"""Conversor de unidades: comprimento, massa, volume, área, velocidade, tempo, dados e temperatura."""

PLUGIN = {
    "name": "conversor_unidades",
    "description": (
        "Converte unidades ('5 milhas em km', '70 graus fahrenheit em celsius', "
        "'2 GB em MB', '3 xícaras em ml'). Comprimento, massa, volume, área, "
        "velocidade, tempo, armazenamento de dados e temperatura. Moedas NÃO."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "valor": {"type": "NUMBER", "description": "O número a converter"},
            "de":    {"type": "STRING", "description": "Unidade de origem, ex.: milha, kg, F, GB"},
            "para":  {"type": "STRING", "description": "Unidade de destino"},
        },
        "required": ["valor", "de", "para"],
    },
}

# factor to the base unit of each group
_UNITS = {
    "comprimento": {"m": 1, "metro": 1, "km": 1000, "quilometro": 1000, "cm": 0.01, "centimetro": 0.01,
                    "mm": 0.001, "milimetro": 0.001, "mi": 1609.344, "milha": 1609.344, "jarda": 0.9144,
                    "yd": 0.9144, "pe": 0.3048, "ft": 0.3048, "polegada": 0.0254, "in": 0.0254,
                    "milha nautica": 1852, "ano luz": 9.4607e15},
    "massa": {"kg": 1, "quilo": 1, "quilograma": 1, "g": 0.001, "grama": 0.001, "mg": 1e-6,
              "tonelada": 1000, "t": 1000, "lb": 0.45359237, "libra": 0.45359237, "oz": 0.028349523,
              "onca": 0.028349523, "arroba": 15},
    "volume": {"l": 1, "litro": 1, "ml": 0.001, "mililitro": 0.001, "m3": 1000, "metro cubico": 1000,
               "galao": 3.785411784, "gal": 3.785411784, "xicara": 0.24, "colher de sopa": 0.015,
               "colher de cha": 0.005, "copo": 0.2, "pint": 0.473176473, "oz fluida": 0.0295735},
    "area": {"m2": 1, "metro quadrado": 1, "km2": 1e6, "hectare": 1e4, "ha": 1e4, "cm2": 1e-4,
             "alqueire": 24200, "acre": 4046.8564224, "pe2": 0.09290304},
    "velocidade": {"m/s": 1, "km/h": 1 / 3.6, "kmh": 1 / 3.6, "mph": 0.44704, "no": 0.514444, "nó": 0.514444},
    "tempo": {"s": 1, "segundo": 1, "min": 60, "minuto": 60, "h": 3600, "hora": 3600, "dia": 86400,
              "semana": 604800, "mes": 2629800, "ano": 31557600, "ms": 0.001},
    "dados": {"b": 1, "byte": 1, "kb": 1e3, "mb": 1e6, "gb": 1e9, "tb": 1e12, "kib": 1024,
              "mib": 1024 ** 2, "gib": 1024 ** 3, "tib": 1024 ** 4, "bit": 0.125},
}
_TEMP = {"c": "c", "celsius": "c", "f": "f", "fahrenheit": "f", "k": "k", "kelvin": "k"}


def _norm(u: str) -> str:
    import unicodedata
    u = unicodedata.normalize("NFKD", (u or "").lower()).encode("ascii", "ignore").decode()
    u = u.replace("graus ", "").replace("grau ", "").replace("²", "2").replace("³", "3").strip()
    for suffix in ("es", "s"):
        if u.endswith(suffix) and u[:-len(suffix)] in {k for g in _UNITS.values() for k in g} | set(_TEMP):
            return u[:-len(suffix)]
    return u


def converter(valor: float, de: str, para: str) -> float:
    a, b = _norm(de), _norm(para)
    if a in _TEMP and b in _TEMP:
        c = {"c": valor, "f": (valor - 32) * 5 / 9, "k": valor - 273.15}[_TEMP[a]]
        return {"c": c, "f": c * 9 / 5 + 32, "k": c + 273.15}[_TEMP[b]]
    for group in _UNITS.values():
        if a in group and b in group:
            return valor * group[a] / group[b]
    raise ValueError(f"não sei converter '{de}' em '{para}'")


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    try:
        v = float(str(p.get("valor", "")).replace(",", "."))
        r = converter(v, p.get("de", ""), p.get("para", ""))
        return f"{v:g} {p['de']} = {r:.6g} {p['para']}".replace(".", ",")
    except Exception as e:
        return f"Não consegui converter: {e}"
