---
name: ana-testes
description: Roda as verificações da ANA: compilação, pyflakes, carregadores e testes dos providers.
---

# ana-testes

1. `python -m py_compile main.py ui.py $(git ls-files '*.py')`
2. `python -m pyflakes main.py ui.py actions core plugins providers memory dashboard` (ignore apenas imports não usados antigos).
3. `python providers/_tests.py` — deve terminar com `0 failed`.
4. Carregadores: `discover_actions(Path('actions'))` e `discover_plugins(Path('plugins'), set())` sem rejeitados.
5. Não abra a sessão real do Gemini em testes; use sessões falsas como em `scratchpad` quando precisar de `JarvisLive`.
