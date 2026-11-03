"""
JARVIS action — interpreter mode.

"Ana, seja minha intérprete com espanhol": from then on whatever is said in one
language is spoken back in the other, both ways, until "Ana, para de traduzir".
The mode lives in the conversation itself — the tool hands the model the rule
to follow — so it costs nothing per sentence.
"""

from __future__ import annotations

from core import outcome

# Read by main.py so presence reminders do not talk over a translation.
_active = False


def active() -> bool:
    return _active


def interpreter(parameters=None, player=None) -> str:
    global _active
    p = parameters or {}
    action = (p.get("action") or "start").strip().lower()
    if action == "stop":
        _active = False
        return outcome.done("interpreter", mode="off",
                            note="Interpreter mode is OFF. Talk normally again.")
    a = (p.get("language_a") or "português").strip()
    b = (p.get("language_b") or "").strip()
    if not b:
        return outcome.ask("interpreter", "Para qual idioma devo traduzir?")
    _active = True
    return outcome.done("interpreter", mode="on", languages=f"{a} <-> {b}", note=(
        f"INTERPRETER MODE IS NOW ON. From now on, for every utterance: if it is in "
        f"{a}, say ONLY its faithful translation in {b}; if it is in {b}, say ONLY "
        f"its translation in {a}. Do not answer, comment, add greetings or explain — "
        f"you are a transparent interpreter. Keep tone and register. The ONLY "
        f"exception is when someone addresses you by name to stop translating: then "
        f"call interpreter with action='stop'. First, say in one short sentence in "
        f"both languages that you are ready."))


TOOL = {
    "name": "interpreter",
    "description": (
        "Live interpreter between two people speaking different languages. "
        "action='start' with language_a (default português) and language_b when "
        "the user says 'seja minha intérprete', 'traduz a conversa com ele em "
        "inglês'; action='stop' for 'para de traduzir'. For translating ONE "
        "sentence just answer, no tool."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":     {"type": "STRING", "description": "start | stop"},
            "language_a": {"type": "STRING", "description": "The user's language (default português)"},
            "language_b": {"type": "STRING", "description": "The other person's language"},
        },
        "required": ["action"],
    },
    "handler": interpreter,
}
