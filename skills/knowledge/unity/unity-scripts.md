---
title: Unity: scripts em C#
aliases: [unity c#, script unity, monobehaviour, unity script]
tags: [unity, c#, programacao]
category: unity
generated: _build_knowledge.py
---
# Unity: scripts em C#

- Script de comportamento herda MonoBehaviour; o nome da classe deve ser igual ao do arquivo.
- Ciclo: Awake (referências) → OnEnable → Start (inicialização) → Update (todo frame) → FixedUpdate (física) → LateUpdate (câmera).
- Exponha campos no Inspector com [SerializeField] private em vez de public.
- Pegue componentes uma vez em Awake com GetComponent<T>() e guarde; evite Find e GetComponent dentro do Update.
- Movimento independente de FPS: multiplique por Time.deltaTime.
- Corrotinas: IEnumerator com yield return new WaitForSeconds(1f), iniciadas com StartCoroutine.
