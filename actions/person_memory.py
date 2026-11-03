"""
JARVIS action — memory per person (core/people.py).

"Ana, meu nome é Maria e eu gosto de chá" from a sister is stored under Maria,
not over the owner's own memory. Without a name the CURRENT person is used —
whoever voice_id or face_id last recognised.
"""

from __future__ import annotations

from core import outcome
from core import people


def person_memory(parameters=None, player=None) -> str:
    p      = parameters or {}
    action = (p.get("action") or "recall").strip().lower()
    name   = (p.get("person") or "").strip() or people.current()
    key    = (p.get("key") or "").strip()
    value  = (p.get("value") or "").strip()

    if action == "who":
        cur = people.current()
        return outcome.done("person_memory", current_person=cur or "unknown",
                            known_people=", ".join(people.known()) or "none")

    if action == "list":
        return outcome.done("person_memory", known_people=", ".join(people.known()) or "none")

    if not name:
        return outcome.ask("person_memory", "Com quem estou falando?")

    if action == "set_current":
        people.set_current(name, "told")
        return outcome.done("person_memory", current_person=name, about=people.describe(name))

    if action == "save":
        if not key or not value:
            return outcome.failed("person_memory", "save needs a key and a value")
        people.remember(name, key, value)
        return outcome.done("person_memory", person=name, saved=f"{key} = {value}")

    if action == "recall":
        return outcome.done("person_memory", person=name, about=people.describe(name))

    if action == "forget":
        if not people.forget(name, key):
            return outcome.failed("person_memory", f"nothing called '{key}' stored for {name}")
        return outcome.done("person_memory", person=name, forgotten=key)

    return outcome.failed("person_memory", "action must be save, recall, forget, who, set_current or list")


TOOL = {
    "name": "person_memory",
    "description": (
        "Memory kept SEPARATELY for each person in the house. Use it instead of "
        "save_memory when the speaker is NOT the main user (a [PERSON] note, voice_id "
        "or face_id told you someone else is here, or they introduced themselves). "
        "action='save' with key/value for a fact about them; 'recall' to see what "
        "you know about them (greet them by name with it); 'set_current' when "
        "someone tells you who they are; 'who' for who is speaking now; 'forget'; "
        "'list'. 'person' defaults to whoever was last recognised."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "save | recall | forget | who | set_current | list"},
            "person": {"type": "STRING", "description": "Person's name; empty = current person"},
            "key":    {"type": "STRING", "description": "Fact name, e.g. 'bebida_favorita'"},
            "value":  {"type": "STRING", "description": "Fact value, e.g. 'chá de hortelã'"},
        },
        "required": ["action"],
    },
    "handler": person_memory,
}
