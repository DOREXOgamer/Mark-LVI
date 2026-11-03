"""
core/presence.py — the assistant notices who is in front of the computer.

OFF BY DEFAULT. Turning it on keeps the webcam open (its light stays on), so
it starts only when the user asks ("Ana, ative o modo presença") and the
setting is remembered in memory/presence.json.

WHAT IT WATCHES — one frame every ~2 s, faces found with YuNet and named with
SFace, the same local models as actions/face_id.py:

    arrive   a known face sits down after an absence → wake up and welcome
             them with the day's summary; "presence" routines run.
    away     no face for `away_minutes` → lower the volume and pause what is
             playing; after `lock_minutes` more, lock the screen. Volume comes
             back when they do.
    posture  head well below where it sat at the start of this sitting, for a
             minute → a gentle posture reminder (at most every 20 min).
    breaks   seated for `break_minutes` without leaving → suggest a break.
    guard    when armed and the owner is away: any face that appears is saved
             as a photo in memory/security/ and sent to the paired phone.

Everything is local; frames are not stored except the guard's photos.

EVENTS reach main.py through `on_event(kind, data)`, set by start().

SHARING THE CAMERA
    Windows gives a webcam to one VideoCapture at a time. When the HUD's live
    view opens (ui.py calls hud_camera(True)), this releases the device and
    reads the view's frames instead, until the view closes.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Optional

import numpy as np


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


SETTINGS_FILE = _base_dir() / "memory" / "presence.json"
SECURITY_DIR  = _base_dir() / "memory" / "security"

DEFAULTS = {
    "enabled": False, "welcome": True, "away_minutes": 3, "lock_minutes": 7,
    "posture": True, "break_minutes": 120, "guard": False,
}

_TICK = 2.0
_WELCOME_COOLDOWN = 30 * 60
_POSTURE_COOLDOWN = 20 * 60
_BREAK_COOLDOWN   = 30 * 60
_GUARD_COOLDOWN   = 60

_thread: Optional[threading.Thread] = None
_stop = threading.Event()
_hud_open = threading.Event()
_cam_free = threading.Event()        # set while this module holds no webcam
_cam_free.set()
_on_event: Callable[[str, dict], None] = lambda k, d: None
_player = None
_state_lock = threading.Lock()
_state = {"present": False, "who": "", "since": 0.0, "last_face": 0.0}


# ── settings ─────────────────────────────────────────────────────────────────

def settings() -> dict:
    try:
        d = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        return {**DEFAULTS, **(d if isinstance(d, dict) else {})}
    except Exception:
        return dict(DEFAULTS)


def update_settings(**values) -> dict:
    s = settings()
    s.update({k: v for k, v in values.items() if k in DEFAULTS and v is not None})
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(s, indent=2), encoding="utf-8")
    return s


def state() -> dict:
    with _state_lock:
        return dict(_state)


def hud_camera(open_: bool, timeout: float = 8.0) -> bool:
    """ui.py: the live view is taking (True) or giving back (False) the webcam.

    Taking it waits until this module has actually released the device (it
    notices within one tick, but a tick can run longer than _TICK while a
    frame is analysed) and returns whether it did within `timeout`."""
    if not open_:
        _hud_open.clear()
        return True
    _hud_open.set()
    return _cam_free.wait(timeout)


# ── lifecycle ────────────────────────────────────────────────────────────────

def start(player, on_event: Callable[[str, dict], None]) -> bool:
    """Start watching if the setting is on. Safe to call more than once."""
    global _thread, _on_event, _player
    _on_event, _player = on_event, player
    if not settings()["enabled"]:
        return False
    if _thread and _thread.is_alive():
        if not _stop.is_set():
            return False                 # already running
        _thread.join(timeout=_TICK * 3)  # stop() was just called: let it finish first
        if _thread.is_alive():
            return False
    _stop.clear()
    _thread = threading.Thread(target=_run, daemon=True, name="presence")
    _thread.start()
    return True


def stop() -> None:
    _stop.set()


def running() -> bool:
    return bool(_thread and _thread.is_alive())


# ── actions on the machine ──────────────────────────────────────────────────

_saved_volume: Optional[int] = None


def _audio_playing() -> bool:
    try:
        from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
        from comtypes import CLSCTX_ALL
        dev = AudioUtilities.GetSpeakers()
        meter = dev.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None)
        from ctypes import cast, POINTER
        m = cast(meter, POINTER(IAudioMeterInformation))
        return m.GetPeakValue() > 0.01
    except Exception:
        return False


def _go_away_mode() -> None:
    global _saved_volume
    try:
        from actions.computer_settings import volume_get, volume_set
        v = volume_get()
        if v is not None and v > 15:
            _saved_volume = v
            volume_set(10)
    except Exception as e:
        print(f"[Presence] volume: {e}")
    # The media key TOGGLES, so it is pressed only when something is audible —
    # otherwise it would start music nobody asked for.
    if _audio_playing():
        try:
            import pyautogui
            pyautogui.press("playpause")
        except Exception:
            pass


def _back_from_away() -> None:
    global _saved_volume
    if _saved_volume is not None:
        try:
            from actions.computer_settings import volume_set
            volume_set(_saved_volume)
        except Exception:
            pass
        _saved_volume = None


def _lock_screen() -> None:
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.LockWorkStation()
        elif sys.platform == "darwin":
            import subprocess
            subprocess.run(["pmset", "displaysleepnow"], capture_output=True)
        else:
            import subprocess
            subprocess.run(["loginctl", "lock-session"], capture_output=True)
    except Exception as e:
        print(f"[Presence] lock: {e}")


# ── the loop ─────────────────────────────────────────────────────────────────

def _hud_frame():
    from actions.face_id import _hud_frame as hf
    return hf(_player)


def _run() -> None:
    import cv2
    from actions import face_id as F
    from actions.screen_processor import _cv2_backend, _get_camera_index

    try:
        det, rec = F._get_nets(_player)
    except Exception as e:
        _on_event("error", {"reason": f"face models unavailable: {e}"})
        return

    cap = None
    last_id = 0.0
    sitting_y: list[float] = []
    posture_bad_since = 0.0
    cool = {"welcome": 0.0, "posture": 0.0, "break": 0.0, "guard": 0.0}
    owner_seen = 0.0                 # last time the owner's face was recognised
    away_done = lock_done = False
    owner = ""
    try:
        from core import voiceprint
        owner = voiceprint.settings().get("owner", "")
    except Exception:
        pass

    while not _stop.wait(_TICK):
        s = settings()
        if not s["enabled"]:
            break

        # ── get a frame ──
        frame = None
        if _hud_open.is_set():
            if cap is not None:
                cap.release()
                cap = None
            _cam_free.set()
            frame = _hud_frame()
        else:
            if cap is None:
                _cam_free.clear()
                cap = cv2.VideoCapture(_get_camera_index(), _cv2_backend())
                if not cap.isOpened():
                    cap.release()
                    cap = None
                    _cam_free.set()
                    time.sleep(5)
                    continue
                for _ in range(5):
                    cap.read()
            ok, frame = cap.read()
            if not ok:
                cap.release()
                cap = None
                _cam_free.set()
                continue
            if _hud_open.is_set():       # the live view asked for it mid-read
                cap.release()
                cap = None
                _cam_free.set()
        if frame is None:
            continue

        now = time.monotonic()
        faces = F._faces(frame, det)
        people_db = F._load()

        with _state_lock:
            st = dict(_state)

        if len(faces):
            largest = faces[np.argmax(faces[:, 2] * faces[:, 3])]
            h = frame.shape[0]
            centre_y = float(largest[1] + largest[3] / 2) / h

            # Who is it? Re-identified every 5 s, or at once on arrival.
            who = st["who"]
            if people_db and (not st["present"] or now - last_id > 5):
                name, _ = F._best_match(F._embedding(frame, largest, rec), people_db)
                who, last_id = name, now

            if not st["present"]:
                gone_for = now - st["last_face"] if st["last_face"] else 1e9
                with _state_lock:
                    _state.update(present=True, who=who, since=now)
                sitting_y.clear()
                posture_bad_since = 0.0
                if away_done:
                    _back_from_away()
                away_done = lock_done = False
                if who and s["welcome"] and gone_for > s["away_minutes"] * 60 \
                        and now - cool["welcome"] > _WELCOME_COOLDOWN:
                    cool["welcome"] = now
                    _on_event("arrive", {"name": who})
            elif who != st["who"]:
                with _state_lock:
                    _state["who"] = who

            with _state_lock:
                _state["last_face"] = now
            if owner and who == owner:
                owner_seen = now

            # ── guard: someone at the machine while the owner is away ──
            # Only with enrolled faces (otherwise every face, the owner's
            # included, is "unknown"), only for a face that is not the owner,
            # and only once the owner has not been seen for away_minutes — one
            # frame where recognition misses the owner's own face does not
            # make them an intruder.
            owner_away = (now - owner_seen > s["away_minutes"] * 60) if owner_seen else True
            if s["guard"] and people_db and owner and who != owner and owner_away \
                    and now - cool["guard"] > _GUARD_COOLDOWN:
                cool["guard"] = now
                SECURITY_DIR.mkdir(parents=True, exist_ok=True)
                path = SECURITY_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}.jpg"
                ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
                if ok:
                    path.write_bytes(buf.tobytes())
                    _on_event("intruder", {"name": who or "", "path": str(path),
                                           "jpeg": buf.tobytes()})

            # ── posture: head sinking below where this sitting started ──
            if s["posture"]:
                if len(sitting_y) < 30:             # first minute = this sitting's baseline
                    sitting_y.append(centre_y)
                else:
                    base = float(np.median(sitting_y))
                    if centre_y - base > 0.12:
                        posture_bad_since = posture_bad_since or now
                        if now - posture_bad_since > 60 and now - cool["posture"] > _POSTURE_COOLDOWN:
                            cool["posture"] = now
                            _on_event("posture", {"name": who})
                    else:
                        posture_bad_since = 0.0

            # ── breaks ──
            if now - st["since"] > s["break_minutes"] * 60 and st["present"] \
                    and now - cool["break"] > _BREAK_COOLDOWN:
                cool["break"] = now
                _on_event("break", {"name": who, "minutes": int((now - st["since"]) / 60)})

        else:
            gone_for = now - st["last_face"] if st["last_face"] else 0
            if st["present"] and gone_for > s["away_minutes"] * 60:
                with _state_lock:
                    _state.update(present=False)
                if not away_done:
                    away_done = True
                    _go_away_mode()
                    _on_event("away", {"name": st["who"]})
            if away_done and not lock_done and gone_for > (s["away_minutes"] + s["lock_minutes"]) * 60:
                lock_done = True
                _lock_screen()

    if cap is not None:
        cap.release()
    _cam_free.set()
