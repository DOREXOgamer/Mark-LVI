---
title: Unity: personagem em terceira/primeira pessoa
aliases: [controle de personagem, character controller, fps unity, player unity]
tags: [unity, jogabilidade]
category: unity
generated: _build_knowledge.py
---
# Unity: personagem em terceira/primeira pessoa

- CharacterController é o jeito simples de andar sem empurrões da física: controller.Move(direção * velocidade * Time.deltaTime).
- Gravidade manual: acumule velocidade.y -= 9.81f * Time.deltaTime e aplique no Move.
- Chão: controller.isGrounded antes de permitir pulo.
- Câmera: pacote Cinemachine (CinemachineCamera + Orbital Follow) para terceira pessoa sem escrever código de câmera.
- Os Starter Assets da Unity trazem personagens prontos em primeira e terceira pessoa.
