---
name: ana-novo-plugin
description: Cria um plugin drop-in da ANA em plugins/ seguindo plugins/_template.py. Use para habilidades simples e independentes.
---

# ana-novo-plugin

1. Copie `plugins/_template.py` para `plugins/<nome>.py` (sem `_` no início).
2. Preencha `PLUGIN` (name snake_case único, description com frases-gatilho, parameters OBJECT) e `run(parameters, player=None, session_memory=None) -> str`.
3. `run` nunca levanta exceção: capture e devolva uma frase em pt-BR.
4. Modelo de IA só via `core.gemini` (nunca um `genai.Client` próprio).
5. Valide: `discover_plugins(Path('plugins'), set())` deve mostrar 0 rejeitados.
