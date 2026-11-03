"""
core/diary.py — a diary of each day, and the thread to pick up the next one.

HOW A DAY IS RECORDED
    Every time a conversation ends, main.py's session summary is also appended
    here (log_session). Nothing else is written during the day.

HOW A DAY IS CLOSED
    The first time the assistant starts on a NEW day, close_pending_days()
    writes the diary of every earlier day that has sessions but no diary yet:
    the sessions, the tasks completed that day (memory/tasks.json) and what was
    learned (memory/learning.json), turned by a model into a short entry plus
    the things left in progress. One model call per day, at most, and only
    once — the result is a file.

HOW IT IS USED
    continuation_hint() gives the morning greeting a sentence like "yesterday
    you were working on X" so the assistant can offer to continue. The diary
    tool (actions/diary.py) reads any day back.

Files: memory/diary/YYYY-MM-DD.sessions.json and YYYY-MM-DD.json (git-ignored).
"""

from __future__ import annotations

import json
import sys
import threading
from datetime import date, datetime, timedelta
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


DIARY_DIR = _base_dir() / "memory" / "diary"
_MEM_DIR  = _base_dir() / "memory"
_lock = threading.Lock()


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def log_session(summary: str, turns: list[str] | None = None) -> None:
    """Record one finished conversation under today's date."""
    summary = (summary or "").strip()
    if not summary:
        return
    today = date.today().isoformat()
    path = DIARY_DIR / f"{today}.sessions.json"
    with _lock:
        items = _read(path, [])
        items.append({"time": datetime.now().strftime("%H:%M"), "summary": summary[:400],
                      "user_said": [t[6:][:160] for t in (turns or [])
                                    if t.startswith("User: ")][-12:]})
        _write(path, items)


def _day_facts(day: str) -> dict:
    tasks = _read(_MEM_DIR / "tasks.json", [])
    learning = _read(_MEM_DIR / "learning.json", {})
    return {
        "sessions": _read(DIARY_DIR / f"{day}.sessions.json", []),
        "tasks_done": [t["text"] for t in tasks
                       if t.get("done") and str(t.get("completed", "")).startswith(day)],
        "tasks_open": [t["text"] for t in tasks if not t.get("done")][:10],
        "learned": [l["topic"] for l in learning.get("learned", [])
                    if str(l.get("at", "")).startswith(day)],
    }


def close_day(day: str, persist: bool = True) -> dict | None:
    """Write the diary for `day` (YYYY-MM-DD) and return it, or None if there is nothing."""
    facts = _day_facts(day)
    if not facts["sessions"] and not facts["tasks_done"] and not facts["learned"]:
        return None
    from core import gemini
    entry = gemini.as_json(
        "You keep a voice assistant's diary. From the facts of one day below, "
        "reply with JSON only: {\"diary\": \"3-6 sentences in Brazilian Portuguese, "
        "first person as the assistant, warm and concrete — what the user and you "
        "did, finished and learned\", \"open_threads\": [\"short phrases in "
        "Brazilian Portuguese of things left in progress that the user may want to "
        "continue, at most 3, empty if none\"]}\n\nFACTS:\n"
        + json.dumps(facts, ensure_ascii=False),
        tier=gemini.SMART, timeout_ms=30_000, default=None)
    if not isinstance(entry, dict) or not entry.get("diary"):
        # No model: still keep a plain diary so the day is not lost.
        entry = {"diary": " ".join(s["summary"] for s in facts["sessions"]) or
                          "Dia sem conversas registradas.",
                 "open_threads": []}
    entry["date"] = day
    entry["tasks_done"] = facts["tasks_done"]
    entry["learned"] = facts["learned"]
    entry["sessions"] = len(facts["sessions"])
    if persist:
        with _lock:
            _write(DIARY_DIR / f"{day}.json", entry)
    return entry


def close_pending_days(max_days: int = 7) -> list[str]:
    """Close every earlier day (up to a week back) that has sessions but no diary."""
    closed = []
    today = date.today()
    for back in range(1, max_days + 1):
        day = (today - timedelta(days=back)).isoformat()
        if (DIARY_DIR / f"{day}.sessions.json").exists() and not (DIARY_DIR / f"{day}.json").exists():
            try:
                if close_day(day):
                    closed.append(day)
            except Exception as e:
                print(f"[Diary] ⚠️ could not close {day}: {e}")
    return closed


def read_day(day: str) -> dict | None:
    """The diary of a day. Today's is written on the spot and NOT saved, since
    the day is not over; an earlier day without one is closed now."""
    if day == date.today().isoformat():
        return close_day(day, persist=False)
    return _read(DIARY_DIR / f"{day}.json", None) or close_day(day)


def days() -> list[str]:
    if not DIARY_DIR.exists():
        return []
    return sorted({p.name[:10] for p in DIARY_DIR.glob("????-??-??*.json")}, reverse=True)


def continuation_hint() -> str:
    """A clause for the greeting about the latest closed day, or ''."""
    for day in days():
        if day == date.today().isoformat():
            continue
        entry = _read(DIARY_DIR / f"{day}.json", None)
        if not entry:
            continue
        threads = [t for t in entry.get("open_threads", []) if t][:2]
        delta = (date.today() - date.fromisoformat(day)).days
        when = "yesterday" if delta == 1 else f"{delta} days ago"
        if threads:
            return (f" From your diary, {when} the user was in the middle of: "
                    f"{'; '.join(threads)}. Ask briefly if they want to continue.")
        return f" From your diary, {when}: {entry['diary'][:200]}"
    return ""
