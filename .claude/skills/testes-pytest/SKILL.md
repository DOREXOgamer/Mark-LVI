---
name: testes-pytest
description: Escreve testes com pytest que testam comportamento.
---

# testes-pytest

1. Um arquivo `tests/test_<modulo>.py`; nomes de teste que descrevem o comportamento.
2. Fixtures para preparação; `tmp_path` para arquivos; `monkeypatch` para ambiente.
3. Cubra o caminho feliz, bordas e erros.
4. Rode `pytest -q` e mostre o resultado real.
