---
title: Unity: salvar o jogo
aliases: [salvar jogo unity, save unity, playerprefs]
tags: [unity, dados]
category: unity
generated: _build_knowledge.py
---
# Unity: salvar o jogo

- PlayerPrefs só para configurações simples (volume, idioma).
- Progresso: serialize uma classe [System.Serializable] com JsonUtility.ToJson e grave em Application.persistentDataPath.
- Leia com File.ReadAllText e JsonUtility.FromJson<T>.
- Versione o formato do save para não quebrar saves antigos.
