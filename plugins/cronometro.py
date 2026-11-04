"""Cronômetro de voz: iniciar, ver, marcar volta, parar."""

import time

PLUGIN = {
    "name": "cronometro",
    "description": (
        "Cronômetro: 'inicie o cronômetro', 'quanto tempo passou', 'marque uma "
        "volta', 'pare o cronômetro', 'zere'. Para contagem regressiva ou alarme "
        "use reminder."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "acao": {"type": "STRING", "description": "iniciar | ver | volta | parar | zerar"},
        },
        "required": ["acao"],
    },
}

_state = {"start": 0.0, "acc": 0.0, "running": False, "laps": []}


def _elapsed() -> float:
    return _state["acc"] + (time.monotonic() - _state["start"] if _state["running"] else 0)


def _fmt(s: float) -> str:
    h, rem = divmod(int(s), 3600)
    m, sec = divmod(rem, 60)
    dec = int((s - int(s)) * 10)
    return (f"{h}h {m:02d}min {sec:02d},{dec}s" if h else f"{m}min {sec:02d},{dec}s")


def run(parameters: dict, player=None, session_memory=None) -> str:
    a = ((parameters or {}).get("acao") or "ver").lower()
    if a == "iniciar":
        if _state["running"]:
            return f"Já está rodando: {_fmt(_elapsed())}."
        _state.update(start=time.monotonic(), running=True)
        return "Cronômetro iniciado." if not _state["acc"] else f"Retomado em {_fmt(_state['acc'])}."
    if a == "volta":
        if not _state["running"]:
            return "O cronômetro não está rodando."
        _state["laps"].append(_elapsed())
        return f"Volta {len(_state['laps'])}: {_fmt(_state['laps'][-1])}."
    if a == "parar":
        if _state["running"]:
            _state.update(acc=_elapsed(), running=False)
        return f"Parado em {_fmt(_state['acc'])}."
    if a == "zerar":
        _state.update(start=0.0, acc=0.0, running=False, laps=[])
        return "Cronômetro zerado."
    if not _state["running"] and not _state["acc"]:
        return "O cronômetro não foi iniciado."
    return f"{_fmt(_elapsed())}{' (parado)' if not _state['running'] else ''}."
