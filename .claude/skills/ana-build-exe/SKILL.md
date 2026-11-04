---
name: ana-build-exe
description: Gera o executável da ANA com PyInstaller usando MarkLVI.spec.
---

# ana-build-exe

1. `pip install pyinstaller` no mesmo ambiente do app.
2. `pyinstaller MarkLVI.spec --noconfirm`.
3. Em build congelado, caminhos vêm de `core.storage.base_dir()` (pasta do .exe): confira que `memory/`, `config/` e `skills/` ficam ao lado do executável.
4. Ações que dependem de git ou do Python do sistema (self_update, self_improve) não funcionam no .exe — já retornam erro explicativo.
