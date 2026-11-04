---
name: blender-script
description: Escreve scripts Python (bpy) para o Blender: modelagem, materiais, exportação.
---

# blender-script

1. Rode sem janela: `blender --background --python script.py`.
2. Crie com `bpy.ops.mesh.primitive_*` ou `bmesh`; nomeie objetos; escala real em metros, Z para cima.
3. Modificadores via `obj.modifiers.new(nome, TIPO)`; aplique a escala antes de Bevel/Boolean.
4. Materiais com Principled BSDF (`node_tree.nodes['Principled BSDF']`).
5. A ação `actions/modeling_3d.py` da ANA restringe imports e partes do bpy — respeite `check_script`.
