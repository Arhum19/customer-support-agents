"""Tests use a scripted stand-in for Gemini: free, repeatable, and no API key needed."""
import copy

import pytest

from support_agents.agents import Draft, Emotion, Plan, Review
from support_agents.config import load_config
from support_agents.llm import LLMUnavailable
from support_agents.service import SupportService


class FakeLLM:
    model, ready = "fake", True

    def __init__(self):
        self.calls, self.prompts, self.down = [], [], False
        self.answers = {
            "orchestrator": Plan(intent="policy_question", needs_policies=True, needs_orders=False,
                                 search_query="return window days", wants_human=False, sensitive_topic="none"),
            "emotion": Emotion(emotion="neutral", anger=1),
            "reply": Draft(can_answer=True, reply="You have 14 days.", used_sources=["returns/return_window", "made/up"]),
            "reviewer": Review(supported=True, claims_action=False, unsafe=False, reason="fine"),
        }

    def set(self, agent, **changes):
        self.answers[agent] = self.answers[agent].model_copy(update=changes)

    def generate(self, agent, system, prompt, schema):
        if self.down:
            raise LLMUnavailable("test")
        self.calls.append(agent)
        self.prompts.append(prompt)
        return self.answers[agent].model_copy(deep=True)


@pytest.fixture(scope="session")
def storage(tmp_path_factory):
    return tmp_path_factory.mktemp("storage")


@pytest.fixture
def cfg(storage, tmp_path):
    cfg = copy.deepcopy(load_config())
    cfg["paths"] |= {"storage": storage, "logs": tmp_path / "logs"}
    return cfg


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def service(cfg, llm):
    return SupportService(cfg, llm)


@pytest.fixture
def send(service):
    """Send messages in one conversation and return it as it is afterwards."""
    conversation_id = service.store.create("C001")

    def _send(text):
        service.send(service.store.get(conversation_id), text)
        return service.store.get(conversation_id)

    return _send
