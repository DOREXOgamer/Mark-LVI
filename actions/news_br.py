"""
JARVIS action — news in Brazilian Portuguese, from Brazilian sources.

web_search's news mode asks DuckDuckGo in its default region, which answers in
English from US outlets. This asks the Brazil region (br-pt) instead, so "Ana,
quais as notícias de hoje?" gets G1, Folha, UOL, Estadão — and falls back to
web_search's own news path, with the query in Portuguese, when DDG is empty.
"""

from __future__ import annotations

from core import outcome


_TOPICS = {
    "geral":       "notícias Brasil hoje",
    "brasil":      "notícias Brasil hoje",
    "mundo":       "notícias internacionais hoje",
    "economia":    "economia Brasil notícias",
    "politica":    "política Brasil notícias",
    "tecnologia":  "tecnologia notícias",
    "esportes":    "esportes notícias",
    "futebol":     "futebol brasileiro notícias",
}


def _fetch(query: str, limit: int) -> list[dict]:
    from actions.web_search import _get_ddgs
    DDGS = _get_ddgs()
    out = []
    with DDGS() as ddgs:
        for r in ddgs.news(query, region="br-pt", max_results=limit):
            out.append({"title": r.get("title", ""), "source": r.get("source", ""),
                        "snippet": r.get("body", ""), "date": r.get("date", "")})
    return [r for r in out if r["title"]]


def news_brazil(parameters=None, player=None) -> str:
    p     = parameters or {}
    topic = (p.get("topic") or "geral").strip().lower()
    topic_key = (topic.replace("í", "i").replace("ô", "o"))
    query = _TOPICS.get(topic_key, f"{topic} notícias")
    try:
        limit = max(3, min(10, int(p.get("count") or 6)))
    except (TypeError, ValueError):
        limit = 6

    try:
        items = _fetch(query, limit)
    except Exception as e:
        print(f"[NewsBR] DDG br-pt failed: {e}")
        items = []

    if not items:
        try:
            from actions.web_search import _news
            text = _news(query)
        except Exception as e:
            return outcome.failed("news_brazil", f"no news source answered: {e}")
        if text.startswith("No news found"):
            return outcome.failed("news_brazil", f"no news found for '{topic}'")
        body = text
    else:
        lines = []
        for i, r in enumerate(items, 1):
            src = f" ({r['source']})" if r["source"] else ""
            lines.append(f"{i}. {r['title']}{src}")
            if r["snippet"]:
                lines.append(f"   {r['snippet'][:160]}")
        body = "\n".join(lines)

    if player and hasattr(player, "show_content"):
        try:
            player.show_content(f"NOTÍCIAS — {topic.upper()}", body)
        except Exception:
            pass

    return outcome.untrusted("news", body) + (
        "\nSummarise the most important 3-5 headlines for the user in Brazilian "
        "Portuguese, briefly, naming the source. They are on screen too.")


TOOL = {
    "name": "news_brazil",
    "description": (
        "Latest news in Brazilian Portuguese from Brazilian outlets. Use when the "
        "user asks for news, headlines or 'o que está acontecendo' — in general or "
        "on a topic ('notícias de economia', 'notícias do Flamengo'). 'topic' is "
        "geral, brasil, mundo, economia, politica, tecnologia, esportes, futebol "
        "or any free subject. Prefer this over web_search for news."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "topic": {"type": "STRING", "description": "Topic or free subject; default 'geral'"},
            "count": {"type": "INTEGER", "description": "How many headlines, 3-10 (default 6)"},
        },
        "required": [],
    },
    "handler": news_brazil,
}
