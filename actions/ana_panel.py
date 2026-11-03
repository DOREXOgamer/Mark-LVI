"""
JARVIS action — the assistant's own status panel.

"Ana, mostra seu painel": one screen with what it has learned, the functions
it created or improved, the AIs it can reach, the voice lock's refusals, the
people and faces it knows, the indexed documents and the last self-test. All
of it is read from the files the other features already keep — nothing here
records anything of its own.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from core import outcome


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE = _base_dir()
MEM = BASE / "memory"


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _section(title: str, lines: list[str]) -> str:
    return f"▸ {title}\n" + ("\n".join(f"   {l}" for l in lines) if lines else "   —")


def build() -> tuple[str, dict]:
    learning = _read(MEM / "learning.json", {})
    learned = [f"{l['topic']} ({'habilidade' if l.get('kind') == 'skill' else 'conhecimento'}, {l.get('at', '')[:10]})"
               for l in learning.get("learned", [])[-8:]][::-1]
    wishes = [w["topic"] for w in learning.get("wishes", [])[:5]]
    lessons = [c["lesson"] for c in learning.get("corrections", [])[-5:]][::-1]

    created = sorted((p for p in (BASE / "plugins").glob("*.py")
                      if not p.name.startswith("_")), key=lambda p: -p.stat().st_mtime)
    backups_dir = BASE / "backups" / "self_improve"
    improved = sorted({b.name.split("__", 2)[2] for b in backups_dir.glob("*__*__*.py")}) \
        if backups_dir.exists() else []

    try:
        from plugins.ask_ai import _AIS, _cfg, _configured
        ais = [_AIS[a][0] for a in _configured(_cfg())]
    except Exception:
        ais = ["Gemini"]

    try:
        from core import voiceprint
        vs = voiceprint.settings()
        voices = voiceprint.people()
        refusals = [f"{r['at']} — {r['tool']} {r['action']} (voz: {r['voice']})"
                    for r in voiceprint.refusals()[-5:]][::-1]
    except Exception:
        vs, voices, refusals = {"owner": "", "lock": False}, [], []

    faces = list(_read(MEM / "faces.json", {}))
    docs = _read(MEM / "docs_index.json", {})
    st = _read(MEM / "self_test.json", {})
    try:
        from core import presence
        pres = presence.settings()
    except Exception:
        pres = {}

    text = "\n\n".join([
        _section("Aprendi recentemente", learned),
        _section("Quero aprender", wishes),
        _section("Lições das suas correções", lessons),
        _section("Plugins instalados", [p.stem for p in created[:10]]),
        _section("Funções que melhorei", improved),
        _section("IAs conectadas", ais),
        _section("Trava de voz", [f"{'ligada' if vs.get('lock') else 'desligada'} — dona: {vs.get('owner') or 'nenhuma'}",
                                  f"vozes: {', '.join(voices) or 'nenhuma'}", "recusas recentes:"]
                 + (refusals or ["nenhuma"])),
        _section("Rostos conhecidos", faces),
        _section("Modo presença", [f"{'ligado' if pres.get('enabled') else 'desligado'}"
                                   + (" · vigia ativo" if pres.get("guard") else "")]),
        _section("Documentos", [f"{len(docs.get('docs', {}))} arquivos em "
                                f"{len(docs.get('folders', []))} pastas"]),
        _section("Último autoteste", [f"{st.get('at', 'nunca')} — {st.get('tested', 0)} testadas, "
                                      f"{len(st.get('failed', {}))} com falha"] if st else []),
    ])
    summary = {"learned": len(learning.get("learned", [])), "wishes": len(wishes),
               "lessons": len(learning.get("corrections", [])), "plugins": len(created),
               "improved": len(improved), "ais": ", ".join(ais),
               "voice_lock": "on" if vs.get("lock") else "off",
               "refusals": len(voiceprint.refusals()) if voices else 0,
               "self_test_failures": len(st.get("failed", {})) if st else "never run"}
    return text, summary


def ana_panel(parameters=None, player=None) -> str:
    text, summary = build()
    if player and hasattr(player, "show_content"):
        try:
            player.show_content("PAINEL DA ANA", text)
        except Exception:
            pass
    return outcome.done("ana_panel", shown_on_screen=True, **summary,
                        note="Give the user a 2-sentence spoken overview in Brazilian Portuguese.")


TOOL = {
    "name": "ana_panel",
    "description": (
        "Shows your own status panel on screen: what you learned and want to learn, "
        "lessons from corrections, plugins you created and functions you improved, "
        "connected AIs, the voice lock and its refusals, known faces, presence mode, "
        "indexed documents and the last self-test. Use for 'mostra seu painel', "
        "'o que você aprendeu?', 'como você está?' (about yourself)."
    ),
    "parameters": {"type": "OBJECT", "properties": {}},
    "handler": ana_panel,
    "tier": "extra",
}
