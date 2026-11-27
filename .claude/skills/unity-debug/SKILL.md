---
name: unity-debug
description: Depura erros e problemas de desempenho em projetos Unity a partir do Console, logs e Profiler.
---

# unity-debug

1. Leia o erro completo do Console (ou `%LOCALAPPDATA%\Unity\Editor\Editor.log` no Windows); o primeiro erro de compilação é o que importa.
2. NullReferenceException: ache o campo nulo (Inspector vazio, GetComponent sem achar, objeto destruído).
3. Colisões que não disparam: Rigidbody ausente, Is Trigger, Layer Collision Matrix.
4. Desempenho: Profiler (CPU, GC Alloc), Frame Debugger para draw calls; corrija o maior custo primeiro.
5. Build que falha: leia o log do build; erros comuns são código de editor fora de `#if UNITY_EDITOR` e plataforma sem módulo instalado.
