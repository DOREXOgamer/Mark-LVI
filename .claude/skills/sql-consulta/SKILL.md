---
name: sql-consulta
description: Escreve ou otimiza consultas SQL com segurança.
---

# sql-consulta

1. Confirme o esquema (tabelas, chaves) antes de escrever a consulta.
2. Parâmetros, nunca concatenação de texto do usuário.
3. Use `EXPLAIN` para consultas lentas e crie índices nas colunas de WHERE/JOIN.
4. Para alterações, mostre um SELECT do que será afetado antes do UPDATE/DELETE.
