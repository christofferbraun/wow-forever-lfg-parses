"""Local config in %APPDATA%\\ForeverLFGParses. Secrets stay out of the repo."""

from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT_WOW = r"C:\Program Files (x86)\World of Warcraft\_forever_"


def appdata_dir() -> Path:
    root = os.environ.get("APPDATA") or str(Path.home() / ".config")
    path = Path(root) / "ForeverLFGParses"
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_path() -> Path:
    return appdata_dir() / "config.json"


def log_path() -> Path:
    return appdata_dir() / "companion.log"


def cache_path() -> Path:
    return appdata_dir() / "cache.sqlite"


def load_config() -> dict:
    path = config_path()
    data = {
        "client_id": "",
        "client_secret": "",
        "wow_path": DEFAULT_WOW,
        "autostart": False,
        "paused": False,
        "points_cap_per_hour": 1000,
    }
    if path.is_file():
        try:
            stored = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                data.update(stored)
        except (OSError, json.JSONDecodeError):
            pass
    return data


def save_config(data: dict) -> None:
    path = config_path()
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def credentials_ready(data: dict) -> bool:
    return bool(data.get("client_id") and data.get("client_secret"))
