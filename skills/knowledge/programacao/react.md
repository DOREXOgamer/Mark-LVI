---
title: React
aliases: [rea, reactjs, react.js]
tags: [frontend, javascript, ui]
category: programacao
generated: _build_knowledge.py
---
# React

- Biblioteca de UI baseada em componentes; um componente é uma função que recebe props e retorna JSX.
- Estado: useState para valores locais; useReducer quando há muitas transições.
- Efeitos: useEffect para sincronizar com algo externo (rede, timers); liste as dependências e limpe no return.
- Listas precisam de key estável (id), nunca o índice se a ordem muda.
- Criar projeto: npm create vite@latest meu-app -- --template react-ts.
- Dados do servidor: TanStack Query ou o framework (Next.js). Evite estado global antes de precisar.
- Erros comuns: mutar estado direto, efeito sem dependências corretas, buscar dados em loop.
