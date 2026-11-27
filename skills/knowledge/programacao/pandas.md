---
title: pandas
aliases: [pandas, pd]
tags: [python, dados]
category: programacao
generated: _build_knowledge.py
---
# pandas

- Tabelas (DataFrame) em Python.
- pd.read_csv
- read_excel; df.head(), df.info(), df.describe().
- Filtro: df[df['col'] > 5]; agrupamento: df.groupby('cat')['valor'].sum().
- Salvar: df.to_csv('saida.csv', index=False).
- Para dados enormes, considere Polars ou DuckDB.
