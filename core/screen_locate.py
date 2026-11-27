"""
core/screen_locate.py — where things are on screen, in coordinates that match.

WHY THIS EXISTS
    Clicks landed in the wrong place for two reasons, both about scale:
      * The model sees the screen as live-vision frames shrunk to 1024 px wide
        (main.py screen_live) or as screenshots of whatever size, then answered
        with pixel positions read off THAT image — and the mouse took them as
        positions on the real 1920×1080 screen.
      * Asked for raw pixels, Gemini guesses. It is trained to answer spatial
        questions on a normalised 0–1000 grid ([ymin, xmin, ymax, xmax]).
    So every position here goes through one grid: 0–1000 on both axes of the
    primary monitor, whatever the image size was. 500,500 is the centre of the
    screen on any resolution, DPI or frame size.

    locate("botão Enviar") takes a fresh screenshot and asks the vision model
    for the element's box on that grid — the most reliable way to click
    something, since it does not depend on what the model remembers of an
    older frame.
"""

from __future__ import annotations

import io
import json
import re
import time

import numpy as np

GRID = 1000
_LOCATE_MODEL = "gemini-3.5-flash-lite"     # see locate() for the measurement


def geometry() -> dict:
    """Primary monitor: {'left', 'top', 'width', 'height'} in real pixels."""
    try:
        import mss
        with mss.mss() as s:
            mons = s.monitors
            m = next((x for x in mons[1:] if x.get("is_primary")), mons[1] if len(mons) > 1 else mons[0])
            return {k: int(m[k]) for k in ("left", "top", "width", "height")}
    except Exception:
        import pyautogui
        w, h = pyautogui.size()
        return {"left": 0, "top": 0, "width": int(w), "height": int(h)}


def to_pixels(nx: float, ny: float, g: dict | None = None) -> tuple[int, int]:
    """0–1000 grid → absolute screen pixels, kept 2 px off the edges (a corner
    would trip pyautogui's emergency stop)."""
    g = g or geometry()
    x = g["left"] + round(float(nx) / GRID * (g["width"] - 1))
    y = g["top"] + round(float(ny) / GRID * (g["height"] - 1))
    x = min(max(x, g["left"] + 2), g["left"] + g["width"] - 3)
    y = min(max(y, g["top"] + 2), g["top"] + g["height"] - 3)
    return x, y


def to_grid(x: int, y: int, g: dict | None = None) -> tuple[int, int]:
    g = g or geometry()
    return (round((x - g["left"]) / max(1, g["width"] - 1) * GRID),
            round((y - g["top"]) / max(1, g["height"] - 1) * GRID))


def grab(region: tuple[int, int, int, int] | None = None) -> np.ndarray:
    """Screen pixels as an RGB array; region = (left, top, width, height)."""
    import mss
    g = geometry()
    box = ({"left": region[0], "top": region[1], "width": region[2], "height": region[3]}
           if region else g)
    with mss.mss() as s:
        shot = s.grab(box)
    return np.frombuffer(shot.rgb, dtype=np.uint8).reshape(shot.height, shot.width, 3)


def jpeg(max_w: int = 1280, quality: int = 80) -> bytes:
    from PIL import Image
    img = Image.fromarray(grab())
    img.thumbnail((max_w, max_w))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def around(x: int, y: int, radius: int = 90) -> np.ndarray:
    """A small patch around a point, for before/after comparisons."""
    g = geometry()
    left = max(g["left"], x - radius)
    top = max(g["top"], y - radius)
    w = min(2 * radius, g["left"] + g["width"] - left)
    h = min(2 * radius, g["top"] + g["height"] - top)
    return grab((left, top, w, h))


def changed(before: np.ndarray, after: np.ndarray, threshold: float = 3.0) -> bool:
    """Did the picture change visibly? Mean absolute difference on 0–255."""
    if before.shape != after.shape:
        return True
    return float(np.mean(np.abs(before.astype(np.int16) - after.astype(np.int16)))) >= threshold


def _parse_box(text: str) -> list[float] | None:
    try:
        data = json.loads(text[text.find("{"): text.rfind("}") + 1])
        if not data.get("found", True):
            return None
        box = data.get("box_2d") or data.get("box")
        if isinstance(box, list) and len(box) == 4:
            return [float(v) for v in box]
    except Exception:
        pass
    nums = re.findall(r"\d+(?:\.\d+)?", text or "")
    if len(nums) >= 4 and "not_found" not in (text or "").lower():
        return [float(v) for v in nums[:4]]
    return None


def locate(description: str, timeout_ms: int = 25_000) -> dict | None:
    """Find a described element on a FRESH screenshot.

    → {'x', 'y' (pixels), 'gx', 'gy' (grid), 'box' (grid [ymin,xmin,ymax,xmax]),
       'seconds'} or None when it is not visible."""
    from google.genai import types
    from core import gemini
    t = time.perf_counter()
    img = jpeg()
    prompt = (
        "Find this element in the screenshot: \"" + description + "\". "
        "Reply with JSON only: {\"found\": true|false, \"box_2d\": [ymin, xmin, ymax, xmax]} "
        "with coordinates normalised to 0-1000. If several match, pick the most "
        "prominent one; if it is not visible, {\"found\": false}."
    )
    # Measured on a synthetic 1920x1080 screen (5 targets): every Gemini model
    # put the point within 0-2 px, but the time differed tenfold — the FAST
    # tier's first rung, the Live model, took ~13 s (a fresh websocket per call)
    # while gemini-3.5-flash-lite answered in ~1.6 s. It leads; core.gemini
    # walks on to the other models if it does not answer.
    resp = gemini.call([types.Part.from_bytes(data=img, mime_type="image/jpeg"), prompt],
                       tier=_LOCATE_MODEL, timeout_ms=timeout_ms)
    text = (getattr(resp, "text", "") or "") if resp is not None else ""
    box = _parse_box(text)
    if not box:
        return None
    ymin, xmin, ymax, xmax = (max(0.0, min(GRID, v)) for v in box)
    if ymax < ymin:
        ymin, ymax = ymax, ymin
    if xmax < xmin:
        xmin, xmax = xmax, xmin
    gx, gy = (xmin + xmax) / 2, (ymin + ymax) / 2
    x, y = to_pixels(gx, gy)
    return {"x": x, "y": y, "gx": round(gx), "gy": round(gy),
            "box": [round(v) for v in (ymin, xmin, ymax, xmax)],
            "seconds": round(time.perf_counter() - t, 2)}
