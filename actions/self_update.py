"""
JARVIS action — update the assistant from its GitHub repository.

    check  fetches origin and says how many commits are new, with their titles.
    apply  puts a CONFIRM banner on the HUD; on confirm it merges origin into
           the current branch with --autostash, so the user's own local edits
           survive, and reinstalls requirements.txt when it changed.

A merge that conflicts is aborted on the spot, leaving the checkout exactly as
it was: an assistant that half-updated itself would not start again to explain
what went wrong. Secrets and personal data are git-ignored, so an update never
touches them.

Only works on a git checkout. A frozen .exe has no repository to pull into.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from core import confirm, outcome


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR = _base_dir()
_CNW: dict = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}


def _git(*args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=str(BASE_DIR), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, **_CNW,
    )


def _ready() -> str:
    """'' when an update is possible here, else why not."""
    if getattr(sys, "frozen", False):
        return "this is a compiled build; updates only work from the source folder"
    if not shutil.which("git"):
        return "git is not installed"
    if not (BASE_DIR / ".git").exists():
        return "this folder is not a git checkout"
    return ""


def _upstream() -> tuple[str, str]:
    """(remote, branch) to update from — the current branch's upstream, else origin/main."""
    r = _git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if r.returncode == 0 and "/" in r.stdout.strip():
        remote, branch = r.stdout.strip().split("/", 1)
        return remote, branch
    return "origin", "main"


def _pending() -> tuple[list[str], str]:
    """(new commit titles, error). Fetches first."""
    remote, branch = _upstream()
    f = _git("fetch", remote, branch, timeout=120)
    if f.returncode != 0:
        return [], (f.stderr.strip().splitlines() or ["git fetch failed"])[-1]
    log = _git("log", "--oneline", "--no-decorate", f"HEAD..{remote}/{branch}")
    return [l for l in log.stdout.splitlines() if l.strip()], ""


def _apply() -> str:
    remote, branch = _upstream()
    before = _git("rev-parse", "HEAD").stdout.strip()
    r = _git("pull", "--no-rebase", "--autostash", "--no-edit", remote, branch, timeout=180)
    if r.returncode != 0:
        _git("merge", "--abort")
        return ("Atualização cancelada: o código novo conflita com suas mudanças locais. "
                "Nada foi alterado. " + (r.stderr.strip().splitlines() or [""])[-1][:160])

    changed = _git("diff", "--name-only", before, "HEAD").stdout.split()
    note = f"{len(changed)} arquivos atualizados."
    if "requirements.txt" in changed:
        pip = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            cwd=str(BASE_DIR), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=900, **_CNW,
        )
        note += " Dependências reinstaladas." if pip.returncode == 0 else \
                " Falha ao reinstalar dependências — rode: pip install -r requirements.txt"
    return note + " Reinicie a ANA para usar a versão nova."


def update_assistant(parameters=None, player=None) -> str:
    action = ((parameters or {}).get("action") or "check").strip().lower()

    why = _ready()
    if why:
        return outcome.failed("update_assistant", why)

    try:
        commits, err = _pending()
    except subprocess.TimeoutExpired:
        return outcome.failed("update_assistant", "GitHub did not answer in time")
    if err:
        return outcome.failed("update_assistant", f"could not reach GitHub: {err}")
    if not commits:
        return outcome.done("update_assistant", status="already up to date")

    if action == "check":
        return outcome.done("update_assistant", new_commits=len(commits),
                            latest="; ".join(c.split(" ", 1)[-1] for c in commits[:5]))

    if confirm.pending_title():
        return outcome.failed("update_assistant",
                              f"another confirmation is already on screen: {confirm.pending_title()}")
    return confirm.request(
        "update_assistant",
        f"Atualizar a ANA ({len(commits)} novidades)",
        "Baixa do GitHub e mescla com suas mudanças locais. "
        "Se houver conflito, nada é alterado.",
        _apply,
    )


TOOL = {
    "name": "update_assistant",
    "description": (
        "Checks for or installs a new version of the assistant itself from its "
        "GitHub repository. action='check' when the user asks if there is an "
        "update ('tem atualização?'); action='apply' when they ask to update "
        "('atualize-se', 'instale a atualização'). Apply only puts a confirmation "
        "on screen — the update happens after the user confirms and needs a "
        "restart. For improving or creating a single function, use self_improve."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {"type": "STRING", "description": "check | apply"},
        },
        "required": [],
    },
    "handler": update_assistant,
    "tier": "extra",
}
