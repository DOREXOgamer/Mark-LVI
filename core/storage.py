"""
core/storage.py — where the app lives on disk, and how its JSON files are kept.

Every feature module used to carry its own copy of the same three helpers:
find the app folder (source checkout or frozen .exe), read a JSON file with a
fallback, and write one atomically. They live here once, so a fix to one of
them (atomic writes, the frozen-build path) reaches every caller.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any


def base_dir() -> Path:
    """The app folder: next to the .exe in a frozen build, else the repo root."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR   = base_dir()
MEMORY_DIR = BASE_DIR / "memory"


def read_json(path: Path, default: Any = None) -> Any:
    """The file's JSON, or a fresh copy of `default` when it is missing,
    unreadable, or not the same kind of value as `default` (a list where a
    dict is expected, say). `default=None` accepts any JSON value."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return copy.deepcopy(default)
    if default is not None and not isinstance(data, type(default)):
        return copy.deepcopy(default)
    return data


def write_json(path: Path, data: Any, indent: int | None = 2) -> None:
    """Write atomically: a crash mid-write leaves the old file, never half a new one."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")
    tmp.replace(path)
