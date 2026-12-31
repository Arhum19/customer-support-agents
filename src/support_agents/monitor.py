"""Monitoring: a summary of how the system has been doing, from logs/traces.jsonl.

Run with:  python -m support_agents.monitor
"""
import json
from collections import Counter

from .config import load_config


def summarise(traces: list[dict]) -> dict:
    if not traces:
        return {"messages": 0}
    seconds = sorted(t["seconds"] for t in traces)
    handoffs = [t for t in traces if t["handoff"]]
    return {
        "messages": len(traces),
        "handoff_rate": round(len(handoffs) / len(traces), 2),
        "seconds_typical": seconds[len(seconds) // 2],
        "seconds_slowest": seconds[-1],
        "handoff_reasons": dict(Counter(reason for t in handoffs for reason in t["reasons"]).most_common()),
        "most_used_sections": dict(Counter(s for t in traces for s in t["sections"]).most_common(5)),
    }


def main() -> None:
    path = load_config()["paths"]["logs"] / "traces.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    print(json.dumps(summarise([json.loads(line) for line in lines if line.strip()]), indent=2))


if __name__ == "__main__":
    main()
