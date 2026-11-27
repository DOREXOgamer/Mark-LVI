---
title: Blender: scripts Python
aliases: [bpy, blender python, script blender]
tags: [3d, python]
category: 3d
generated: _build_knowledge.py
---
# Blender: scripts Python

- Módulo bpy: bpy.data (dados), bpy.context (seleção), bpy.ops (operadores).
- Criar: bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,0)).
- Objeto ativo: bpy.context.active_object.
- Modificador: obj.modifiers.new('Bevel', 'BEVEL').
- Rodar sem janela: blender --background --python script.py.
