# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[('config', 'config'), ('core', 'core'), ('memory', 'memory'), ('actions', 'actions'), ('dashboard', 'dashboard'), ('providers', 'providers'), ('plugins', 'plugins')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

# The folders above are copied whole, and config/ and memory/ also hold what the
# app creates on first run: your API keys, the dashboard's TLS private key, a
# linked WhatsApp session and everything the assistant remembers about you.
# Shipping the .exe would ship all of it, so it is dropped here — a fresh build
# boots to the setup screen exactly like a fresh clone.
import fnmatch
_PRIVATE = [
    'config/api_keys.json',
    'config/certs/*',
    'config/whatsapp_web/*',
    'memory/long_term.json',
    'memory/*.db',
    'memory/tasks.json',
    'memory/routines.json',
    'memory/learning.json',
    'memory/voiceprints.json',
    'memory/faces.json',
    'memory/docs_index.json',
    'memory/diary/*',
    'memory/people/*',
    'memory/security/*',
    'memory/meetings/*',
    'memory/presence.json',
    'memory/mood.json',
    'memory/shopping.json',
    'memory/finance.json',
    'memory/self_test.json',
    'memory/voice_lock_log.json',
    '*token*.json',
    '*client_secret*.json',
    '*credentials*.json',
    '*/__pycache__/*',
]
a.datas = [d for d in a.datas
           if not any(fnmatch.fnmatch(d[0].replace('\\', '/'), p) for p in _PRIVATE)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MarkLVI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['config/jarvis.ico'],
)
