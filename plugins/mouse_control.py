"""
Mouse control for the assistant — accurate, smooth, and checked.

HOW IT AVOIDS MISSED CLICKS (core/screen_locate.py)
    * 'alvo': describe what to click ("botão Enviar", "ícone do Chrome na barra
      de tarefas") and a fresh screenshot is searched for it. The most
      reliable way — it does not depend on an older frame.
    * x, y: positions on a 0–1000 grid of the screen (500,500 = centre), the
      same grid on any resolution and on the live-vision frames, which are
      smaller than the real screen. Raw pixels only with escala='pixels'.
    * Every click is checked: the area around it is compared before and after,
      and the answer says honestly whether anything on screen changed.
    * After acting, live screen vision (main.py screen_live) is asked for a new
      frame at once, so the model sees the result instead of the old screen.

SMOOTH
    The pointer glides with an ease-in-out curve, faster for short hops; scroll
    goes in small steps. The emergency stop stays ON: throw the mouse into a
    screen corner to abort, which is why targets are kept 2 px off the edges.
"""

import math
import time

PLUGIN = {
    "name": "mouse_control",
    "description": (
        "Controls the mouse: click, double_click, right_click, move, drag, scroll, "
        "hover, position. PREFER 'alvo' = a short description of what to click as "
        "seen on screen ('botão Enviar', 'campo de pesquisa', 'ícone do Chrome na "
        "barra de tarefas') — it is located on a fresh screenshot. When you give x,y "
        "instead, use the 0-1000 grid of the screen (0,0 top-left, 1000,1000 "
        "bottom-right), the same grid as the live screen frames — never pixels read "
        "off a frame. The result says whether the screen changed; if it did not, "
        "look again before retrying. For typing use computer_control."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":  {"type": "STRING", "description": "click | double_click | right_click | move | drag | scroll | hover | position"},
            "alvo":    {"type": "STRING", "description": "What to click/move to, described as seen on screen (preferred)"},
            "x":       {"type": "NUMBER", "description": "0-1000 grid, horizontal (only without alvo)"},
            "y":       {"type": "NUMBER", "description": "0-1000 grid, vertical (only without alvo)"},
            "alvo_final": {"type": "STRING", "description": "For drag: where to drop, described"},
            "x2":      {"type": "NUMBER", "description": "For drag: 0-1000 grid destination x"},
            "y2":      {"type": "NUMBER", "description": "For drag: 0-1000 grid destination y"},
            "amount":  {"type": "NUMBER", "description": "For scroll: positive = up, negative = down, in notches (default -5)"},
            "escala":  {"type": "STRING", "description": "'grade' (0-1000, default) or 'pixels'"},
        },
        "required": ["action"],
    },
}

_SETTLE = 0.35          # seconds for the screen to react before the after-picture


def _pg():
    import pyautogui
    pyautogui.FAILSAFE = True            # corner = emergency stop
    pyautogui.PAUSE = 0.02
    return pyautogui


def _glide(pg, x: int, y: int) -> None:
    """Move with an ease-in-out curve; duration grows with distance."""
    cx, cy = pg.position()
    dist = math.hypot(x - cx, y - cy)
    if dist < 2:
        return
    duration = min(0.6, 0.12 + dist / 4000)
    pg.moveTo(x, y, duration=duration, tween=pg.easeInOutQuad)


def _point(p: dict, prefix: str = "") -> tuple[int, int, str] | str:
    """(x, y, how) in real pixels, or an error sentence."""
    from core import screen_locate as SL
    alvo = (p.get("alvo_final" if prefix else "alvo") or "").strip()
    if alvo:
        hit = SL.locate(alvo)
        if not hit:
            return f"Não encontrei '{alvo}' na tela agora."
        return hit["x"], hit["y"], f"'{alvo}' (grade {hit['gx']},{hit['gy']}, achado em {hit['seconds']}s)"
    kx, ky = ("x2", "y2") if prefix else ("x", "y")
    if p.get(kx) is None or p.get(ky) is None:
        return "Diga o alvo (o que clicar) ou as coordenadas x e y na grade 0-1000."
    x, y = float(p[kx]), float(p[ky])
    if (p.get("escala") or "grade").lower().startswith("pix"):
        # Exact pixels, only kept on the primary screen and off its edges —
        # not through the grid, whose rounding would move the point a pixel.
        g = SL.geometry()
        px = min(max(int(x), g["left"] + 2), g["left"] + g["width"] - 3)
        py = min(max(int(y), g["top"] + 2), g["top"] + g["height"] - 3)
        return px, py, f"pixel {px},{py}"
    if not (0 <= x <= 1000 and 0 <= y <= 1000):
        return "As coordenadas da grade vão de 0 a 1000."
    px, py = SL.to_pixels(x, y)
    return px, py, f"grade {round(x)},{round(y)}"


def _kick(player) -> None:
    """Ask live screen vision for a fresh frame now."""
    try:
        if player and hasattr(player, "screen_live_kick"):
            player.screen_live_kick()
    except Exception:
        pass


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    action = (p.get("action") or "").strip().lower()
    try:
        pg = _pg()
    except Exception:
        return "A biblioteca pyautogui não está instalada; não consigo controlar o mouse."
    from core import screen_locate as SL

    try:
        if action == "position":
            x, y = pg.position()
            gx, gy = SL.to_grid(x, y)
            return f"O mouse está em {gx},{gy} na grade 0-1000 (pixel {x},{y})."

        if action == "scroll":
            amount = int(p.get("amount") or -5)
            if p.get("alvo") or p.get("x") is not None:
                pt = _point(p)
                if isinstance(pt, str):
                    return pt
                _glide(pg, pt[0], pt[1])
            step = 1 if amount > 0 else -1
            for _ in range(min(abs(amount), 40)):
                pg.scroll(step * 120)
                time.sleep(0.025)
            _kick(player)
            return f"Rolei {'para cima' if amount > 0 else 'para baixo'} ({abs(amount)} passos)."

        pt = _point(p)
        if isinstance(pt, str):
            return pt
        x, y, how = pt

        if action in ("move", "hover"):
            _glide(pg, x, y)
            if action == "hover":
                time.sleep(0.6)
            _kick(player)
            return f"Mouse em {how}."

        if action == "drag":
            end = _point(p, prefix="2")
            if isinstance(end, str):
                return end
            _glide(pg, x, y)
            pg.mouseDown()
            try:
                dist = math.hypot(end[0] - x, end[1] - y)
                pg.moveTo(end[0], end[1], duration=min(1.2, 0.3 + dist / 2500), tween=pg.easeInOutQuad)
            finally:
                pg.mouseUp()
            _kick(player)
            return f"Arrastei de {how} até {end[2]}."

        if action in ("click", "double_click", "right_click"):
            # Two before-pictures: right at the point, and a wider area, since
            # a menu or dialog often opens a little away from where you click.
            before, before_wide = SL.around(x, y), SL.around(x, y, 400)
            _glide(pg, x, y)
            if action == "double_click":
                pg.doubleClick()
            elif action == "right_click":
                pg.rightClick()
            else:
                pg.click()
            time.sleep(_SETTLE)
            reacted = (SL.changed(before, SL.around(x, y))
                       or SL.changed(before_wide, SL.around(x, y, 400), threshold=1.5))
            _kick(player)
            label = {"click": "Cliquei", "double_click": "Dei clique duplo", "right_click": "Cliquei com o direito"}[action]
            if player:
                try:
                    player.write_log(f"SYS: {label} em {how}.")
                except Exception:
                    pass
            if reacted:
                return f"{label} em {how}; a tela mudou."
            return (f"{label} em {how}, mas nada mudou perto do ponto — pode ter errado o alvo "
                    "ou o efeito aparece em outro lugar. Olhe a tela antes de tentar de novo.")

        return "Ação de mouse desconhecida."
    except Exception as e:
        if type(e).__name__ == "FailSafeException":
            return "Parei: o mouse foi levado a um canto da tela (parada de emergência)."
        return f"Erro ao controlar o mouse: {e}"
