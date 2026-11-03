"""
JARVIS action — a to-do list kept by voice.

"Ana, anota: pagar a conta de luz até sexta às 10h" adds a task and, when it has
a due time, schedules a desktop reminder through actions/reminder.py — the same
OS scheduler the reminder tool uses, so it fires even if the assistant is
closed. Tasks live in memory/tasks.json (git-ignored — personal data).

Tasks are addressed by number ("conclua a tarefa 2") or by a piece of their
text ("conclua a da conta de luz"). A piece that matches more than one task is
answered with a question rather than a guess.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

from core import outcome
from core.undo import push_undo


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


TASKS_FILE = _base_dir() / "memory" / "tasks.json"
_lock = threading.Lock()


def _load() -> list[dict]:
    try:
        data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save(tasks: list[dict]) -> None:
    TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = TASKS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(TASKS_FILE)


def _open(tasks: list[dict]) -> list[dict]:
    return [t for t in tasks if not t.get("done")]


def _find(tasks: list[dict], ref: str) -> list[dict]:
    """Open tasks matching a 1-based number (as listed) or a text fragment."""
    pending = _open(tasks)
    ref = (ref or "").strip().lower()
    m = re.fullmatch(r"#?(\d+)", ref)
    if m:
        i = int(m.group(1)) - 1
        return [pending[i]] if 0 <= i < len(pending) else []
    return [t for t in pending if ref and ref in t["text"].lower()]


def _parse_due(due: str) -> datetime | None:
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(due.strip(), fmt)
        except ValueError:
            continue
    return None


def _describe(pending: list[dict]) -> str:
    return "; ".join(
        f"{i}. {t['text']}" + (f" (até {t['due']})" if t.get("due") else "")
        for i, t in enumerate(pending, 1))


def task_list(parameters=None, player=None) -> str:
    p      = parameters or {}
    action = (p.get("action") or "list").strip().lower()
    text   = (p.get("text") or "").strip()
    due    = (p.get("due") or "").strip()

    with _lock:
        tasks = _load()

        if action == "add":
            if not text:
                return outcome.ask("task_list", "Qual tarefa devo anotar?")
            item = {"id": int(time.time() * 1000), "text": text,
                    "created": time.strftime("%Y-%m-%d %H:%M"), "done": False}
            reminder_note = ""
            if due:
                when = _parse_due(due)
                if when is None:
                    return outcome.failed("task_list",
                                          "the due date must be 'YYYY-MM-DD HH:MM' or 'YYYY-MM-DD'")
                item["due"] = when.strftime("%Y-%m-%d %H:%M")
                has_time = " " in due.strip() or "T" in due
                if has_time and when > datetime.now():
                    try:
                        from actions.reminder import reminder
                        r = reminder({"date": when.strftime("%Y-%m-%d"),
                                      "time": when.strftime("%H:%M"),
                                      "message": f"Tarefa: {text}"}, player=player)
                        reminder_note = str(r)[:120]
                    except Exception as e:
                        reminder_note = f"reminder failed: {e}"
            tasks.append(item)
            _save(tasks)
            iid = item["id"]

            def _undo() -> str:
                with _lock:
                    _save([t for t in _load() if t.get("id") != iid])
                return f"Tarefa '{text}' removida."
            push_undo(f"tarefa '{text}' adicionada", _undo)
            return outcome.done("task_list", added=text, due=item.get("due", "none"),
                                open_tasks=len(_open(tasks)),
                                reminder=reminder_note or "none")

        if action == "list":
            pending = _open(tasks)
            if player and hasattr(player, "show_content") and pending:
                try:
                    player.show_content("TAREFAS", "\n".join(
                        f"{i}. {t['text']}" + (f"  — até {t['due']}" if t.get("due") else "")
                        for i, t in enumerate(pending, 1)))
                except Exception:
                    pass
            return outcome.done("task_list", open_tasks=len(pending),
                                tasks=_describe(pending) or "none")

        if action in ("complete", "remove"):
            matches = _find(tasks, text)
            if not matches:
                return outcome.failed("task_list", f"no open task matches '{text}'",
                                      open_tasks=_describe(_open(tasks)) or "none")
            if len(matches) > 1:
                return outcome.ask("task_list", "Qual delas? " + _describe(matches))
            t = matches[0]
            snapshot = [dict(x) for x in tasks]
            if action == "complete":
                t["done"] = True
                t["completed"] = time.strftime("%Y-%m-%d %H:%M")
            else:
                tasks.remove(t)
            _save(tasks)

            def _undo() -> str:
                with _lock:
                    _save(snapshot)
                return f"Tarefa '{t['text']}' restaurada."
            push_undo(f"tarefa '{t['text']}' {'concluída' if action == 'complete' else 'removida'}", _undo)
            return outcome.done("task_list",
                                **{"completed" if action == "complete" else "removed": t["text"]},
                                open_tasks=len(_open(tasks)))

        if action == "clear_done":
            kept = _open(tasks)
            removed = len(tasks) - len(kept)
            _save(kept)
            return outcome.done("task_list", cleared=removed)

    return outcome.failed("task_list", "action must be add, list, complete, remove or clear_done")


TOOL = {
    "name": "task_list",
    "description": (
        "The user's to-do list. action='add' to note a task ('anota: comprar pão', "
        "'adicione tarefa…') with optional 'due' as 'YYYY-MM-DD HH:MM' — a due "
        "time also schedules a desktop reminder, so do NOT call reminder as well. "
        "'list' to read the open tasks ('minhas tarefas'). 'complete' or 'remove' "
        "with 'text' = the task number as listed or a piece of its text. "
        "'clear_done' deletes finished tasks."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "add | list | complete | remove | clear_done"},
            "text":   {"type": "STRING", "description": "Task text, or number/fragment to complete/remove"},
            "due":    {"type": "STRING", "description": "Optional due: 'YYYY-MM-DD HH:MM' or 'YYYY-MM-DD'"},
        },
        "required": ["action"],
    },
    "handler": task_list,
}
