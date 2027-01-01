"""What happens when a customer sends a message or asks for a person."""
import json
import logging
import threading
import time
from collections import defaultdict
from logging.handlers import RotatingFileHandler

from . import risk
from .agents import Agents
from .graph import SupportGraph
from .llm import GeminiLLM
from .rag import KnowledgeBase
from .security import mask_private_data
from .store import Store, now
from .tools import OrderTool

log = logging.getLogger("support_agents")

# Fixed text, so it is always correct and works when the AI is down.
HANDOFF_TEXT = (
    "I am passing you to a member of our team, who will reply here. They can see this conversation, so you do not "
    "need to repeat anything. (Aap ki baat hamari team ke ek insaan tak pahuncha di gayi hai.)\n\n"
    "Our team works Monday to Saturday, 9 am to 9 pm."
)
TAKEOVER_TEXT = "A member of our team has joined the chat."
SAFETY_TEXT = "If anyone is hurt or in danger, call the emergency number 1122 first and stop using the product.\n\n"


def setup_logging(folder) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    if not log.handlers:
        for handler in (logging.StreamHandler(),
                        RotatingFileHandler(folder / "app.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")):
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            log.addHandler(handler)
        log.setLevel(logging.INFO)
        log.propagate = False


class SupportService:
    def __init__(self, cfg: dict, llm=None):
        paths = cfg["paths"]
        self.cfg = cfg
        self.llm = llm or GeminiLLM(cfg["llm"])
        self.store = Store(paths["storage"])
        self.knowledge = KnowledgeBase(paths["policies"], paths["storage"], **cfg["rag"])
        self.graph = SupportGraph(Agents(self.llm, cfg["prompts"]), self.knowledge, OrderTool(paths["orders"]), cfg["risk"])
        self.trace_file = paths["logs"] / "traces.jsonl"
        self._turns = defaultdict(threading.Lock)  # one lock per conversation
        self.progress: dict[str, list[str]] = {}  # conversation -> steps started for the message being answered

    def send(self, conversation: dict, text: str) -> None:
        """Messages of one conversation take turns: the next one starts when the one before has its answer.

        Other conversations are not held up.
        """
        with self._turns[conversation["id"]]:
            # Read it again: an earlier message may have changed it while this one waited.
            self._answer(self.store.get(conversation["id"]), text)

    def _answer(self, conversation: dict, text: str) -> None:
        conversation_id = conversation["id"]
        text = mask_private_data(text.strip())
        self.store.add_message(conversation_id, "customer", text)
        if conversation["status"] != "ai":
            return  # a person is handling it; the AI stays silent

        started = time.perf_counter()
        history = [{"sender": m["sender"], "text": m["text"]} for m in conversation["messages"]]
        steps = self.progress[conversation_id] = []
        try:
            state = self.graph.run(
                customer_id=conversation["customer_id"], message=text, on_step=steps.append,
                history=history[-self.cfg["limits"]["history_messages"]:],
                ai_replies=sum(m["sender"] == "ai" for m in history), previous_anger=conversation["anger"],
            )
        finally:
            del self.progress[conversation_id]
        emotion = state.get("emotion")
        facts = {"risk": state["risk"], "reasons": state["reasons"],
                 "anger": emotion.anger if emotion else conversation["anger"],
                 "emotion": emotion.emotion if emotion else conversation["emotion"]}
        seconds = round(time.perf_counter() - started, 2)
        self._trace(conversation_id, state, seconds)
        # Shown to staff only (see for_customer in api.py).
        work = {"steps": state["steps"], "risk": state["risk"], "reasons": state["reasons"], "seconds": seconds}

        if self.store.get(conversation_id)["status"] != "ai":
            return  # the customer pressed "Talk to a person" while the AI was working
        if state["handoff"]:
            self.hand_off(conversation_id, state.get("plan") and state["plan"].sensitive_topic == "safety", work, **facts)
            return
        self.store.update(conversation_id, **facts)
        self.store.add_message(conversation_id, "ai", state["draft"].reply, {
            "sources": state["draft"].used_sources,
            "risk_level": risk.level(self.cfg["risk"], state["risk"]),
            "work": work,
        })

    def hand_off(self, conversation_id: str, safety: bool = False, work: dict | None = None, **facts) -> None:
        self.store.update(conversation_id, status="waiting", **facts)
        self.store.add_message(conversation_id, "system", (SAFETY_TEXT if safety else "") + HANDOFF_TEXT,
                               {"work": work} if work else None)
        log.info("handoff conversation=%s risk=%s reasons=%s", conversation_id[:8], facts["risk"], facts["reasons"])

    def customer_wants_person(self, conversation: dict) -> None:
        if conversation["status"] == "ai":
            self.hand_off(conversation["id"], risk=100, reasons=["customer asked for a person"])

    def take_over(self, conversation: dict) -> None:
        """Staff can step into any open chat. The AI is silent from then on."""
        if conversation["status"] in ("ai", "waiting"):
            self.store.update(conversation["id"], status="human")
            self.store.add_message(conversation["id"], "system", TAKEOVER_TEXT)
            log.info("takeover conversation=%s", conversation["id"][:8])

    def _trace(self, conversation_id: str, state: dict, seconds: float) -> None:
        """One line per message for monitoring. The message text is left out on purpose."""
        record = {
            "time": now(), "conversation": conversation_id[:8], "steps": state["steps"], "risk": state["risk"],
            "reasons": state["reasons"], "handoff": state["handoff"], "seconds": seconds,
            "sections": [s.id for s in state.get("sections", [])],
            "model": getattr(self.llm, "model", "test"), "prompts": self.cfg["prompts"]["version"],
            "knowledge": self.knowledge.version,
        }
        self.trace_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.trace_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
