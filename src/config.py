"""Configuration loader for config.yaml and environment variables."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load environment variables from .env and YAML configuration."""
    load_dotenv(ROOT_DIR / ".env")
    path = config_path or (ROOT_DIR / "config.yaml")
    with path.open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    cfg["_root_dir"] = str(ROOT_DIR)
    return cfg


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()
