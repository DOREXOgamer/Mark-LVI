---
title: RAG: IA com seus documentos
aliases: [rag, retrieval, busca em documentos]
tags: [ia, dados]
category: ia
generated: _build_knowledge.py
---
# RAG: IA com seus documentos

- Divide documentos em trechos, gera embeddings e guarda num índice.
- Na pergunta, busca os trechos parecidos e manda junto ao modelo.
- Bons trechos: 300-800 tokens com sobreposição.
- Cite a fonte de cada resposta.
