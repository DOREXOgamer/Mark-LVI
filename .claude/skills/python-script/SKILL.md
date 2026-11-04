---
name: python-script
description: Escreve um script Python de automação robusto (argumentos, logs, erros).
---

# python-script

1. `argparse` para entradas; `pathlib` para caminhos; `logging` em vez de prints soltos.
2. Funções pequenas com type hints; `if __name__ == "__main__": main()`.
3. Trate erros esperados com mensagem clara; deixe os inesperados aparecerem.
4. Rode o script uma vez com dados reais antes de dizer que funciona.
