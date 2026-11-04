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


def parse(text: str) -> date:
    t = (text or "").strip().lower()
    if t in ("", "hoje"):
        return date.today()
    if t == "amanha" or t == "amanhã":
        return date.today() + timedelta(days=1)
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            pass
    try:
        d = datetime.strptime(t, "%d/%m").date().replace(year=date.today().year)
        return d
    except ValueError:
        raise ValueError(f"data '{text}' não reconhecida (use DD/MM/AAAA)")


def fmt(d: date) -> str:
    return f"{d:%d/%m/%Y} ({_DIAS[d.weekday()]})"


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    op = (p.get("operacao") or "").lower()
    try:
        d1 = parse(p.get("data1", ""))
        if op == "diferenca":
            d2 = parse(p.get("data2", ""))
            if not p.get("data2") and d1 < date.today():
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
