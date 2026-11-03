"""
core/meeting.py — records the microphone while a meeting is on.

main.py hands every microphone block to feed(); while a meeting is active
they are appended to a WAV in memory/meetings/, whatever the assistant is
doing (asleep, speaking, push-to-talk closed). Outside a meeting feed() is one
boolean check.

What is recorded is the MICROPHONE: the people in the room, and the other side
of a call only when it plays through speakers rather than headphones.
"""

from __future__ import annotations

import queue
import sys
import threading
import time
import wave
from pathlib import Path

import numpy as np


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


MEETINGS_DIR = _base_dir() / "memory" / "meetings"
SR = 16000
MAX_SECONDS = 3 * 60 * 60

_lock = threading.Lock()
_wav: wave.Wave_write | None = None
_path: Path | None = None
_started = 0.0
_frames = 0
_title = ""
# The microphone callback only puts blocks here; a writer thread does the disk
# I/O, because a slow write inside an audio callback makes the stream drop or
# glitch blocks — for the assistant as well as for the recording.
_queue: "queue.SimpleQueue[np.ndarray | None]" = queue.SimpleQueue()
_writer: threading.Thread | None = None


def active() -> bool:
    return _wav is not None


def status() -> dict:
    with _lock:
        return {"active": _wav is not None, "title": _title,
                "minutes": round(_frames / SR / 60, 1), "path": str(_path or "")}


def _write_loop(wav: wave.Wave_write) -> None:
    global _frames
    while True:
        a = _queue.get()
        if a is None:
            break
        try:
            with _lock:
                if _frames < MAX_SECONDS * SR:
                    wav.writeframes(a.tobytes())
                    _frames += len(a)
        except Exception:
            pass
    wav.close()


def _new_path() -> Path:
    base = time.strftime('%Y%m%d-%H%M%S')
    path, n = MEETINGS_DIR / f"{base}.wav", 1
    while path.exists():                 # never overwrite an earlier recording
        path, n = MEETINGS_DIR / f"{base}-{n}.wav", n + 1
    return path


def start(title: str = "") -> Path:
    global _wav, _path, _started, _frames, _title, _writer
    with _lock:
        if _wav is not None:
            return _path
        MEETINGS_DIR.mkdir(parents=True, exist_ok=True)
        _path = _new_path()
        _wav = wave.open(str(_path), "wb")
        _wav.setnchannels(1)
        _wav.setsampwidth(2)
        _wav.setframerate(SR)
        _started, _frames, _title = time.time(), 0, title.strip()
        _writer = threading.Thread(target=_write_loop, args=(_wav,),
                                   daemon=True, name="meeting-writer")
        _writer.start()
        return _path


def feed(block) -> None:
    if _wav is None:
        return
    try:
        _queue.put(np.asarray(block, dtype=np.int16).reshape(-1).copy())
    except Exception:
        pass


def stop() -> tuple[Path | None, float, str]:
    """Close the recording. (path, seconds, title)."""
    global _wav, _writer
    with _lock:
        if _wav is None:
            return None, 0.0, ""
        _wav = None                      # feed() stops queueing from here on
        writer, _writer = _writer, None
    _queue.put(None)                     # the writer drains what is left, then closes
    if writer is not None:
        writer.join(timeout=10)
    with _lock:
        return _path, _frames / SR, _title
