"""The Gemini client itself, with Google's side replaced by a script."""
from types import SimpleNamespace

import pytest
from google.genai import errors
from pydantic import BaseModel

from support_agents import llm as module
from support_agents.llm import GeminiLLM, LLMUnavailable


class Answer(BaseModel):
    ok: bool


GOOD = SimpleNamespace(text='{"ok": true}', usage_metadata=None)
BUSY = errors.ServerError(503, {"error": {"message": "busy"}})
TOO_FAST = errors.ClientError(429, {"error": {"details": [{"violations": [{"quotaId": "PerMinute"}]}]}})
DAY_OVER = errors.ClientError(429, {"error": {"details": [{"violations": [{"quotaId": "GenerateRequestsPerDay"}]}]}})
BAD_KEY = errors.ClientError(400, {"error": {"message": "API key not valid"}})


@pytest.fixture
def gemini(cfg, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    waits, used = [], []
    monkeypatch.setattr(module.time, "sleep", waits.append)

    def build(*script, **changes):
        llm = GeminiLLM({**cfg["llm"], "model": "main", "backup_model": "backup", "max_retries": 2, **changes})
        steps = iter(script)

        def call(model, **_):
            used.append(model)
            step = next(steps)
            if isinstance(step, Exception):
                raise step
            return step

        llm.client = SimpleNamespace(models=SimpleNamespace(generate_content=call))
        llm.waits, llm.used = waits, used
        return llm

    return build


def ask(llm):
    return llm.generate("reply", "system", "prompt", Answer)


def test_short_problems_are_retried_with_a_longer_wait_for_rate_limits(gemini):
    llm = gemini(BUSY, TOO_FAST, GOOD)
    assert ask(llm).ok and llm.waits == [2, 10] and llm.used == ["main"] * 3


def test_backup_model_takes_over_when_the_day_is_used_up(gemini):
    llm = gemini(DAY_OVER, GOOD, GOOD)
    assert ask(llm).ok and ask(llm).ok
    assert llm.used == ["main", "backup", "backup"] and llm.waits == []  # no pointless waiting


def test_gives_up_when_both_models_are_used_up(gemini):
    with pytest.raises(LLMUnavailable):
        ask(gemini(DAY_OVER, DAY_OVER))


@pytest.mark.parametrize("script", [[BAD_KEY], [BUSY] * 3, [SimpleNamespace(text="not json", usage_metadata=None)] * 3])
def test_lasting_problems_become_llm_unavailable(gemini, script):
    llm = gemini(*script)
    with pytest.raises(LLMUnavailable):
        ask(llm)
    assert len(llm.used) == len(script)


def test_own_daily_limit_and_missing_key(gemini, monkeypatch):
    with pytest.raises(LLMUnavailable):
        ask(gemini(GOOD, max_calls_per_day=0))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert not GeminiLLM({"model": "main", "timeout_seconds": 1}).ready
