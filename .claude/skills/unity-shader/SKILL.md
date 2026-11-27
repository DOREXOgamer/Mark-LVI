---
name: unity-shader
description: Cria shaders e materiais para Unity URP (Shader Graph ou HLSL).
---

# unity-shader

1. Prefira Shader Graph para efeitos visuais; HLSL só quando precisar de controle fino.
2. Em URP use os includes do pacote (`Core.hlsl`, `Lighting.hlsl`) e as tags `"RenderPipeline"="UniversalPipeline"`.
3. Exponha propriedades (cor, textura, intensidade) no Blackboard/Properties.
4. Teste em Play e em build; cuidado com custo de fragment shader em celulares.
