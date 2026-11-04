"""
Drop-in JARVIS plugin template for controlling the mouse.
"""

import time

try:
    import pyautogui
    pyautogui.FAILSAFE = False
except ImportError:
    pyautogui = None

PLUGIN = {
    "name": "mouse_control",
    "description": (
        "Controls the mouse pointer on screen. "
        "Use this for clicking, moving, dragging, or scrolling. "
        "Do NOT use this for typing; use standard keyboard inputs instead."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING", 
                "enum": ["click", "double_click", "right_click", "move_to", "drag_to", "scroll"],
                "description": "The action to perform with the mouse."
            },
            "x": {"type": "INTEGER", "description": "The screen x-coordinate, required for move_to, drag_to, and clicks."},
            "y": {"type": "INTEGER", "description": "The screen y-coordinate, required for move_to, drag_to, and clicks."},
            "amount": {"type": "INTEGER", "description": "Amount to scroll. Positive scrolls up, negative scrolls down."}
        },
        "required": ["action"],
    },
}

def run(parameters: dict, player=None, session_memory=None) -> str:
    """
    parameters: dict containing action and optional coordinates or amount.
    """
    if pyautogui is None:
        return "Senhor, a biblioteca pyautogui não está instalada e não posso controlar o mouse."

    action = parameters.get("action")
    x = parameters.get("x")
    y = parameters.get("y")
    amount = parameters.get("amount", 0)

    try:
        response = ""
        if action == "click":
            if x is not None and y is not None:
                pyautogui.click(x, y)
                response = f"Cliquei em {x}, {y}."
            else:
                pyautogui.click()
                response = "Cliquei na posição atual."
        elif action == "double_click":
            if x is not None and y is not None:
                pyautogui.doubleClick(x, y)
                response = f"Clique duplo em {x}, {y}."
            else:
                pyautogui.doubleClick()
                response = "Clique duplo na posição atual."
        elif action == "right_click":
            if x is not None and y is not None:
                pyautogui.rightClick(x, y)
                response = f"Clique direito em {x}, {y}."
            else:
                pyautogui.rightClick()
                response = "Clique direito na posição atual."
        elif action == "move_to":
            if x is not None and y is not None:
                pyautogui.moveTo(x, y, duration=0.25)
                response = f"Movi o mouse para {x}, {y}."
            else:
                return "Senhor, preciso de coordenadas x e y para mover o mouse."
        elif action == "drag_to":
            if x is not None and y is not None:
                pyautogui.dragTo(x, y, duration=0.5)
                response = f"Arrastei o mouse para {x}, {y}."
            else:
                return "Senhor, preciso de coordenadas x e y para arrastar o mouse."
        elif action == "scroll":
            pyautogui.scroll(amount)
            response = f"Rolei a tela {amount} unidades."
        else:
            return "Senhor, essa ação do mouse não é reconhecida."

    except Exception as e:
        return f"Senhor, ocorreu um erro ao controlar o mouse: {e}"

    if player:
        try:
            player.write_log(f"JARVIS: {response}")
        except Exception:
            pass
    return response
