r"""The orchestration layer: a LangGraph that decides which agent works next.

check -> plan -> emotion -> [knowledge -> orders] -> reply -> review -> send
   \________\________\___________________________\________\-> handoff (a person takes over)
"""
import logging
from collections.abc import Callable
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from . import risk
from .agents import Agents, Draft, Emotion, Plan, Review
from .llm import LLMUnavailable
from .rag import KnowledgeBase, Section
from .security import asks_for_human, looks_suspicious
from .tools import OrderTool

log = logging.getLogger("support_agents")


class State(TypedDict, total=False):
    # given at the start
    customer_id: str
    message: str           # private data is already hidden
    history: list[dict]
    ai_replies: int
    previous_anger: int
    on_step: Callable[[str], None]  # told the name of each step as it starts
    # filled in by the steps
    suspicious: bool
    plan: Plan
    emotion: Emotion
    sections: list[Section]
    orders: list[dict]
    draft: Draft
    review: Review
    risk: int
    reasons: list[str]
    handoff: bool
    steps: list[str]


class SupportGraph:
    def __init__(self, agents: Agents, knowledge: KnowledgeBase, orders: OrderTool, risk_settings: dict):
        self.agents, self.knowledge, self.order_tool, self.rs = agents, knowledge, orders, risk_settings
        self.graph = self._build()

    # ---- helpers ----
    def _score(self, state: State, **found) -> dict:
        value, reasons = risk.score(
            self.rs,
            anger=state["emotion"].anger if "emotion" in state else 1,
            previous_anger=state.get("previous_anger", 1),
            sensitive_topic=state["plan"].sensitive_topic if "plan" in state else "none",
            suspicious=state.get("suspicious", False),
            **found,
        )
        return {"risk": value, "reasons": reasons, "handoff": value >= self.rs["handoff_at"]}

    @staticmethod
    def _to_person(reason: str, value: int = 100) -> dict:
        return {"risk": value, "reasons": [reason], "handoff": True}

    def _step(self, name, function):
        """Record the step, and send the case to a person if the LLM cannot be used."""
        def run(state: State) -> dict:
            steps = [*state.get("steps", []), name]
            if "on_step" in state:
                state["on_step"](name)
            try:
                return {**function(state), "steps": steps}
            except LLMUnavailable as error:
                log.error("llm_unavailable step=%s reason=%s", name, error)
                return {**self._to_person("AI is not available"), "steps": steps}
        return run

    # ---- steps ----
    def _check(self, state):
        """No LLM here, so asking for a person works at once, even when the AI is down."""
        if asks_for_human(state["message"]):
            return self._to_person("customer asked for a person")
        if state.get("ai_replies", 0) >= self.rs["max_ai_replies"]:
            return self._to_person("too many AI replies without a solution")
        return {"suspicious": looks_suspicious(state["message"]), "handoff": False}

    def _plan(self, state):
        plan = self.agents.plan(state["message"], state["history"])
        if plan.wants_human:
            return {"plan": plan, **self._to_person("customer asked for a person")}
        return {"plan": plan}

    def _emotion(self, state):
        emotion = self.agents.emotion(state["message"], state["history"])
        return {"emotion": emotion, **self._score({**state, "emotion": emotion})}

    def _knowledge(self, state):
        return {"sections": self.knowledge.search(state["plan"].search_query, state["message"])}

    def _orders(self, state):
        return {"orders": self.order_tool.for_customer(state["customer_id"])}

    def _reply(self, state):
        sections, orders = state.get("sections", []), state.get("orders", [])
        draft = self.agents.reply(state["message"], state["history"], state["plan"].intent,
                                  state["emotion"].emotion, sections, orders)
        found = {s.id for s in sections}
        draft.used_sources = [s for s in draft.used_sources if s in found]  # drop invented sources
        no_answer = not draft.can_answer or not draft.reply.strip()
        return {"draft": draft, **self._score(state, no_answer=no_answer)}

    def _review(self, state):
        review = self.agents.review(state["message"], state["draft"].reply,
                                    state.get("sections", []), state.get("orders", []))
        return {"review": review, **self._score(state, failed_review=not review.passed)}

    # ---- wiring ----
    def _build(self):
        g = StateGraph(State)
        for name, function in (("check", self._check), ("plan", self._plan), ("emotion", self._emotion),
                               ("knowledge", self._knowledge), ("orders", self._orders),
                               ("reply", self._reply), ("review", self._review)):
            g.add_node(f"{name}_step", self._step(name, function))

        def unless_handoff(next_step):
            return lambda state: END if state.get("handoff") else next_step

        def after_emotion(state):
            if state["handoff"]:
                return END
            if state["plan"].needs_policies:
                return "knowledge_step"
            # Orders are always looked up for store questions. When the LLM could choose, it sometimes forgot,
            # and then missed facts such as "Final Sale".
            return "reply_step" if state["plan"].intent in ("small_talk", "out_of_scope") else "orders_step"

        g.add_edge(START, "check_step")
        g.add_conditional_edges("check_step", unless_handoff("plan_step"), ["plan_step", END])
        g.add_conditional_edges("plan_step", unless_handoff("emotion_step"), ["emotion_step", END])
        g.add_conditional_edges("emotion_step", after_emotion, ["knowledge_step", "orders_step", "reply_step", END])
        g.add_edge("knowledge_step", "orders_step")
        g.add_edge("orders_step", "reply_step")
        g.add_conditional_edges("reply_step", unless_handoff("review_step"), ["review_step", END])
        g.add_edge("review_step", END)
        return g.compile()

    def run(self, **start) -> State:
        return self.graph.invoke({"history": [], "ai_replies": 0, "previous_anger": 1, **start})
