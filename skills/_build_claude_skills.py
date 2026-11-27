"""
Builds .claude/skills/<name>/SKILL.md — skills for Claude Code working on this
repository (not for the assistant itself).

    python skills/_build_claude_skills.py
"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / ".claude" / "skills"

SKILLS = {
# ── this project ────────────────────────────────────────────────────────────
"ana-nova-acao": ("Cria uma nova ação da ANA em actions/ (arquivo com dict TOOL e handler). Use quando pedirem uma nova função/ferramenta para a assistente.", """
1. Leia um exemplo parecido em `actions/` (ex.: `actions/tasks.py` para dados, `actions/routines.py` para execução).
2. Crie `actions/<nome>.py` com: docstring explicando o que faz e por quê; função `handler(parameters=None, player=None) -> str`; dict `TOOL` com `name`, `description` (gatilhos em pt-BR), `parameters` (`type: OBJECT`), `handler` e `tier` (`core` ou `extra`).
3. Respostas pelo módulo `core.outcome`: `done` só quando verificado, `unverified(acao, motivo)` quando não dá para conferir, `failed(acao, motivo)` com causa acionável, `started` para trabalho em thread.
4. Dados persistentes via `core.storage.read_json`/`write_json` em `memory/` e adicione o arquivo ao `.gitignore`.
5. Trabalho > 2 s: rode numa thread e fale o resultado com `player.request_say`.
6. Verifique: `python -m pyflakes actions/<nome>.py` e `discover_actions(Path('actions'))` deve listar o nome.
"""),
"ana-novo-plugin": ("Cria um plugin drop-in da ANA em plugins/ seguindo plugins/_template.py. Use para habilidades simples e independentes.", """
1. Copie `plugins/_template.py` para `plugins/<nome>.py` (sem `_` no início).
2. Preencha `PLUGIN` (name snake_case único, description com frases-gatilho, parameters OBJECT) e `run(parameters, player=None, session_memory=None) -> str`.
3. `run` nunca levanta exceção: capture e devolva uma frase em pt-BR.
4. Modelo de IA só via `core.gemini` (nunca um `genai.Client` próprio).
5. Valide: `discover_plugins(Path('plugins'), set())` deve mostrar 0 rejeitados.
"""),
"ana-skill-comando": ("Adiciona skills de comando (abrir app/site, busca, configurações, atalho) à biblioteca skills/commands da ANA.", """
1. Edite as tabelas em `skills/_build_commands.py` (APPS, SITES, SEARCHES, SETTINGS, SHORTCUTS, FOLDERS, MEDIA).
2. Rode `python skills/_build_commands.py` para regenerar `skills/commands/*.json`.
3. Tipos de passo permitidos: app, close, url, uri, keys, press, volume, wait — nenhum executa shell.
4. Teste a correspondência: `from actions.skills import match; match('pesquisar no youtube lofi')`.
"""),
"ana-ficha-conhecimento": ("Cria ou edita fichas de conhecimento em skills/knowledge que a ANA lê por apelido (ex.: rea = React).", """
1. Para fichas em lote edite `skills/_build_knowledge.py` e rode-o; para uma ficha avulsa crie `skills/knowledge/<categoria>/<id>.md`.
2. Formato: frontmatter com `title`, `aliases: [...]`, `tags: [...]`, `category`, depois `# Título` e tópicos curtos e corretos.
3. Inclua apelidos curtos que o usuário fala (ex.: `rea`, `js`, `k8s`).
4. Teste: `from actions.skills import find_card; find_card('rea')['title']`.
"""),
"ana-testes": ("Roda as verificações da ANA: compilação, pyflakes, carregadores e testes dos providers.", """
1. `python -m py_compile main.py ui.py $(git ls-files '*.py')`
2. `python -m pyflakes main.py ui.py actions core plugins providers memory dashboard` (ignore apenas imports não usados antigos).
3. `python providers/_tests.py` — deve terminar com `0 failed`.
4. Carregadores: `discover_actions(Path('actions'))` e `discover_plugins(Path('plugins'), set())` sem rejeitados.
5. Não abra a sessão real do Gemini em testes; use sessões falsas como em `scratchpad` quando precisar de `JarvisLive`.
"""),
"ana-debug-audio": ("Investiga problemas de microfone, eco, palavra de ativação ou fala cortada na ANA.", """
1. Microfone/saída: `core/audio_devices.py` (configure, resolve, measure_input).
2. Eco e interrupções: `core/echo.py` (EchoGuard) e o callback de `_listen_audio` em `main.py`.
3. Palavra de ativação: `core/wake_word.py`; push-to-talk: `core/hotkey.py`.
4. Taxas: entrada 16 kHz mono int16 (`SEND_SAMPLE_RATE`), saída `RECEIVE_SAMPLE_RATE`.
5. Nunca faça I/O de disco dentro do callback de áudio — use fila + thread (veja `core/meeting.py`).
"""),
"ana-providers": ("Configura ou depura motores alternativos da ANA (LLM local, STT, TTS) em providers/.", """
1. LLM compatível com OpenAI: `providers/llm_openai.py` (PRESETS e CATALOG). Endereços locais com 127.0.0.1, não localhost.
2. Motor de pipeline: `providers/engine_pipeline.py` — só áudio, sem vídeo (screen_live é bloqueado).
3. Registro e validação: `providers/registry.py`, `providers/schema.py`.
4. Rode `python providers/_tests.py` após mudanças.
"""),
"ana-build-exe": ("Gera o executável da ANA com PyInstaller usando MarkLVI.spec.", """
1. `pip install pyinstaller` no mesmo ambiente do app.
2. `pyinstaller MarkLVI.spec --noconfirm`.
3. Em build congelado, caminhos vêm de `core.storage.base_dir()` (pasta do .exe): confira que `memory/`, `config/` e `skills/` ficam ao lado do executável.
4. Ações que dependem de git ou do Python do sistema (self_update, self_improve) não funcionam no .exe — já retornam erro explicativo.
"""),
"ana-seguranca": ("Revisa uma mudança na ANA quanto a riscos: código gerado por IA, ferramentas que controlam o PC, dados pessoais.", """
1. Código gerado por modelo nunca roda antes de confirmação do usuário (`core.confirm`) ou sem checagem AST (veja `actions/modeling_3d.check_script`).
2. Ferramentas sensíveis passam pelo bloqueio de voz (`core/voiceprint.SENSITIVE`).
3. Conteúdo de fora (web, arquivos, mensagens) volta envolvido por `outcome.untrusted`.
4. Dados pessoais em `memory/` precisam estar no `.gitignore`.
5. Sem `shell=True`, sem `eval` de texto externo, timeouts em toda chamada de rede/processo.
"""),

# ── general development ─────────────────────────────────────────────────────
"rea": ("React (atalho 'rea'): cria ou revisa componentes React com hooks, TypeScript e boas práticas.", """
1. Componentes funcionais em TypeScript; props tipadas com `type Props = {...}`.
2. Estado mínimo com `useState`; derive o resto no render. `useReducer` para muitas transições.
3. `useEffect` só para sincronizar com algo externo; dependências completas e cleanup.
4. Listas com `key` estável. Nada de mutar estado.
5. Dados do servidor: TanStack Query ou o framework; formulários: react-hook-form + zod.
6. Projeto novo: `npm create vite@latest app -- --template react-ts`.
7. Verifique com `npm run build` e os testes (Vitest + Testing Library).
"""),
"nextjs": ("Next.js App Router: rotas, Server Components, dados e deploy.", """
1. Rotas em `app/`; `page.tsx`, `layout.tsx`, `loading.tsx`, `error.tsx`.
2. Server Components por padrão; `'use client'` só onde há estado/eventos.
3. Mutação com Server Actions; APIs em `app/api/*/route.ts`.
4. Rode `npm run build` antes de concluir.
"""),
"python-script": ("Escreve um script Python de automação robusto (argumentos, logs, erros).", """
1. `argparse` para entradas; `pathlib` para caminhos; `logging` em vez de prints soltos.
2. Funções pequenas com type hints; `if __name__ == "__main__": main()`.
3. Trate erros esperados com mensagem clara; deixe os inesperados aparecerem.
4. Rode o script uma vez com dados reais antes de dizer que funciona.
"""),
"fastapi-api": ("Cria uma API com FastAPI, Pydantic e testes.", """
1. Modelos Pydantic para entrada/saída; rotas com tipos de resposta.
2. Dependências com `Depends` (banco, autenticação).
3. Testes com `fastapi.testclient.TestClient` e pytest.
4. Rodar: `uvicorn main:app --reload`; docs em /docs.
"""),
"sql-consulta": ("Escreve ou otimiza consultas SQL com segurança.", """
1. Confirme o esquema (tabelas, chaves) antes de escrever a consulta.
2. Parâmetros, nunca concatenação de texto do usuário.
3. Use `EXPLAIN` para consultas lentas e crie índices nas colunas de WHERE/JOIN.
4. Para alterações, mostre um SELECT do que será afetado antes do UPDATE/DELETE.
"""),
"git-commit-pt": ("Escreve mensagens de commit claras (assunto curto + corpo explicando o porquê).", """
1. Veja `git diff --staged` inteiro antes de escrever.
2. Assunto no imperativo, até ~70 caracteres, dizendo o que muda.
3. Corpo: por que a mudança foi feita e efeitos colaterais; listas curtas.
4. Nunca inclua segredos; confira `git status` antes do commit.
"""),
"docker-app": ("Containeriza uma aplicação com Dockerfile e docker compose.", """
1. Imagem base slim, build multi-stage, usuário não-root.
2. Copie primeiro os arquivos de dependência para aproveitar o cache.
3. `.dockerignore` com node_modules, .venv, .git, segredos.
4. Teste: `docker build -t app . && docker run --rm -p 8000:8000 app`.
"""),
"blender-script": ("Escreve scripts Python (bpy) para o Blender: modelagem, materiais, exportação.", """
1. Rode sem janela: `blender --background --python script.py`.
2. Crie com `bpy.ops.mesh.primitive_*` ou `bmesh`; nomeie objetos; escala real em metros, Z para cima.
3. Modificadores via `obj.modifiers.new(nome, TIPO)`; aplique a escala antes de Bevel/Boolean.
4. Materiais com Principled BSDF (`node_tree.nodes['Principled BSDF']`).
5. A ação `actions/modeling_3d.py` da ANA restringe imports e partes do bpy — respeite `check_script`.
"""),
"testes-pytest": ("Escreve testes com pytest que testam comportamento.", """
1. Um arquivo `tests/test_<modulo>.py`; nomes de teste que descrevem o comportamento.
2. Fixtures para preparação; `tmp_path` para arquivos; `monkeypatch` para ambiente.
3. Cubra o caminho feliz, bordas e erros.
4. Rode `pytest -q` e mostre o resultado real.
"""),
"regex": ("Cria e explica expressões regulares com casos de teste.", """
1. Escreva a regex e explique cada parte.
2. Liste exemplos que devem e que não devem casar.
3. Teste de verdade (Python `re` ou regex101) antes de entregar.
4. Prefira clareza: grupos nomeados e `re.VERBOSE` em regex longas.
"""),
"readme": ("Escreve ou melhora um README: o que é, como instalar, como usar.", """
1. Primeira linha: o que o projeto faz e para quem.
2. Instalação com comandos copiáveis; requisitos com versões.
3. Uso com exemplo mínimo que funciona.
4. Configuração, solução de problemas e licença.
"""),
"refatorar": ("Refatora código sem mudar comportamento, em passos pequenos e verificados.", """
1. Garanta testes (ou um teste rápido) antes de mexer.
2. Um tipo de mudança por vez: renomear, extrair função, remover duplicação.
3. Rode os testes depois de cada passo.
4. Não misture refatoração com mudança de funcionalidade.
"""),
"revisar-codigo": ("Revisa um diff em busca de bugs reais, riscos e simplificações.", """
1. Leia o diff inteiro e o código ao redor.
2. Priorize: corretude e segurança > desempenho > estilo.
3. Para cada achado: arquivo:linha, cenário concreto que falha, sugestão.
4. Não invente problemas; diga quando está bom.
"""),
"explicar-codigo": ("Explica um trecho de código ou arquitetura em português claro.", """
1. Comece pelo propósito em uma frase.
2. Descreva o fluxo principal na ordem em que roda.
3. Aponte as partes não óbvias e por que existem.
4. Use os nomes reais de arquivos e funções com links `arquivo:linha`.
"""),
"otimizar": ("Encontra e corrige gargalos de desempenho medindo antes e depois.", """
1. Meça primeiro (cProfile, time.perf_counter, DevTools); não otimize no escuro.
2. Ataque o maior custo: I/O repetido, loops aninhados, trabalho no caminho crítico.
3. Cache e preguiça (lazy import) só onde a medição mostrar ganho.
4. Meça de novo e relate os números.
"""),
"debug": ("Depura um erro sistematicamente até a causa raiz.", """
1. Reproduza o erro e leia o traceback inteiro.
2. Formule uma hipótese e teste a menor coisa que a confirma ou derruba.
3. Corrija a causa, não o sintoma; adicione um teste que falharia antes.
4. Confirme a correção rodando de novo.
"""),
"html-css": ("Cria páginas HTML/CSS responsivas e acessíveis.", """
1. HTML semântico (header, main, nav, section, footer) e labels em inputs.
2. Layout com flexbox/grid; unidades rem; mobile primeiro com @media.
3. Contraste suficiente e foco visível.
4. Confira em largura de celular (375 px) e desktop.
"""),
"typescript": ("Escreve TypeScript bem tipado (strict) sem any.", """
1. `strict: true`; prefira `unknown` a `any` e estreite com guardas.
2. Tipos de união discriminada para estados.
3. Valide dados externos com zod.
4. `npx tsc --noEmit` deve passar.
"""),

# ── Unity ───────────────────────────────────────────────────────────────────
"unity-script": ("Escreve scripts C# para Unity (MonoBehaviour, ScriptableObject) corretos e performáticos. Use para jogabilidade, personagem, inimigos, UI e sistemas de jogo.", """
1. Confirme a versão da Unity (`ProjectSettings/ProjectVersion.txt`) e o pipeline (URP/HDRP/Built-in) antes de escrever.
2. Uma classe por arquivo, nome do arquivo = nome da classe; `namespace` do projeto se houver.
3. Campos com `[SerializeField] private`; `[Header]`, `[Tooltip]`, `[Range]` para o Inspector; `[RequireComponent]` quando depender de outro componente.
4. Referências em `Awake` (GetComponent uma vez); nada de `Find`/`GetComponent`/alocações dentro de `Update`.
5. Física no `FixedUpdate` via Rigidbody (`linearVelocity`, `AddForce`); movimento com `Time.deltaTime`.
6. Entrada pelo Input System novo (`InputSystem.actions.FindAction`), a menos que o projeto use o antigo.
7. Dados de configuração em `ScriptableObject`; eventos com `UnityEvent` ou `event Action`.
8. Diga onde anexar o script e o que preencher no Inspector.
"""),
"unity-editor": ("Cria ferramentas de Editor da Unity (menus, janelas, inspectors personalizados) para automatizar tarefas no projeto.", """
1. Código de editor em uma pasta `Editor/` (ou assembly só de editor); `using UnityEditor;`.
2. Menu: `[MenuItem("Ferramentas/Minha Ação")] static void Rodar()`.
3. Janela: classe que herda `EditorWindow`, aberta com `GetWindow<T>()`; UI com UI Toolkit (`CreateGUI`).
4. Mudanças em objetos: `Undo.RecordObject` antes e `EditorUtility.SetDirty` depois, para o Ctrl+Z funcionar.
5. Assets: `AssetDatabase.CreateAsset`, `AssetDatabase.SaveAssets`, `AssetDatabase.Refresh`.
6. Nunca deixe código `UnityEditor` em scripts de runtime sem `#if UNITY_EDITOR`.
"""),
"unity-debug": ("Depura erros e problemas de desempenho em projetos Unity a partir do Console, logs e Profiler.", """
1. Leia o erro completo do Console (ou `%LOCALAPPDATA%\\Unity\\Editor\\Editor.log` no Windows); o primeiro erro de compilação é o que importa.
2. NullReferenceException: ache o campo nulo (Inspector vazio, GetComponent sem achar, objeto destruído).
3. Colisões que não disparam: Rigidbody ausente, Is Trigger, Layer Collision Matrix.
4. Desempenho: Profiler (CPU, GC Alloc), Frame Debugger para draw calls; corrija o maior custo primeiro.
5. Build que falha: leia o log do build; erros comuns são código de editor fora de `#if UNITY_EDITOR` e plataforma sem módulo instalado.
"""),
"unity-shader": ("Cria shaders e materiais para Unity URP (Shader Graph ou HLSL).", """
1. Prefira Shader Graph para efeitos visuais; HLSL só quando precisar de controle fino.
2. Em URP use os includes do pacote (`Core.hlsl`, `Lighting.hlsl`) e as tags `"RenderPipeline"="UniversalPipeline"`.
3. Exponha propriedades (cor, textura, intensidade) no Blackboard/Properties.
4. Teste em Play e em build; cuidado com custo de fragment shader em celulares.
"""),
}


def main() -> None:
    for name, (desc, body) in SKILLS.items():
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n{body}", encoding="utf-8")
    print(f"claude code skills: {len(SKILLS)}")


if __name__ == "__main__":
    main()
