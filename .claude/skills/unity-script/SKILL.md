---
name: unity-script
description: Escreve scripts C# para Unity (MonoBehaviour, ScriptableObject) corretos e performáticos. Use para jogabilidade, personagem, inimigos, UI e sistemas de jogo.
---

# unity-script

1. Confirme a versão da Unity (`ProjectSettings/ProjectVersion.txt`) e o pipeline (URP/HDRP/Built-in) antes de escrever.
2. Uma classe por arquivo, nome do arquivo = nome da classe; `namespace` do projeto se houver.
3. Campos com `[SerializeField] private`; `[Header]`, `[Tooltip]`, `[Range]` para o Inspector; `[RequireComponent]` quando depender de outro componente.
4. Referências em `Awake` (GetComponent uma vez); nada de `Find`/`GetComponent`/alocações dentro de `Update`.
5. Física no `FixedUpdate` via Rigidbody (`linearVelocity`, `AddForce`); movimento com `Time.deltaTime`.
6. Entrada pelo Input System novo (`InputSystem.actions.FindAction`), a menos que o projeto use o antigo.
7. Dados de configuração em `ScriptableObject`; eventos com `UnityEvent` ou `event Action`.
8. Diga onde anexar o script e o que preencher no Inspector.
