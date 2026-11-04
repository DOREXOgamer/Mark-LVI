---
name: ana-nova-acao
description: Cria uma nova ação da ANA em actions/ (arquivo com dict TOOL e handler). Use quando pedirem uma nova função/ferramenta para a assistente.
---

# ana-nova-acao

1. Leia um exemplo parecido em `actions/` (ex.: `actions/tasks.py` para dados, `actions/routines.py` para execução).
2. Crie `actions/<nome>.py` com: docstring explicando o que faz e por quê; função `handler(parameters=None, player=None) -> str`; dict `TOOL` com `name`, `description` (gatilhos em pt-BR), `parameters` (`type: OBJECT`), `handler` e `tier` (`core` ou `extra`).
3. Respostas pelo módulo `core.outcome`: `done` só quando verificado, `unverified(acao, motivo)` quando não dá para conferir, `failed(acao, motivo)` com causa acionável, `started` para trabalho em thread.
4. Dados persistentes via `core.storage.read_json`/`write_json` em `memory/` e adicione o arquivo ao `.gitignore`.
5. Trabalho > 2 s: rode numa thread e fale o resultado com `player.request_say`.
6. Verifique: `python -m pyflakes actions/<nome>.py` e `discover_actions(Path('actions'))` deve listar o nome.
