"""Decides when a person takes over. Plain rules, so the same facts always give the same decision."""


def score(settings: dict, *, anger: int = 1, previous_anger: int = 1, sensitive_topic: str = "none",
          suspicious: bool = False, no_answer: bool = False, failed_review: bool = False) -> tuple[int, list[str]]:
    """Return a score from 0 to 100 and the reasons behind it."""
    points = [
        (settings["anger_points"][anger], f"anger level {anger} of 5"),
        (settings["still_angry"] if anger >= 3 and previous_anger >= 3 else 0, "still upset after the last reply"),
        (settings["sensitive_topic"] if sensitive_topic != "none" else 0, f"sensitive topic: {sensitive_topic}"),
        (settings["suspicious_message"] if suspicious else 0, "message looks like an attempt to trick the AI"),
        (settings["no_answer"] if no_answer else 0, "answer not found in the store documents"),
        (settings["failed_review"] if failed_review else 0, "reply failed the reviewer's check"),
    ]
    return min(100, sum(p for p, _ in points)), [reason for p, reason in points if p]


def level(settings: dict, value: int) -> str:
    if value >= settings["handoff_at"]:
        return "high"
    return "medium" if value >= settings["medium_at"] else "low"
