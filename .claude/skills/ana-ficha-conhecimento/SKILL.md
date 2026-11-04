---
name: ana-ficha-conhecimento
description: Cria ou edita fichas de conhecimento em skills/knowledge que a ANA lê por apelido (ex.: rea = React).
---

# ana-ficha-conhecimento

1. Para fichas em lote edite `skills/_build_knowledge.py` e rode-o; para uma ficha avulsa crie `skills/knowledge/<categoria>/<id>.md`.
2. Formato: frontmatter com `title`, `aliases: [...]`, `tags: [...]`, `category`, depois `# Título` e tópicos curtos e corretos.
3. Inclua apelidos curtos que o usuário fala (ex.: `rea`, `js`, `k8s`).
4. Teste: `from actions.skills import find_card; find_card('rea')['title']`.
