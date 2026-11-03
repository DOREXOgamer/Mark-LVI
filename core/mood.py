"""
core/mood.py — how the user sounds, compared with how they USUALLY sound.

From each spoken turn (the microphone buffer core/voiceprint.py already
keeps) three things are measured:

    pitch     median and spread of the voice's fundamental frequency
    energy    how loud the voiced parts are
    pace      voiced segments per second — a stand-in for speaking rate

Each is compared with this user's own running baseline (memory/mood.json),
never with an absolute norm: a deep voice is not a tired one. A turn is read
as

    tired      lower, flatter, quieter and slower than usual
    stressed   higher, more variable, louder and faster than usual
    neutral    anything in between — which is most turns, on purpose

The first ~20 turns only build the baseline and say nothing. This is a hint
for the assistant's tone, not a diagnosis, and the model is told so.
"""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

import numpy as np


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


MOOD_FILE = _base_dir() / "memory" / "mood.json"
SR = 16000
_MIN_TURNS = 20
_ALPHA = 0.05          # baseline adapts slowly, so one bad day does not become "normal"
_lock = threading.Lock()


def _pitch_track(x: np.ndarray) -> np.ndarray:
    """F0 per 40 ms frame by autocorrelation, voiced frames only (70–400 Hz)."""
    frame, hop = 640, 320
    lo, hi = SR // 400, SR // 70
    f0 = []
    for i in range(0, len(x) - frame, hop):
        w = x[i:i + frame] * np.hanning(frame)
        if np.sqrt(np.mean(w ** 2)) < 0.01:
            continue
        spec = np.fft.rfft(w, 2 * frame)
        ac = np.fft.irfft(spec * np.conj(spec))[:frame]
        if ac[0] <= 0:
            continue
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] / ac[0] > 0.35:
            f0.append(SR / lag)
    return np.asarray(f0)


def features(pcm: np.ndarray) -> dict | None:
    x = pcm.astype(np.float32) / 32768.0
    if len(x) < SR:                       # under a second says nothing
        return None
    f0 = _pitch_track(x)
    if len(f0) < 10:
        return None
    rms = np.sqrt(np.convolve(x ** 2, np.ones(320) / 320, "valid")[::160])
    voiced = rms > max(0.01, np.percentile(rms, 30) * 2)
    onsets = int(np.sum(np.diff(voiced.astype(int)) == 1))
    return {
        "pitch": float(np.median(f0)),
        "pitch_var": float(np.std(np.log(f0))),
        "energy": float(np.log(np.mean(rms[voiced]) + 1e-6)) if voiced.any() else -6.0,
        "pace": onsets / (len(x) / SR),
    }


def _load() -> dict:
    try:
        return json.loads(MOOD_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"turns": 0, "mean": {}, "var": {}, "last": "neutral"}


def _save(d: dict) -> None:
    MOOD_FILE.parent.mkdir(parents=True, exist_ok=True)
    MOOD_FILE.write_text(json.dumps(d), encoding="utf-8")


def assess(pcm: np.ndarray) -> dict:
    """{'mood': tired|stressed|neutral|learning, 'changed': bool, 'z': {...}}.

    Also folds the turn into the baseline."""
    f = features(pcm)
    if f is None:
        return {"mood": "unknown", "changed": False, "z": {}}
    with _lock:
        d = _load()
        z = {}
        for k, v in f.items():
            m, s2 = d["mean"].get(k), d["var"].get(k)
            if m is None:
                d["mean"][k], d["var"][k] = v, (abs(v) * 0.1 + 1e-3) ** 2
                continue
            z[k] = (v - m) / (np.sqrt(s2) + 1e-6)
            d["mean"][k] = (1 - _ALPHA) * m + _ALPHA * v
            d["var"][k] = (1 - _ALPHA) * s2 + _ALPHA * (v - m) ** 2
        d["turns"] = d.get("turns", 0) + 1

        mood = "learning"
        if d["turns"] > _MIN_TURNS and z:
            score = (z.get("pitch", 0) + z.get("pitch_var", 0)
                     + z.get("energy", 0) + z.get("pace", 0)) / 4
            mood = "stressed" if score > 1.0 else "tired" if score < -1.0 else "neutral"
        changed = mood in ("tired", "stressed") and mood != d.get("last")
        if mood in ("tired", "stressed", "neutral"):
            d["last"] = mood
        _save(d)
    return {"mood": mood, "changed": changed, "z": {k: round(float(v), 2) for k, v in z.items()}}
