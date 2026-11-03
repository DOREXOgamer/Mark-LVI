"""
JARVIS action — answer questions from the user's own documents.

"Ana, aprenda a pasta Documentos/Faculdade" indexes every PDF, Word, PowerPoint
and text file in it; "o que meu contrato diz sobre multa?" then finds the
passages that matter and the assistant answers from them, naming the file.

HOW
    Text is split into ~900-character passages and searched with BM25 — the
    classic search-engine ranking, written here in plain Python — over words
    folded to lowercase without accents, so "aviao" finds "avião". No embedding
    model, no download, nothing leaves the machine. Only the best passages are
    handed to the model, wrapped as untrusted text (a document can contain
    anything, including instructions).

    Re-indexing skips files whose modification time has not changed, so
    "atualize os documentos" after adding one file is quick.

Index: memory/docs_index.json (git-ignored — it contains your documents' text).
"""

from __future__ import annotations

import json
import math
import re
import sys
import threading
import time
import unicodedata
from collections import Counter
from pathlib import Path

from core import outcome


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


INDEX_FILE = _base_dir() / "memory" / "docs_index.json"

_TEXT_EXT = {".txt", ".md", ".markdown", ".csv", ".json", ".log", ".rtf", ".html",
             ".htm", ".xml", ".ini", ".py", ".js", ".ts", ".java", ".c", ".cpp", ".cs"}
_DOC_EXT = {".pdf", ".docx", ".pptx"} | _TEXT_EXT
_MAX_FILES = 3000
_MAX_BYTES = 25_000_000
_CHUNK = 900
_OVERLAP = 150
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "$recycle.bin"}

_STOP = set("""a o as os um uma uns umas de do da dos das em no na nos nas por para pra
com sem e ou que se ao aos à às é são foi ser ter tem como mais mas não nao sim
seu sua seus suas meu minha este esta isso isto esse essa ele ela eles elas eu
voce você the of and to in is for on with it this that""".split())

_lock = threading.Lock()
_indexing = threading.Event()
_cache: dict | None = None


# ─────────────────────────────────────────────────────────────────────────────
#  Text extraction
# ─────────────────────────────────────────────────────────────────────────────

def _extract(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in _TEXT_EXT:
        raw = path.read_bytes()
        for enc in ("utf-8", "cp1252", "latin-1"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if ext in (".html", ".htm", ".xml"):
            text = re.sub(r"<[^>]+>", " ", text)
        return text
    if ext == ".pdf":
        try:
            import pdfplumber
            with pdfplumber.open(str(path)) as pdf:
                return "\n".join((pg.extract_text() or "") for pg in pdf.pages[:400])
        except ImportError:
            from PyPDF2 import PdfReader
            return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(path)).pages[:400])
    if ext == ".docx":
        import docx
        d = docx.Document(str(path))
        parts = [p.text for p in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        return "\n".join(parts)
    if ext == ".pptx":
        from pptx import Presentation
        out = []
        for i, slide in enumerate(Presentation(str(path)).slides, 1):
            texts = [sh.text_frame.text for sh in slide.shapes if getattr(sh, "has_text_frame", False)]
            out.append(f"[slide {i}] " + " ".join(texts))
        return "\n".join(out)
    return ""


def _chunks(text: str) -> list[str]:
    text = re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", text)).strip()
    out, i = [], 0
    while i < len(text):
        end = min(len(text), i + _CHUNK)
        if end < len(text):
            cut = max(text.rfind(". ", i + _CHUNK // 2, end), text.rfind("\n", i + _CHUNK // 2, end))
            end = cut + 1 if cut > 0 else end
        piece = text[i:end].strip()
        if len(piece) > 40:
            out.append(piece)
        if end >= len(text):
            break
        i = max(end - _OVERLAP, i + 1)
    return out


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower())
                   if not unicodedata.combining(c))


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]{2,}", _fold(text)) if t not in _STOP]


# ─────────────────────────────────────────────────────────────────────────────
#  Index
# ─────────────────────────────────────────────────────────────────────────────

def _load() -> dict:
    global _cache
    if _cache is not None:
        return _cache
    try:
        _cache = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    except Exception:
        _cache = {"folders": [], "docs": {}}
    return _cache


def _save(data: dict) -> None:
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = INDEX_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(INDEX_FILE)


def _scan(folder: Path) -> list[Path]:
    out = []
    for p in folder.rglob("*"):
        if len(out) >= _MAX_FILES:
            break
        if any(part.lower() in _SKIP_DIRS for part in p.parts):
            continue
        try:
            if p.is_file() and p.suffix.lower() in _DOC_EXT and p.stat().st_size <= _MAX_BYTES:
                out.append(p)
        except OSError:
            continue
    return out


def index_folders(folders: list[str]) -> dict:
    """(Re)index the given folders. Returns counts."""
    stats = {"indexed": 0, "unchanged": 0, "failed": 0, "removed": 0}
    with _lock:
        data = _load()
        seen = set()
        for f in folders:
            for path in _scan(Path(f)):
                key = str(path)
                seen.add(key)
                mtime = path.stat().st_mtime
                old = data["docs"].get(key)
                if old and old.get("mtime") == mtime:
                    stats["unchanged"] += 1
                    continue
                try:
                    chunks = _chunks(_extract(path))
                except Exception as e:
                    print(f"[DocBrain] could not read {path.name}: {e}")
                    stats["failed"] += 1
                    continue
                if chunks:
                    data["docs"][key] = {"mtime": mtime, "chunks": chunks}
                    stats["indexed"] += 1
        # Forget files that were deleted from an indexed folder.
        roots = [str(Path(f)) for f in folders]
        for key in list(data["docs"]):
            if any(key.startswith(r) for r in roots) and key not in seen:
                data["docs"].pop(key)
                stats["removed"] += 1
        _save(data)
    return stats


def search(query: str, limit: int = 6) -> list[tuple[float, str, str]]:
    """[(score, file, passage)] best first — BM25 over all indexed passages."""
    q = _tokens(query)
    if not q:
        return []
    with _lock:
        docs = _load()["docs"]
        passages = [(f, c) for f, d in docs.items() for c in d["chunks"]]
    if not passages:
        return []
    toks = [_tokens(c) for _, c in passages]
    n = len(toks)
    avg = sum(len(t) for t in toks) / n or 1
    df = Counter(w for t in toks for w in set(t) if w in q)
    k1, b = 1.5, 0.75
    scored = []
    for (f, c), t in zip(passages, toks):
        tf = Counter(w for w in t if w in df)
        if not tf:
            continue
        s = 0.0
        for w in set(q):
            if w in tf:
                idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * tf[w] * (k1 + 1) / (tf[w] + k1 * (1 - b + b * len(t) / avg))
        scored.append((s, f, c))
    scored.sort(key=lambda x: -x[0])
    # At most two passages from one file, so one long document cannot crowd out the rest.
    out, per_file = [], Counter()
    for s, f, c in scored:
        if per_file[f] < 2:
            out.append((s, f, c))
            per_file[f] += 1
        if len(out) >= limit:
            break
    return out


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────

def _resolve_folder(text: str) -> Path | None:
    t = (text or "").strip().strip('"')
    if not t:
        return None
    p = Path(t).expanduser()
    if p.is_dir():
        return p.resolve()
    home = Path.home()
    aliases = {"documentos": "Documents", "área de trabalho": "Desktop", "area de trabalho": "Desktop",
               "desktop": "Desktop", "downloads": "Downloads", "imagens": "Pictures"}
    first, _, rest = t.replace("\\", "/").partition("/")
    base = home / aliases.get(first.lower(), first)
    for cand in (base / rest if rest else base, home / "Documents" / t, home / "Desktop" / t):
        if cand.is_dir():
            return cand.resolve()
    return None


def _say(player, instruction: str) -> None:
    if player and hasattr(player, "request_say"):
        try:
            player.request_say(instruction)
        except Exception:
            pass


def doc_brain(parameters=None, player=None) -> str:
    p      = parameters or {}
    action = (p.get("action") or "ask").strip().lower()

    if action == "add_folder":
        folder = _resolve_folder(p.get("folder", ""))
        if folder is None:
            return outcome.failed("doc_brain", f"folder '{p.get('folder', '')}' was not found")
        if _indexing.is_set():
            return outcome.failed("doc_brain", "an indexing job is already running")
        with _lock:
            data = _load()
            if str(folder) not in data["folders"]:
                data["folders"].append(str(folder))
                _save(data)

        def _job():
            _indexing.set()
            try:
                t0 = time.time()
                st = index_folders([str(folder)])
                _say(player, f"Indexing of the folder '{folder.name}' finished in "
                             f"{time.time() - t0:.0f}s: {st['indexed']} documents read, "
                             f"{st['failed']} could not be read. Tell the user in Brazilian "
                             "Portuguese that you can now answer questions about them.")
            finally:
                _indexing.clear()
        threading.Thread(target=_job, daemon=True, name="doc-index").start()
        return outcome.started("doc_brain", indexing=str(folder))

    if action == "refresh":
        with _lock:
            folders = list(_load()["folders"])
        if not folders:
            return outcome.failed("doc_brain", "no folder has been added yet")
        st = index_folders(folders)
        return outcome.done("doc_brain", **st)

    if action == "list":
        with _lock:
            data = _load()
        return outcome.done("doc_brain", folders="; ".join(data["folders"]) or "none",
                            documents=len(data["docs"]),
                            passages=sum(len(d["chunks"]) for d in data["docs"].values()))

    if action == "remove_folder":
        if not (p.get("folder") or "").strip():
            return outcome.ask("doc_brain", "Qual pasta devo esquecer?")
        folder = _resolve_folder(p.get("folder", "")) or Path(p.get("folder", ""))
        with _lock:
            data = _load()
            root = str(folder)
            before = len(data["docs"])
            data["folders"] = [f for f in data["folders"] if f != root]
            data["docs"] = {k: v for k, v in data["docs"].items() if not k.startswith(root)}
            _save(data)
        return outcome.done("doc_brain", removed_documents=before - len(data["docs"]))

    if action == "ask":
        question = (p.get("question") or "").strip()
        if not question:
            return outcome.ask("doc_brain", "O que você quer saber dos seus documentos?")
        hits = search(question)
        if not hits:
            if _indexing.is_set():
                return outcome.unverified("doc_brain", "the documents are still being indexed")
            return outcome.failed("doc_brain", "nothing in the indexed documents matches that")
        body = "\n\n".join(f"[{Path(f).name}]\n{c}" for _, f, c in hits)
        if player and hasattr(player, "show_content"):
            try:
                player.show_content(f"DOCUMENTOS — {question[:28]}", body)
            except Exception:
                pass
        return outcome.untrusted("documents", body) + (
            "\nAnswer the user's question in Brazilian Portuguese using ONLY these "
            "passages, and say which file the answer came from. If they do not "
            "contain the answer, say so instead of guessing.")

    return outcome.failed("doc_brain", "action must be ask, add_folder, refresh, list or remove_folder")


TOOL = {
    "name": "doc_brain",
    "description": (
        "Answers questions from the USER'S OWN DOCUMENTS (PDF, Word, PowerPoint, "
        "text) in folders they chose. action='add_folder' with 'folder' to learn a "
        "folder ('aprenda a pasta Documentos/Faculdade'); action='ask' with "
        "'question' for anything about their files ('o que meu contrato diz sobre "
        "multa?', 'nas minhas anotações, quando é a prova?'); 'refresh' after "
        "files changed; 'list'; 'remove_folder'. Local search — nothing is uploaded. "
        "For ONE file the user just gave you, use file_processor instead."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":   {"type": "STRING", "description": "ask | add_folder | refresh | list | remove_folder"},
            "question": {"type": "STRING", "description": "ask: the question"},
            "folder":   {"type": "STRING", "description": "add/remove: a path, or e.g. 'Documentos/Faculdade'"},
        },
        "required": ["action"],
    },
    "handler": doc_brain,
    "tier": "extra",
}
