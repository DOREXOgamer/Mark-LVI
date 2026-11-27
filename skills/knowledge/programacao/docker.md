---
title: Docker
aliases: [docker, container, conteiner]
tags: [devops]
category: programacao
generated: _build_knowledge.py
---
# Docker

- Container empacota app e dependências.
- Dockerfile: FROM, WORKDIR, COPY, RUN, CMD.
- docker build -t app . ; docker run -p 8000:8000 app.
- Vários serviços: docker compose up -d.
- Imagens menores: base slim/alpine e build multi-stage.
