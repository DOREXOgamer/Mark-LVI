---
name: ana-seguranca
description: Revisa uma mudança na ANA quanto a riscos: código gerado por IA, ferramentas que controlam o PC, dados pessoais.
---

# ana-seguranca

1. Código gerado por modelo nunca roda antes de confirmação do usuário (`core.confirm`) ou sem checagem AST (veja `actions/modeling_3d.check_script`).
2. Ferramentas sensíveis passam pelo bloqueio de voz (`core/voiceprint.SENSITIVE`).
3. Conteúdo de fora (web, arquivos, mensagens) volta envolvido por `outcome.untrusted`.
4. Dados pessoais em `memory/` precisam estar no `.gitignore`.
5. Sem `shell=True`, sem `eval` de texto externo, timeouts em toda chamada de rede/processo.
