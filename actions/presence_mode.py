"""
JARVIS action — turn presence detection on/off and tune it (core/presence.py).

"Ana, ative o modo presença", "ative o vigia", "me avise de pausa a cada hora",
"desligue o alerta de postura", "quem está na frente do PC?".
"""

from __future__ import annotations

from core import outcome, presence


def presence_mode(parameters=None, player=None) -> str:
    p = parameters or {}
    action = (p.get("action") or "status").strip().lower()

    if action == "status":
        s, st = presence.settings(), presence.state()
        return outcome.done("presence_mode", running=presence.running(), **{
            k: s[k] for k in ("enabled", "welcome", "guard", "posture",
                              "away_minutes", "lock_minutes", "break_minutes")},
            present=st["present"], who=st["who"] or "unknown")

    if action in ("on", "off"):
        presence.update_settings(enabled=action == "on")
        if action == "on":
            started = presence.start(player, getattr(presence, "_on_event"))
            return outcome.done("presence_mode", enabled=True, started=started or presence.running(),
                                note="The webcam light stays on while this is active. "
                                     "Faces must be enrolled with face_id to be recognised.")
        presence.stop()
        return outcome.done("presence_mode", enabled=False)

    if action == "set":
        values = {}
        for key in ("welcome", "guard", "posture"):
            if key in p and p[key] is not None:
                values[key] = bool(p[key])
        for key in ("away_minutes", "lock_minutes", "break_minutes"):
            if p.get(key) not in (None, ""):
                try:
                    values[key] = max(1, min(600, int(p[key])))
                except (TypeError, ValueError):
                    pass
        if not values:
            return outcome.failed("presence_mode", "nothing to change was given")
        s = presence.update_settings(**values)
        if values.get("guard") and not s["enabled"]:
            presence.update_settings(enabled=True)
            presence.start(player, getattr(presence, "_on_event"))
        return outcome.done("presence_mode", **values)

    return outcome.failed("presence_mode", "action must be status, on, off or set")


TOOL = {
    "name": "presence_mode",
    "description": (
        "Presence detection through the webcam: welcomes the user when they sit "
        "down, lowers the volume / pauses media and locks the screen when they "
        "leave, warns about bad posture and long sittings, and the security guard "
        "that photographs anyone at the PC while the owner is away and sends it "
        "to the phone. action='on'/'off' for the whole mode; 'set' to change "
        "welcome, guard, posture (true/false) or away_minutes, lock_minutes, "
        "break_minutes; 'status'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":        {"type": "STRING", "description": "on | off | set | status"},
            "welcome":       {"type": "BOOLEAN"},
            "guard":         {"type": "BOOLEAN"},
            "posture":       {"type": "BOOLEAN"},
            "away_minutes":  {"type": "INTEGER", "description": "minutes without a face before away mode"},
            "lock_minutes":  {"type": "INTEGER", "description": "further minutes before locking the screen"},
            "break_minutes": {"type": "INTEGER", "description": "minutes seated before a break reminder"},
        },
        "required": ["action"],
    },
    "handler": presence_mode,
}
