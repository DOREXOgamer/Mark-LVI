"""
JARVIS action — read the assistant's diary (core/diary.py).

"Ana, o que fizemos ontem?", "lê o diário de segunda", "como foi o dia hoje?".
"""

from __future__ import annotations

from datetime import date, timedelta

from core import diary as _diary
from core import outcome

_WEEKDAYS = {"segunda": 0, "terca": 1, "terça": 1, "quarta": 2, "quinta": 3,
             "sexta": 4, "sabado": 5, "sábado": 5, "domingo": 6}


def _resolve_day(text: str) -> str:
    t = (text or "hoje").strip().lower()
    today = date.today()
    if t in ("hoje", "today", ""):
        return today.isoformat()
    if t in ("ontem", "yesterday"):
        return (today - timedelta(days=1)).isoformat()
    if t in ("anteontem",):
        return (today - timedelta(days=2)).isoformat()
    for name, wd in _WEEKDAYS.items():
        if name in t:
            back = (today.weekday() - wd) % 7 or 7
            return (today - timedelta(days=back)).isoformat()
    try:
        return date.fromisoformat(t[:10]).isoformat()
    except ValueError:
        return ""


def diary(parameters=None, player=None) -> str:
    p = parameters or {}
    if (p.get("action") or "read").strip().lower() == "list":
        return outcome.done("diary", days=", ".join(_diary.days()[:14]) or "none yet")

    day = _resolve_day(p.get("day", "hoje"))
    if not day:
        return outcome.failed("diary", "say the day as hoje, ontem, a weekday or YYYY-MM-DD")
    entry = _diary.read_day(day)
    if not entry:
        return outcome.done("diary", day=day, entry="nothing was recorded that day")

    text = entry["diary"]
    if entry.get("tasks_done"):
        text += "\n\nTarefas concluídas: " + "; ".join(entry["tasks_done"])
    if entry.get("learned"):
        text += "\nAprendi: " + "; ".join(entry["learned"])
    if entry.get("open_threads"):
        text += "\nFicou em andamento: " + "; ".join(entry["open_threads"])
    if player and hasattr(player, "show_content"):
        try:
            player.show_content(f"DIÁRIO — {day}", text)
        except Exception:
            pass
    return outcome.done("diary", day=day, entry=text)


TOOL = {
    "name": "diary",
    "description": (
        "Your diary of each day with the user — conversations, tasks finished, "
        "things learned and what was left in progress. Use for 'o que fizemos "
        "ontem?', 'como foi o dia?', 'lê o diário de segunda'. 'day' is hoje, "
        "ontem, a weekday name or YYYY-MM-DD; action='list' gives the days that exist."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "read (default) | list"},
            "day":    {"type": "STRING", "description": "hoje | ontem | segunda… | YYYY-MM-DD"},
        },
        "required": [],
    },
    "handler": diary,
}
