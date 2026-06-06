from __future__ import annotations

import os
from pathlib import Path


APP_NAME = "DeepPaperReader"
APP_VERSION = "0.1.0"


def app_home() -> Path:
    override = os.environ.get("DEEP_PAPER_READER_HOME")
    if override:
        return Path(override).expanduser().resolve()

    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / APP_NAME

    return Path.home() / f".{APP_NAME}"


def ensure_app_dirs() -> dict[str, Path]:
    root = app_home()
    dirs = {
        "root": root,
        "config": root / "config",
        "db": root / "db",
        "library": root / "library",
        "logs": root / "logs",
        "cache": root / "cache",
        "temp": root / "cache" / "temp",
    }
    for path in dirs.values():
        path.mkdir(parents=True, exist_ok=True)
    return dirs


def db_path() -> Path:
    return ensure_app_dirs()["db"] / "app.sqlite"


def api_providers_path() -> Path:
    return ensure_app_dirs()["config"] / "api-providers.local.json"
