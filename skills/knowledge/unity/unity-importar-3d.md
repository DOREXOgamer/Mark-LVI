---
title: Unity: importar modelos 3D
aliases: [importar modelo unity, fbx unity, glb unity, blender para unity]
tags: [unity, 3d, blender]
category: unity
generated: _build_knowledge.py
---
# Unity: importar modelos 3D

- Formatos: FBX (padrão) ou GLB/glTF (instale o pacote glTFast).
- No Blender: aplique escala e rotação (Ctrl+A), Z para cima no Blender vira Y para cima na Unity — no export FBX use Apply Transform.
- Escala: 1 unidade Unity = 1 metro.
- Materiais: extraia em Materials > Extract Materials e troque para o shader do pipeline (URP/Lit).
- Os .glb que a ANA gera em Documentos/ANA 3D entram direto com glTFast.
