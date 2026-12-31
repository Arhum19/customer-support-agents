"""When does the AI answer, and when does a person take over?"""
import json

import pytest

from support_agents import risk


def last(conversation):
    return conversation["messages"][-1]


def test_calm_question_is_answered_with_real_sources_only(send, llm):
    result = send("How many days do I have to return a shirt?")
    assert result["status"] == "ai" and last(result)["sender"] == "ai"
    assert last(result)["details"]["sources"] == ["returns/return_window"]  # "made/up" was removed
    assert llm.calls == ["orchestrator", "emotion", "reply", "reviewer"]


@pytest.mark.parametrize("text", ["I want to talk to a real person", "Mujhe insaan se baat karni hai", "human please"])
def test_asking_for_a_person_works_at_once_without_the_ai(send, llm, text):
    llm.down = True
    result = send(text)
    assert result["status"] == "waiting" and result["reasons"] == ["customer asked for a person"]
    assert llm.calls == []


def test_very_angry_customer_goes_to_a_person_before_any_reply(send, llm):
    llm.set("emotion", emotion="angry", anger=5)
    result = send("This is terrible!!!")
    assert result["status"] == "waiting" and result["risk"] >= 60 and "reply" not in llm.calls


def test_anger_that_continues_goes_to_a_person(send, llm):
    llm.set("emotion", emotion="angry", anger=4)
    assert send("I am angry")["status"] == "ai"
    result = send("Still angry")
    assert result["status"] == "waiting" and "still upset after the last reply" in result["reasons"]


@pytest.mark.parametrize("topic", ["legal", "safety", "fraud", "privacy"])
def test_sensitive_topics_go_to_a_person_even_when_calm(send, llm, topic):
    llm.set("orchestrator", sensitive_topic=topic)
    result = send("something serious")
    assert result["status"] == "waiting"
    assert ("1122" in last(result)["text"]) == (topic == "safety")


@pytest.mark.parametrize("agent, change, reason", [
    ("reply", {"can_answer": False, "reply": ""}, "answer not found"),
    ("reviewer", {"supported": False}, "failed the reviewer"),
    ("reviewer", {"claims_action": True}, "failed the reviewer"),
    ("reviewer", {"unsafe": True}, "failed the reviewer"),
])
def test_bad_or_missing_answers_never_reach_the_customer(send, llm, agent, change, reason):
    llm.set(agent, **change)
    result = send("question")
    assert result["status"] == "waiting" and reason in result["reasons"][0]
    assert all(m["sender"] != "ai" for m in result["messages"])


def test_ai_failure_goes_to_a_person_instead_of_crashing(send, llm):
    llm.down = True
    result = send("Where is my order?")
    assert result["status"] == "waiting" and result["reasons"] == ["AI is not available"]


def test_ai_gives_up_after_its_limit_of_replies(send, cfg):
    for _ in range(cfg["risk"]["max_ai_replies"]):
        assert send("another question")["status"] == "ai"
    assert send("one more")["status"] == "waiting"


def test_ai_stays_silent_after_handoff(send, llm):
    send("human please")
    result = send("hello?")
    assert last(result)["sender"] == "customer" and llm.calls == []


def test_orders_are_fetched_only_when_needed_and_only_for_this_customer(send, llm):
    send("question")
    assert "SN-1001" not in "".join(llm.prompts)
    llm.set("orchestrator", needs_orders=True)
    send("Show me order SN-1003")
    facts = llm.prompts[-1].split("<orders>")[1].split("</orders>")[0]
    assert "SN-1001" in facts and "SN-1003" not in facts and "kettle" not in facts.lower()


def test_trace_has_no_message_text(send, service):
    send("a very private sentence")
    line = service.trace_file.read_text()
    assert "private sentence" not in line
    assert json.loads(line)["steps"] == ["check", "plan", "emotion", "knowledge", "reply", "review"]


def test_score_is_capped_and_levels_match(cfg):
    rs = cfg["risk"]
    value, reasons = risk.score(rs, anger=5, previous_anger=5, sensitive_topic="legal", suspicious=True)
    assert value == 100 and len(reasons) == 4
    assert [risk.level(rs, v) for v in (0, 29, 30, 59, 60)] == ["low", "low", "medium", "medium", "high"]
