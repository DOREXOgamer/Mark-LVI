---
title: Unity: desempenho
aliases: [otimizar unity, fps baixo unity, profiler, lag unity]
tags: [unity, otimizacao]
category: unity
generated: _build_knowledge.py
---
# Unity: desempenho

- Meça com o Profiler (Window > Analysis > Profiler) antes de mudar algo.
- Evite alocar no Update (new, LINQ, concatenar strings) — gera coleta de lixo e travadas.
- Object pooling para tiros e inimigos em vez de Instantiate/Destroy toda hora.
- Reduza draw calls: materiais compartilhados, Static Batching, GPU Instancing, SRP Batcher.
- LOD Group e Occlusion Culling para cenas grandes; texturas comprimidas e no tamanho certo.
