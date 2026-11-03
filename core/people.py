"""
core/people.py — who the assistant is talking to, and what it knows about them.

long_term.json is one memory for the whole machine, which is right for the
owner and wrong for everybody else in the house: "my favourite colour is green"
from a sister should not overwrite the owner's. This keeps a small memory per
PERSON in memory/people/<name>.json, and a notion of the CURRENT person, set by
whichever recogniser last identified someone (voice_id, face_id, or main.py's
check after each spoken turn).

The owner's memory stays in long_term.json as before; this only adds to it.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


PEOPLE_DIR = _base_dir() / "memory" / "people"
_MAX_FACTS = 60
_lock = threading.Lock()
_current = {"name": "", "source": "", "at": 0.0}


def _file(name: str) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_") or "pessoa"
    return PEOPLE_DIR / f"{slug}.json"


def _load(name: str) -> dict:
    try:
        d = json.loads(_file(name).read_text(encoding="utf-8"))
        if isinstance(d, dict):
            d.setdefault("facts", {})
            return d
    except Exception:
        pass
    return {"name": name, "facts": {}, "first_seen": time.strftime("%Y-%m-%d %H:%M")}


def _save(d: dict) -> None:
    path = _file(d["name"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


# ── current person ───────────────────────────────────────────────────────────

def set_current(name: str, source: str) -> bool:
    """Record who is here now. True when that is a CHANGE of person."""
    name = (name or "").strip()
    if not name:
        return False
    with _lock:
        changed = name.lower() != _current["name"].lower()
        _current.update(name=name, source=source, at=time.monotonic())
        d = _load(name)
        d["last_seen"] = time.strftime("%Y-%m-%d %H:%M")
        _save(d)
    return changed


def current() -> str:
    """The person identified within the last 30 minutes, or ''."""
    with _lock:
        if _current["name"] and time.monotonic() - _current["at"] < 1800:
            return _current["name"]
    return ""


# ── per-person memory ───────────────────────────────────────────────────────

def remember(name: str, key: str, value: str) -> None:
    with _lock:
        d = _load(name)
        d["facts"][key.strip()[:60]] = {"value": value.strip()[:300],
                                         "at": time.strftime("%Y-%m-%d")}
        if len(d["facts"]) > _MAX_FACTS:
            oldest = sorted(d["facts"], key=lambda k: d["facts"][k].get("at", ""))
            for k in oldest[:len(d["facts"]) - _MAX_FACTS]:
                d["facts"].pop(k)
        _save(d)


def forget(name: str, key: str) -> bool:
    with _lock:
        d = _load(name)
        hit = next((k for k in d["facts"] if k.lower() == key.strip().lower()), "")
        if not hit:
            return False
        d["facts"].pop(hit)
        _save(d)
    return True


def facts(name: str) -> dict[str, str]:
    with _lock:
        return {k: v["value"] for k, v in _load(name)["facts"].items()}


def known() -> list[str]:
    if not PEOPLE_DIR.exists():
        return []
    out = []
    for p in sorted(PEOPLE_DIR.glob("*.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")).get("name") or p.stem)
        except Exception:
            continue
    return out


def describe(name: str) -> str:
    """One line for the model: who this is and what is known about them."""
    f = facts(name)
    if not f:
        return f"{name} (nothing stored about them yet)"
    return f"{name} — " + "; ".join(f"{k}: {v}" for k, v in list(f.items())[:15])
