"""Cálculos de saúde: IMC, água por dia, gasto calórico (Mifflin-St Jeor), frequência cardíaca."""

PLUGIN = {
    "name": "saude",
    "description": (
        "Cálculos de saúde com fórmulas padrão: 'meu IMC com 80 kg e 1,75 m', "
        "'quanta água devo beber pesando 70 kg', 'quantas calorias gasto por dia', "
        "'frequência cardíaca máxima com 30 anos'. São estimativas, não diagnóstico."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "calculo":   {"type": "STRING", "description": "imc | agua | calorias | fc_max"},
            "peso":      {"type": "NUMBER", "description": "kg"},
            "altura":    {"type": "NUMBER", "description": "metros (1.75) ou cm (175)"},
            "idade":     {"type": "NUMBER", "description": "anos"},
            "sexo":      {"type": "STRING", "description": "m | f"},
            "atividade": {"type": "STRING", "description": "sedentario | leve | moderado | intenso"},
        },
        "required": ["calculo"],
    },
}

def _n(v: float, casas: int = 1) -> str:
    """Spoken in Portuguese: 26,1 — not 26.1."""
    return f"{v:.{casas}f}".replace(".", ",")


_FATOR = {"sedentario": 1.2, "leve": 1.375, "moderado": 1.55, "intenso": 1.725}


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    c = (p.get("calculo") or "").lower()
    try:
        peso = float(p.get("peso") or 0)
        altura = float(p.get("altura") or 0)
        altura = altura / 100 if altura > 3 else altura
        idade = float(p.get("idade") or 0)
        if c == "imc":
            imc = peso / altura ** 2
            faixa = ("abaixo do peso" if imc < 18.5 else "peso normal" if imc < 25 else
                     "sobrepeso" if imc < 30 else "obesidade")
            return f"IMC {_n(imc)} — {faixa} (estimativa; um médico avalia melhor)."
        if c == "agua":
            return f"Cerca de {_n(peso * 35 / 1000)} litros por dia (35 ml por kg)."
        if c == "calorias":
            base = 10 * peso + 6.25 * altura * 100 - 5 * idade
            base += 5 if (p.get("sexo") or "m").lower().startswith("m") else -161
            total = base * _FATOR.get((p.get("atividade") or "leve").lower(), 1.375)
            return f"Metabolismo basal ~{base:.0f} kcal; gasto diário estimado ~{total:.0f} kcal."
        if c == "fc_max":
            m = 208 - 0.7 * idade
            return f"FC máxima ~{m:.0f} bpm; zona aeróbica (60-80%): {m*.6:.0f}-{m*.8:.0f} bpm."
        return "Cálculo desconhecido."
    except Exception as e:
        return f"Faltam dados para o cálculo: {e}"
