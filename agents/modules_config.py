"""Shared helpers for loading and selecting WebGoat module definitions.

Used by every agent that needs the module list (id, OWASP category, risk
level, description) so the YAML schema is only known in one place.
"""

from __future__ import annotations

from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODULES_CONFIG_PATH = PROJECT_ROOT / "config" / "webgoat_modules.yaml"


def load_modules(config_path: Path = DEFAULT_MODULES_CONFIG_PATH) -> list[dict]:
    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["modules"]


def select_modules(modules: list[dict], module_ids: list[str]) -> list[dict]:
    by_id = {m["id"]: m for m in modules}
    missing = [mid for mid in module_ids if mid not in by_id]
    if missing:
        raise ValueError(f"Unknown module id(s): {', '.join(missing)}")
    return [by_id[mid] for mid in module_ids]
