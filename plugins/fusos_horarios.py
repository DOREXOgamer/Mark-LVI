"""Horário em outras cidades e conversão entre fusos (zoneinfo, sem internet)."""

from datetime import datetime
from zoneinfo import ZoneInfo

PLUGIN = {
    "name": "fusos_horarios",
    "description": (
        "Que horas são em outra cidade ou país ('que horas são em Tóquio', 'hora em "
        "Lisboa') e conversão ('15h de Brasília em Nova York'). Use os nomes de "
        "cidade em português ou inglês."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "cidade":  {"type": "STRING", "description": "Cidade de destino"},
            "horario": {"type": "STRING", "description": "Opcional, HH:MM a converter"},
            "origem":  {"type": "STRING", "description": "Cidade do horário informado (padrão São Paulo)"},
        },
        "required": ["cidade"],
    },
}

_CITIES = {
    "sao paulo": "America/Sao_Paulo", "brasilia": "America/Sao_Paulo", "rio de janeiro": "America/Sao_Paulo",
    "manaus": "America/Manaus", "fortaleza": "America/Fortaleza", "recife": "America/Recife",
    "cuiaba": "America/Cuiaba", "rio branco": "America/Rio_Branco", "fernando de noronha": "America/Noronha",
    "nova york": "America/New_York", "new york": "America/New_York", "miami": "America/New_York",
    "chicago": "America/Chicago", "los angeles": "America/Los_Angeles", "san francisco": "America/Los_Angeles",
    "denver": "America/Denver", "toronto": "America/Toronto", "vancouver": "America/Vancouver",
    "cidade do mexico": "America/Mexico_City", "buenos aires": "America/Argentina/Buenos_Aires",
    "santiago": "America/Santiago", "lima": "America/Lima", "bogota": "America/Bogota",
    "montevideu": "America/Montevideo", "londres": "Europe/London", "london": "Europe/London",
    "lisboa": "Europe/Lisbon", "porto": "Europe/Lisbon", "madri": "Europe/Madrid", "paris": "Europe/Paris",
    "berlim": "Europe/Berlin", "roma": "Europe/Rome", "amsterda": "Europe/Amsterdam", "zurique": "Europe/Zurich",
    "moscou": "Europe/Moscow", "istambul": "Europe/Istanbul", "atenas": "Europe/Athens", "kiev": "Europe/Kyiv",
    "cairo": "Africa/Cairo", "joanesburgo": "Africa/Johannesburg", "luanda": "Africa/Luanda",
    "maputo": "Africa/Maputo", "lagos": "Africa/Lagos", "dubai": "Asia/Dubai", "tel aviv": "Asia/Jerusalem",
    "nova delhi": "Asia/Kolkata", "mumbai": "Asia/Kolkata", "bangkok": "Asia/Bangkok", "singapura": "Asia/Singapore",
    "hong kong": "Asia/Hong_Kong", "pequim": "Asia/Shanghai", "xangai": "Asia/Shanghai", "seul": "Asia/Seoul",
    "toquio": "Asia/Tokyo", "tokyo": "Asia/Tokyo", "sydney": "Australia/Sydney", "melbourne": "Australia/Melbourne",
    "auckland": "Pacific/Auckland", "honolulu": "Pacific/Honolulu",
}


# Standard UTC offsets, used only when the IANA database is missing (Windows
# without the `tzdata` package — `pip install tzdata`). They ignore daylight
# saving time, so answers carry a note that they may be an hour off.
_FALLBACK_OFFSET = {
    "America/Sao_Paulo": -3, "America/Manaus": -4, "America/Fortaleza": -3, "America/Recife": -3,
    "America/Cuiaba": -4, "America/Rio_Branco": -5, "America/Noronha": -2, "America/New_York": -5,
    "America/Chicago": -6, "America/Los_Angeles": -8, "America/Denver": -7, "America/Toronto": -5,
    "America/Vancouver": -8, "America/Mexico_City": -6, "America/Argentina/Buenos_Aires": -3,
    "America/Santiago": -4, "America/Lima": -5, "America/Bogota": -5, "America/Montevideo": -3,
    "Europe/London": 0, "Europe/Lisbon": 0, "Europe/Madrid": 1, "Europe/Paris": 1, "Europe/Berlin": 1,
    "Europe/Rome": 1, "Europe/Amsterdam": 1, "Europe/Zurich": 1, "Europe/Moscow": 3, "Europe/Istanbul": 3,
    "Europe/Athens": 2, "Europe/Kyiv": 2, "Africa/Cairo": 2, "Africa/Johannesburg": 2, "Africa/Luanda": 1,
    "Africa/Maputo": 2, "Africa/Lagos": 1, "Asia/Dubai": 4, "Asia/Jerusalem": 2, "Asia/Kolkata": 5.5,
    "Asia/Bangkok": 7, "Asia/Singapore": 8, "Asia/Hong_Kong": 8, "Asia/Shanghai": 8, "Asia/Seoul": 9,
    "Asia/Tokyo": 9, "Australia/Sydney": 10, "Australia/Melbourne": 10, "Pacific/Auckland": 12,
    "Pacific/Honolulu": -10,
}
_approx = False


def _tz(name: str):
    global _approx
    try:
        return ZoneInfo(name)
    except Exception:
        if name not in _FALLBACK_OFFSET:
            raise
        from datetime import timedelta, timezone
        _approx = True
        return timezone(timedelta(hours=_FALLBACK_OFFSET[name]))


def _zone(city: str):
    import unicodedata
    c = unicodedata.normalize("NFKD", (city or "").lower()).encode("ascii", "ignore").decode().strip()
    if c in _CITIES:
        return _tz(_CITIES[c])
    hit = next((z for name, z in _CITIES.items() if c and (c in name or name in c)), None)
    if hit:
        return _tz(hit)
    return _tz(city)                           # an IANA name such as Europe/Oslo


def _note() -> str:
    return (" (Aproximado: sem a base de fusos instalada, o horário de verão não "
            "é considerado.)" if _approx else "")


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    try:
        dest = _zone(p.get("cidade", ""))
        if p.get("horario"):
            src = _zone(p.get("origem") or "sao paulo")
            import re
            m_ = re.match(r"\s*(\d{1,2})\s*(?:[:h]\s*(\d{2}))?", str(p["horario"]).lower())
            if not m_:
                raise ValueError("horário deve ser HH:MM")
            h, m = int(m_.group(1)), int(m_.group(2) or 0)
            t = datetime.now(src).replace(hour=h, minute=m, second=0, microsecond=0)
            out = t.astimezone(dest)
            return (f"{h:02d}:{m:02d} em {p.get('origem') or 'São Paulo'} = {out:%H:%M} em {p['cidade']}"
                    + (f" ({out:%d/%m})" if out.date() != t.date() else "") + "." + _note())
        now = datetime.now(dest)
        diff = (now.utcoffset() - datetime.now(_tz("America/Sao_Paulo")).utcoffset()).total_seconds() / 3600
        return (f"Em {p['cidade']} são {now:%H:%M} de {now:%d/%m} "
                f"({diff:+g}h em relação a Brasília)." + _note())
    except Exception as e:
        return f"Não reconheci essa cidade ou horário: {e}"
