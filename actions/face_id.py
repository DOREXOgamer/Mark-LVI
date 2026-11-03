"""
JARVIS action — recognise people by their face, through the webcam.

    enroll    "Ana, aprenda meu rosto" — ~3 seconds of frames, the largest face
              in each, saved as a set of face embeddings under that name.
    identify  "Ana, quem está aí?" — who is in front of the camera right now,
              by name, plus how many faces it does not know.
    list / forget

HOW
    OpenCV's own face models from the official opencv_zoo repository: YuNet to
    find faces and SFace to describe them (a 128-number embedding compared by
    cosine similarity, threshold 0.363 as published with the model). Both run
    on the CPU through cv2, which this app already uses for the webcam — no new
    package. The two .onnx files (~38 MB together) are downloaded on first use
    into models/ and never again.

    Frames never leave the machine and are not stored: only the embeddings,
    in memory/faces.json (git-ignored).

THE CAMERA MAY ALREADY BE OPEN
    When the HUD's live camera view is running, Windows will not hand the same
    webcam to a second VideoCapture. The view keeps its latest frame on the
    window (ui.py: _cam_last_frame), so that frame is used instead of fighting
    the view for the device.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np

from core import outcome


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR   = _base_dir()
MODELS_DIR = BASE_DIR / "models"
FACES_FILE = BASE_DIR / "memory" / "faces.json"

_ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models"
_MODELS = {
    "detector":   ("face_detection_yunet_2023mar.onnx",
                   f"{_ZOO}/face_detection_yunet/face_detection_yunet_2023mar.onnx"),
    "recognizer": ("face_recognition_sface_2021dec.onnx",
                   f"{_ZOO}/face_recognition_sface/face_recognition_sface_2021dec.onnx"),
}
_MATCH = 0.363          # SFace cosine threshold published with the model
_MAX_SAMPLES = 12       # embeddings kept per person

_lock = threading.Lock()
_nets: dict = {}


# ─────────────────────────────────────────────────────────────────────────────
#  Models
# ─────────────────────────────────────────────────────────────────────────────

def _model_path(kind: str, player=None) -> Path:
    filename, url = _MODELS[kind]
    path = MODELS_DIR / filename
    if path.exists() and path.stat().st_size > 100_000:
        return path
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    if player:
        try:
            player.write_log(f"SYS: Baixando modelo de rosto ({filename})…")
        except Exception:
            pass
    tmp = path.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 16):
            f.write(chunk)
    tmp.replace(path)
    return path


def _get_nets(player=None):
    import cv2
    with _lock:
        if not _nets:
            _nets["det"] = cv2.FaceDetectorYN.create(
                str(_model_path("detector", player)), "", (320, 320), 0.8, 0.3, 5000)
            _nets["rec"] = cv2.FaceRecognizerSF.create(
                str(_model_path("recognizer", player)), "")
        return _nets["det"], _nets["rec"]


# ─────────────────────────────────────────────────────────────────────────────
#  Frames
# ─────────────────────────────────────────────────────────────────────────────

def _hud_frame(player):
    """The live view's latest frame, if it is running and fresh."""
    for obj in (player, getattr(player, "_win", None)):
        frame = getattr(obj, "_cam_last_frame", None) if obj is not None else None
        at = getattr(obj, "_cam_last_at", 0.0) if obj is not None else 0.0
        if frame is not None and time.monotonic() - at < 1.0:
            return frame
    return None


def _frames(player, count: int, spacing: float) -> list:
    out = []
    if _hud_frame(player) is not None:
        for _ in range(count):
            f = _hud_frame(player)
            if f is not None:
                out.append(f.copy())
            time.sleep(spacing)
        return out

    import cv2
    from actions.screen_processor import _cv2_backend, _get_camera_index
    cap = cv2.VideoCapture(_get_camera_index(), _cv2_backend())
    if not cap.isOpened():
        raise RuntimeError("the camera could not be opened")
    try:
        for _ in range(8):           # exposure settles over the first frames
            cap.read()
        for _ in range(count):
            ok, f = cap.read()
            if ok and f is not None:
                out.append(f)
            time.sleep(spacing)
    finally:
        cap.release()
    return out


def _faces(frame, det) -> np.ndarray:
    h, w = frame.shape[:2]
    det.setInputSize((w, h))
    _, faces = det.detect(frame)
    return faces if faces is not None else np.zeros((0, 15), np.float32)


def _embedding(frame, face, rec) -> np.ndarray:
    aligned = rec.alignCrop(frame, face)
    e = rec.feature(aligned).reshape(-1).astype(np.float32)
    return e / (np.linalg.norm(e) + 1e-9)


# ─────────────────────────────────────────────────────────────────────────────
#  Storage
# ─────────────────────────────────────────────────────────────────────────────

def _load() -> dict:
    try:
        data = json.loads(FACES_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save(data: dict) -> None:
    FACES_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FACES_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(FACES_FILE)


def _best_match(emb: np.ndarray, people: dict) -> tuple[str, float]:
    best, score = "", -1.0
    for name, p in people.items():
        s = float(np.max(np.asarray(p["samples"], np.float32) @ emb))
        if s > score:
            best, score = name, s
    return (best, score) if score >= _MATCH else ("", score)


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────

def face_id(parameters=None, player=None) -> str:
    p      = parameters or {}
    action = (p.get("action") or "identify").strip().lower()
    name   = (p.get("name") or "").strip()

    if action == "list":
        people = _load()
        return outcome.done("face_id", faces=", ".join(
            f"{n} ({len(v['samples'])} amostras)" for n, v in people.items()) or "none")

    if action == "forget":
        people = _load()
        key = next((k for k in people if k.lower() == name.lower()), "")
        if not key:
            return outcome.failed("face_id", f"no face called '{name}'")
        people.pop(key)
        _save(people)
        return outcome.done("face_id", forgotten=key)

    if action not in ("enroll", "identify"):
        return outcome.failed("face_id", "action must be enroll, identify, list or forget")
    if action == "enroll" and not name:
        return outcome.ask("face_id", "De quem é o rosto que vou aprender?")

    try:
        det, rec = _get_nets(player)
    except Exception as e:
        return outcome.failed("face_id", f"the face models could not be loaded: {e}")

    try:
        frames = _frames(player, 15 if action == "enroll" else 5,
                         0.2 if action == "enroll" else 0.1)
    except Exception as e:
        return outcome.failed("face_id", str(e))
    if not frames:
        return outcome.failed("face_id", "the camera returned no image")

    if action == "enroll":
        samples = []
        for f in frames:
            faces = _faces(f, det)
            if len(faces):
                largest = faces[np.argmax(faces[:, 2] * faces[:, 3])]
                samples.append(_embedding(f, largest, rec))
        if len(samples) < 3:
            return outcome.failed(
                "face_id", "no face was seen clearly enough — look at the camera "
                "with good light in front of you, not behind")
        people = _load()
        key = next((k for k in people if k.lower() == name.lower()), name)
        old = [np.asarray(s, np.float32) for s in people.get(key, {}).get("samples", [])]
        keep = (old + samples)[-_MAX_SAMPLES:]
        people[key] = {"samples": [s.round(5).tolist() for s in keep],
                       "at": time.strftime("%Y-%m-%d %H:%M")}
        _save(people)
        from core import people as _people
        _people.set_current(key, "rosto")
        return outcome.done("face_id", learned=key, samples=len(keep),
                            note="Tell them in Brazilian Portuguese you will now recognise them.")

    # identify
    people = _load()
    if not people:
        return outcome.failed("face_id", "no face has been enrolled yet")
    seen: dict[str, float] = {}
    unknown_max = 0
    for f in frames:
        faces = _faces(f, det)
        unknown = 0
        for face in faces:
            who, score = _best_match(_embedding(f, face, rec), people)
            if who:
                seen[who] = max(seen.get(who, 0.0), score)
            else:
                unknown += 1
        unknown_max = max(unknown_max, unknown)
    if not seen and not unknown_max:
        return outcome.done("face_id", people_seen="nobody — no face in view")
    about = ""
    if seen:
        from core import people
        top = max(seen, key=seen.get)
        people.set_current(top, "rosto")
        about = people.describe(top)
    return outcome.done("face_id",
                        recognised=", ".join(f"{n} ({s:.2f})" for n, s in seen.items()) or "none",
                        unknown_faces=unknown_max, about=about or "none")


TOOL = {
    "name": "face_id",
    "description": (
        "Recognise people by their FACE through the webcam. action='enroll' to "
        "learn someone's face ('aprenda meu rosto', name = their name; ask them to "
        "look at the camera); 'identify' for 'quem está aí?', 'você me reconhece?'; "
        "'list'; 'forget' with name. Works locally — images are not stored or sent. "
        "For describing what the camera shows use screen_process instead; for "
        "voices use voice_id."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "enroll | identify | list | forget"},
            "name":   {"type": "STRING", "description": "Person's name (enroll / forget)"},
        },
        "required": ["action"],
    },
    "handler": face_id,
}
