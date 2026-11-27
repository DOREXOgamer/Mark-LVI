---
title: Unity: física e colisões
aliases: [unity fisica, rigidbody, collider, colisao unity]
tags: [unity, fisica]
category: unity
generated: _build_knowledge.py
---
# Unity: física e colisões

- Rigidbody faz o objeto obedecer à física; Collider dá a forma da colisão.
- Mova Rigidbody no FixedUpdate com rb.linearVelocity (Unity 6) ou AddForce, não pelo Transform.
- OnCollisionEnter para batidas; marque Is Trigger e use OnTriggerEnter para áreas que só detectam.
- Para um evento disparar, pelo menos um dos objetos precisa de Rigidbody.
- Raycast: Physics.Raycast(origem, direção, out RaycastHit hit, distância) para tiros, chão e mira.
- Layers e a Layer Collision Matrix (Project Settings > Physics) definem quem colide com quem.
