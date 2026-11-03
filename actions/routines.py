"""
JARVIS action — named routines: one phrase, several actions.

"Ana, crie a rotina trabalho: abrir VS Code, abrir o Gmail, volume 30" is saved
once; "Ana, modo trabalho" runs it. Routines live in memory/routines.json
(git-ignored — it is the user's, not the repository's).

STEP FORMAT
    Each step is one "kind: value" string, which is what a model reliably
    produces from speech and what a person can read back:

        app: Spotify              open_app, with its launch verification
        close: Discord            computer_control's polite close
        url: https://mail.google.com
        volume: 30                0–100
        wait: 2                   seconds, at most 30

    Anything else is refused when the routine is SAVED, not when it runs, so a
    routine that was accepted is a routine that can run.

AUTOMATIC TRIGGERS ("Ana, rode a rotina trabalho nos dias úteis às 8h")
        time: seg-sex 08:00       days: seg ter qua qui sex sab dom, ranges, or 'todos'
        presence                  when presence mode sees the owner sit down
        app: steam                when a process with that name starts

    start_scheduler() (called by main.py) checks every 20 s. A time trigger runs
    once per day; an app trigger runs when the process APPEARS, not while it
    keeps running.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path

from core import outcome


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


ROUTINES_FILE = _base_dir() / "memory" / "routines.json"
_KINDS = ("app", "close", "url", "volume", "wait")
_DAYS = {"seg": 0, "ter": 1, "qua": 2, "qui": 3, "sex": 4, "sab": 5, "sáb": 5, "dom": 6}
_lock = threading.Lock()
_player = None


def _key(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip().lower())


def _load() -> dict:
    try:
        return json.loads(ROUTINES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(data: dict) -> None:
    ROUTINES_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = ROUTINES_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(ROUTINES_FILE)


def _parse_step(raw: str) -> tuple[str, str] | None:
    if ":" not in str(raw):
        return None
    kind, value = str(raw).split(":", 1)
    kind, value = kind.strip().lower(), value.strip()
    kind = {"fechar": "close", "abrir": "app", "site": "url", "esperar": "wait"}.get(kind, kind)
    if kind not in _KINDS or not value:
        return None
    if kind == "url" and not re.match(r"^https?://", value):
        value = "https://" + value
    if kind in ("volume", "wait"):
        if not re.fullmatch(r"\d{1,3}", value):
            return None
    return kind, value


def _parse_days(text: str) -> list[int] | None:
    t = text.strip().lower().replace("á", "a")
    if t in ("todos", "todo dia", "diario", "diariamente", "*"):
        return list(range(7))
    if t in ("uteis", "dias uteis", "semana"):
        return [0, 1, 2, 3, 4]
    if t in ("fds", "fim de semana"):
        return [5, 6]
    out: set[int] = set()
    for part in re.split(r"[,\s]+", t):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            if a[:3] not in _DAYS or b[:3] not in _DAYS:
                return None
            i, j = _DAYS[a[:3]], _DAYS[b[:3]]
            out.update(range(i, j + 1) if i <= j else list(range(i, 7)) + list(range(0, j + 1)))
        elif part[:3] in _DAYS:
            out.add(_DAYS[part[:3]])
        else:
            return None
    return sorted(out) or None


def _parse_trigger(raw: str) -> dict | None:
    t = str(raw).strip()
    low = t.lower()
    if low in ("presence", "presença", "presenca", "chegada"):
        return {"type": "presence"}
    if low.startswith(("app:", "programa:")):
        name = t.split(":", 1)[1].strip()
        return {"type": "app", "app": name} if name else None
    if low.startswith(("time:", "hora:", "horario:", "horário:")):
        t = t.split(":", 1)[1].strip()
    m = re.match(r"^(.*?)\s*(\d{1,2})[:h](\d{2})?$", t.strip())
    if not m:
        return None
    hh, mm = int(m.group(2)), int(m.group(3) or 0)
    if hh > 23 or mm > 59:
        return None
    days = _parse_days(m.group(1) or "todos")
    if days is None:
        return None
    return {"type": "time", "days": days, "at": f"{hh:02d}:{mm:02d}"}


def _describe_trigger(tr: dict) -> str:
    if tr["type"] == "time":
        names = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
        return f"{','.join(names[d] for d in tr['days'])} {tr['at']}"
    if tr["type"] == "app":
        return f"ao abrir {tr['app']}"
    return "na sua chegada"


def _run_steps(name: str, steps: list[list[str]], player) -> None:
    from actions.open_app import open_app
    from actions.computer_settings import volume_set

    problems = []
    for kind, value in steps:
        try:
            if kind == "app":
                r = open_app({"app_name": value}, player=player)
                if outcome.is_problem(r):
                    problems.append(f"{value} não abriu")
            elif kind == "close":
                from actions.computer_control import _close_app
                r = _close_app(value)
                if outcome.is_problem(r):
                    problems.append(f"{value} não fechou")
            elif kind == "url":
                webbrowser.open(value)
            elif kind == "volume":
                volume_set(int(value))
            elif kind == "wait":
                time.sleep(min(30, int(value)))
            time.sleep(0.6)   # let each window appear before the next steals focus
        except Exception as e:
            problems.append(f"{kind} {value}: {e}")

    if problems and player and hasattr(player, "request_say"):
        try:
            player.request_say(
                f"Tell the user in Brazilian Portuguese that routine '{name}' "
                f"finished with problems: {'; '.join(problems)}.")
        except Exception:
            pass


def _launch(name: str, r: dict, player, reason: str = "") -> None:
    if player:
        try:
            player.write_log(f"SYS: Rotina '{name}'" + (f" ({reason})" if reason else ""))
        except Exception:
            pass
    threading.Thread(target=_run_steps, args=(name, r["steps"], player),
                     daemon=True, name=f"routine-{name}").start()


# ── automatic triggers ───────────────────────────────────────────────────────

_sched_thread: threading.Thread | None = None


def fire_presence(player=None) -> list[str]:
    """Run every routine with a presence trigger. Called by main.py on arrival."""
    with _lock:
        data = _load()
    ran = []
    for name, r in data.items():
        if any(t["type"] == "presence" for t in r.get("triggers", [])):
            _launch(name, r, player or _player, "chegada")
            ran.append(name)
    return ran


def _scheduler() -> None:
    import psutil
    known: set[str] = set()
    try:
        known = {p.info["name"].lower() for p in psutil.process_iter(["name"]) if p.info["name"]}
    except Exception:
        pass
    while True:
        time.sleep(20)
        try:
            with _lock:
                data = _load()
            now = datetime.now()
            today, hhmm = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
            app_triggers = [(n, r, t) for n, r in data.items()
                            for t in r.get("triggers", []) if t["type"] == "app"]
            # Listed on EVERY tick, even with no app trigger yet: otherwise the
            # snapshot from startup goes stale, and the first app trigger added
            # later sees every program opened since then as "new" and fires.
            current = {p.info["name"].lower() for p in psutil.process_iter(["name"])
                       if p.info["name"]}
            changed = False
            for name, r in data.items():
                for t in r.get("triggers", []):
                    if t["type"] == "time" and now.weekday() in t["days"] \
                            and hhmm >= t["at"] and t.get("last") != today \
                            and _minutes(hhmm) - _minutes(t["at"]) <= 10:
                        t["last"] = today
                        changed = True
                        _launch(name, r, _player, f"horário {t['at']}")
            for name, r, t in app_triggers:
                want = t["app"].lower().removesuffix(".exe")
                new = {p for p in current - known if want in p}
                if new:
                    _launch(name, r, _player, f"abriu {t['app']}")
            known = current
            if changed:
                with _lock:
                    fresh = _load()
                    for name, r in data.items():
                        if name in fresh:
                            fresh[name]["triggers"] = r.get("triggers", [])
                    _save(fresh)
        except Exception as e:
            print(f"[Routines] scheduler: {e}")


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def start_scheduler(player) -> None:
    global _sched_thread, _player
    _player = player
    if _sched_thread and _sched_thread.is_alive():
        return
    _sched_thread = threading.Thread(target=_scheduler, daemon=True, name="routine-scheduler")
    _sched_thread.start()


# ── tool ─────────────────────────────────────────────────────────────────────

def routine(parameters=None, player=None) -> str:
    p      = parameters or {}
    action = (p.get("action") or "").strip().lower()
    name   = _key(p.get("name", ""))
    steps  = p.get("steps") or []
    if isinstance(steps, str):
        steps = [s for s in re.split(r"[;\n]", steps) if s.strip()]
    triggers = p.get("triggers") or []
    if isinstance(triggers, str):
        triggers = [t for t in re.split(r"[;\n]", triggers) if t.strip()]

    with _lock:
        data = _load()

        if action == "list":
            if not data:
                return outcome.done("routine", routines="none saved")
            return outcome.done("routine", routines="; ".join(
                f"{n}: {', '.join(f'{k} {v}' for k, v in r['steps'])}"
                + (f" [auto: {', '.join(_describe_trigger(t) for t in r.get('triggers', []))}]"
                   if r.get("triggers") else "")
                for n, r in data.items()))

        if not name:
            return outcome.ask("routine", "Qual é o nome da rotina?")

        if action == "create":
            parsed = [_parse_step(s) for s in steps]
            bad = [s for s, ok in zip(steps, parsed) if ok is None]
            if not steps:
                return outcome.ask("routine", "Quais passos a rotina deve ter?")
            if bad:
                return outcome.failed(
                    "routine", f"these steps are not understood: {bad}. Each step "
                    "must be 'app: <name>', 'close: <name>', 'url: <site>', "
                    "'volume: <0-100>' or 'wait: <seconds>'")
            replaced = name in data
            data[name] = {"steps": [list(s) for s in parsed],
                          "triggers": data.get(name, {}).get("triggers", []),
                          "created": time.strftime("%Y-%m-%d %H:%M")}
            _save(data)
            if not triggers:
                return outcome.done("routine", saved=name, steps=len(parsed),
                                    replaced_existing=replaced)
            action = "schedule"     # steps and triggers given together

        if action == "schedule":
            if name not in data:
                return outcome.failed("routine", f"no routine called '{name}'")
            parsed_t = [_parse_trigger(t) for t in triggers]
            bad = [t for t, ok in zip(triggers, parsed_t) if ok is None]
            if not triggers or bad:
                return outcome.failed(
                    "routine", f"triggers not understood: {bad or 'none given'}. Use "
                    "'seg-sex 08:00', 'todos 22:30', 'presença' or 'app: steam'")
            data[name]["triggers"] = parsed_t
            _save(data)
            return outcome.done("routine", routine=name,
                                runs_automatically=", ".join(_describe_trigger(t) for t in parsed_t))

        if action == "unschedule":
            if name not in data:
                return outcome.failed("routine", f"no routine called '{name}'")
            data[name]["triggers"] = []
            _save(data)
            return outcome.done("routine", routine=name, runs_automatically="no")

        if action == "delete":
            if data.pop(name, None) is None:
                return outcome.failed("routine", f"no routine called '{name}'")
            _save(data)
            return outcome.done("routine", deleted=name)

        if action == "run":
            r = data.get(name)
            if r is None:
                close = [n for n in data if name in n or n in name]
                if len(close) == 1:
                    name, r = close[0], data[close[0]]
                else:
                    return outcome.failed("routine", f"no routine called '{name}'",
                                          available=", ".join(data) or "none")
            _launch(name, r, player)
            return outcome.started("routine", running=name, steps=len(r["steps"]))

    return outcome.failed("routine", "action must be create, run, schedule, unschedule, list or delete")


TOOL = {
    "name": "routine",
    "description": (
        "Saved routines: one phrase that runs several actions. action='create' "
        "when the user defines one ('crie a rotina trabalho: abrir VS Code, abrir "
        "gmail.com, volume 30'); action='run' when they ask for it ('modo "
        "trabalho'); 'schedule' to make it run BY ITSELF ('rode a rotina trabalho "
        "nos dias úteis às 8h', 'quando eu chegar', 'quando abrir o Steam'); "
        "'unschedule'; 'list'; 'delete'. Each step in 'steps' is ONE string "
        "'app: <application>', 'close: <application>', 'url: <site>', "
        "'volume: <0-100>' or 'wait: <seconds>'. Each trigger in 'triggers' is "
        "'seg-sex 08:00' (days seg ter qua qui sex sab dom, ranges, 'todos', "
        "'uteis', 'fds'), 'presença', or 'app: <process name>'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":   {"type": "STRING", "description": "create | run | schedule | unschedule | list | delete"},
            "name":     {"type": "STRING", "description": "Routine name, e.g. 'trabalho'"},
            "steps":    {"type": "ARRAY", "items": {"type": "STRING"},
                         "description": "For create: ['app: Spotify', 'close: Discord', 'url: youtube.com', 'volume: 30']"},
            "triggers": {"type": "ARRAY", "items": {"type": "STRING"},
                         "description": "For schedule: ['seg-sex 08:00'] or ['presença'] or ['app: steam']"},
        },
        "required": ["action"],
    },
    "handler": routine,
    "tier": "extra",
}
