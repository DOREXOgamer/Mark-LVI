---
name: rea
description: React (atalho 'rea'): cria ou revisa componentes React com hooks, TypeScript e boas práticas.
---

# rea

1. Componentes funcionais em TypeScript; props tipadas com `type Props = {...}`.
2. Estado mínimo com `useState`; derive o resto no render. `useReducer` para muitas transições.
3. `useEffect` só para sincronizar com algo externo; dependências completas e cleanup.
4. Listas com `key` estável. Nada de mutar estado.
5. Dados do servidor: TanStack Query ou o framework; formulários: react-hook-form + zod.
6. Projeto novo: `npm create vite@latest app -- --template react-ts`.
7. Verifique com `npm run build` e os testes (Vitest + Testing Library).
