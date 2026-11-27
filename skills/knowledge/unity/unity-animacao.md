---
title: Unity: animação
aliases: [animacao unity, animator, mecanim]
tags: [unity, animacao]
category: unity
generated: _build_knowledge.py
---
# Unity: animação

- Animator Controller é a máquina de estados (Idle, Walk, Run, Jump).
- Transições usam parâmetros: animator.SetFloat("Speed", v); animator.SetTrigger("Jump").
- Desmarque Has Exit Time em transições que devem responder na hora.
- Blend Tree mistura Walk/Run pela velocidade.
- Personagens humanoides: Rig = Humanoid permite reaproveitar animações do Mixamo.
