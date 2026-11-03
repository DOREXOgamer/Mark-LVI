"""
JARVIS action — the assistant writes and improves its own skills.

WHAT IT DOES
    create   "aprenda a fazer X" → a model writes a new plugin in plugins/, it
             is checked WITHOUT running it (parses, valid PLUGIN + run) and
             shown on the HUD. Only after the user presses CONFIRM is it
             imported in a separate process and installed; it goes live on
             the next launch.
    improve  "melhore a função Y porque Z" → the model rewrites one file in
             actions/ or plugins/. The diff is shown, the same checks run, and
             nothing is written until CONFIRM. The old file is kept in
             backups/self_improve/ and the change is pushed onto undo.
    backups  lists what can be restored.
    restore  puts the newest backup of a file back.

WHY EVERY CHANGE GOES THROUGH THE CONFIRM GATE
    Code the model wrote runs with the user's permissions on the next launch.
    A file the user never saw is not something to start executing, so the
    model can propose but only a button the user presses can apply — the same
    rule core/confirm.py enforces for shutdown.

WHAT IT WILL NOT TOUCH
    core/, main.py, ui.py, providers/, dashboard/, its own gates
    (self_improve.py, self_update.py, self_test.py) and the biometric and
    camera functions (voice_id.py, face_id.py, presence_mode.py). Rewriting
    the gate that guards a change is exactly the change this must never make
    on its own.

WHY IT ANSWERS BEFORE IT HAS FINISHED
    Writing a file takes the model 20–90 seconds. Holding the tool open that
    long stalls the conversation, so the work runs on a thread and the result
    is spoken through player.request_say when it is ready.
"""

from __future__ import annotations

import ast
import difflib
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from core import confirm, gemini, outcome
from core.undo import push_undo


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR    = _base_dir()
PLUGINS_DIR = BASE_DIR / "plugins"
ACTIONS_DIR = BASE_DIR / "actions"
BACKUP_DIR  = BASE_DIR / "backups" / "self_improve"

_NAME_RE  = re.compile(r"^[a-z_][a-z0-9_]{0,63}$")
# Files a model-written change may never touch: the gates themselves (this
# file, the updater, the self-test) and everything biometric or watching —
# rewriting one of those could switch off the voice lock or the camera's
# limits without anyone noticing.
_PROTECTED = {"self_improve.py", "self_update.py", "self_test.py", "__init__.py",
              "_template.py", "voice_id.py", "face_id.py", "presence_mode.py"}
_MAX_SOURCE = 80_000          # bytes — a bigger file than this is rewritten badly

# Patterns a generated file may not contain. The confirm gate is the real
# protection; this only stops the obvious mistakes before the user has to read
# them.
_FORBIDDEN = [
    (r"shell\s*=\s*True",               "shell=True"),
    (r"\bos\.system\s*\(",              "os.system"),
    (r"(?<![\w.])eval\s*\(",            "eval()"),
    (r"(?<![\w.])exec\s*\(",            "exec()"),
    (r"__import__\s*\(",                "__import__"),
    (r"shutil\.rmtree\s*\(",            "shutil.rmtree"),
    (r"api_keys\.json",                 "reading api_keys.json directly"),
    (r"genai\.Client\s*\(",             "its own genai.Client (use core.gemini)"),
]

_busy = threading.Lock()


# ─────────────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _say(player, instruction: str) -> None:
    if player and hasattr(player, "request_say"):
        try:
            player.request_say(instruction)
        except Exception:
            pass


def _log(player, message: str) -> None:
    if player:
        try:
            player.write_log(f"SYS: {message}")
        except Exception:
            pass
    print(f"[SelfImprove] {message}")


def _show(player, title: str, text: str) -> None:
    if player and hasattr(player, "show_content"):
        try:
            player.show_content(title, text)
        except Exception:
            pass


def _strip_fences(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip() + "\n"


def _static_check(source: str, kind: str, expected_name: str = "",
                  original: str = "") -> str:
    """'' when the source is acceptable, otherwise the reason it is not.

    `original` is the file being improved: a pattern it already contained is
    the existing code's business, so only patterns the rewrite INTRODUCES are
    refused."""
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return f"syntax error on line {e.lineno}: {e.msg}"

    for pattern, label in _FORBIDDEN:
        if re.search(pattern, source) and not re.search(pattern, original):
            return f"it uses {label}, which self-written code is not allowed to"

    names = {n.targets[0].id for n in tree.body
             if isinstance(n, ast.Assign) and len(n.targets) == 1
             and isinstance(n.targets[0], ast.Name)}
    funcs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}

    if kind == "plugin":
        if "PLUGIN" not in names:
            return "it has no module-level PLUGIN dict"
        if "run" not in funcs:
            return "it has no run() function"
    else:
        if "TOOL" not in names:
            return "it has no module-level TOOL dict"

    if expected_name and f'"{expected_name}"' not in source \
            and f"'{expected_name}'" not in source:
        return f"the tool name '{expected_name}' changed or disappeared"
    return ""


_LOAD_CHECK = r"""
import importlib.util, sys
sys.path.insert(0, sys.argv[1])
spec = importlib.util.spec_from_file_location("_selfcheck", sys.argv[2])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
meta = getattr(mod, "PLUGIN", None) or getattr(mod, "TOOL", None)
assert isinstance(meta, dict), "no PLUGIN/TOOL dict"
assert meta.get("name") and meta.get("description"), "name/description missing"
assert (meta.get("parameters") or {"type": "OBJECT"}).get("type") == "OBJECT", "parameters.type must be OBJECT"
print("OK", meta["name"])
"""


def _meta_check(source: str) -> str:
    """Check the PLUGIN/TOOL dict WITHOUT running anything. '' when it is fine.

    This is what runs before the user has confirmed: the file is only parsed,
    never imported, because importing executes its module-level code — and
    code the user has not seen and approved must not run at all, not even in
    a "disposable" process, which still has the user's full permissions."""
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return f"syntax error on line {e.lineno}: {e.msg}"
    meta = None
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 \
                and isinstance(n.targets[0], ast.Name) \
                and n.targets[0].id in ("PLUGIN", "TOOL"):
            meta = n.value
    if not isinstance(meta, ast.Dict):
        return "PLUGIN/TOOL must be a literal dict"
    fields = {k.value: v for k, v in zip(meta.keys, meta.values)
              if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    if "name" not in fields or "description" not in fields:
        return "name/description missing"
    try:
        name = ast.literal_eval(fields["name"])
    except Exception:
        return "the name must be a plain string"
    if not isinstance(name, str) or not name:
        return "the name must be a plain string"
    if "parameters" in fields:
        try:
            params = ast.literal_eval(fields["parameters"])
        except Exception:
            params = None          # built from variables — the post-confirm import checks it
        if isinstance(params, dict) and params.get("type") != "OBJECT":
            return "parameters.type must be OBJECT"
    return ""


def _load_check(path: Path) -> str:
    """Import the file in a SEPARATE process. '' on success, else the error.

    Called ONLY after the user pressed CONFIRM (see _install / _apply), since
    importing runs the module-level code. A separate process so a broken
    import cannot take the running assistant down. Skipped in a frozen build,
    where sys.executable is the app."""
    if getattr(sys, "frozen", False):
        return ""
    try:
        r = subprocess.run(
            [sys.executable, "-c", _LOAD_CHECK, str(BASE_DIR), str(path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, cwd=str(BASE_DIR),
        )
    except subprocess.TimeoutExpired:
        return "importing it took more than 60 seconds"
    if r.returncode != 0 or "OK" not in r.stdout:
        tail = (r.stderr or r.stdout).strip().splitlines()[-3:]
        return " / ".join(tail)[:300] or f"exit code {r.returncode}"
    return ""


def _ask_model(prompt: str) -> str:
    return gemini.text(prompt, tier=gemini.SMART, timeout_ms=180_000, default="")


def _resolve_target(target: str) -> Path | None:
    """A file in actions/ or plugins/ named by the user, or None."""
    stem = Path(str(target).strip().lower()).stem.replace(" ", "_").replace("-", "_")
    if not stem:
        return None
    for folder in (PLUGINS_DIR, ACTIONS_DIR):
        p = folder / f"{stem}.py"
        if p.exists() and p.name not in _PROTECTED:
            return p
    # Fall back to the tool name declared inside a file.
    for folder in (PLUGINS_DIR, ACTIONS_DIR):
        for p in folder.glob("*.py"):
            if p.name in _PROTECTED:
                continue
            try:
                if re.search(rf"""["']name["']\s*:\s*["']{re.escape(stem)}["']""",
                             p.read_text(encoding="utf-8")):
                    return p
            except Exception:
                continue
    return None


def _declared_name(source: str) -> str:
    m = re.search(r"""["']name["']\s*:\s*["']([a-zA-Z_][a-zA-Z0-9_]*)["']""", source)
    return m.group(1) if m else ""


def _backup(path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    dest = BACKUP_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}__{path.parent.name}__{path.name}"
    shutil.copy2(path, dest)
    return dest


# ─────────────────────────────────────────────────────────────────────────────
#  create — a brand-new plugin
# ─────────────────────────────────────────────────────────────────────────────

def _create_worker(request: str, name: str, player) -> None:
    try:
        template = (PLUGINS_DIR / "_template.py").read_text(encoding="utf-8")
        existing = sorted(p.stem for p in PLUGINS_DIR.glob("*.py")
                          if not p.name.startswith("_"))
        prompt = (
            "You write plugins for a Python voice assistant. Follow the template "
            "below EXACTLY: a module-level PLUGIN dict (name, description, "
            "parameters with type OBJECT) and a run(parameters, player=None, "
            "session_memory=None) -> str that never raises and returns a short "
            "sentence to be spoken in Brazilian Portuguese.\n"
            "Rules: standard library or packages from the template's notes only; "
            "import optional packages inside try/except; to call a model use "
            "core.gemini as the template shows; no shell=True, os.system, eval, "
            "exec, __import__ or shutil.rmtree; never read config/api_keys.json; "
            "no network calls at import time; Windows is the main OS.\n"
            f"Plugin name (PLUGIN['name']): {name}\n"
            f"Names already taken: {', '.join(existing) or 'none'}\n"
            f"What the user wants it to do: {request}\n\n"
            "Reply with ONLY the complete Python file in one ```python block.\n\n"
            f"TEMPLATE:\n```python\n{template}\n```"
        )
        _log(player, f"Escrevendo o plugin '{name}'…")
        source = _strip_fences(_ask_model(prompt))
        if len(source) < 80:
            _say(player, "Tell the user in Brazilian Portuguese that the model did "
                         "not return any code, so the new skill was not created.")
            return

        problem = _static_check(source, "plugin", name)
        drafts = PLUGINS_DIR / "_drafts"
        drafts.mkdir(parents=True, exist_ok=True)
        draft = drafts / f"{name}.py"
        draft.write_text(source, encoding="utf-8")
        if not problem:
            problem = _meta_check(source)
        if problem:
            # One repair round: hand the error back and ask again.
            _log(player, f"Primeira versão falhou ({problem}); corrigindo…")
            source = _strip_fences(_ask_model(
                f"{prompt}\n\nYour previous file failed this check: {problem}\n"
                f"Previous file:\n```python\n{source}\n```\nReturn the fixed file."))
            draft.write_text(source, encoding="utf-8")
            problem = _static_check(source, "plugin", name) or _meta_check(source)
        if problem:
            _say(player, "Tell the user in Brazilian Portuguese that the new skill "
                         f"'{name}' was written but failed its check ({problem}), so "
                         f"it was NOT installed. The draft is in plugins/_drafts.")
            return

        _show(player, f"NOVO PLUGIN — {name}", source)
        target = PLUGINS_DIR / f"{name}.py"

        def _install() -> str:
            # The user has seen and approved the code: only now may it run.
            problem = _load_check(draft)
            if problem:
                return (f"O plugin {name} não carregou ({problem}); NÃO foi instalado. "
                        "O rascunho ficou em plugins/_drafts.")
            shutil.move(str(draft), str(target))
            push_undo(f"criação do plugin {name}",
                      lambda: (target.unlink(missing_ok=True),
                               f"Plugin {name} removido.")[1])
            return f"Plugin {name} instalado — ativo no próximo início."

        msg = confirm.request(
            f"self_improve:create:{name}",
            f"Instalar o plugin '{name}'",
            f"{len(source.splitlines())} linhas, código no painel. "
            "Fica ativo ao reiniciar a ANA.",
            _install,
        )
        _say(player, "The new skill is ready and passed its static checks. " + msg)
    except Exception as e:
        _say(player, f"Tell the user in Brazilian Portuguese that creating the skill failed: {e}")
    finally:
        _busy.release()


# ─────────────────────────────────────────────────────────────────────────────
#  improve — rewrite an existing action or plugin
# ─────────────────────────────────────────────────────────────────────────────

def _improve_worker(path: Path, request: str, player) -> None:
    try:
        old = path.read_text(encoding="utf-8")
        kind = "plugin" if path.parent == PLUGINS_DIR else "action"
        name = _declared_name(old)
        prompt = (
            f"Below is one {kind} file of a Python voice assistant. Improve it as "
            f"the user asks, and change NOTHING else: keep the {'PLUGIN' if kind == 'plugin' else 'TOOL'} "
            f"dict, its name '{name}', the handler signature and every existing "
            "behaviour the request does not mention. Keep the file's style and "
            "comments. No shell=True, os.system, eval, exec, __import__ or "
            "shutil.rmtree; never read config/api_keys.json; model calls only "
            "through core.gemini.\n"
            f"What the user wants improved: {request}\n\n"
            "Reply with ONLY the complete new file in one ```python block.\n\n"
            f"FILE {path.parent.name}/{path.name}:\n```python\n{old}\n```"
        )
        _log(player, f"Reescrevendo {path.parent.name}/{path.name}…")
        new = _strip_fences(_ask_model(prompt))
        if len(new) < len(old) * 0.4:
            _say(player, "Tell the user in Brazilian Portuguese that the model returned "
                         "a much shorter file than the original, which usually means it "
                         "cut code out, so the change was discarded.")
            return
        if new.strip() == old.strip():
            _say(player, "Tell the user in Brazilian Portuguese that the model found "
                         "nothing to change in that function.")
            return

        problem = _static_check(new, kind, name, original=old)
        if not problem:
            problem = _meta_check(new)
        if problem:
            _say(player, "Tell the user in Brazilian Portuguese that the improved "
                         f"version failed its check ({problem}), so the original "
                         "was kept untouched.")
            return

        diff = "".join(difflib.unified_diff(
            old.splitlines(keepends=True), new.splitlines(keepends=True),
            f"antes/{path.name}", f"depois/{path.name}", n=2))
        changed = sum(1 for l in diff.splitlines()
                      if l[:1] in "+-" and not l.startswith(("+++", "---")))
        _show(player, f"MELHORIA — {path.name}", diff)

        def _apply() -> str:
            # Approved by the user — now the new version may be imported.
            trial = BACKUP_DIR / "_trial" / path.name
            trial.parent.mkdir(parents=True, exist_ok=True)
            trial.write_text(new, encoding="utf-8")
            try:
                problem = _load_check(trial)
            finally:
                trial.unlink(missing_ok=True)
            if problem:
                return (f"A nova versão de {path.name} não carregou ({problem}); "
                        "o original foi mantido.")
            backup = _backup(path)
            path.write_text(new, encoding="utf-8")

            def _undo() -> str:
                shutil.copy2(backup, path)
                return f"{path.name} restaurado."
            push_undo(f"melhoria em {path.name}", _undo)
            return f"{path.name} atualizado (backup em {backup.name}). Vale ao reiniciar."

        msg = confirm.request(
            f"self_improve:improve:{path.name}",
            f"Aplicar melhoria em {path.name}",
            f"{changed} linhas mudam, diff no painel. Backup automático; "
            "vale ao reiniciar a ANA.",
            _apply,
        )
        _say(player, "The improvement is ready and passed its static checks. " + msg)
    except Exception as e:
        _say(player, f"Tell the user in Brazilian Portuguese that improving the function failed: {e}")
    finally:
        _busy.release()


# ─────────────────────────────────────────────────────────────────────────────
#  backups / restore
# ─────────────────────────────────────────────────────────────────────────────

def _backups() -> list[Path]:
    if not BACKUP_DIR.exists():
        return []
    return sorted((p for p in BACKUP_DIR.glob("*__*__*.py")), reverse=True)


def _restore(target: str) -> str:
    stem = Path(str(target).strip().lower()).stem.replace(" ", "_")
    for b in _backups():
        _, folder, filename = b.name.split("__", 2)
        if Path(filename).stem == stem:
            dest = BASE_DIR / folder / filename
            if dest.exists():
                current = _backup(dest)
                push_undo(f"restauração de {filename}",
                          lambda: (shutil.copy2(current, dest), f"{filename} de volta.")[1])
            shutil.copy2(b, dest)
            return outcome.done("self_improve", file=f"{folder}/{filename}",
                                restored_from=b.name, note="takes effect on restart")
    return outcome.failed("self_improve", f"no backup of '{target}' exists")


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────

def self_improve(parameters=None, player=None) -> str:
    p       = parameters or {}
    action  = (p.get("action") or "").strip().lower()
    request = (p.get("request") or "").strip()
    target  = (p.get("target") or "").strip()

    if action == "backups":
        items = _backups()
        if not items:
            return outcome.done("self_improve", backups="none")
        return outcome.done("self_improve", backups=", ".join(
            f"{b.name.split('__', 2)[2]} ({b.name[:15]})" for b in items[:10]))

    if action == "restore":
        if not target:
            return outcome.ask("self_improve", "Qual função devo restaurar?")
        return _restore(target)

    if action not in ("create", "improve"):
        return outcome.failed("self_improve", "action must be create, improve, backups or restore")
    if not request:
        return outcome.ask("self_improve", "O que exatamente a função deve fazer ou melhorar?")
    if confirm.pending_title():
        return outcome.failed("self_improve",
                              f"another confirmation is already on screen: {confirm.pending_title()}")
    if not _busy.acquire(blocking=False):
        return outcome.failed("self_improve", "a previous self-improvement is still being written")

    try:
        if action == "create":
            name = re.sub(r"[^a-z0-9_]", "_", (target or "").lower()).strip("_")[:40]
            if not name or not _NAME_RE.match(name):
                name = re.sub(r"[^a-z0-9_]", "_",
                              gemini.text("Give a short snake_case English Python "
                                          f"identifier (max 3 words) for a tool that: {request}. "
                                          "Reply with the identifier only.",
                                          default="new_skill").lower()).strip("_")[:40] or "new_skill"
            if (PLUGINS_DIR / f"{name}.py").exists() or (ACTIONS_DIR / f"{name}.py").exists():
                name = f"{name}_2"
            threading.Thread(target=_create_worker, args=(request, name, player),
                             daemon=True, name="self-improve-create").start()
            return outcome.started("self_improve", creating_plugin=name,
                                   note="takes up to two minutes; result arrives by itself")

        path = _resolve_target(target)
        if path is None:
            _busy.release()
            return outcome.failed(
                "self_improve",
                f"no editable function named '{target}' in actions/ or plugins/ "
                "(core files and the self-update tools are protected)")
        if path.stat().st_size > _MAX_SOURCE:
            _busy.release()
            return outcome.failed("self_improve",
                                  f"{path.name} is too large to rewrite safely in one go")
        threading.Thread(target=_improve_worker, args=(path, request, player),
                         daemon=True, name="self-improve-improve").start()
        return outcome.started("self_improve", improving=f"{path.parent.name}/{path.name}",
                               note="takes up to two minutes; result arrives by itself")
    except Exception as e:
        if _busy.locked():
            _busy.release()
        return outcome.failed("self_improve", str(e))


TOOL = {
    "name": "self_improve",
    "description": (
        "Lets the assistant write NEW skills for itself or IMPROVE an existing one. "
        "action='create' when the user asks you to learn / add / create a new "
        "ability ('aprenda a…', 'crie uma função que…'): put what it must do in "
        "'request' and optionally a snake_case name in 'target'. "
        "action='improve' when the user says one of your functions works badly or "
        "should do more ('melhore o open_app', 'a busca está lenta'): 'target' is "
        "the function/tool name, 'request' what to change. "
        "action='backups' lists previous versions; action='restore' with 'target' "
        "puts the last backup back. "
        "Create/improve answer at once and finish in the background; the change is "
        "only applied after the user presses CONFIRM on screen and takes effect "
        "on restart — never say it is installed before that."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":  {"type": "STRING", "description": "create | improve | backups | restore"},
            "request": {"type": "STRING", "description": "What the new skill must do, or what to improve"},
            "target":  {"type": "STRING", "description": "Tool/file name to improve or restore, or the new plugin's name"},
        },
        "required": ["action"],
    },
    "handler": self_improve,
    "tier": "extra",
}
