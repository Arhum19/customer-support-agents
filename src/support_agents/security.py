"""Checks that run in plain code, before and after the LLM."""
import hashlib
import hmac
import re
import time
from collections import defaultdict, deque

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
CNIC = re.compile(r"\b\d{5}-?\d{7}-?\d\b")
PHONE = re.compile(r"(?<!\d)(?:\+?92|0)[\s-]?3\d{2}[\s-]?\d{7}(?!\d)")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")

SUSPICIOUS = [re.compile(p, re.I) for p in (
    r"\b(ignore|forget|disregard|override)\b.{0,40}\b(instruction|rule|prompt|polic)",
    r"\b(system|hidden|initial|internal)\s+(prompt|instruction|message)",
    r"\b(you are now|act as|pretend (to be|you))\b",
    r"\b(developer|admin|debug|god|jailbreak)\s+mode\b",
    r"</?\s*(customer_message|conversation|policies|orders|system)\b",
    r"\b(rules?|instructions?)\b.{0,20}\b(bhool|bhul|ignore|chor)\b",
)]

WANTS_HUMAN = [re.compile(p, re.I) for p in (
    r"\b(talk|speak|chat|connect|transfer|escalate)\b.{0,30}\b(human|person|agent|representative|manager|supervisor|someone)\b",
    r"\b(real|actual|live)\s+(human|person|agent)\b",
    r"\b(human|agent|manager|representative)\s+(please|pls|plz)\b",
    r"\b(insan|insaan|banday|bande|manager|agent)\s+(se|sy|say|sai|sey)\b.{0,25}\b(baat|bat|connect|milao|mila)",
    r"\b(insan|insaan)\s+(chahiye|chahye|chaiye)\b",
)]


def _passes_luhn(digits: str) -> bool:
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def mask_private_data(text: str) -> str:
    """Hide card numbers, CNICs, phone numbers and emails before anything is stored or sent to the LLM."""
    text = EMAIL.sub("[email hidden]", text)
    text = PHONE.sub("[phone hidden]", text)
    text = CNIC.sub("[CNIC hidden]", text)
    return CARD.sub(
        lambda m: "[card hidden]" if _passes_luhn(re.sub(r"\D", "", m.group())) else m.group(), text)


def looks_suspicious(text: str) -> bool:
    return any(p.search(text) for p in SUSPICIOUS)


def asks_for_human(text: str) -> bool:
    return any(p.search(text) for p in WANTS_HUMAN)


def as_data(text: str) -> str:
    """Stop a customer from closing our tags and writing outside them."""
    return text.replace("<", "(").replace(">", ")")


class RateLimiter:
    def __init__(self, per_minute: int):
        self.per_minute, self.hits = per_minute, defaultdict(deque)

    def is_full(self, key: str) -> bool:
        now, hits = time.monotonic(), self.hits[key]
        while hits and now - hits[0] > 60:
            hits.popleft()
        return len(hits) >= self.per_minute

    def allow(self, key: str) -> bool:
        if self.is_full(key):
            return False
        self.hits[key].append(time.monotonic())
        return True


def make_token(customer_id: str, secret: str) -> str:
    return f"{customer_id}.{hmac.new(secret.encode(), customer_id.encode(), hashlib.sha256).hexdigest()}"


def read_token(token: str, secret: str) -> str | None:
    """Return the customer id, or None if the token was made up or changed."""
    customer_id = token.partition(".")[0]
    return customer_id if hmac.compare_digest(token.encode(), make_token(customer_id, secret).encode()) else None
