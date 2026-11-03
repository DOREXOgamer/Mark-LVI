"""
JARVIS plugin — Tuya / Smart Life lights and plugs, on the local network.

"Ana, liga a luz do quarto", "apaga tudo", "luz da sala em 30%", "deixa a luz
azul". Talks to each device directly over the LAN with tinytuya — no cloud
round-trip once it is set up.

SETUP (once): every device needs its id, IP and local key. The easiest way to
get them is `python -m tinytuya wizard` (it asks for a free Tuya IoT account
and lists everything). Then, in ⚙ Plugin Settings → "Casa inteligente", one
device per line:

    nome, id, ip, local_key, versão
    quarto, bf1234abcd, 192.168.0.40, a1b2c3d4e5f6g7h8, 3.3
"""

from __future__ import annotations

from core import outcome
from memory.config_manager import get_plugin_config

_NS = "smart_home"
_COLORS = {"vermelho": (255, 0, 0), "verde": (0, 255, 0), "azul": (0, 0, 255),
           "amarelo": (255, 200, 0), "laranja": (255, 120, 0), "roxo": (150, 0, 255),
           "rosa": (255, 80, 160), "branco": (255, 255, 255), "ciano": (0, 255, 255)}


def _devices() -> dict[str, dict]:
    raw = get_plugin_config(_NS).get("devices") or ""
    out = {}
    for line in str(raw).replace(";", "\n").splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) >= 4 and parts[0] and not parts[0].startswith("#"):
            out[parts[0].lower()] = {"name": parts[0], "id": parts[1], "ip": parts[2],
                                     "key": parts[3],
                                     "version": float(parts[4]) if len(parts) > 4 and parts[4] else 3.3}
    return out


def _match(devs: dict, target: str) -> list[dict]:
    t = (target or "").strip().lower()
    if t in ("tudo", "todas", "todos", "all", "casa"):
        return list(devs.values())
    return [d for k, d in devs.items() if k in t or t in k]


def _open(d: dict, bulb: bool):
    import tinytuya
    cls = tinytuya.BulbDevice if bulb else tinytuya.OutletDevice
    dev = cls(d["id"], d["ip"], d["key"])
    dev.set_version(d["version"])
    dev.set_socketTimeout(4)
    return dev


def run(parameters: dict, player=None) -> str:
    p = parameters or {}
    action = (p.get("action") or "").strip().lower()
    devs = _devices()
    if not devs:
        return outcome.failed("smart_home", "no device configured — add them in Plugin Settings "
                              "> Casa inteligente (run 'python -m tinytuya wizard' to get the keys)")
    if action == "list":
        return outcome.done("smart_home", devices=", ".join(d["name"] for d in devs.values()))

    targets = _match(devs, p.get("device", ""))
    if not targets:
        return outcome.failed("smart_home", f"no device matches '{p.get('device', '')}'",
                              devices=", ".join(d["name"] for d in devs.values()))
    try:
        import tinytuya  # noqa: F401
    except ImportError:
        return outcome.failed("smart_home", "tinytuya is not installed (pip install tinytuya)")

    done, failed = [], []
    for d in targets:
        try:
            if action in ("on", "off"):
                dev = _open(d, bulb=False)
                r = dev.turn_on() if action == "on" else dev.turn_off()
            elif action == "brightness":
                dev = _open(d, bulb=True)
                pct = max(1, min(100, int(p.get("value") or 50)))
                r = dev.set_brightness_percentage(pct)
            elif action == "color":
                dev = _open(d, bulb=True)
                rgb = _COLORS.get((p.get("value") or "").strip().lower())
                if not rgb:
                    return outcome.failed("smart_home", f"unknown colour; use one of {', '.join(_COLORS)}")
                r = dev.set_white() if rgb == (255, 255, 255) else dev.set_colour(*rgb)
            elif action == "status":
                r = _open(d, bulb=False).status()
                on = (r or {}).get("dps", {}).get("1") if isinstance(r, dict) else None
                done.append(f"{d['name']}: {'ligado' if on else 'desligado' if on is False else '?'}")
                continue
            else:
                return outcome.failed("smart_home", "action must be on, off, brightness, color, status or list")
            if isinstance(r, dict) and r.get("Error"):
                failed.append(f"{d['name']} ({r['Error']})")
            else:
                done.append(d["name"])
        except Exception as e:
            failed.append(f"{d['name']} ({e})")

    if failed and not done:
        return outcome.failed("smart_home", "; ".join(failed))
    return outcome.done("smart_home", action=action, devices=", ".join(done),
                        failed=", ".join(failed) or "none")


PLUGIN = {
    "name": "smart_home",
    "description": (
        "Controls the user's Tuya / Smart Life lights and plugs. action='on' / 'off' "
        "('liga a luz do quarto', 'desliga a tomada', 'apaga tudo' → device='tudo'), "
        "'brightness' with value 1-100, 'color' with value (vermelho, azul, verde, "
        "amarelo, laranja, roxo, rosa, branco, ciano), 'status', 'list'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "on | off | brightness | color | status | list"},
            "device": {"type": "STRING", "description": "Device name, or 'tudo'"},
            "value":  {"type": "STRING", "description": "brightness 1-100 or a colour name"},
        },
        "required": ["action"],
    },
}

PLUGIN_SETTINGS = {
    "namespace": _NS,
    "title": "Casa inteligente",
    "fields": [
        {"key": "devices", "label": "Dispositivos (nome, id, ip, local_key, versão; ...)",
         "type": "password",
         "placeholder": "quarto, bf12..., 192.168.0.40, a1b2..., 3.3; sala, ..."},
    ],
}
