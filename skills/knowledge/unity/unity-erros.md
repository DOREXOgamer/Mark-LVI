---
title: Unity: erros comuns
aliases: [erro unity, nullreferenceexception, bug unity]
tags: [unity, depuracao]
category: unity
generated: _build_knowledge.py
---
# Unity: erros comuns

- NullReferenceException: um campo não foi preenchido no Inspector ou o GetComponent não achou o componente.
- "The type or namespace could not be found": falta um using ou o pacote.
- Script não aparece para arrastar: nome da classe diferente do nome do arquivo, ou erro de compilação no Console.
- Colisão não dispara: falta Rigidbody, Is Trigger errado ou layers que não colidem.
- Debug.Log e breakpoints (anexe o Visual Studio/Rider) para investigar.
