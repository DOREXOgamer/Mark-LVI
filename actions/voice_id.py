"""
JARVIS action — recognise people by their voice (core/voiceprint.py).

    enroll    "Ana, aprenda minha voz" — collects ~30 s of the user's speech
              from the open microphone and saves a voiceprint. The first
              person enrolled is the owner.
    identify  "Ana, quem está falando?" — matches the last seconds of speech.
    lock      on/off — when on, shutdown, self-update and self-improvement
              only run for the owner's voice.
    list / forget
"""

from __future__ import annotations

from core import outcome, voiceprint


def _say(player, instruction: str) -> None:
    if player and hasattr(player, "request_say"):
        try:
            player.request_say(instruction)
        except Exception:
            pass


def voice_id(parameters=None, player=None) -> str:
    p      = parameters or {}
    action = (p.get("action") or "identify").strip().lower()
    name   = (p.get("name") or "").strip()

    if action == "enroll":
        if not name:
            return outcome.ask("voice_id", "De quem é a voz que vou aprender?")
        if voiceprint.enrolling():
            return outcome.failed("voice_id", "a voice enrolment is already running")

        def _done(ok: bool, msg: str) -> None:
            if ok:
                lock = voiceprint.settings()
                _say(player, f"Voice enrolment for {name} finished ({msg}). Tell them in "
                             "Brazilian Portuguese that you now know their voice"
                             + ("" if lock["lock"] else
                                ", and offer to turn on the voice lock so only the owner "
                                "can shut you down or change your code") + ".")
            else:
                _say(player, f"Tell the user in Brazilian Portuguese that learning "
                             f"{name}'s voice failed: {msg}. They can try again speaking "
                             "a bit longer.")

        voiceprint.enroll(name, bool(p.get("owner")), _done)
        return outcome.started(
            "voice_id", enrolling=name,
            note=("Ask the user, in one short Brazilian Portuguese sentence, to talk "
                  "naturally for about 30 seconds — about their day, or reading "
                  "something aloud. Then stay SILENT and do not answer what they say "
                  "until the enrolment result arrives."))

    if action == "identify":
        if not voiceprint.people():
            return outcome.failed("voice_id", "no voice has been enrolled yet")
        r = voiceprint.identify()
        if r["seconds"] < 0.6:
            return outcome.unverified("voice_id", "not enough recent speech to judge")
        if r["name"]:
            from core import people
            people.set_current(r["name"], "voz")
            return outcome.done("voice_id", speaker=r["name"], confidence_ratio=r["distance"],
                                about=people.describe(r["name"]))
        return outcome.done("voice_id", speaker="unknown", scores=r["scores"])

    if action == "lock":
        on = str(p.get("on", "true")).lower() not in ("false", "0", "no", "off", "nao", "não")
        err = voiceprint.set_lock(on)
        if err:
            return outcome.failed("voice_id", err)
        return outcome.done("voice_id", voice_lock="on" if on else "off",
                            owner=voiceprint.settings()["owner"])

    if action == "list":
        s = voiceprint.settings()
        return outcome.done("voice_id", voices=", ".join(voiceprint.people()) or "none",
                            owner=s["owner"] or "none", voice_lock="on" if s["lock"] else "off")

    if action == "forget":
        if not voiceprint.forget(name):
            return outcome.failed("voice_id", f"no voice called '{name}'")
        return outcome.done("voice_id", forgotten=name)

    return outcome.failed("voice_id", "action must be enroll, identify, lock, list or forget")


TOOL = {
    "name": "voice_id",
    "description": (
        "Recognise people by their VOICE. action='enroll' to learn someone's voice "
        "('aprenda minha voz', name = their name; owner=true for the main user); "
        "'identify' for 'quem está falando?'; 'lock' with on=true/false turns the "
        "voice lock on or off (only the owner's voice can then shut you down, "
        "update you or change your code); 'list'; 'forget' with name. "
        "For recognising FACES use face_id."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "enroll | identify | lock | list | forget"},
            "name":   {"type": "STRING", "description": "Person's name"},
            "owner":  {"type": "BOOLEAN", "description": "enroll: this is the main user"},
            "on":     {"type": "BOOLEAN", "description": "lock: true to turn on, false to turn off"},
        },
        "required": ["action"],
    },
    "handler": voice_id,
}
