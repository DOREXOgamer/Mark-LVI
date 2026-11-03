"""
core/voiceprint.py — who is speaking, from the microphone the assistant
already has open.

WHAT IT IS
    A voiceprint per person: the statistics of their MFCCs (the standard
    description of a voice's timbre), measured from ~20 seconds of ordinary
    speech. Verification compares a fresh utterance with each stored print and
    accepts the closest one only when it is within the distance that person's
    own enrolment chunks showed.

    It is local numpy only — no model download, no extra package, nothing
    leaves the machine. It is a CONVENIENCE lock, good at telling the people of
    one household apart on one microphone. It is not bank-grade biometrics and
    a recording of the owner will pass it.

WHERE THE AUDIO COMES FROM
    main.py calls feed() with every microphone block it streams. Blocks are
    only streamed while the assistant is NOT speaking, so the buffer holds the
    user's voice, never the assistant's own. feed() is a deque append; nothing
    is computed until someone asks.

THE LOCK
    gate(tool, args) is called by main.py before every tool. When the owner has
    enrolled and the lock is on, the tools in SENSITIVE run only if the last
    few seconds of speech match the owner. A command with too little recent
    speech to judge (typed in the HUD, sent from the paired phone) passes —
    those already required access to the machine or a paired device.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np

SAMPLE_RATE = 16000

# Tools that change or stop the assistant itself. (tool, action-or-None)
SENSITIVE = {
    ("shutdown_jarvis", None),
    ("update_assistant", "apply"),
    ("self_improve", "create"),
    ("self_improve", "improve"),
    ("self_improve", "restore"),
    ("learning", "learn"),
    ("voice_id", "forget"),
    ("voice_id", "lock"),
    ("face_id", "forget"),
}

_BUFFER_S    = 15.0     # how much recent audio is kept
_RECENT_S    = 10.0     # how far back a verification looks
_MIN_VERIFY  = 0.6      # seconds of voiced audio below which we cannot judge
_ENROLL_S    = 12.0     # voiced seconds an enrolment collects (~25 s of talking)
_ENROLL_MAX  = 90.0     # give up after this long
_CHUNK_S     = 3.0      # enrolment is split into chunks to calibrate the threshold


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


PRINTS_FILE = _base_dir() / "memory" / "voiceprints.json"

_buf: deque = deque()            # (monotonic time, int16 block)
_buf_lock = threading.Lock()
_collect: list | None = None     # blocks gathered while enrolling
_file_lock = threading.Lock()


# ─────────────────────────────────────────────────────────────────────────────
#  Audio intake — called from the microphone callback, so it must stay trivial
# ─────────────────────────────────────────────────────────────────────────────

def feed(block) -> None:
    try:
        a = np.asarray(block, dtype=np.int16).reshape(-1).copy()
    except Exception:
        return
    now = time.monotonic()
    with _buf_lock:
        _buf.append((now, a))
        while _buf and now - _buf[0][0] > _BUFFER_S:
            _buf.popleft()
        if _collect is not None:
            _collect.append(a)


def _recent(seconds: float) -> np.ndarray:
    now = time.monotonic()
    with _buf_lock:
        parts = [a for t, a in _buf if now - t <= seconds]
    return np.concatenate(parts) if parts else np.zeros(0, np.int16)


# ─────────────────────────────────────────────────────────────────────────────
#  Features
# ─────────────────────────────────────────────────────────────────────────────

_FRAME, _HOP, _NFFT, _NMEL, _NCEP = 400, 160, 512, 40, 20


def _mel_bank() -> np.ndarray:
    def hz2mel(h): return 2595 * np.log10(1 + h / 700)
    def mel2hz(m): return 700 * (10 ** (m / 2595) - 1)
    pts = mel2hz(np.linspace(hz2mel(80), hz2mel(7600), _NMEL + 2))
    bins = np.floor((_NFFT + 1) * pts / SAMPLE_RATE).astype(int)
    fb = np.zeros((_NMEL, _NFFT // 2 + 1))
    for m in range(1, _NMEL + 1):
        l, c, r = bins[m - 1], bins[m], bins[m + 1]
        if c > l:
            fb[m - 1, l:c] = (np.arange(l, c) - l) / (c - l)
        if r > c:
            fb[m - 1, c:r] = (r - np.arange(c, r)) / (r - c)
    return fb


_MEL = _mel_bank()
_DCT = np.cos(np.pi / _NMEL * (np.arange(_NMEL) + 0.5)[None, :] * np.arange(_NCEP)[:, None])
_LIFTER = 1 + 11 * np.sin(np.pi * np.arange(_NCEP) / 22)


def _frames(pcm: np.ndarray) -> np.ndarray:
    x = pcm.astype(np.float32) / 32768.0
    if len(x) < _FRAME:
        return np.zeros((0, _FRAME), np.float32)
    x = np.append(x[0], x[1:] - 0.97 * x[:-1])
    n = 1 + (len(x) - _FRAME) // _HOP
    idx = np.arange(_FRAME)[None, :] + _HOP * np.arange(n)[:, None]
    return x[idx] * np.hamming(_FRAME)


def _voiced(frames: np.ndarray) -> np.ndarray:
    """Frames that carry speech — energy well above this recording's floor."""
    if len(frames) == 0:
        return frames
    e = 10 * np.log10(np.mean(frames ** 2, axis=1) + 1e-10)
    floor = np.percentile(e, 15)
    keep = (e > floor + 12) & (e > -55)
    return frames[keep]


def _mfcc(frames: np.ndarray) -> np.ndarray:
    spec = np.abs(np.fft.rfft(frames, _NFFT)) ** 2
    mel = np.log(spec @ _MEL.T + 1e-10)
    cep = (mel @ _DCT.T) * _LIFTER
    return cep[:, 1:]                       # c0 is loudness, not voice


def _embed(frames: np.ndarray) -> np.ndarray:
    c = _mfcc(frames)
    d = np.diff(c, axis=0) if len(c) > 1 else np.zeros_like(c)
    return np.concatenate([c.mean(0), c.std(0), d.std(0)])


def voiced_seconds(pcm: np.ndarray) -> float:
    return len(_voiced(_frames(pcm))) * _HOP / SAMPLE_RATE


# ─────────────────────────────────────────────────────────────────────────────
#  Storage
# ─────────────────────────────────────────────────────────────────────────────

def _load() -> dict:
    try:
        data = json.loads(PRINTS_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("people", {})
            return data
    except Exception:
        pass
    return {"people": {}, "owner": "", "lock": False}


def _save(data: dict) -> None:
    PRINTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = PRINTS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(PRINTS_FILE)


def people() -> list[str]:
    with _file_lock:
        return list(_load()["people"])


def settings() -> dict:
    with _file_lock:
        d = _load()
    return {"owner": d.get("owner", ""), "lock": bool(d.get("lock"))}


def set_lock(on: bool) -> str:
    with _file_lock:
        d = _load()
        if on and not d.get("owner"):
            return "no owner voice enrolled"
        d["lock"] = bool(on)
        _save(d)
    return ""


def forget(name: str) -> bool:
    with _file_lock:
        d = _load()
        key = _match_name(d, name)
        if not key:
            return False
        d["people"].pop(key)
        if d.get("owner") == key:
            d["owner"], d["lock"] = "", False
        _save(d)
    return True


def _match_name(d: dict, name: str) -> str:
    n = (name or "").strip().lower()
    for k in d["people"]:
        if k.lower() == n:
            return k
    return ""


# ─────────────────────────────────────────────────────────────────────────────
#  Enrolment and verification
# ─────────────────────────────────────────────────────────────────────────────

def build_print(pcm: np.ndarray) -> dict | None:
    """A voiceprint from enrolment audio, or None if there is too little speech."""
    v = _voiced(_frames(pcm))
    per_chunk = int(_CHUNK_S * SAMPLE_RATE / _HOP)
    n = len(v) // per_chunk
    if n < 3:
        return None
    embs = np.stack([_embed(v[i * per_chunk:(i + 1) * per_chunk]) for i in range(n)])
    mean = embs.mean(0)
    std = embs.std(0) + 0.15 * np.abs(mean).mean() + 1e-3
    # Leave-one-out distances: how far this person's own chunks fall from them.
    loo = []
    for i in range(n):
        rest = np.delete(embs, i, axis=0)
        m, s = rest.mean(0), rest.std(0) + 0.15 * np.abs(rest.mean(0)).mean() + 1e-3
        loo.append(float(np.sqrt(np.mean(((embs[i] - m) / s) ** 2))))
    threshold = max(1.6, float(np.max(loo)) * 1.35)
    return {"mean": mean.tolist(), "std": std.tolist(),
            "threshold": round(threshold, 3), "chunks": n,
            "at": time.strftime("%Y-%m-%d %H:%M")}


def _distance(emb: np.ndarray, p: dict) -> float:
    m, s = np.asarray(p["mean"]), np.asarray(p["std"])
    return float(np.sqrt(np.mean(((emb - m) / s) ** 2)))


def identify(pcm: np.ndarray | None = None) -> dict:
    """{'name': str|'' , 'distance': float, 'seconds': float, 'scores': {...}}.

    name is '' when nobody enrolled is close enough; seconds is the voiced
    audio it judged — below _MIN_VERIFY the answer means "cannot tell"."""
    if pcm is None:
        pcm = _recent(_RECENT_S)
    v = _voiced(_frames(pcm))
    secs = len(v) * _HOP / SAMPLE_RATE
    out = {"name": "", "distance": 0.0, "seconds": round(secs, 2), "scores": {}}
    if secs < _MIN_VERIFY:
        return out
    emb = _embed(v)
    with _file_lock:
        ppl = _load()["people"]
    best, best_ratio = "", 1e9
    for name, p in ppl.items():
        d = _distance(emb, p)
        ratio = d / p["threshold"]
        out["scores"][name] = round(ratio, 3)
        if ratio < best_ratio:
            best, best_ratio = name, ratio
    if best and best_ratio <= 1.0:
        out["name"], out["distance"] = best, round(best_ratio, 3)
    return out


def enroll(name: str, owner: bool, on_done) -> None:
    """Collect the next _ENROLL_S seconds of speech on a thread, then save.

    on_done(ok: bool, message: str) is called from that thread."""
    global _collect

    def _worker():
        global _collect
        start = time.monotonic()
        try:
            while time.monotonic() - start < _ENROLL_MAX:
                time.sleep(1.0)
                with _buf_lock:
                    got = np.concatenate(_collect) if _collect else np.zeros(0, np.int16)
                if voiced_seconds(got) >= _ENROLL_S:
                    break
            with _buf_lock:
                got = np.concatenate(_collect) if _collect else np.zeros(0, np.int16)
                _collect = None
            vp = build_print(got)
            if vp is None:
                on_done(False, f"only {voiced_seconds(got):.0f} seconds of speech were heard")
                return
            with _file_lock:
                d = _load()
                d["people"][name] = vp
                if owner or not d.get("owner"):
                    d["owner"] = name
                _save(d)
            on_done(True, f"voiceprint saved from {vp['chunks'] * _CHUNK_S:.0f}s of speech")
        except Exception as e:
            with _buf_lock:
                _collect = None
            on_done(False, str(e))

    with _buf_lock:
        _collect = []
    threading.Thread(target=_worker, daemon=True, name="voice-enroll").start()


def enrolling() -> bool:
    return _collect is not None


REFUSALS_FILE = _base_dir() / "memory" / "voice_lock_log.json"


def _log_refusal(tool: str, action: str | None, voice: str) -> None:
    """Keep the last 50 refusals for the assistant's status panel."""
    try:
        items = json.loads(REFUSALS_FILE.read_text(encoding="utf-8"))
    except Exception:
        items = []
    items.append({"at": time.strftime("%Y-%m-%d %H:%M"), "tool": tool,
                  "action": action or "", "voice": voice})
    try:
        REFUSALS_FILE.parent.mkdir(parents=True, exist_ok=True)
        REFUSALS_FILE.write_text(json.dumps(items[-50:], ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def refusals() -> list[dict]:
    try:
        return json.loads(REFUSALS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def gate(tool: str, args: dict, spoken: bool = True) -> str:
    """'' to let the tool run, else the refusal the model should relay.

    `spoken` is main.py's word on where the command came from: False when the
    latest user input was typed in the HUD or came from the paired phone —
    those already required access to the machine or a paired device, so they
    pass. A SPOKEN command with too little audio to judge is refused, not
    waved through: otherwise a short or quiet command from anyone would slip
    past the lock exactly because it could not be checked."""
    action = str((args or {}).get("action", "")).strip().lower() or None
    if (tool, action) not in SENSITIVE and (tool, None) not in SENSITIVE:
        return ""
    s = settings()
    if not s["lock"] or not s["owner"]:
        return ""
    if not spoken:
        return ""
    r = identify()
    if r["seconds"] < _MIN_VERIFY:
        _log_refusal(tool, action, "inaudível")
        return (f"[VOICE_LOCK] Refused: '{tool}' is protected and there was too "
                "little speech to check the owner's voice. Do NOT run it. Ask the "
                "user briefly in Brazilian Portuguese to repeat the command a bit "
                "louder and longer.")
    if r["name"] == s["owner"]:
        return ""
    who = r["name"] or "an unrecognised voice"
    _log_refusal(tool, action, r["name"] or "desconhecida")
    return (f"[VOICE_LOCK] Refused: '{tool}' is protected and only {s['owner']}'s "
            f"voice may run it; this sounded like {who}. Do NOT run it. Tell the "
            "user briefly in Brazilian Portuguese that you did not recognise the "
            "owner's voice for this command.")
