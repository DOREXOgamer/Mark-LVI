"""Sorteios: dados, moeda, número aleatório, escolher de uma lista, embaralhar, times."""

import random
import re

PLUGIN = {
    "name": "sorteio",
    "description": (
        "Sorteia de verdade: 'jogue um dado', 'role 2d20', 'cara ou coroa', 'número "
        "de 1 a 100', 'escolha entre pizza, sushi e hambúrguer', 'embaralhe', "
        "'divida em 2 times: ...'. Nunca invente o resultado — chame esta ferramenta."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "tipo":   {"type": "STRING", "description": "dado | moeda | numero | escolher | embaralhar | times"},
            "dados":  {"type": "STRING", "description": "Para dado: notação como 1d6, 2d20. Padrão 1d6."},
            "minimo": {"type": "NUMBER", "description": "Para numero. Padrão 1."},
            "maximo": {"type": "NUMBER", "description": "Para numero. Padrão 100."},
            "itens":  {"type": "STRING", "description": "Itens separados por vírgula (escolher, embaralhar, times)"},
            "grupos": {"type": "NUMBER", "description": "Quantos times. Padrão 2."},
        },
        "required": ["tipo"],
    },
}

_rng = random.SystemRandom()


def run(parameters: dict, player=None, session_memory=None) -> str:
    p = parameters or {}
    tipo = (p.get("tipo") or "").lower()
    itens = [i.strip() for i in re.split(r",|;| e ", p.get("itens") or "") if i.strip()]
    try:
        if tipo == "dado":
            m = re.fullmatch(r"(\d*)d(\d+)", (p.get("dados") or "1d6").lower().replace(" ", ""))
            n, faces = (int(m.group(1) or 1), int(m.group(2))) if m else (1, 6)
            n, faces = max(1, min(n, 50)), max(2, min(faces, 1000))
            rolls = [_rng.randint(1, faces) for _ in range(n)]
            return f"{n}d{faces}: {', '.join(map(str, rolls))}" + (f" (total {sum(rolls)})" if n > 1 else "")
        if tipo == "moeda":
            return _rng.choice(["Cara", "Coroa"])
        if tipo == "numero":
            lo, hi = int(p.get("minimo") or 1), int(p.get("maximo") or 100)
            lo, hi = min(lo, hi), max(lo, hi)
            return f"Número sorteado entre {lo} e {hi}: {_rng.randint(lo, hi)}"
        if tipo == "escolher":
            if len(itens) < 2:
                return "Diga pelo menos duas opções."
            return f"Escolhido: {_rng.choice(itens)}"
        if tipo == "embaralhar":
            _rng.shuffle(itens)
            return "Ordem: " + ", ".join(itens)
        if tipo == "times":
            g = max(2, int(p.get("grupos") or 2))
            _rng.shuffle(itens)
            teams = [itens[i::g] for i in range(g)]
            return " | ".join(f"Time {i + 1}: {', '.join(t)}" for i, t in enumerate(teams))
        return "Tipo de sorteio desconhecido."
    except Exception as e:
        return f"Não consegui sortear: {e}"
