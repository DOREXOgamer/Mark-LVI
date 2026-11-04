"""Matemática financeira: juros compostos, parcelas (Price), porcentagem, desconto e quanto rende."""

PLUGIN = {
    "name": "financeiro",
    "description": (
        "Contas financeiras exatas: 'quanto rendem 1000 reais a 1% ao mês por 12 "
        "meses', 'parcela de 5000 em 10x a 2% ao mês', 'quanto é 15% de desconto em "
        "200', 'quanto % 30 é de 120', 'aumento de 80 para 100'. Para registrar "
        "gastos use finance."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "calculo": {"type": "STRING", "description": "juros_compostos | parcela | desconto | porcentagem | variacao"},
            "valor":   {"type": "NUMBER", "description": "Valor principal"},
            "taxa":    {"type": "NUMBER", "description": "Taxa em % (por período) ou % de desconto"},
            "periodos": {"type": "NUMBER", "description": "Número de meses/períodos/parcelas"},
            "aporte":  {"type": "NUMBER", "description": "Aporte mensal opcional, para juros_compostos"},
            "valor2":  {"type": "NUMBER", "description": "Segundo valor, para porcentagem e variacao"},
        },
        "required": ["calculo"],
    },
}


def brl(v: float) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    c = (p.get("calculo") or "").lower()
    try:
        v = float(p.get("valor") or 0)
        i = float(p.get("taxa") or 0) / 100
        n = int(p.get("periodos") or 0)
        if c == "juros_compostos":
            a = float(p.get("aporte") or 0)
            total = v * (1 + i) ** n + (a * (((1 + i) ** n - 1) / i) if i else a * n)
            investido = v + a * n
            return f"Total {brl(total)} — investido {brl(investido)}, juros {brl(total - investido)}."
        if c == "parcela":
            pmt = v / n if i == 0 else v * i / (1 - (1 + i) ** -n)
            return f"{n}x de {brl(pmt)} — total {brl(pmt * n)} (juros {brl(pmt * n - v)})."
        if c == "desconto":
            return f"Com {i*100:g}% de desconto: {brl(v * (1 - i))} (economia de {brl(v * i)})."
        if c == "porcentagem":
            v2 = float(p.get("valor2") or 0)
            return f"{v:g} é {v / v2 * 100:.2f}% de {v2:g}."
        if c == "variacao":
            v2 = float(p.get("valor2") or 0)
            return f"De {v:g} para {v2:g}: {(v2 - v) / v * 100:+.2f}%."
        return "Cálculo desconhecido."
    except ZeroDivisionError:
        return "Algum valor está zerado onde não pode."
    except Exception as e:
        return f"Faltam dados: {e}"
