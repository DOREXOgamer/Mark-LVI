---
title: Unity: controles (Input System)
aliases: [input system, controles unity, teclado unity, unity input]
tags: [unity, controles]
category: unity
generated: _build_knowledge.py
---
# Unity: controles (Input System)

- Use o Input System novo (pacote padrão no Unity 6).
- Crie um Input Actions asset com ações (Move, Jump) e ligações para teclado e controle.
- Leia no código: InputAction move = InputSystem.actions.FindAction("Move"); Vector2 v = move.ReadValue<Vector2>();
- Pulo: jump.WasPressedThisFrame().
- O componente Player Input chama métodos como OnMove(InputValue v) automaticamente.
