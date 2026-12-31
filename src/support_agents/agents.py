"""The four LLM agents. Each has one job and must answer in a fixed shape."""
import json
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from .rag import Section
from .security import as_data


class Plan(BaseModel):
    intent: Literal["policy_question", "order_question", "complaint", "small_talk", "out_of_scope"]
    needs_policies: bool
    needs_orders: bool
    search_query: str
    wants_human: bool
    sensitive_topic: Literal["none", "legal", "safety", "fraud", "privacy"]


class Emotion(BaseModel):
    emotion: Literal["angry", "frustrated", "worried", "sad", "neutral", "happy"]
    anger: int = Field(ge=1, le=5)


class Draft(BaseModel):
    can_answer: bool
    reply: str
    used_sources: list[str]


class Review(BaseModel):
    supported: bool
    claims_action: bool
    unsafe: bool
    reason: str

    @property
    def passed(self) -> bool:
        return self.supported and not self.claims_action and not self.unsafe


class Agents:
    def __init__(self, llm, prompts: dict):
        self.llm, self.prompts = llm, prompts

    def _ask(self, agent: str, prompt: str, schema: type[BaseModel]):
        return self.llm.generate(agent, f"{self.prompts['shared']}\n{self.prompts[agent]}", prompt, schema)

    @staticmethod
    def _customer(message: str, history: list[dict]) -> str:
        past = "\n".join(f"{m['sender']}: {as_data(m['text'])}" for m in history) or "(first message)"
        return f"<conversation>\n{past}\n</conversation>\n<customer_message>\n{as_data(message)}\n</customer_message>"

    @staticmethod
    def _facts(sections: list[Section], orders: list[dict]) -> str:
        policies = "\n\n".join(f"[{s.id}] {s.title}\n{s.text}" for s in sections) or "(none)"
        return (f"Today is {date.today().isoformat()}.\n<policies>\n{policies}\n</policies>\n"
                f"<orders>\n{json.dumps(orders, indent=1) if orders else '(none)'}\n</orders>")

    def plan(self, message: str, history: list[dict]) -> Plan:
        return self._ask("orchestrator", self._customer(message, history), Plan)

    def emotion(self, message: str, history: list[dict]) -> Emotion:
        return self._ask("emotion", self._customer(message, history), Emotion)

    def reply(self, message, history, intent, emotion, sections, orders) -> Draft:
        prompt = (f"{self._facts(sections, orders)}\n{self._customer(message, history)}\n"
                  f"Intent: {intent}. Customer feels: {emotion}.")
        return self._ask("reply", prompt, Draft)

    def review(self, message, reply, sections, orders) -> Review:
        prompt = (f"{self._facts(sections, orders)}\n{self._customer(message, [])}\n"
                  f"<draft>\n{as_data(reply)}\n</draft>")
        return self._ask("reviewer", prompt, Review)
