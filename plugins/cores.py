"""Cores: HEX ↔ RGB ↔ HSL, cores complementares e paletas harmônicas."""

import colorsys
import re

PLUGIN = {
    "name": "cores",
    "description": (
        "Converte e combina cores: 'converta #3498db para RGB', 'rgb 52 152 219 em "
        "hex', 'complementar de #ff6600', 'paleta análoga/triádica de #2ecc71'. A "
        "resposta vai também para a área de transferência."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "cor":      {"type": "STRING", "description": "#RRGGBB ou 'r,g,b'"},
            "operacao": {"type": "STRING", "description": "converter | complementar | analoga | triadica | tons"},
        },
        "required": ["cor"],
    },
}


_NOMES = {"preto": "000000", "branco": "ffffff", "vermelho": "ff0000", "verde": "00a000",
          "azul": "0066ff", "amarelo": "ffd700", "laranja": "ff8c00", "roxo": "800080",
          "rosa": "ff69b4", "cinza": "808080", "marrom": "8b4513", "bege": "f5f5dc",
          "ciano": "00ffff", "magenta": "ff00ff", "vinho": "722f37", "dourado": "d4af37",
          "prata": "c0c0c0", "azul marinho": "000080", "verde limao": "32cd32", "lilas": "c8a2c8",
          "turquesa": "40e0d0", "salmao": "fa8072", "creme": "fffdd0"}


def parse(c: str) -> tuple[int, int, int]:
    import unicodedata
    c = (c or "").strip().lower()
    name = unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode()
    if name in _NOMES:
        c = "#" + _NOMES[name]
    m = re.fullmatch(r"#?([0-9a-f]{6}|[0-9a-f]{3})", c)
    if m:
        h = m.group(1)
        h = "".join(x * 2 for x in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    nums = [int(n) for n in re.findall(r"\d+", c)][:3]
    if len(nums) == 3 and all(0 <= n <= 255 for n in nums):
        return tuple(nums)
    raise ValueError("use #RRGGBB ou r,g,b")


def hexc(rgb) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in rgb)


def rotate(rgb, deg: float):
    h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
    return tuple(v * 255 for v in colorsys.hls_to_rgb((h + deg / 360) % 1, l, s))


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    op = (p.get("operacao") or "converter").lower()
    try:
        rgb = parse(p.get("cor", ""))
        if op == "complementar":
            out = [hexc(rotate(rgb, 180))]
        elif op == "analoga":
            out = [hexc(rotate(rgb, d)) for d in (-30, 0, 30)]
        elif op == "triadica":
            out = [hexc(rotate(rgb, d)) for d in (0, 120, 240)]
        elif op == "tons":
            h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
            out = [hexc(tuple(v * 255 for v in colorsys.hls_to_rgb(h, x, s))) for x in (.2, .35, .5, .65, .8)]
        else:
            h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in rgb))
            text = f"{hexc(rgb)} = rgb({rgb[0]}, {rgb[1]}, {rgb[2]}) = hsl({h*360:.0f}, {s*100:.0f}%, {l*100:.0f}%)"
            out = [text]
        text = ", ".join(out)
        try:
            import pyperclip
            pyperclip.copy(text)
        except Exception:
            pass
        return text
    except Exception as e:
        return f"Não entendi a cor: {e}"
