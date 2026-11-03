"""
JARVIS action — dictation into any window.

"Ana, digita isso: …" types the text into whichever window has the keyboard
focus, through the clipboard (so accents and emoji survive, which per-key
typing does not), and puts the user's clipboard back afterwards. If the
focused window is the assistant's own, it switches to the previous window first.
"""

from __future__ import annotations

import sys
import time

from core import outcome


def _own_window_focused() -> bool:
    try:
        import pygetwindow as gw
        w = gw.getActiveWindow()
        title = (w.title if w else "") or ""
        from memory.config_manager import get_assistant_name
        name = get_assistant_name().lower()
        return any(k in title.lower() for k in (name, "jarvis", "mark lvi"))
    except Exception:
        return False


def dictate(parameters=None, player=None) -> str:
    p = parameters or {}
    text = p.get("text") or ""
    if not text.strip():
        return outcome.ask("dictate", "O que devo digitar?")
    try:
        import pyautogui
        import pyperclip
    except ImportError as e:
        return outcome.failed("dictate", f"missing package: {e.name}")

    mod = "command" if sys.platform == "darwin" else "ctrl"
    try:
        if _own_window_focused():
            pyautogui.hotkey("alt" if sys.platform != "darwin" else "command", "tab")
            time.sleep(0.5)
        try:
            previous = pyperclip.paste()
        except Exception:
            previous = None
        pyperclip.copy(text)
        time.sleep(0.1)
        pyautogui.hotkey(mod, "v")
        if p.get("press_enter"):
            time.sleep(0.1)
            pyautogui.press("enter")
        time.sleep(0.3)
        if previous is not None:
            pyperclip.copy(previous)
    except Exception as e:
        return outcome.failed("dictate", str(e))
    return outcome.unverified("dictate", "the text was pasted into the focused window, "
                              "which cannot be read back", chars=len(text))


TOOL = {
    "name": "dictate",
    "description": (
        "Types text into the window the user is working in (any program: Word, "
        "WhatsApp Web, an e-mail…). Use for 'digita isso', 'escreve aqui: …', "
        "'ditado'. Put EXACTLY the words to type in 'text', with punctuation and "
        "capitalisation fixed, without 'digita' or your own comments. "
        "press_enter=true to send it afterwards (only when they ask to send)."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "text":        {"type": "STRING", "description": "The exact text to type"},
            "press_enter": {"type": "BOOLEAN", "description": "Press Enter after typing"},
        },
        "required": ["text"],
    },
    "handler": dictate,
}
