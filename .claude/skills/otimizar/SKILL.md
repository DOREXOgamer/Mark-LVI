---
name: otimizar
description: Encontra e corrige gargalos de desempenho medindo antes e depois.
---

# otimizar

1. Meça primeiro (cProfile, time.perf_counter, DevTools); não otimize no escuro.
2. Ataque o maior custo: I/O repetido, loops aninhados, trabalho no caminho crítico.
3. Cache e preguiça (lazy import) só onde a medição mostrar ganho.
4. Meça de novo e relate os números.
