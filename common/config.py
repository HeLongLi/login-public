from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


@lru_cache(maxsize=1)
def load_env_config() -> dict[str, Any]:
    raw_config = _load_yaml(CONFIG_DIR / "env.yaml")
    current_env = raw_config["current_env"]
    env_config = raw_config["environments"][current_env]
    defaults = raw_config.get("defaults", {})
    return {"current_env": current_env, **defaults, **env_config}


@lru_cache(maxsize=1)
def load_db_config() -> dict[str, Any]:
    return _load_yaml(CONFIG_DIR / "db.yaml").get("mysql", {})
