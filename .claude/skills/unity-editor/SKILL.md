---
name: unity-editor
description: Cria ferramentas de Editor da Unity (menus, janelas, inspectors personalizados) para automatizar tarefas no projeto.
---

# unity-editor

1. Código de editor em uma pasta `Editor/` (ou assembly só de editor); `using UnityEditor;`.
2. Menu: `[MenuItem("Ferramentas/Minha Ação")] static void Rodar()`.
3. Janela: classe que herda `EditorWindow`, aberta com `GetWindow<T>()`; UI com UI Toolkit (`CreateGUI`).
4. Mudanças em objetos: `Undo.RecordObject` antes e `EditorUtility.SetDirty` depois, para o Ctrl+Z funcionar.
5. Assets: `AssetDatabase.CreateAsset`, `AssetDatabase.SaveAssets`, `AssetDatabase.Refresh`.
6. Nunca deixe código `UnityEditor` em scripts de runtime sem `#if UNITY_EDITOR`.
