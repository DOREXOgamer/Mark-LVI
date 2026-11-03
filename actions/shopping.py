"""
JARVIS action — shopping list, and reading what is held up to the camera.

    add / list / remove / clear      the list, in memory/shopping.json
    look                             one webcam frame, read by the vision model
                                     for a PURPOSE: 'product' (name, brand,
                                     size — ready to add), 'receipt' (shop,
                                     items, total), 'medicine' (name, active
                                     ingredient, dose as printed), or 'any'.

"Ana, o que é isso?" while holding a box → look; "coloca na lista" → add. A
medicine is read exactly as printed and the answer always tells the user to
follow the leaflet or a pharmacist, never a dose of the model's own.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

from core import outcome


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


LIST_FILE = _base_dir() / "memory" / "shopping.json"
_lock = threading.Lock()

_PROMPTS = {
    "product": "Identify the product held up to the camera. Reply with JSON only: "
               "{\"item\": \"short name for a shopping list, in Brazilian Portuguese, "
               "with brand and size if visible\", \"details\": \"one sentence\"}",
    "receipt": "Read this receipt / invoice. Reply with JSON only: {\"store\": \"\", "
               "\"date\": \"\", \"items\": [{\"name\": \"\", \"price\": 0}], \"total\": 0}",
    "medicine": "Read this medicine package EXACTLY as printed. Reply with JSON only: "
                "{\"name\": \"\", \"active_ingredient\": \"\", \"strength\": \"\", "
                "\"printed_instructions\": \"only what is printed, else ''\"}. Never "
                "invent a dose.",
    "any": "Describe briefly what is held up to the camera and read any text on it. "
           "Reply with JSON only: {\"what\": \"\", \"text\": \"\"}",
}


def _load() -> list[dict]:
    try:
        d = json.loads(LIST_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, list) else []
    except Exception:
        return []


def _save(items: list[dict]) -> None:
    LIST_FILE.parent.mkdir(parents=True, exist_ok=True)
    LIST_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def _frame_jpeg(player) -> bytes:
    from actions.face_id import _hud_frame
    frame = _hud_frame(player)
    if frame is not None:
        import cv2
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if ok:
            return buf.tobytes()
    from actions.screen_processor import _capture_camera
    data, _ = _capture_camera()
    return data


def shopping(parameters=None, player=None) -> str:
    p = parameters or {}
    action = (p.get("action") or "list").strip().lower()
    item = (p.get("item") or "").strip()

    if action == "look":
        purpose = (p.get("purpose") or "any").strip().lower()
        purpose = purpose if purpose in _PROMPTS else "any"
        try:
            jpeg = _frame_jpeg(player)
        except Exception as e:
            return outcome.failed("shopping", f"the camera could not be read: {e}")
        from google.genai import types
        from core import gemini
        data = gemini.as_json([types.Part.from_bytes(data=jpeg, mime_type="image/jpeg"),
                               _PROMPTS[purpose]],
                              tier=gemini.SMART, timeout_ms=30_000, default=None)
        if not data:
            return outcome.failed("shopping", "nothing could be read — hold it closer, facing the camera, in good light")
        tail = {
            "product": " Offer to add it to the shopping list.",
            "receipt": " Offer to register the total as an expense with the finance tool.",
            "medicine": " Read it to the user and remind them to follow the leaflet or "
                        "ask a pharmacist; never suggest a dose yourself.",
            "any": "",
        }[purpose]
        return outcome.untrusted("camera", json.dumps(data, ensure_ascii=False)) + \
            "\nTell the user what you read, in Brazilian Portuguese." + tail

    with _lock:
        items = _load()
        if action == "add":
            if not item:
                return outcome.ask("shopping", "O que devo colocar na lista?")
            if any(i["item"].lower() == item.lower() and not i.get("bought") for i in items):
                return outcome.done("shopping", already_on_list=item)
            items.append({"item": item, "qty": (p.get("quantity") or "").strip(),
                          "at": time.strftime("%Y-%m-%d")})
            _save(items)
            return outcome.done("shopping", added=item, items=len(items))
        if action == "list":
            text = "\n".join(f"• {i['item']}" + (f" ({i['qty']})" if i.get("qty") else "")
                             for i in items)
            if player and hasattr(player, "show_content") and items:
                try:
                    player.show_content("LISTA DE COMPRAS", text)
                except Exception:
                    pass
            return outcome.done("shopping", items=", ".join(i["item"] for i in items) or "empty")
        if action == "remove":
            keep = [i for i in items if item.lower() not in i["item"].lower()]
            if len(keep) == len(items):
                return outcome.failed("shopping", f"'{item}' is not on the list")
            _save(keep)
            return outcome.done("shopping", removed=len(items) - len(keep))
        if action == "clear":
            _save([])
            return outcome.done("shopping", cleared=len(items))
    return outcome.failed("shopping", "action must be add, list, remove, clear or look")


TOOL = {
    "name": "shopping",
    "description": (
        "Shopping list and reading things held up to the WEBCAM. action='add' / "
        "'list' / 'remove' / 'clear' for the list ('coloca leite na lista'). "
        "action='look' when the user holds something up and asks what it is or to "
        "read it: purpose='product' (to add it to the list), 'receipt' (nota "
        "fiscal), 'medicine' (remédio — read as printed only) or 'any'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":   {"type": "STRING", "description": "add | list | remove | clear | look"},
            "item":     {"type": "STRING", "description": "Item name"},
            "quantity": {"type": "STRING", "description": "Optional, e.g. '2 caixas'"},
            "purpose":  {"type": "STRING", "description": "look: product | receipt | medicine | any"},
        },
        "required": ["action"],
    },
    "handler": shopping,
}
