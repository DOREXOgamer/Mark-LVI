---
name: docker-app
description: Containeriza uma aplicação com Dockerfile e docker compose.
---

# docker-app

1. Imagem base slim, build multi-stage, usuário não-root.
2. Copie primeiro os arquivos de dependência para aproveitar o cache.
3. `.dockerignore` com node_modules, .venv, .git, segredos.
4. Teste: `docker build -t app . && docker run --rm -p 8000:8000 app`.
