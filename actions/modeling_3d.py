"""
JARVIS action — the assistant models in 3D with Blender, and gets better at it.

WHAT IT DOES
    create    "Ana, modele uma caneca" → a model writes a Blender Python script,
              Blender runs it with no window, and the result is saved as .blend
              (editable), .glb (games, web, Windows 3D viewer) and .stl (3D
              printing), plus a preview render shown on the HUD.
    refine    "deixa a alça maior" → the last (or named) model is rewritten with
              that feedback as a new version.
    practice  works through a curriculum of exercises, easiest first, one per
              call — this is how it practises on its own.
    lesson    "Ana, aprenda: sempre arredonde as bordas" → a rule kept for good.
    lessons / list / open / install
              what it has learned, what it has made, open a model in Blender,
              install Blender (behind the HUD's CONFIRM).

HOW IT LEARNS — three sources, all kept in memory/modeling3d.json:
    1. Its own errors. When Blender rejects a script, the error goes back to
       the model with the code; the fix and a one-line LESSON come back, and
       the lesson is reused in every later script.
    2. Its own eyes. The preview render is shown to a vision model that scores
       it 1-10 against the request. Below 7 it gets one rewrite with that
       critique; when the rewrite scores better, the critique becomes a lesson.
    3. The user. Feedback on refine, and explicit `lesson`s.
    The best-scoring finished scripts are kept as worked examples and the most
    similar ones are shown to the model next time.

WHY THE GENERATED SCRIPT IS CHECKED BEFORE BLENDER RUNS IT
    Blender's Python can do anything Python can. The script comes from a model,
    so before it runs it is parsed and refused unless it only imports bpy,
    bmesh, math, mathutils and a few pure modules, calls no file/OS builtins,
    and touches no part of bpy that saves, loads, exports, renders or runs
    other code. Saving, exporting and rendering are done by a fixed wrapper
    in this file, into the model's own folder. This narrows what a bad script
    can do; it is not a perfect sandbox.
"""

from __future__ import annotations

import ast
import glob
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from core import confirm, gemini, outcome
from core.storage import base_dir, read_json, write_json

STATE_FILE = base_dir() / "memory" / "modeling3d.json"
OUT_DIR    = Path.home() / "Documents" / "ANA 3D"

_TIMEOUT_S      = 240        # one Blender run
_GOOD_SCORE     = 7          # below this the vision critique triggers a rewrite
_REPAIRS        = 3          # fixes tried when Blender rejects a script
_MAX_LESSONS    = 40
_PROMPT_LESSONS = 15
_MAX_EXAMPLES   = 12

_CNW: dict = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
_lock = threading.Lock()     # the state file
_busy = threading.Lock()     # one modelling job at a time

CURRICULUM = [
    "um dado de seis faces com bordas arredondadas e os pontos afundados",
    "uma caneca de café com alça",
    "uma mesa de madeira com quatro pernas",
    "uma cadeira simples com encosto",
    "uma luminária de mesa articulada",
    "uma árvore low-poly com tronco e copa",
    "uma casa low-poly com telhado, porta e janelas",
    "uma espada estilizada com guarda e cabo",
    "um carro low-poly com quatro rodas",
    "um robô simples com cabeça, corpo, braços e pernas",
    "um personagem low-poly em pose T",
]


# ─────────────────────────────────────────────────────────────────────────────
#  State
# ─────────────────────────────────────────────────────────────────────────────

def _load() -> dict:
    d = read_json(STATE_FILE, {})
    for key, value in (("models", {}), ("lessons", []), ("examples", []),
                       ("level", 0), ("blender", "")):
        d.setdefault(key, value)
    return d


def _save(d: dict) -> None:
    write_json(STATE_FILE, d)


def _add_lesson(text: str, source: str) -> None:
    text = re.sub(r"\s+", " ", (text or "")).strip()[:240]
    if len(text) < 8 or text.lower() in ("none", "nenhuma", "n/a"):
        return
    with _lock:
        d = _load()
        hit = next((l for l in d["lessons"] if l["text"].lower() == text.lower()), None)
        if hit:
            hit["count"] = hit.get("count", 1) + 1
        else:
            d["lessons"].append({"text": text, "source": source, "count": 1,
                                 "at": time.strftime("%Y-%m-%d %H:%M")})
            d["lessons"] = d["lessons"][-_MAX_LESSONS:]
        _save(d)


def _lessons_block(d: dict) -> str:
    items = sorted(d["lessons"], key=lambda l: (-l.get("count", 1), l.get("at", "")))
    items = items[:_PROMPT_LESSONS]
    if not items:
        return ""
    return ("LESSONS YOU LEARNED IN EARLIER MODELS (apply them):\n"
            + "\n".join(f"- {l['text']}" for l in items) + "\n\n")


def _examples_block(d: dict, description: str) -> str:
    """Up to two earlier good scripts, the most similar to this request."""
    words = set(re.findall(r"\w{4,}", description.lower()))
    ranked = sorted(d["examples"],
                    key=lambda e: (-len(words & set(re.findall(r"\w{4,}", e["description"].lower()))),
                                   -e.get("score", 0)))
    out = []
    for e in ranked[:2]:
        out.append(f"EXAMPLE THAT WORKED (\"{e['description']}\", score {e.get('score', '?')}/10):\n"
                   f"```python\n{e['script'][:3500]}\n```")
    return ("\n\n".join(out) + "\n\n") if out else ""


# ─────────────────────────────────────────────────────────────────────────────
#  Blender
# ─────────────────────────────────────────────────────────────────────────────

def _find_blender() -> str:
    saved = _load().get("blender") or ""
    if saved and Path(saved).exists():
        return saved
    found = shutil.which("blender") or ""
    if not found and sys.platform == "win32":
        roots = [os.environ.get("ProgramFiles", r"C:\Program Files"),
                 os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                 os.path.expandvars(r"%LOCALAPPDATA%\Programs")]
        hits = []
        for root in roots:
            hits += glob.glob(os.path.join(root, "Blender Foundation", "Blender*", "blender.exe"))
            hits += glob.glob(os.path.join(root, "Steam", "steamapps", "common", "Blender", "blender.exe"))
        found = sorted(hits)[-1] if hits else ""      # highest version folder
    elif not found and sys.platform == "darwin":
        mac = "/Applications/Blender.app/Contents/MacOS/Blender"
        found = mac if Path(mac).exists() else ""
    if found:
        with _lock:
            d = _load()
            d["blender"] = found
            _save(d)
    return found


_version_cache: dict[str, str] = {}


def _blender_version(exe: str) -> str:
    if exe not in _version_cache:
        try:
            r = subprocess.run([exe, "--version"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=60, **_CNW)
            m = re.search(r"Blender\s+(\d+\.\d+(?:\.\d+)?)", r.stdout)
            _version_cache[exe] = m.group(1) if m else "unknown"
        except Exception:
            _version_cache[exe] = "unknown"
    return _version_cache[exe]


# The fixed part that runs inside Blender around the generated script: clears
# the scene, runs it, then frames, lights, renders, saves and exports. It is
# the only code here that saves or exports anything.
_WRAPPER = r'''
import bpy, sys, math, traceback
from mathutils import Vector

out_dir, script_path = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
src = open(script_path, encoding="utf-8").read()
try:
    exec(compile(src, "model_script.py", "exec"), {"__name__": "__main__"})
except Exception:
    # All on stdout: stdout and stderr are captured separately, so a traceback
    # on stderr would land outside these markers and reach the repair empty.
    print("ANA_SCRIPT_ERROR_BEGIN")
    traceback.print_exc(file=sys.stdout)
    print("ANA_SCRIPT_ERROR_END", flush=True)
    sys.exit(3)

scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type in {"MESH", "CURVE", "META", "SURFACE", "FONT"}]
if not meshes:
    print("ANA_SCRIPT_ERROR_BEGIN\nThe script created no visible object.\nANA_SCRIPT_ERROR_END")
    sys.exit(3)

dg = bpy.context.evaluated_depsgraph_get()
pts = [o.evaluated_get(dg).matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
centre, size = (lo + hi) / 2, max((hi - lo).length, 1e-3)
print(f"ANA_SIZE {hi.x-lo.x:.3f} {hi.y-lo.y:.3f} {hi.z-lo.z:.3f}")

if not any(o.type == "CAMERA" for o in scene.objects):
    cam = bpy.data.objects.new("ANA_Camera", bpy.data.cameras.new("ANA_Camera"))
    scene.collection.objects.link(cam)
    direction = Vector((1.0, -1.25, 0.85)).normalized()
    cam.location = centre + direction * size * 1.9
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = size * 20
    scene.camera = cam
elif scene.camera is None:
    scene.camera = next(o for o in scene.objects if o.type == "CAMERA")
if not any(o.type == "LIGHT" for o in scene.objects):
    sun = bpy.data.objects.new("ANA_Sun", bpy.data.lights.new("ANA_Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)

# Workbench colours objects by each material's viewport colour, not by the
# node tree, so a script's Principled Base Color would render grey. Copy it.
for mat in bpy.data.materials:
    try:
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        mat.diffuse_color = tuple(bsdf.inputs["Base Color"].default_value)
        mat.roughness = float(bsdf.inputs["Roughness"].default_value)
        mat.metallic = float(bsdf.inputs["Metallic"].default_value)
    except Exception:
        pass

scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y = 960, 720
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = out_dir + "/preview.png"
bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=out_dir + "/model.blend")
try:
    bpy.ops.export_scene.gltf(filepath=out_dir + "/model.glb", export_format="GLB")
except Exception as e:
    print("ANA_EXPORT_WARN glb", e)
for exporter in ("wm.stl_export", "export_mesh.stl"):
    try:
        mod, op = exporter.split(".")
        getattr(getattr(bpy.ops, mod), op)(filepath=out_dir + "/model.stl")
        break
    except Exception as e:
        print("ANA_EXPORT_WARN stl", exporter, e)
print("ANA_OK")
'''


def _run_blender(exe: str, out: Path, script: str) -> tuple[bool, str, str]:
    """(ok, error text for the model, size line)."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "model_script.py").write_text(script, encoding="utf-8")
    wrapper = out / "_ana_wrapper.py"
    wrapper.write_text(_WRAPPER, encoding="utf-8")
    try:
        r = subprocess.run(
            [exe, "--background", "--factory-startup", "--disable-autoexec",
             "--python", str(wrapper), "--", str(out), str(out / "model_script.py")],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=_TIMEOUT_S, cwd=str(out), **_CNW)
    except subprocess.TimeoutExpired:
        return False, f"Blender took more than {_TIMEOUT_S} s — the script is too heavy " \
                      "(too many subdivisions or objects).", ""
    finally:
        wrapper.unlink(missing_ok=True)
    log = (r.stdout or "") + "\n" + (r.stderr or "")
    size = next((l[9:] for l in log.splitlines() if l.startswith("ANA_SIZE ")), "")
    if "ANA_OK" in log and (out / "preview.png").exists():
        return True, "", size
    m = re.search(r"ANA_SCRIPT_ERROR_BEGIN\n(.*?)ANA_SCRIPT_ERROR_END", log, re.S)
    err = (m.group(1) if m else log[-1500:]).strip()
    return False, err[-1500:], size


# ─────────────────────────────────────────────────────────────────────────────
#  Checking the generated script
# ─────────────────────────────────────────────────────────────────────────────

_ALLOWED_IMPORTS = {"bpy", "bmesh", "math", "mathutils", "random", "colorsys",
                    "itertools", "functools"}
_BANNED_CALLS = {"open", "exec", "eval", "compile", "__import__", "getattr", "setattr",
                 "delattr", "globals", "locals", "vars", "input", "breakpoint", "exit",
                 "quit", "memoryview"}
_BANNED_ATTRS = {"filepath", "filepath_raw", "driver_namespace", "handlers", "load",
                 "save", "save_as", "libraries", "texts", "preferences", "addon_utils"}
_BANNED_PREFIXES = ("bpy.ops.wm", "bpy.ops.export", "bpy.ops.import", "bpy.ops.script",
                    "bpy.ops.preferences", "bpy.ops.render", "bpy.ops.text", "bpy.ops.file",
                    "bpy.ops.image", "bpy.ops.sound", "bpy.ops.sequencer", "bpy.ops.extensions",
                    "bpy.app", "bpy.utils", "bpy.data.texts", "bpy.data.libraries",
                    "bpy.data.images.load")


def _dotted(node: ast.AST) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ""


def check_script(source: str) -> str:
    """'' when the script may run in Blender, else why not."""
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return f"syntax error on line {e.lineno}: {e.msg}"
    parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] not in _ALLOWED_IMPORTS:
                    return f"import of '{a.name}' is not allowed"
                if a.name.split(".")[0] in ("bpy", "bmesh") and a.asname:
                    return f"'{a.name}' may not be renamed"
        elif isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            if mod not in _ALLOWED_IMPORTS or mod in ("bpy", "bmesh") or node.level:
                return f"'from {node.module} import …' is not allowed"
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in _BANNED_CALLS:
            return f"calling {node.func.id}() is not allowed"
        elif isinstance(node, ast.Name) and node.id in _BANNED_CALLS:
            return f"using {node.id} is not allowed"
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__"):
                return f"dunder attribute '{node.attr}' is not allowed"
            if node.attr in _BANNED_ATTRS:
                return f"attribute '{node.attr}' is not allowed"
            if isinstance(parents.get(node), ast.Attribute):
                continue                     # judged at the outermost attribute
            name = _dotted(node)
            if name.startswith(_BANNED_PREFIXES):
                return f"'{name}' is not allowed (saving/exporting/rendering is done for you)"
            if name in ("bpy.ops", "bpy.data", "bpy.context", "bpy.types") and \
                    not isinstance(parents.get(node), ast.Subscript):
                return f"'{name}' may not be stored on its own"
        elif isinstance(node, ast.Name) and node.id == "bpy" \
                and not isinstance(parents.get(node), ast.Attribute):
            return "'bpy' may not be used on its own"
    return ""


# ─────────────────────────────────────────────────────────────────────────────
#  The model
# ─────────────────────────────────────────────────────────────────────────────

def _code_and_lesson(reply: str) -> tuple[str, str]:
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", reply or "", re.S)
    code = (m.group(1) if m else (reply or "")).strip()
    lm = re.search(r"LESSON:\s*(.+)", reply or "")
    return code + "\n", (lm.group(1).strip() if lm else "")


def _rules(version: str) -> str:
    return (
        f"You write Python scripts for Blender {version} that build a 3D model. "
        "Rules: import only bpy, bmesh, math, mathutils, random. The scene is "
        "already empty. Build the model centred on the origin, standing on Z=0, "
        "real-world scale in metres, Z up. Give every object a clear name. Give "
        "materials a Principled BSDF Base Color so parts are distinguishable. Use "
        "modifiers (Bevel, Subdivision Surface level <=2, Mirror, Array, Solidify, "
        "Boolean) where they make the shape better, and apply smooth shading on "
        "curved parts. Prefer bmesh or primitive ops (bpy.ops.mesh.primitive_*) "
        "plus transforms. Do NOT save, export, render, add cameras or lights, read "
        "or write files, or use getattr/exec/open — that is done for you. Keep it "
        "under 250 lines and fast to run.\n\n")


def _write_script(version: str, description: str, d: dict, base_script: str = "",
                  feedback: str = "") -> tuple[str, str]:
    task = (f"Rewrite this script so the model follows the feedback.\nFEEDBACK: {feedback}\n"
            f"CURRENT SCRIPT:\n```python\n{base_script}\n```\n" if base_script else "")
    prompt = (_rules(version) + _lessons_block(d) + _examples_block(d, description)
              + f"MODEL TO BUILD: {description}\n" + task
              + "\nReply with the complete script in one ```python block. After the "
                "block, one line 'LESSON: <a general, reusable modelling rule you "
                "applied or learned here, in Portuguese>' or 'LESSON: none'.")
    return _code_and_lesson(gemini.text(prompt, tier=gemini.SMART, timeout_ms=180_000, default=""))


def _repair(version: str, description: str, script: str, error: str) -> tuple[str, str]:
    prompt = (_rules(version) + f"MODEL TO BUILD: {description}\n"
              f"This script failed in Blender {version}:\n```python\n{script}\n```\n"
              f"ERROR:\n{error}\n\nReturn the fixed complete script in one ```python "
              "block. After it, one line 'LESSON: <the Blender API mistake to avoid "
              "next time, in Portuguese>'.")
    return _code_and_lesson(gemini.text(prompt, tier=gemini.SMART, timeout_ms=180_000, default=""))


def _critique(description: str, png: bytes) -> dict:
    from google.genai import types
    r = gemini.as_json(
        [types.Part.from_bytes(data=png, mime_type="image/png"),
         "This is a render of a 3D model that was asked to be: "
         f"\"{description}\". Judge it as a 3D modelling teacher. Reply with JSON "
         "only: {\"score\": 1-10 (how well it matches the request and how good the "
         "modelling is), \"problems\": \"what is wrong or missing, concrete, in "
         "English\", \"lesson\": \"one general modelling rule that would have avoided "
         "the biggest problem, in Portuguese, or empty\"}"],
        tier=gemini.SMART, timeout_ms=60_000, default=None)
    if not isinstance(r, dict):
        return {"score": 0, "problems": "", "lesson": ""}
    try:
        r["score"] = max(1, min(10, int(r.get("score", 0))))
    except (TypeError, ValueError):
        r["score"] = 0
    return r


# ─────────────────────────────────────────────────────────────────────────────
#  A modelling job
# ─────────────────────────────────────────────────────────────────────────────

def _slug(text: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:40] or "modelo"


def _say(player, text: str) -> None:
    if player and hasattr(player, "request_say"):
        try:
            player.request_say(text)
        except Exception:
            pass


def _log(player, text: str) -> None:
    print(f"[3D] {text}")
    if player:
        try:
            player.write_log(f"SYS: {text}")
        except Exception:
            pass


def _build(exe: str, version: str, out: Path, description: str, script: str,
           lesson: str, player) -> tuple[bool, str, str, str]:
    """Check + run, with up to _REPAIRS repair rounds. (ok, script, error, size).

    Every lesson from a repair that led to a working script is kept: each one
    names a Blender API mistake that the next script will not repeat."""
    lessons: list[str] = []
    problem = ""
    for attempt in range(_REPAIRS + 1):
        problem = check_script(script)
        if not problem:
            ok, problem, size = _run_blender(exe, out, script)
            if ok:
                for l in lessons:
                    _add_lesson(l, "erro do Blender")
                return True, script, "", size
        if attempt == _REPAIRS:
            break
        last_line = problem.strip().splitlines()[-1] if problem.strip() else "sem detalhes"
        _log(player, f"3D: corrigindo o script ({last_line[:100]})")
        script, lesson = _repair(version, description, script, problem)
        if lesson:
            lessons.append(lesson)
    return False, script, problem, ""


def _job(description: str, name: str, player, base: dict | None, feedback: str,
         from_practice: bool) -> None:
    try:
        exe = _find_blender()
        version = _blender_version(exe)
        with _lock:
            d = _load()
        version_no = len(base["versions"]) + 1 if base else 1
        out = OUT_DIR / name / f"v{version_no}"
        _log(player, f"3D: modelando '{description}' (v{version_no})…")

        script, lesson = _write_script(version, description, d,
                                       base["versions"][-1]["script"] if base else "", feedback)
        if len(script) < 40:
            _say(player, "Tell the user in Brazilian Portuguese that the model did not "
                         "return a Blender script, so nothing was modelled.")
            return
        ok, script, error, size = _build(exe, version, out, description, script, lesson, player)
        if not ok:
            _say(player, "Tell the user in Brazilian Portuguese that the 3D model could "
                         f"not be built even after a fix. Blender said: {error[:300]}")
            return

        png = (out / "preview.png").read_bytes()
        crit = _critique(description, png)
        first_lesson_kept = False
        # A rule is only worth keeping from a model that came out well.
        if lesson and crit["score"] >= _GOOD_SCORE:
            _add_lesson(lesson, "modelagem")
            first_lesson_kept = True
        # The reviewer's rule names the biggest mistake it saw — worth keeping
        # whether or not the rewrite below manages to fix it.
        if 0 < crit["score"] < _GOOD_SCORE:
            _add_lesson(crit.get("lesson", ""), "autocrítica")

        # Its own eyes: one rewrite when the render is weak.
        if 0 < crit["score"] < _GOOD_SCORE and crit.get("problems"):
            _log(player, f"3D: nota {crit['score']}/10 — melhorando ({crit['problems'][:80]})")
            better_out = out.parent / f"v{version_no}_revisado"
            s2, l2 = _write_script(version, description, d, script,
                                   f"A reviewer looked at the render: {crit['problems']}")
            ok2, s2, err2, size2 = _build(exe, version, better_out, description, s2, l2, player)
            if ok2:
                crit2 = _critique(description, (better_out / "preview.png").read_bytes())
                if crit2["score"] > crit["score"]:
                    _log(player, f"3D: revisão aceita — nota {crit['score']} → {crit2['score']}")
                    shutil.rmtree(out, ignore_errors=True)
                    better_out.rename(out)
                    if l2 and not first_lesson_kept and crit2["score"] >= _GOOD_SCORE:
                        _add_lesson(l2, "modelagem")
                    script, size, crit = s2, size2, crit2
                    png = (out / "preview.png").read_bytes()
                else:
                    _log(player, f"3D: revisão descartada — nota {crit2['score']} não superou {crit['score']}")
                    shutil.rmtree(better_out, ignore_errors=True)
            else:
                _log(player, f"3D: revisão não montou ({err2[:120]})")
                shutil.rmtree(better_out, ignore_errors=True)

        with _lock:
            d = _load()
            m = d["models"].setdefault(name, {"description": description, "versions": []})
            m["versions"].append({"at": time.strftime("%Y-%m-%d %H:%M"), "script": script,
                                  "score": crit["score"], "critique": crit.get("problems", ""),
                                  "feedback": feedback, "dir": str(out)})
            if crit["score"] >= _GOOD_SCORE:
                d["examples"].append({"description": description, "script": script,
                                      "score": crit["score"]})
                d["examples"] = sorted(d["examples"], key=lambda e: -e["score"])[:_MAX_EXAMPLES]
            if from_practice and crit["score"] >= _GOOD_SCORE:
                d["level"] = d.get("level", 0) + 1
            _save(d)

        if player and hasattr(player, "show_camera_frame"):
            try:
                player.show_camera_frame(png)
            except Exception:
                pass
        dims = ""
        if size:
            x, y, z = (float(v) for v in size.split())
            dims = f" Tamanho: {x:.2f} × {y:.2f} × {z:.2f} m."
        _log(player, f"3D: '{name}' v{version_no} pronto — nota {crit['score']}/10. {out}")
        _say(player,
             f"Tell the user in Brazilian Portuguese, in two short sentences, that the 3D "
             f"model '{description}' is ready (version {version_no}, self-assessed score "
             f"{crit['score']}/10{', ' + crit['problems'][:120] if crit['score'] < _GOOD_SCORE else ''})"
             f" and saved in the folder Documentos/ANA 3D/{name}.{dims} "
             + ("It counted as a passed practice exercise. " if from_practice and crit["score"] >= _GOOD_SCORE else
                "It did not pass the practice exercise yet — say you will try it again. " if from_practice else "")
             + "Offer to refine it or open it in Blender.")
    except Exception as e:
        _say(player, f"Tell the user in Brazilian Portuguese that the 3D modelling failed: {e}")
    finally:
        _busy.release()


# ─────────────────────────────────────────────────────────────────────────────
#  Tool
# ─────────────────────────────────────────────────────────────────────────────

def _install_blender() -> str:
    if sys.platform != "win32" or not shutil.which("winget"):
        return "Instale o Blender por blender.org e peça de novo."
    r = subprocess.run(["winget", "install", "--id", "BlenderFoundation.Blender", "-e",
                        "--accept-source-agreements", "--accept-package-agreements"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=1800, **_CNW)
    with _lock:
        d = _load()
        d["blender"] = ""
        _save(d)
    if _find_blender():
        return "Blender instalado. Já posso modelar em 3D."
    return "A instalação do Blender não terminou: " + (r.stdout or r.stderr).strip()[-200:]


def _find_model(d: dict, ref: str) -> str:
    if not d["models"]:
        return ""
    ref = _slug(ref) if ref else ""
    if ref in d["models"]:
        return ref
    hits = [n for n in d["models"] if ref and (ref in n or n in ref)]
    if hits:
        return hits[0]
    if ref:
        return ""
    return max(d["models"], key=lambda n: d["models"][n]["versions"][-1]["at"])


def model_3d(parameters=None, player=None) -> str:
    p = parameters or {}
    action = (p.get("action") or "").strip().lower()
    desc = (p.get("description") or "").strip()
    name_ref = (p.get("name") or "").strip()

    with _lock:
        d = _load()

    if action == "lessons":
        if not d["lessons"]:
            return outcome.done("model_3d", lessons="nothing learned yet", level=d["level"])
        return outcome.done("model_3d", level=f"{d['level']}/{len(CURRICULUM)} practice exercises passed",
                            lessons=" | ".join(l["text"] for l in d["lessons"][-15:]))
    if action == "lesson":
        if len(desc) < 8:
            return outcome.failed("model_3d", "say the rule to remember in 'description'")
        _add_lesson(desc, "usuário")
        return outcome.done("model_3d", learned=desc)
    if action == "list":
        if not d["models"]:
            return outcome.done("model_3d", models="none yet", folder=str(OUT_DIR))
        return outcome.done("model_3d", folder=str(OUT_DIR), models="; ".join(
            f"{n}: {m['description']} (v{len(m['versions'])}, nota {m['versions'][-1]['score']}/10)"
            for n, m in d["models"].items()))

    exe = _find_blender()
    if action == "install":
        if exe:
            return outcome.done("model_3d", status="Blender is already installed", path=exe)
        if confirm.pending_title():
            return outcome.failed("model_3d", f"another confirmation is on screen: {confirm.pending_title()}")
        return confirm.request("model_3d:install", "Instalar o Blender",
                               "Baixa ~400 MB pelo winget (aceita os termos do winget e "
                               "do Blender) e instala. Pode levar alguns minutos.",
                               _install_blender)
    if not exe:
        return outcome.failed("model_3d", "Blender is not installed. Offer to install it: "
                                          "call model_3d with action='install'.")
    if action == "open":
        name = _find_model(d, name_ref)
        if not name:
            return outcome.failed("model_3d", "no model with that name")
        blend = Path(d["models"][name]["versions"][-1]["dir"]) / "model.blend"
        subprocess.Popen([exe, str(blend)], **_CNW)
        return outcome.unverified("model_3d", "Blender was started; its window was not checked",
                                  opened=str(blend))

    if action not in ("create", "refine", "practice"):
        return outcome.failed("model_3d", "action must be create | refine | practice | "
                                          "lesson | lessons | list | open | install")
    if not _busy.acquire(blocking=False):
        return outcome.failed("model_3d", "a 3D model is already being made; wait for it")

    try:
        base, feedback, practice = None, "", False
        if action == "create":
            if len(desc) < 3:
                raise ValueError("describe the model to build in 'description'")
            name = _slug(name_ref or desc)
            if name in d["models"]:
                name = f"{name}_{time.strftime('%H%M%S')}"
        elif action == "refine":
            name = _find_model(d, name_ref)
            if not name or not desc:
                raise ValueError("say which model (name) and what to change (description)")
            base, feedback = d["models"][name], desc
            desc = base["description"]
        else:
            level = d.get("level", 0)
            if level >= len(CURRICULUM):
                raise ValueError("all practice exercises are done; ask for any model with create")
            desc, practice = CURRICULUM[level], True
            name = f"pratica_{level + 1:02d}_{_slug(desc)[:24]}"
            base = d["models"].get(name)
            if base:      # retrying a failed exercise: start from what the critique said
                feedback = base["versions"][-1].get("critique") or "make it clearly better"
    except ValueError as e:
        _busy.release()
        return outcome.failed("model_3d", str(e))

    threading.Thread(target=_job, args=(desc, name, player, base, feedback, practice),
                     daemon=True, name="model-3d").start()
    return outcome.started("model_3d", model=desc,
                           note="takes 1-3 minutes; the result is announced when ready. "
                                "Tell the user briefly that you started modelling it.")


TOOL = {
    "name": "model_3d",
    "description": (
        "Models in 3D with Blender and learns from each model. action='create' with "
        "'description' ('Ana, modele uma caneca', 'crie um modelo 3D de uma casa'); "
        "'refine' with 'description' = what to change and optional 'name' ('deixa a "
        "alça maior'); 'practice' to do the next exercise of its 3D-modelling "
        "curriculum ('Ana, pratique modelagem 3D', 'vá aprendendo a modelar'); "
        "'lesson' with 'description' = a rule to always follow ('aprenda: sempre "
        "arredonde as bordas'); 'lessons' for what it has learned and its level; "
        "'list' for the models made; 'open' with 'name' to open one in Blender; "
        "'install' to install Blender when it is missing. Results are saved in "
        "Documentos/ANA 3D as .blend, .glb and .stl with a preview image."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":      {"type": "STRING", "description": "create | refine | practice | lesson | lessons | list | open | install"},
            "description": {"type": "STRING", "description": "What to model, what to change, or the rule to learn"},
            "name":        {"type": "STRING", "description": "Model name, for refine/open (optional: the latest one)"},
        },
        "required": ["action"],
    },
    "handler": model_3d,
    "tier": "extra",
}
