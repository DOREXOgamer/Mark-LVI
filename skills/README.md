# Skills da ANA

Mais de 1.200 habilidades, em quatro formas:

| Pasta | O que é | Quem usa | Como gerar |
|---|---|---|---|
| `skills/commands/*.json` | **Comandos** prontos: abrir/fechar apps, abrir sites, pesquisar em sites, páginas das Configurações do Windows, atalhos de teclado, pastas, mídia e volume | ANA, pela ferramenta `skills` (`actions/skills.py`) | `python skills/_build_commands.py` |
| `skills/knowledge/<categoria>/*.md` | **Fichas de conhecimento** com apelidos (`rea` → React, `k8s` → Kubernetes) | ANA, `skills` com `action='read'` | `python skills/_build_knowledge.py` (ou crie um `.md` à mão) |
| `plugins/*.py` | **Plugins Python**: calculadora, conversor de unidades, senhas, sorteios, datas, texto, hashes, saúde, finanças, cronômetro, fusos, cores | ANA, uma ferramenta por plugin | escreva a partir de `plugins/_template.py` |
| `.claude/skills/*/SKILL.md` | **Skills do Claude Code** para trabalhar neste projeto (`ana-nova-acao`, `rea`, `debug`…) | Claude Code | `python skills/_build_claude_skills.py` |

## Exemplos de voz

- "Ana, pesquisar no youtube lofi para estudar"
- "Ana, configurações de bluetooth"
- "Ana, abra o site do Kabum"
- "Ana, nova aba" / "Ana, print da tela"
- "Ana, abrir pasta downloads"
- "Ana, o que você sabe de rea?" → lê a ficha de React

## Por que uma ferramenta só

Mil ferramentas na lista do modelo deixariam cada conversa lenta e cara. Os
comandos e fichas são **dados**: a ferramenta `skills` recebe a frase do
usuário, acha a melhor skill e a executa — ou busca e lê a ficha. Nenhum tipo
de passo roda comando de shell; o máximo que uma skill faz é abrir uma página,
um app, uma tela de configuração ou apertar teclas.

## Formato de um comando

```json
{"id": "search.youtube", "name": "YouTube", "category": "search",
 "triggers": ["pesquisar no youtube {q}"],
 "steps": [{"kind": "url", "value": "https://www.youtube.com/results?search_query={q}"}]}
```

Tipos de passo: `app`, `close`, `url`, `uri` (`ms-settings:`/`shell:`), `keys`, `press`, `volume`, `wait`.
`{q}` no gatilho captura o resto da frase. Depois de editar à mão, peça "Ana, recarregue as skills".
