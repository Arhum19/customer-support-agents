"""Loads the settings and prompts, and resolves paths from the project root."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config() -> dict:
    cfg = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
    cfg["paths"] = {name: ROOT / path for name, path in cfg["paths"].items()}
    cfg["prompts"] = yaml.safe_load(cfg["paths"]["prompts"].read_text(encoding="utf-8"))
    return cfg
