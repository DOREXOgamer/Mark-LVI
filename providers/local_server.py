"""
ANA's own model server: llama.cpp, started and stopped by ANA herself.

WHY
    The local engine used to depend on another app's server. Locally Uncensored
    runs llama.cpp on 127.0.0.1:8127, protects it with an API key, and shuts it
    down after a while idle — so ANA either found nothing listening or was
    refused, and fell back to Gemini until somebody opened that app and pasted
    the key.

    The binary and the models are already on disk. This starts the same
    llama.cpp with a model ANA chooses, bound to loopback only (nothing outside
    this computer can reach it, which is why it needs no key), and stops it
    when ANA exits.

THE SETTINGS, AND WHERE EACH NUMBER CAME FROM (RTX 3050 6 GB, Vulkan)
    - Thinking OFF. Qwen3.5 with thinking took 70 s to answer "oi, tudo bem?"
      and 139 s for a two-sentence explanation (3-7 thousand hidden tokens).
      Without it: first word in 0.7 s, and the tool calls were just as right.
    - Context 16384. ANA's system prompt plus the tools is 5-10 thousand
      tokens; the server's usual 8192 left no room for the conversation.
    - One slot, so the whole context and the prompt cache belong to ANA.
      Prompt reading runs at ~300 tokens/s on this GPU — 18-23 s for the first
      sentence of a session — and the cache turns every later one into 0.4-3 s.
      engine_pipeline.warmup() pays that first cost before the user speaks.
    - Layers on the GPU: decided by the server's own --fit (default on).
"""
from __future__ import annotations

import atexit
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

PORT = 8130
HOST = "127.0.0.1"
BASE_URL = f"http://{HOST}:{PORT}/v1"
CONTEXT = 16384

_SERVER_NAMES = ("lu-llama-server.exe", "llama-server.exe", "llama-server")
_SKIP_MODEL = re.compile(r"mmproj|embed|nomic|bge-|e5-|minilm|rerank|whisper", re.I)

_lock = threading.Lock()
_proc: subprocess.Popen | None = None
_model: Path | None = None


# ── finding things ───────────────────────────────────────────────────────────
def _lu_dirs() -> list[Path]:
    out = []
    for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        root = os.environ.get(env)
        if root:
            out.append(Path(root) / "Locally Uncensored")
            out.append(Path(root) / "Programs" / "Locally Uncensored")
    return out


def find_server(override: str = "") -> Path | None:
    """The llama.cpp server binary: the one configured, Locally Uncensored's,
    or one on PATH."""
    if override and Path(override).is_file():
        return Path(override)
    for d in _lu_dirs():
        for name in _SERVER_NAMES:
            if (d / name).is_file():
                return d / name
    for name in _SERVER_NAMES:
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def model_dirs(extra: str = "") -> list[Path]:
    dirs = []
    if extra:
        dirs.append(Path(extra))
    appdata = os.environ.get("APPDATA")
    if appdata:
        dirs.append(Path(appdata) / "Locally Uncensored" / "models")
    dirs.append(Path.home() / "models")
    return [d for d in dirs if d.is_dir()]


def find_models(extra_dir: str = "") -> list[Path]:
    """Chat models (GGUF), biggest first. Vision projectors and embedding
    models are files of the same type that cannot hold a conversation."""
    seen, out = set(), []
    for d in model_dirs(extra_dir):
        for f in d.glob("*.gguf"):
            if _SKIP_MODEL.search(f.name) or f.name.lower() in seen:
                continue
            seen.add(f.name.lower())
            out.append(f)
    return sorted(out, key=lambda f: f.stat().st_size, reverse=True)


def choose_model(preferred: str = "", extra_dir: str = "", vram_mib: int = 0) -> Path | None:
    """The model named in the settings (a path, a file name or part of one),
    else the biggest chat model that FITS the graphics card, else the smallest.

    WHY "FITS" AND NOT "BIGGEST"
        Biggest-first picked a 10.1 GB Qwen 27B on a 6 GB RTX 3050 as soon as
        it was downloaded. Most of it then ran on the CPU: ~9 s per answer even
        with the prompt cached, and 42 s for the first. The 5.2 GB 9B fits and
        answers in a fraction of that. A model chosen in the settings still
        wins — this only decides when nobody chose."""
    if preferred and Path(preferred).is_file():
        return Path(preferred)
    models = find_models(extra_dir)
    want = Path(preferred).stem.lower() if preferred else ""
    if want:
        for m in models:
            if want in m.stem.lower() or m.stem.lower() in want:
                return m
    if not models:
        return None
    if vram_mib:
        fitting = [m for m in models if m.stat().st_size / 2**20 <= vram_mib]
        return fitting[0] if fitting else models[-1]
    return models[0]


def _gpu(server: Path) -> tuple[str, int]:
    """(device to pass, its memory in MiB) for the discrete GPU when there is
    one. Vulkan also lists the integrated graphics, and llama.cpp splitting a
    model across both is slower than the discrete card alone. ('', 0) when
    there is nothing to choose or it cannot be read."""
    try:
        out = subprocess.run([str(server), "--list-devices"], capture_output=True,
                             text=True, timeout=30, creationflags=_NO_WINDOW).stdout
    except Exception:
        return "", 0
    devices = re.findall(r"^\s*(\w+\d+):\s*(.+?)\s*\((\d+) MiB", out, re.M)
    discrete = [d for d in devices if re.search(r"nvidia|geforce|rtx|radeon rx|arc a", d[1], re.I)]
    pool = discrete or devices
    if not pool:
        return "", 0
    best = max(pool, key=lambda d: int(d[2]))
    # Integrated graphics alone shares system memory: its "MiB" is not a card.
    vram = int(best[2]) if discrete else 0
    return (best[0] if len(devices) >= 2 else ""), vram


def pick_device(server: Path) -> str:
    return _gpu(server)[0]


_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# Every layer on the card, context cache in 8 bits (flash attention needs to
# be on for a quantized cache). See ensure_running for the measurements.
_FULL_GPU = ["-ngl", "99", "--fit", "off", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0"]
# Room left for the context cache, the compute buffers and the desktop itself.
_VRAM_HEADROOM_MIB = 600


# ── running it ───────────────────────────────────────────────────────────────
def answering(base: str = f"http://{HOST}:{PORT}", timeout: float = 2.0) -> bool:
    try:
        import httpx
        with httpx.Client(timeout=timeout, trust_env=False) as cl:
            return cl.get(f"{base}/health").status_code == 200
    except Exception:
        return False


def running_model() -> str:
    """The model name the server reports, '' when it is not up."""
    try:
        import httpx
        with httpx.Client(timeout=3, trust_env=False) as cl:
            data = cl.get(f"{BASE_URL}/models").json().get("data") or []
        return str(data[0].get("id") or "") if data else ""
    except Exception:
        return ""


def _log_path() -> Path:
    from core.storage import MEMORY_DIR
    return Path(MEMORY_DIR) / "local_server.log"


def ensure_running(preferred_model: str = "", *, server_path: str = "",
                   models_dir: str = "", log=None, timeout: float = 120.0) -> tuple[str, str]:
    """Start ANA's server unless it is already up. Returns (base_url, model).

    Raises RuntimeError with a Portuguese reason when it cannot: no llama.cpp
    on this computer, no model, or the server exited while loading.
    """
    global _proc, _model
    say = log or (lambda _m: None)
    with _lock:
        if answering():
            return BASE_URL, running_model()
        server = find_server(server_path)
        if server is None:
            raise RuntimeError("não achei o llama.cpp (instale o Locally Uncensored ou o llama-server)")
        device, vram = _gpu(server)
        model = choose_model(preferred_model, models_dir, vram)
        if model is None:
            raise RuntimeError("nenhum modelo .gguf encontrado (baixe um no Locally Uncensored)")

        args = [str(server), "-m", str(model), "--host", HOST, "--port", str(PORT),
                "-c", str(CONTEXT), "-np", "1", "--jinja", "--no-mmproj",
                "--no-webui", "--alias", model.stem,
                "--chat-template-kwargs", json.dumps({"enable_thinking": False})]
        if device:
            args += ["--device", device]

        # The WHOLE model on the card when it fits. Measured, Qwen 9B Q4_K_M on
        # the RTX 3050 6 GB: the server's own --fit kept part of it on the CPU
        # (4.1 GB of VRAM used) and wrote 11 tok/s; every layer on the card,
        # with the context cache in 8 bits, wrote 27 tok/s in 5.3 GB. If that
        # does not load (another program holding video memory), the server's
        # own placement is tried next, so it is never worse than before.
        model_mib = model.stat().st_size / 2**20
        attempts = []
        if vram and model_mib + _VRAM_HEADROOM_MIB <= vram:
            attempts.append(("GPU inteira", args + _FULL_GPU))
        attempts.append(("", args))

        for label, cmd in attempts:
            say(f"SYS: ligando o modelo local {model.stem} "
                f"({model.stat().st_size / 2**30:.1f} GB{', ' + device if device else ''}"
                f"{', ' + label if label else ''})…")
            logf = open(_log_path(), "w", encoding="utf-8", errors="replace")
            _proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
            _model = model
            t0 = time.monotonic()
            failed = ""
            while time.monotonic() - t0 < timeout:
                if _proc.poll() is not None:
                    failed = _tail(_log_path())
                    _proc = None
                    break
                if answering():
                    say(f"SYS: modelo local pronto em {time.monotonic() - t0:.0f}s.")
                    return BASE_URL, model.stem
                time.sleep(0.5)
            else:
                stop()
                failed = f"não carregou em {timeout:.0f}s"
            if label:
                say(f"SYS: o modelo não coube inteiro na placa ({failed[:80]}) — "
                    f"tentando com parte na CPU.")
        raise RuntimeError(f"o servidor do modelo fechou ao carregar ({failed})")


def stop() -> None:
    """Stop the server this process started. One started by someone else is
    left alone."""
    global _proc
    p, _proc = _proc, None
    if p is None or p.poll() is not None:
        return
    p.terminate()
    try:
        p.wait(timeout=8)
    except Exception:
        p.kill()


atexit.register(stop)


def _tail(path: Path, n: int = 3) -> str:
    try:
        lines = [l.strip() for l in path.read_text(encoding="utf-8", errors="replace").splitlines()
                 if l.strip()]
        bad = [l for l in lines if re.search(r"error|failed|out of memory|unable", l, re.I)]
        return " | ".join((bad or lines)[-n:])[-300:]
    except Exception:
        return "sem log"


if __name__ == "__main__":
    print("server:", find_server())
    for m in find_models():
        print(f"  {m.stat().st_size / 2**30:5.1f} GB  {m.name}")
    if "--start" in sys.argv:
        print(ensure_running(log=print))
        input("Enter para parar…")
