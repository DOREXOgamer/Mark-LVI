---
name: ana-skill-comando
description: Adiciona skills de comando (abrir app/site, busca, configurações, atalho) à biblioteca skills/commands da ANA.
---

# ana-skill-comando

1. Edite as tabelas em `skills/_build_commands.py` (APPS, SITES, SEARCHES, SETTINGS, SHORTCUTS, FOLDERS, MEDIA).
2. Rode `python skills/_build_commands.py` para regenerar `skills/commands/*.json`.
3. Tipos de passo permitidos: app, close, url, uri, keys, press, volume, wait — nenhum executa shell.
4. Teste a correspondência: `from actions.skills import match; match('pesquisar no youtube lofi')`.
