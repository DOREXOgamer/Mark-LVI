"""
providers/tool_router.py — every tool reachable by a local model, at a FIXED cost.

THE PROBLEM
    A local model gets a tool budget (providers/llm_openai.py: 14 tools,
    12 000 chars) because all 64 declarations are ~49 000 chars — ~12 000
    tokens, more than a 7-9B model can carry. A fixed budgeted subset left 51
    tools unreachable (WhatsApp, YouTube, 3D, routines, tasks, finance, every
    plugin).

WHAT WAS TRIED FIRST, AND WHY IT IS GONE
    Choosing the tools per request. Measured on the local llama.cpp server
    (cache_n / prompt_n from its timings), it threw away the prompt cache on
    every turn: the tool list is part of the prompt prefix, so a different
    list meant re-reading the whole system prompt — 5 600 tokens, 48 s per
    request against 9 s with a fixed list. Five times slower for the same
    answers.

WHAT THIS DOES
    The tool list never changes during a session, so the server's cache keeps
    working. It holds the core tools plus ONE bridge tool, `usar_ferramenta`,
    whose description is a one-line catalog of all the other tools. The model
    calls the bridge with a tool name and its arguments; the engine turns that
    into the real call before main.py sees it, so nothing else changes. A
    model unsure of the arguments calls with the name only and gets the tool's
    parameters back, then calls again.
"""

from __future__ import annotations

import json
import re
from typing import Any, Sequence

from . import schema
from .base import FunctionCall

BRIDGE_NAME = "usar_ferramenta"

# Kept as their own tools (when present): what almost any request needs.
ALWAYS = ("skills", "open_app", "computer_control", "computer_settings",
          "web_search", "save_memory", "recall_memory")


def _name(decl: Any) -> str:
    return (decl.get("name", "") if isinstance(decl, dict) else getattr(decl, "name", "")) or ""


def _desc(decl: Any) -> str:
    return (decl.get("description", "") if isinstance(decl, dict)
            else getattr(decl, "description", "")) or ""


def _params(decl: Any) -> dict:
    p = decl.get("parameters") if isinstance(decl, dict) else getattr(decl, "parameters", None)
    if p is None:
        return {}
    if not isinstance(p, dict):
        try:
            p = p.model_dump(exclude_none=True)          # a google.genai Schema
        except Exception:
            return {}
    return p


def _summary(decl: Any, limit: int = 70) -> str:
    """The first sentence of a description, short enough for one catalog line."""
    text = re.sub(r"\s+", " ", _desc(decl)).strip()
    first = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0]
    return (first[:limit - 1] + "…") if len(first) > limit else first


class ToolBridge:
    """The fixed tool list for a session, and the translation of bridge calls."""

    def __init__(self, decls: Sequence[Any], max_tools: int | None, max_chars: int | None,
                 always: Sequence[str] = ALWAYS):
        self.all = {_name(d): d for d in decls if _name(d)}
        core_order = tuple(always) + tuple(n for n in schema.CORE_TOOLS if n not in always)

        # One line per ability WITH its argument names ("fusos_horarios(cidade,
        # horario?)"). Measured with Qwen 9B: given names and summaries only, it
        # called the bridge without arguments 6 times out of 7 and needed a
        # second round (~7 s) just to learn them.
        def signature(d) -> str:
            p = _params(d)
            req = set(p.get("required", []) or [])
            args = [a if a in req else a + "?" for a in (p.get("properties") or {})]
            return f"{_name(d)}({', '.join(args)})"

        def catalog_for(excluded: set[str]) -> str:
            return "; ".join(f"{signature(d)}: {_summary(d)}" for n, d in self.all.items()
                             if n not in excluded)

        # The core gets the model's whole budget; the catalog comes ON TOP. It
        # is one fixed block, read once per session and then served from the
        # prompt cache, so its cost is a slightly slower first answer — while
        # taking it out of the core's share pushed out tools as basic as memory.
        max_tools = max_tools or len(decls)
        max_chars = max_chars or 10 ** 9
        core = schema.budget(list(decls), max_tools=max(1, max_tools - 1),
                             max_chars=max_chars, core_names=core_order)
        self.fixed_names = [_name(d) for d in core]
        catalog = catalog_for(set(self.fixed_names))
        self.bridge = {
            "name": BRIDGE_NAME,
            "description": (
                "Runs any of your OTHER abilities — the ones below, which are not "
                "listed as tools of their own. Put the ability's name in 'nome' and "
                "its arguments as a JSON text in 'argumentos', e.g. nome=\"fusos_horarios\", "
                "argumentos=\"{\\\"cidade\\\": \\\"Tóquio\\\"}\" (a '?' marks an optional "
                "argument). Only if an argument's meaning is unclear, call with 'nome' "
                "alone to get its details. Never say you did something (noted, sent, "
                "saved) without calling the ability that does it. Abilities: " + catalog),
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "nome": {"type": "STRING", "description": "Ability name from the list"},
                    # A JSON TEXT, not an object: an object with no declared
                    # properties becomes, in llama.cpp's tool grammar, an object
                    # that may only be {} — measured, the model could never pass
                    # an argument and every call needed a second round.
                    "argumentos": {"type": "STRING",
                                   "description": "The ability's arguments as a JSON object, "
                                                  "e.g. {\"cidade\": \"Tóquio\"}"},
                },
                "required": ["nome"],
            },
        }
        self.declarations = list(core) + [self.bridge]

    # ── translating calls ───────────────────────────────────────────────────
    def resolve(self, calls: Sequence[FunctionCall]) -> tuple[list[FunctionCall], list[tuple[FunctionCall, str]], dict]:
        """(calls to run, calls answered here with a text, {real call id: bridge call}).

        A bridge call becomes the real call it names. One that names nothing
        known, or leaves out a required argument, is answered here with what
        the model needs to try again — it never reaches main.py half-formed."""
        run, answered, originals = [], [], {}
        for c in calls:
            if c.name != BRIDGE_NAME:
                run.append(c)
                continue
            args = c.args or {}
            target = str(args.get("nome") or args.get("name") or "").strip()
            inner = args.get("argumentos", args.get("args", {}))
            if isinstance(inner, str):
                try:
                    inner = json.loads(inner) if inner.strip() else {}
                except Exception:
                    inner = {}
            inner = inner if isinstance(inner, dict) else {}
            if not inner:
                # Small models often flatten it: {"nome": "x", "cidade": "Tóquio"}.
                inner = {k: v for k, v in args.items()
                         if k not in ("nome", "name", "argumentos", "args")}
            decl = self.all.get(target)
            if decl is None or target == BRIDGE_NAME:
                close = [n for n in self.all if target and (target.lower() in n or n in target.lower())]
                answered.append((c, f"Unknown ability '{target}'. "
                                    + (f"Did you mean: {', '.join(close[:5])}? " if close else "")
                                    + "Use a name from the usar_ferramenta list."))
                continue
            params = _params(decl)
            missing = [r for r in params.get("required", []) or [] if r not in inner]
            if missing:
                answered.append((c, (f"Parameters of {target} — {_desc(decl)[:400]}\n"
                                     f"{json.dumps(params.get('properties', {}), ensure_ascii=False)[:1500]}\n"
                                     f"Required: {', '.join(params.get('required', []) or []) or 'none'}. "
                                     f"Call usar_ferramenta again with nome='{target}' and these as "
                                     f"argumentos.")))
                continue
            real = FunctionCall(id=c.id, name=target, args=inner)
            originals[c.id] = c
            run.append(real)
        return run, answered, originals
