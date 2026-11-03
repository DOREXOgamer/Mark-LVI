"""
JARVIS action — personal finances by voice.

"gastei 50 no mercado", "recebi 3000 de salário", "quanto gastei esse mês?",
"quanto foi de comida em outubro?". Entries live in memory/finance.json
(git-ignored). Categories are free text but normalised to a small set so the
monthly summary groups "mercado" and "supermercado" together.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from collections import defaultdict
from datetime import date
from pathlib import Path

from core import outcome
from core.undo import push_undo


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


FINANCE_FILE = _base_dir() / "memory" / "finance.json"
_lock = threading.Lock()

_CATEGORIES = {
    "alimentação": ["mercado", "supermercado", "comida", "restaurante", "lanche", "ifood",
                    "padaria", "almoço", "jantar", "café", "feira", "açougue"],
    "transporte": ["uber", "99", "gasolina", "combustível", "ônibus", "metrô", "estacionamento",
                   "pedágio", "carro", "táxi"],
    "moradia": ["aluguel", "condomínio", "luz", "energia", "água", "gás", "internet", "iptu"],
    "saúde": ["farmácia", "remédio", "médico", "consulta", "exame", "dentista", "plano de saúde"],
    "lazer": ["cinema", "jogo", "steam", "show", "viagem", "bar", "netflix", "spotify", "streaming"],
    "compras": ["roupa", "loja", "amazon", "mercado livre", "shopee", "presente", "eletrônico"],
    "educação": ["curso", "livro", "faculdade", "escola", "mensalidade"],
    "contas": ["celular", "telefone", "cartão", "boleto", "assinatura", "seguro"],
}
_MONTHS = {"janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3, "abril": 4, "maio": 5,
           "junho": 6, "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10,
           "novembro": 11, "dezembro": 12}


def _category(text: str) -> str:
    t = (text or "").lower()
    for cat, words in _CATEGORIES.items():
        if cat in t or any(w in t for w in words):
            return cat
    return t.strip() or "outros"


def _load() -> list[dict]:
    try:
        d = json.loads(FINANCE_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, list) else []
    except Exception:
        return []


def _save(items: list[dict]) -> None:
    FINANCE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FINANCE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(FINANCE_FILE)


def _month(text: str) -> str:
    t = (text or "").strip().lower()
    today = date.today()
    if t in ("", "este mês", "esse mês", "mes atual", "atual"):
        return today.strftime("%Y-%m")
    if t in ("mês passado", "mes passado", "último mês"):
        y, m = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
        return f"{y}-{m:02d}"
    if re.fullmatch(r"\d{4}-\d{2}", t):
        return t
    for name, m in _MONTHS.items():
        if name in t:
            y = today.year if m <= today.month else today.year - 1
            return f"{y}-{m:02d}"
    return today.strftime("%Y-%m")


def _brl(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def finance(parameters=None, player=None) -> str:
    p = parameters or {}
    action = (p.get("action") or "summary").strip().lower()

    if action in ("expense", "income"):
        try:
            amount = abs(float(str(p.get("amount", "")).replace("R$", "").replace(",", ".").strip()))
        except ValueError:
            return outcome.ask("finance", "Qual foi o valor?")
        if amount == 0:
            return outcome.ask("finance", "Qual foi o valor?")
        desc = (p.get("description") or "").strip()
        cat = _category(p.get("category") or desc) if action == "expense" else "receita"
        entry = {"id": int(time.time() * 1000), "type": action, "amount": round(amount, 2),
                 "category": cat, "description": desc,
                 "date": (p.get("date") or date.today().isoformat())[:10]}
        with _lock:
            items = _load()
            items.append(entry)
            _save(items)
        eid = entry["id"]

        def _undo() -> str:
            with _lock:
                _save([i for i in _load() if i.get("id") != eid])
            return "Lançamento removido."
        push_undo(f"lançamento de {_brl(amount)}", _undo)
        month = entry["date"][:7]
        spent = sum(i["amount"] for i in items if i["type"] == "expense" and i["date"].startswith(month))
        return outcome.done("finance", registered=f"{'gasto' if action == 'expense' else 'receita'} "
                            f"{_brl(amount)} ({cat})", spent_this_month=_brl(spent))

    if action == "summary":
        month = _month(p.get("month", ""))
        with _lock:
            items = [i for i in _load() if i["date"].startswith(month)]
        by_cat: dict[str, float] = defaultdict(float)
        income = 0.0
        for i in items:
            if i["type"] == "expense":
                by_cat[i["category"]] += i["amount"]
            else:
                income += i["amount"]
        spent = sum(by_cat.values())
        filt = (p.get("category") or "").strip()
        if filt:
            c = _category(filt)
            return outcome.done("finance", month=month, category=c, spent=_brl(by_cat.get(c, 0.0)))
        lines = [f"{c}: {_brl(v)} ({v / spent * 100:.0f}%)"
                 for c, v in sorted(by_cat.items(), key=lambda x: -x[1])] if spent else []
        if player and hasattr(player, "show_content") and items:
            try:
                player.show_content(f"FINANÇAS — {month}",
                                    "\n".join(lines + ["", f"Total gasto: {_brl(spent)}",
                                                       f"Receitas: {_brl(income)}",
                                                       f"Saldo: {_brl(income - spent)}"]))
            except Exception:
                pass
        return outcome.done("finance", month=month, spent=_brl(spent), income=_brl(income),
                            balance=_brl(income - spent), by_category="; ".join(lines) or "nothing")

    if action == "recent":
        with _lock:
            items = _load()[-8:]
        return outcome.done("finance", recent="; ".join(
            f"{i['date']} {_brl(i['amount'])} {i['category']} {i['description']}".strip()
            for i in reversed(items)) or "none")

    return outcome.failed("finance", "action must be expense, income, summary or recent")


TOOL = {
    "name": "finance",
    "description": (
        "The user's personal finances. action='expense' for 'gastei 50 no mercado' "
        "(amount, description, optional category); 'income' for 'recebi 3000 de "
        "salário'; 'summary' for 'quanto gastei esse mês?' (optional month: 'outubro', "
        "'mês passado', YYYY-MM; optional category); 'recent' for the last entries. "
        "Amounts are in reais. A wrong entry can be removed with undo."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":      {"type": "STRING", "description": "expense | income | summary | recent"},
            "amount":      {"type": "NUMBER", "description": "Value in R$"},
            "description": {"type": "STRING", "description": "What it was, e.g. 'mercado'"},
            "category":    {"type": "STRING", "description": "Optional category"},
            "month":       {"type": "STRING", "description": "summary: 'outubro', 'mês passado', YYYY-MM"},
            "date":        {"type": "STRING", "description": "Optional YYYY-MM-DD (default today)"},
        },
        "required": ["action"],
    },
    "handler": finance,
}
