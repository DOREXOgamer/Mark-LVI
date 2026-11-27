---
title: Segurança web
aliases: [owasp, seguranca web, xss, sql injection]
tags: [seguranca, web]
category: programacao
generated: _build_knowledge.py
---
# Segurança web

- Valide e escape toda entrada (XSS, SQL injection).
- Senhas com bcrypt/argon2, nunca em texto puro.
- HTTPS sempre; cookies HttpOnly, Secure, SameSite.
- Segredos em variáveis de ambiente, fora do repositório.
- Dependências atualizadas.
