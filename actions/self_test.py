"""
JARVIS action — the assistant tests its own functions.

Every file in actions/ and plugins/ is imported in a SEPARATE process and its
declaration is checked (name, description, OBJECT parameters, a callable
handler / run). A file that fails to load is a function the assistant has
silently lost — the loader skips it and says so only in the console.

    run       test now ("Ana, faça um autoteste")
    last      the previous result

main.py calls maybe_run_in_background() at startup: it tests when the last
run is a week old OR the code changed since (a new git commit — an update, or
self_improve applying a change), and speaks up only when something broke,
offering to repair it with self_improve.

Results: memory/self_test.json.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

from core import outcome


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR = _base_dir()
RESULT_FILE = BASE_DIR / "memory" / "self_test.json"
_WEEK = 7 * 24 * 3600
_running = threading.Lock()

_CHECK = r"""
import importlib.util, json, sys, inspect, traceback
sys.path.insert(0, sys.argv[1])
out = {}
for path in sys.argv[2:]:
    name = path.replace("\\", "/").rsplit("/", 2)[-2] + "/" + path.replace("\\", "/").rsplit("/", 1)[-1]
    try:
        spec = importlib.util.spec_from_file_location("_st_" + str(abs(hash(path))), path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        meta = getattr(mod, "TOOL", None) or getattr(mod, "PLUGIN", None)
        if meta is None:
            out[name] = "skip"
            continue
        assert isinstance(meta.get("name"), str) and meta["name"], "no name"
        assert (meta.get("description") or "").strip(), "no description"
        assert (meta.get("parameters") or {"type": "OBJECT"}).get("type") == "OBJECT", "parameters.type is not OBJECT"
        fn = meta.get("handler") or getattr(mod, "run", None)
        assert callable(fn), "no handler/run"
        assert "parameters" in inspect.signature(fn).parameters, "handler does not take 'parameters'"
        out[name] = "ok"
    except Exception as e:
        out[name] = f"{type(e).__name__}: {e}"[:240]
print("RESULT" + json.dumps(out))
"""


def _files() -> list[Path]:
    out = []
    for folder in ("actions", "plugins"):
        out += sorted(p for p in (BASE_DIR / folder).glob("*.py") if not p.name.startswith("_"))
    return out


def _git_head() -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(BASE_DIR),
                           capture_output=True, text=True, timeout=10)
        return r.stdout.strip()
    except Exception:
        return ""


def _code_stamp() -> str:
    """Changes whenever any function file changes — commit or not."""
    newest = max((p.stat().st_mtime for p in _files()), default=0)
    return f"{_git_head()}:{int(newest)}"


def run_tests() -> dict:
    if getattr(sys, "frozen", False):
        return {"at": time.strftime("%Y-%m-%d %H:%M"), "results": {}, "failed": {},
                "note": "self-test needs the source folder"}
    r = subprocess.run([sys.executable, "-c", _CHECK, str(BASE_DIR), *map(str, _files())],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=300, cwd=str(BASE_DIR))
    line = next((l for l in r.stdout.splitlines() if l.startswith("RESULT")), "")
    results = json.loads(line[6:]) if line else {"(test runner)": (r.stderr or "no output")[-300:]}
    failed = {k: v for k, v in results.items() if v not in ("ok", "skip")}
    data = {"at": time.strftime("%Y-%m-%d %H:%M"), "ts": time.time(), "stamp": _code_stamp(),
            "tested": sum(1 for v in results.values() if v != "skip"),
            "failed": failed, "results": results}
    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULT_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def last() -> dict:
    try:
        return json.loads(RESULT_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _report(data: dict, player, quiet_if_ok: bool) -> None:
    if not data.get("failed"):
        if not quiet_if_ok and player and hasattr(player, "request_say"):
            player.request_say(f"Self-test finished: all {data.get('tested', 0)} functions load "
                               "correctly. Tell the user briefly in Brazilian Portuguese.")
        return
    broken = "; ".join(f"{k}: {v}" for k, v in data["failed"].items())
    if player and hasattr(player, "show_content"):
        try:
            player.show_content("AUTOTESTE — FALHAS", "\n".join(
                f"✗ {k}\n   {v}" for k, v in data["failed"].items()))
        except Exception:
            pass
    if player and hasattr(player, "request_say"):
        player.request_say(
            f"Your self-test found {len(data['failed'])} broken function(s): {broken[:600]}. "
            "Tell the user in Brazilian Portuguese which ones broke, in plain words, and "
            "offer to repair them with self_improve (action improve).")


def maybe_run_in_background(player) -> None:
    prev = last()
    due = (not prev or time.time() - prev.get("ts", 0) > _WEEK
           or prev.get("stamp") != _code_stamp())
    if not due or not _running.acquire(blocking=False):
        return

    def _job():
        try:
            time.sleep(45)     # let startup and the greeting finish first
            _report(run_tests(), player, quiet_if_ok=True)
        except Exception as e:
            print(f"[SelfTest] ⚠️ {e}")
        finally:
            _running.release()
    threading.Thread(target=_job, daemon=True, name="self-test").start()


def self_test(parameters=None, player=None) -> str:
    action = ((parameters or {}).get("action") or "run").strip().lower()
    if action == "last":
        d = last()
        if not d:
            return outcome.done("self_test", last_run="never")
        return outcome.done("self_test", last_run=d["at"], tested=d.get("tested", 0),
                            failed="; ".join(f"{k}: {v}" for k, v in d.get("failed", {}).items()) or "none")
    if not _running.acquire(blocking=False):
        return outcome.failed("self_test", "a self-test is already running")

    def _job():
        try:
            _report(run_tests(), player, quiet_if_ok=False)
        except Exception as e:
            if player and hasattr(player, "request_say"):
                player.request_say(f"Tell the user the self-test could not run: {e}")
        finally:
            _running.release()
    threading.Thread(target=_job, daemon=True, name="self-test").start()
    return outcome.started("self_test", functions=len(_files()))


TOOL = {
    "name": "self_test",
    "description": (
        "Tests that every one of your own functions (actions and plugins) still "
        "loads correctly. action='run' for 'faça um autoteste', 'verifique suas "
        "funções'; 'last' for the previous result. It also runs by itself weekly "
        "and after updates. Broken ones can be repaired with self_improve."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {"action": {"type": "STRING", "description": "run | last"}},
        "required": [],
    },
    "handler": self_test,
    "tier": "extra",
}
