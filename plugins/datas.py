"""Contas com datas: dias entre datas, somar dias, dia da semana, idade, dias úteis."""

from datetime import date, datetime, timedelta

PLUGIN = {
    "name": "datas",
    "description": (
        "Contas exatas com datas: 'quantos dias faltam para 25/12', 'que dia "
        "será daqui a 90 dias', 'que dia da semana foi 15/08/1998', 'quantos anos "
        "tem quem nasceu em 03/05/2001', 'dias úteis entre 01/11 e 30/11'. Datas "
        "como DD/MM/AAAA ou DD/MM (ano atual)."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "operacao": {"type": "STRING", "description": "diferenca | somar | dia_semana | idade | dias_uteis"},
            "data1":    {"type": "STRING", "description": "Primeira data (padrão hoje)"},
            "data2":    {"type": "STRING", "description": "Segunda data, para diferenca e dias_uteis"},
            "dias":     {"type": "NUMBER", "description": "Para somar (negativo subtrai)"},
        },
        "required": ["operacao"],
    },
}

_DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


_MESES = {"janeiro": 1, "fevereiro": 2, "marco": 3, "março": 3, "abril": 4, "maio": 5, "junho": 6,
          "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
          "jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8,
          "set": 9, "out": 10, "nov": 11, "dez": 12}


def parse_full(text: str) -> tuple[date, bool]:
    """(date, year_was_given). '25/12', '25 de dezembro', 'natal' carry no year."""
    import re
    t = (text or "").strip().lower()
    today = date.today()
    if t in ("", "hoje"):
        return today, True
    if t in ("amanha", "amanhã"):
        return today + timedelta(days=1), True
    if t in ("ontem",):
        return today - timedelta(days=1), True
    named = {"natal": (25, 12), "ano novo": (1, 1), "reveillon": (31, 12), "réveillon": (31, 12),
             "dia dos namorados": (12, 6), "dia das criancas": (12, 10), "dia das crianças": (12, 10),
             "independencia": (7, 9), "independência": (7, 9), "finados": (2, 11),
             "tiradentes": (21, 4), "dia do trabalho": (1, 5)}
    if t in named:
        d, m = named[t]
        return date(today.year, m, d), False
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(t, fmt).date(), True
        except ValueError:
            pass
    try:
        return datetime.strptime(t, "%d/%m").date().replace(year=today.year), False
    except ValueError:
        pass
    m = re.fullmatch(r"(?:dia\s+)?(\d{1,2})(?:\s+de)?\s+([a-zçã]+)(?:\s+(?:de\s+)?(\d{4}))?", t)
    if m and m.group(2) in _MESES:
        y = int(m.group(3)) if m.group(3) else today.year
        return date(y, _MESES[m.group(2)], int(m.group(1))), bool(m.group(3))
    raise ValueError(f"data '{text}' não reconhecida (use DD/MM/AAAA ou '25 de dezembro')")


def parse(text: str) -> date:
    return parse_full(text)[0]


def fmt(d: date) -> str:
    return f"{d:%d/%m/%Y} ({_DIAS[d.weekday()]})"


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    op = (p.get("operacao") or "").lower()
    try:
        d1, has_year = parse_full(p.get("data1", ""))
        if op == "diferenca":
            d2 = parse(p.get("data2", ""))
            if not p.get("data2") and not has_year and d1 < date.today():
                d1 = d1.replace(year=d1.year + 1)          # "25/12" already passed this year
            n = (d1 - d2).days if p.get("data2") else (d1 - date.today()).days
            return f"{abs(n)} dias {'entre as datas' if p.get('data2') else ('até ' + fmt(d1) if n >= 0 else 'desde ' + fmt(d1))}."
        if op == "somar":
            return f"Resultado: {fmt(d1 + timedelta(days=int(p.get('dias') or 0)))}"
        if op == "dia_semana":
            return fmt(d1)
        if op == "idade":
            t = date.today()
            anos = t.year - d1.year - ((t.month, t.day) < (d1.month, d1.day))
            return f"{anos} anos."
        if op == "dias_uteis":
            d2 = parse(p.get("data2", ""))
            a, b = sorted((d1, d2))
            n = sum(1 for i in range((b - a).days + 1) if (a + timedelta(days=i)).weekday() < 5)
            return f"{n} dias úteis de {a:%d/%m/%Y} a {b:%d/%m/%Y} (sem contar feriados)."
        return "Operação desconhecida."
    except Exception as e:
        return f"Não consegui calcular: {e}"
