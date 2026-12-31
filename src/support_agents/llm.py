"""The only file that talks to Gemini. Every agent goes through generate()."""
import logging
import os
import threading
import time
from datetime import date

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

log = logging.getLogger("support_agents")


class LLMUnavailable(Exception):
    """No usable answer from the LLM. The conversation then goes to a person."""


class GeminiLLM:
    def __init__(self, settings: dict):
        self.s = settings
        self.model = settings["model"]
        self.backup = settings.get("backup_model")
        self._used_up: dict[str, float] = {}  # model -> when to try it again
        key = os.getenv("GEMINI_API_KEY", "").strip()
        self.client = (
            genai.Client(api_key=key, http_options=types.HttpOptions(timeout=settings["timeout_seconds"] * 1000))
            if key else None
        )
        self._lock, self._day, self._calls = threading.Lock(), date.today(), 0
        self.tokens = {"input": 0, "output": 0}

    @property
    def ready(self) -> bool:
        return self.client is not None

    def _count_call(self) -> None:
        with self._lock:
            if self._day != date.today():
                self._day, self._calls = date.today(), 0
            if self._calls >= self.s["max_calls_per_day"]:
                raise LLMUnavailable("daily call limit reached")
            self._calls += 1

    def _choose_model(self) -> str:
        """The main model, or the backup while the main one has no free calls left today."""
        for model in (self.model, self.backup):
            if model and self._used_up.get(model, 0) < time.time():
                return model
        raise LLMUnavailable("no free calls left today")

    def generate(self, agent: str, system: str, prompt: str, schema: type[BaseModel]) -> BaseModel:
        """Ask for an answer in a fixed JSON shape and check that shape."""
        if not self.client:
            raise LLMUnavailable("GEMINI_API_KEY is not set")
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=self.s["temperature"],
            max_output_tokens=self.s["max_output_tokens"],
            response_mime_type="application/json",
            response_schema=schema,
        )
        for attempt in range(self.s["max_retries"] + 1):
            model = self._choose_model()
            self._count_call()
            started = time.perf_counter()
            try:
                response = self.client.models.generate_content(model=model, contents=prompt, config=config)
                result = schema.model_validate_json(response.text or "")
            except errors.APIError as error:
                log.warning("llm_error agent=%s model=%s code=%s attempt=%d", agent, model, error.code, attempt + 1)
                if error.code == 429 and "PerDay" in str(error.details):
                    self._used_up[model] = time.time() + 1800  # waiting seconds will not help; look again in 30 minutes
                    continue
                if error.code not in (429, 500, 502, 503, 504) or attempt == self.s["max_retries"]:
                    raise LLMUnavailable(f"Gemini error {error.code}") from error
                # The free plan counts calls per minute, so "too many requests" needs a longer wait.
                time.sleep((5 if error.code == 429 else 2) * 2**attempt)
            except Exception as error:  # timeout, connection problem or a reply in the wrong shape
                log.warning("llm_error agent=%s type=%s attempt=%d", agent, type(error).__name__, attempt + 1)
                if attempt == self.s["max_retries"]:
                    raise LLMUnavailable(type(error).__name__) from error
            else:
                usage = response.usage_metadata
                used_in = (usage and usage.prompt_token_count) or 0
                used_out = ((usage and usage.candidates_token_count) or 0) + ((usage and usage.thoughts_token_count) or 0)
                with self._lock:
                    self.tokens["input"] += used_in
                    self.tokens["output"] += used_out
                log.info("llm agent=%s model=%s ms=%d tokens_in=%d tokens_out=%d", agent, model,
                         (time.perf_counter() - started) * 1000, used_in, used_out)
                return result
        raise LLMUnavailable("no attempts left")
