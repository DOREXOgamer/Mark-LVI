---
title: PowerShell
aliases: [ps, powershell, pwsh]
tags: [windows, terminal]
category: programacao
generated: _build_knowledge.py
---
# PowerShell

- Shell do Windows baseado em objetos.
- Get-ChildItem (ls), Set-Location (cd), Get-Content (cat).
- Filtro: | Where-Object { $_.Length -gt 1MB }.
- Processos: Get-Process, Stop-Process -Name app.
- Liberar scripts: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned.
