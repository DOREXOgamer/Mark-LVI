"""
Builds skills/knowledge/<category>/<id>.md from the CARDS below.

    python skills/_build_knowledge.py

A card: id | title | aliases (comma) | tags (comma) | body lines separated by
" / ". actions/skills.py finds a card by its id, title or any alias — "rea"
finds React — and the model reads it before explaining or doing the task.
Hand-written .md files dropped into skills/knowledge/ work the same way.
"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parent / "knowledge"

CARDS = {
"programacao": """
react | React | rea, reactjs, react.js | frontend, javascript, ui | Biblioteca de UI baseada em componentes; um componente é uma função que recebe props e retorna JSX. / Estado: useState para valores locais; useReducer quando há muitas transições. / Efeitos: useEffect para sincronizar com algo externo (rede, timers); liste as dependências e limpe no return. / Listas precisam de key estável (id), nunca o índice se a ordem muda. / Criar projeto: npm create vite@latest meu-app -- --template react-ts. / Dados do servidor: TanStack Query ou o framework (Next.js). Evite estado global antes de precisar. / Erros comuns: mutar estado direto, efeito sem dependências corretas, buscar dados em loop.
nextjs | Next.js | next, nextjs, next.js | react, fullstack, ssr | Framework React com rotas por pastas em app/. / Server Components por padrão; 'use client' só onde há estado ou eventos. / Busca de dados direto no componente de servidor com fetch e cache. / Rotas de API em app/api/<nome>/route.ts. / Criar: npx create-next-app@latest. Deploy natural na Vercel.
vue | Vue.js | vue, vuejs, vue3 | frontend, javascript | Framework progressivo com Single File Components (.vue). / Composition API: ref() e reactive() para estado, computed() para derivados, watch() para efeitos. / Diretivas: v-if, v-for (com :key), v-model, @click. / Criar: npm create vue@latest. Estado global: Pinia. Rotas: Vue Router.
angular | Angular | ang, angular | frontend, typescript | Framework completo em TypeScript do Google. / Componentes standalone, signals para estado reativo, injeção de dependência com inject(). / CLI: ng new, ng generate component, ng serve. / RxJS para fluxos assíncronos; HttpClient para requisições.
svelte | Svelte | svelte, sveltekit | frontend, javascript | Compilador: o código vira JS sem runtime pesado. / Svelte 5: runes $state, $derived, $effect. / SvelteKit para rotas, SSR e endpoints. Criar: npx sv create.
javascript | JavaScript | js, javascript, ecmascript | web, linguagem | Linguagem da web; roda no navegador e no Node. / Use const/let, nunca var; === em vez de ==. / Assíncrono: async/await sobre Promises; trate erros com try/catch. / Arrays: map, filter, reduce, find, some. / Módulos ES: import/export.
typescript | TypeScript | ts, typescript | javascript, tipos | JavaScript com tipos estáticos. / type e interface descrevem formas; união com |, genéricos com <T>. / Ative "strict": true no tsconfig. / Evite any; prefira unknown e estreitamento com typeof/in. / Rodar direto: npx tsx arquivo.ts.
nodejs | Node.js | node, nodejs | backend, javascript | JavaScript no servidor. / npm init -y, npm install pacote, scripts em package.json. / HTTP: Express, Fastify ou Hono. / Variáveis de ambiente com process.env (arquivo .env com --env-file). / Use a versão LTS; gerencie versões com nvm ou fnm.
python | Python | py, python, python3 | linguagem, scripts | Linguagem geral, ótima para automação, dados e IA. / Ambiente isolado: python -m venv .venv e ative; pip install -r requirements.txt. / Estruturas: list, dict, set, tuple; compreensões [x for x in ...]. / Tipagem opcional com type hints; formatação com ruff ou black. / Testes com pytest.
django | Django | django | python, backend, web | Framework web Python com ORM, admin e autenticação prontos. / django-admin startproject site; python manage.py startapp app. / Modelos em models.py → makemigrations → migrate. / Admin em /admin depois de createsuperuser. / APIs: Django REST Framework.
fastapi | FastAPI | fastapi | python, api | Framework de APIs Python rápido, baseado em type hints. / @app.get('/rota') e modelos Pydantic para validar entrada. / Documentação automática em /docs. / Rodar: uvicorn main:app --reload (ou fastapi dev main.py).
flask | Flask | flask | python, web | Microframework web Python. / app = Flask(__name__); @app.route('/'). / Rodar: flask --app app run --debug. / Para crescer: Blueprints, Flask-SQLAlchemy.
pandas | pandas | pandas, pd | python, dados | Tabelas (DataFrame) em Python. / pd.read_csv / read_excel; df.head(), df.info(), df.describe(). / Filtro: df[df['col'] > 5]; agrupamento: df.groupby('cat')['valor'].sum(). / Salvar: df.to_csv('saida.csv', index=False). / Para dados enormes, considere Polars ou DuckDB.
numpy | NumPy | numpy, np | python, matematica | Arrays numéricos rápidos. / np.array, np.zeros, np.arange, np.linspace. / Operações vetorizadas em vez de loops; broadcasting entre formas compatíveis. / Álgebra linear em np.linalg.
machine-learning | Machine Learning | ml, aprendizado de maquina, machine learning | ia, dados | Separe treino/validação/teste antes de olhar os dados. / Comece com um baseline simples (regressão logística, árvore). / scikit-learn: fit, predict, Pipeline, cross_val_score. / Métrica certa para o problema (F1 em classes desbalanceadas). / Cuidado com vazamento de dados (data leakage).
pytorch | PyTorch | torch, pytorch | ia, deep learning | Framework de deep learning. / Tensor, nn.Module, otimizador (torch.optim.AdamW) e loop de treino: forward, loss, backward, step, zero_grad. / GPU: .to('cuda'). / Modelos prontos: Hugging Face transformers.
sql | SQL | sql, banco de dados | dados, banco | Consulta: SELECT colunas FROM tabela WHERE condição ORDER BY col LIMIT n. / JOIN liga tabelas pela chave; LEFT JOIN mantém as linhas da esquerda. / GROUP BY com COUNT/SUM/AVG; HAVING filtra grupos. / Índices aceleram WHERE e JOIN. / Use parâmetros, nunca concatene texto do usuário (SQL injection).
postgresql | PostgreSQL | postgres, postgresql, psql | banco, sql | Banco relacional robusto. / psql -U usuario -d banco; \\dt lista tabelas. / Tipos úteis: jsonb, uuid, timestamptz. / EXPLAIN ANALYZE para ver o plano de consulta. / Backup: pg_dump banco > backup.sql.
mongodb | MongoDB | mongo, mongodb | banco, nosql | Banco de documentos JSON. / find({campo: valor}), insertOne, updateOne com $set. / Índices com createIndex. / Modele pelos padrões de leitura; agregações com aggregate([...]).
git | Git | git, versionamento | ferramentas, codigo | git status, git add -p, git commit -m "msg". / Branch: git switch -c nova; juntar: git merge ou git rebase. / Desfazer arquivo: git restore arquivo; desfazer commit publicado: git revert. / Ver histórico: git log --oneline --graph. / Nunca commite segredos; use .gitignore.
github | GitHub | github, gh | git, colaboracao | Hospeda repositórios Git. / Pull request: branch → push → abrir PR → revisão → merge. / CLI: gh repo clone, gh pr create, gh pr checkout. / Actions automatizam testes e deploy em .github/workflows.
docker | Docker | docker, container, conteiner | devops | Container empacota app e dependências. / Dockerfile: FROM, WORKDIR, COPY, RUN, CMD. / docker build -t app . ; docker run -p 8000:8000 app. / Vários serviços: docker compose up -d. / Imagens menores: base slim/alpine e build multi-stage.
kubernetes | Kubernetes | k8s, kubernetes, kubectl | devops, nuvem | Orquestra containers. / Pod, Deployment, Service, Ingress, ConfigMap, Secret. / kubectl get pods, describe, logs, apply -f arquivo.yaml. / Local: kind, minikube ou Docker Desktop.
linux | Linux (terminal) | linux, bash, terminal linux | sistema, terminal | Navegar: ls -la, cd, pwd. Arquivos: cp, mv, rm, mkdir -p. / Procurar: grep -rn texto ., find . -name "*.py". / Permissões: chmod +x script.sh, sudo para administrador. / Processos: ps aux, top/htop, kill PID. / Pacotes: apt install (Debian/Ubuntu).
powershell | PowerShell | ps, powershell, pwsh | windows, terminal | Shell do Windows baseado em objetos. / Get-ChildItem (ls), Set-Location (cd), Get-Content (cat). / Filtro: | Where-Object { $_.Length -gt 1MB }. / Processos: Get-Process, Stop-Process -Name app. / Liberar scripts: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned.
regex | Expressões regulares | regex, regexp, expressao regular | texto | . qualquer caractere; \\d dígito; \\w letra/número; \\s espaço. / * zero ou mais; + um ou mais; ? opcional; {2,4} repetição. / ^ início, $ fim; ( ) grupo; | alternativa. / Teste em regex101.com antes de usar.
html-css | HTML e CSS | html, css, html5, css3 | web, frontend | HTML estrutura com tags semânticas: header, main, nav, section, footer. / CSS: seletores, box model (margin, border, padding), flexbox para linhas/colunas e grid para layouts 2D. / Responsivo: unidades rem/%, @media e meta viewport. / Acessibilidade: alt em imagens, labels em inputs, contraste.
tailwind | Tailwind CSS | tailwind, tw | css, frontend | CSS por classes utilitárias no HTML. / Ex.: class="flex items-center gap-4 p-4 rounded-xl bg-slate-800". / Responsivo com prefixos sm: md: lg:; estados hover: focus: dark:. / Instale pelo plugin do Vite ou PostCSS.
api-rest | APIs REST | rest, api, http api | web, backend | Recursos em URLs (/usuarios/42) e verbos HTTP: GET ler, POST criar, PUT/PATCH alterar, DELETE apagar. / Status: 200 ok, 201 criado, 400 erro do cliente, 401/403 acesso, 404 não existe, 500 erro do servidor. / JSON no corpo; versione (/v1). / Teste com Postman, Insomnia ou curl.
rust | Rust | rust, cargo | linguagem, sistemas | Linguagem segura e rápida sem coletor de lixo. / Ownership e borrowing garantem memória segura em tempo de compilação. / cargo new app, cargo run, cargo add crate. / Erros com Result e o operador ?.
go | Go | go, golang | linguagem, backend | Linguagem simples e concorrente do Google. / go mod init, go run ., go build. / Concorrência com goroutines (go f()) e channels. / Erros retornados como valor: if err != nil { return err }.
java | Java | java, jvm | linguagem | Linguagem orientada a objetos na JVM. / Build com Maven ou Gradle; web com Spring Boot. / Records para dados imutáveis; streams para coleções. / Use a versão LTS (21+).
csharp | C# e .NET | c#, csharp, dotnet, .net | linguagem, microsoft | Linguagem da Microsoft para apps, web (ASP.NET) e jogos (Unity). / dotnet new console, dotnet run. / LINQ para consultas em coleções; async/await.
cpp | C++ | c++, cpp | linguagem, sistemas | Linguagem de alto desempenho. / Prefira smart pointers (unique_ptr, shared_ptr) a new/delete. / Contêineres da STL: vector, map, unordered_map. / Build com CMake.
kotlin | Kotlin | kotlin, kt | android, linguagem | Linguagem oficial para Android. / val imutável, var mutável; null safety com ? e ?:. / Android moderno: Jetpack Compose. / Coroutines para assíncrono.
flutter | Flutter | flutter, dart | mobile, ui | Apps multiplataforma com Dart. / Tudo é widget: StatelessWidget e StatefulWidget. / flutter create app; flutter run. / Hot reload para ver mudanças na hora.
testes | Testes de software | testes, testing, teste unitario, tdd | qualidade, codigo | Unitário testa uma função isolada; integração testa partes juntas; e2e testa o fluxo do usuário. / Arrange, Act, Assert. / Teste o comportamento, não a implementação. / Ferramentas: pytest, Vitest/Jest, Playwright.
clean-code | Código limpo | clean code, codigo limpo, boas praticas | qualidade, codigo | Nomes que dizem o que a coisa é. / Funções pequenas que fazem uma coisa. / Evite duplicação, mas não abstraia antes da terceira repetição. / Comente o porquê, não o quê. / Trate erros perto de onde acontecem.
seguranca-web | Segurança web | owasp, seguranca web, xss, sql injection | seguranca, web | Valide e escape toda entrada (XSS, SQL injection). / Senhas com bcrypt/argon2, nunca em texto puro. / HTTPS sempre; cookies HttpOnly, Secure, SameSite. / Segredos em variáveis de ambiente, fora do repositório. / Dependências atualizadas.
""",

"3d": """
blender-basico | Blender: primeiros passos | blender, blender basico | 3d, modelagem | Navegar: botão do meio gira, Shift+meio arrasta, rolagem dá zoom; Numpad 1/3/7 vistas. / Tab alterna Object/Edit Mode; 1/2/3 vértice/aresta/face. / G move, R gira, S escala; digite X/Y/Z para travar o eixo e um número para valor exato. / Shift+A adiciona objetos; F3 busca qualquer comando. / Ctrl+A > Scale aplica a escala antes de modificadores.
blender-atalhos | Blender: atalhos de modelagem | atalhos blender, blender atalhos | 3d, blender | E extrudar; I inset; Ctrl+R loop cut; Ctrl+B bevel; K faca. / M merge; F preencher face; Alt+clique seleciona loop. / Shift+D duplica; Ctrl+J junta objetos; P separa. / H esconde, Alt+H mostra; a tecla barra do numpad isola (modo local). / Ctrl+Z desfaz.
blender-modificadores | Blender: modificadores | modificadores, modifiers blender | 3d, blender | Não destrutivos: a malha original fica intacta. / Mirror para simetria; Array para repetições; Solidify dá espessura. / Bevel arredonda bordas (use Limit Method: Angle). / Subdivision Surface suaviza (níveis 1-2); combine com loops de apoio. / Boolean corta/une formas; aplique a escala antes.
blender-materiais | Blender: materiais e texturas | materiais blender, shader, texturas | 3d, blender | Principled BSDF cobre quase tudo: Base Color, Metallic, Roughness. / Metal: Metallic 1 e roughness baixa; plástico: Metallic 0. / Texturas PBR (Poly Haven) entram nos nós Base Color, Roughness, Normal. / UV unwrap: no Edit Mode, U > Smart UV Project.
blender-render | Blender: renderização | render blender, cycles, eevee | 3d, blender | Eevee é rápido (tempo real); Cycles é fisicamente correto e mais lento. / Iluminação de três pontos ou um HDRI no World. / F12 renderiza; Ctrl+Numpad 0 põe a câmera na vista. / Cycles: ative a GPU em Preferências > System; use denoise.
blender-python | Blender: scripts Python | bpy, blender python, script blender | 3d, python | Módulo bpy: bpy.data (dados), bpy.context (seleção), bpy.ops (operadores). / Criar: bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,0)). / Objeto ativo: bpy.context.active_object. / Modificador: obj.modifiers.new('Bevel', 'BEVEL'). / Rodar sem janela: blender --background --python script.py.
modelagem-3d | Modelagem 3D: fundamentos | modelagem, modelar 3d, 3d modeling | 3d | Comece pela forma geral (blocking) com primitivas, depois detalhe. / Topologia: prefira quads, evite n-gons em superfícies curvas. / Trabalhe em escala real (metros). / Use referências (imagens de frente e lado). / Low-poly para jogos; high-poly + normal map para detalhes.
low-poly | Estilo low-poly | low poly, lowpoly | 3d, estilo | Poucas faces, formas facetadas e cores chapadas. / Use Decimate ou modele com primitivas de poucas faces. / Shade Flat em vez de Smooth. / Uma paleta pequena de cores dá unidade.
escultura-3d | Escultura digital | sculpt, escultura, zbrush | 3d, organico | Blender Sculpt Mode ou ZBrush para formas orgânicas. / Pincéis base: Draw, Clay Strips, Grab, Smooth, Crease. / Dynamic topology ou Remesh para manter a malha uniforme. / Depois: retopologia para uso em jogos.
impressao-3d | Impressão 3D | impressao 3d, 3d print, stl | 3d, maker | Exporte STL ou 3MF com a malha fechada (manifold). / Paredes com pelo menos 1-2 mm; evite balanços acima de 45° sem suporte. / Fatiador: Cura ou PrusaSlicer — camada 0,2 mm, preenchimento 15-20%. / PLA é o mais fácil; PETG é mais resistente.
game-assets | Assets 3D para jogos | game assets, modelo para jogo | 3d, jogos | Orçamento de polígonos conforme a plataforma. / UV sem sobreposição e textura em atlas. / Exporte GLB/FBX com escala aplicada e eixo correto. / LODs para objetos distantes; pivô na base.
unity | Unity | unity, unity3d | jogos, motor | Motor de jogos com C#. / GameObject + componentes; scripts herdam MonoBehaviour (Start, Update). / Física: Rigidbody e Collider. / Importe modelos FBX/GLB arrastando para Assets.
unreal | Unreal Engine | unreal, ue5 | jogos, motor | Motor da Epic com Blueprints (visual) e C++. / Nanite para malhas de alto detalhe, Lumen para luz global. / Importe FBX; materiais no editor de nós.
godot | Godot | godot | jogos, motor | Motor livre e leve. / Cenas feitas de nós; scripts em GDScript. / _ready() e _process(delta). / Importa GLB direto.
""",

"windows": """
windows-atalhos | Windows: atalhos essenciais | atalhos windows, windows atalhos | windows, produtividade | Win+E explorador; Win+D área de trabalho; Win+L bloquear. / Win+Shift+S captura recortada; Win+V histórico da área de transferência. / Alt+Tab troca janelas; Win+setas encaixa janelas. / Ctrl+Shift+Esc Gerenciador de Tarefas. / Win+. emojis.
windows-lento | Windows lento: o que verificar | pc lento, computador lento, windows lento | windows, manutencao | Gerenciador de Tarefas (Ctrl+Shift+Esc): veja o que usa CPU, memória e disco. / Desative apps de inicialização desnecessários. / Libere espaço: Configurações > Armazenamento > Sensor de armazenamento. / Verifique atualizações e drivers. / Disco a 100% constante pode ser HD velho: SSD resolve.
windows-limpeza | Windows: liberar espaço | liberar espaco, disco cheio | windows, manutencao | Configurações > Sistema > Armazenamento > Arquivos temporários. / Esvazie a Lixeira e a pasta Downloads. / Desinstale programas que não usa. / Ache arquivos grandes com WizTree ou TreeSize.
windows-rede | Windows: problemas de internet | sem internet, wifi nao conecta, internet caiu | windows, rede | Desligue e ligue o roteador (30 s). / ipconfig /flushdns e ipconfig /renew no terminal. / Configurações > Rede > Redefinição de rede. / Teste o cabo e outro dispositivo para saber se é o PC ou a internet.
windows-seguranca | Windows: segurança | antivirus, seguranca windows, virus | windows, seguranca | O Windows Security (Defender) já é um bom antivírus: mantenha-o ativo. / Atualizações em dia. / Não instale programas de sites duvidosos. / Ative a autenticação em dois fatores na conta Microsoft. / Backup regular dos arquivos importantes.
windows-backup | Backup | backup, copia de seguranca | windows, dados | Regra 3-2-1: 3 cópias, 2 mídias, 1 fora de casa. / OneDrive sincroniza Documentos, Imagens e Área de trabalho. / Histórico de Arquivos ou um HD externo para cópias locais. / Teste restaurar um arquivo de vez em quando.
windows-formatar | Formatar o Windows | formatar, reinstalar windows | windows | Faça backup antes. / Configurações > Sistema > Recuperação > Restaurar o PC (mantendo ou não arquivos). / Instalação limpa: pendrive com a Ferramenta de Criação de Mídia da Microsoft. / Depois: drivers, atualizações e seus programas.
windows-drivers | Drivers | driver, drivers, placa de video driver | windows, hardware | Placa de vídeo: baixe do site da NVIDIA, AMD ou Intel. / Outros: Windows Update > Atualizações opcionais. / Gerenciador de Dispositivos mostra aparelhos com problema (ícone amarelo).
terminal-windows | Prompt e terminal do Windows | cmd, prompt de comando, terminal windows | windows, terminal | Windows Terminal reúne PowerShell, CMD e WSL em abas. / cd, dir, cls, ipconfig, ping, tracert. / sfc /scannow corrige arquivos do sistema (como administrador). / winget install programa instala apps pela linha de comando.
winget | winget | winget, instalar programa terminal | windows, terminal | Gerenciador de pacotes do Windows. / winget search nome; winget install --id Pacote.Id. / winget upgrade --all atualiza tudo. / winget uninstall nome.
wsl | WSL | wsl, linux no windows | windows, linux | Linux dentro do Windows. / wsl --install instala o Ubuntu. / Arquivos do Windows em /mnt/c. / VS Code com a extensão WSL edita dentro do Linux.
""",

"produtividade": """
excel | Excel: fórmulas essenciais | excel, planilha, formulas excel | office, dados | SOMA, MÉDIA, MÍNIMO, MÁXIMO, CONT.SE, SOMASE. / PROCX (XLOOKUP) substitui o PROCV: =PROCX(valor; coluna_busca; coluna_retorno). / SE: =SE(A2>10;"alto";"baixo"). / Tabela dinâmica: Inserir > Tabela Dinâmica. / $A$1 trava a referência ao copiar.
word | Word: dicas | word, documento word | office, texto | Estilos (Título 1, 2) geram sumário automático em Referências > Sumário. / Quebra de página: Ctrl+Enter. / Revisão > Controlar Alterações para revisar com outra pessoa. / Salvar como PDF: Arquivo > Salvar como > PDF.
powerpoint | Apresentações | powerpoint, slides, apresentacao | office, comunicacao | Uma ideia por slide; título que diz a conclusão. / Pouco texto, fonte grande (24 pt ou mais). / Imagens e gráficos simples no lugar de listas longas. / Ensaie em voz alta e cronometre.
email-profissional | Escrever e-mails profissionais | email, e-mail profissional | comunicacao | Assunto específico (o que e até quando). / Primeira frase diz o pedido. / Parágrafos curtos; uma pergunta por e-mail. / Feche com o próximo passo e prazo.
pomodoro | Técnica Pomodoro | pomodoro, foco, concentracao | produtividade, foco | 25 minutos de foco total, 5 de pausa. / A cada 4 ciclos, pausa de 15-30 minutos. / Desligue notificações durante o bloco. / Anote distrações para depois em vez de agir nelas.
gtd | GTD: organizar tarefas | gtd, organizar tarefas, getting things done | produtividade | Capture tudo numa caixa de entrada. / Esclareça: se leva menos de 2 minutos, faça já. / Organize por próxima ação concreta e por projeto. / Revise toda semana.
estudo | Como estudar melhor | estudar, tecnicas de estudo, aprender | educacao | Recuperação ativa: teste-se em vez de reler. / Repetição espaçada (Anki). / Explique com suas palavras (técnica Feynman). / Intercale assuntos e durma bem — a memória se consolida no sono.
notion | Notion | notion | produtividade, notas | Páginas e bancos de dados (tabela, quadro, calendário). / Digitar a barra abre o menu de blocos. / Modelos prontos para tarefas, metas e diário. / Relacione bancos de dados com Relation e Rollup.
obsidian | Obsidian | obsidian | notas, conhecimento | Notas em Markdown guardadas no seu computador. / [[link]] conecta notas; o grafo mostra as conexões. / Plugins: Dataview, Templater, Calendar. / Sincronize por Obsidian Sync, Git ou nuvem.
markdown | Markdown | md, markdown | texto, documentacao | # título, ## subtítulo. / **negrito**, *itálico*, `código`. / Listas com - ou 1.; links [texto](url); imagens ![alt](url). / Blocos de código com ``` e o nome da linguagem.
financas-pessoais | Finanças pessoais | financas, orcamento, dinheiro | dinheiro, cotidiano | Anote gastos por um mês para saber para onde vai o dinheiro. / Regra 50-30-20: necessidades, desejos, poupança. / Reserva de emergência de 3 a 6 meses de gastos. / Quite primeiro as dívidas com juros mais altos (cartão, cheque especial).
""",

"ia": """
prompt-engineering | Como escrever bons prompts | prompt, engenharia de prompt, prompt engineering | ia | Diga o objetivo, o público e o formato da resposta. / Dê contexto e exemplos do que é bom. / Divida tarefas grandes em etapas. / Peça para listar suposições e dúvidas. / Itere: ajuste o prompt com base na resposta.
llm-local | Modelos de IA locais | llm local, ollama, lm studio, modelo local | ia, local | Rodam no seu PC, sem enviar dados. / Ferramentas: Ollama, LM Studio, Locally Uncensored, Jan. / Tamanho x memória: 7-9B em Q4 precisa de ~6 GB de VRAM. / Quantização Q4_K_M é o equilíbrio comum entre qualidade e memória. / Expõem API compatível com OpenAI.
rag | RAG: IA com seus documentos | rag, retrieval, busca em documentos | ia, dados | Divide documentos em trechos, gera embeddings e guarda num índice. / Na pergunta, busca os trechos parecidos e manda junto ao modelo. / Bons trechos: 300-800 tokens com sobreposição. / Cite a fonte de cada resposta.
gemini-api | API do Gemini | gemini, gemini api, google ai | ia, api | Chave em aistudio.google.com. / SDK Python: pip install google-genai; client.models.generate_content(model, contents). / Live API para voz em tempo real. / Imagens e áudio entram como Part.from_bytes.
claude-api | API do Claude | claude, anthropic, claude api | ia, api | Chave em console.anthropic.com. / SDK: pip install anthropic; client.messages.create(model, max_tokens, messages). / Suporta ferramentas (tool use), imagens e cache de prompt. / Escolha o modelo mais recente da família Claude.
stable-diffusion | Geração de imagens | stable diffusion, gerar imagem, comfyui | ia, imagem | Locais: ComfyUI, Automatic1111, Fooocus. / Prompt descreve sujeito, estilo, luz e enquadramento; negative prompt remove o indesejado. / Modelos SDXL e Flux têm boa qualidade. / ControlNet guia pose e composição.
""",

"redes": """
redes-basico | Redes: o básico | rede, ip, dns, roteador | redes | IP identifica o aparelho; DNS traduz nomes em IPs. / Roteador distribui a internet (DHCP dá IPs automáticos). / Wi-Fi 5 GHz é mais rápido; 2,4 GHz alcança mais longe. / ping testa se algo responde; tracert mostra o caminho.
senhas | Senhas seguras | senha, senhas, gerenciador de senhas | seguranca | Use frases longas (4+ palavras) e uma senha diferente por site. / Gerenciador de senhas: Bitwarden, 1Password, KeePass. / Ative 2FA, de preferência com app autenticador ou chave física. / Verifique vazamentos em haveibeenpwned.com.
golpes | Golpes comuns | golpe, phishing, fraude, golpe pix | seguranca, cotidiano | Desconfie de urgência ("sua conta será bloqueada"). / Bancos não pedem senha nem código por mensagem. / Confira o endereço do site antes de digitar dados. / Golpe do falso parente: ligue para a pessoa antes de pagar. / Na dúvida, desligue e ligue você para o número oficial.
vpn | VPN | vpn | redes, privacidade | Cria um túnel criptografado até um servidor. / Útil em Wi-Fi público e para acessar a rede da empresa. / Não deixa você anônimo: o provedor da VPN vê seu tráfego. / Opções: WireGuard, ProtonVPN, Mullvad.
""",

"cotidiano": """
receita-basica | Cozinha: técnicas básicas | cozinhar, receita, cozinha | cozinha, cotidiano | Arroz: 1 xícara de arroz para 2 de água, refogue no alho e óleo, fogo baixo tampado até secar. / Feijão: deixe de molho e cozinhe na pressão ~25 min após pegar pressão. / Ovo cozido: 7-10 min após ferver. / Tempere aos poucos e prove.
exercicio | Exercício físico | exercicio, treino, academia | saude | 150 minutos por semana de atividade moderada. / Musculação 2-3 vezes por semana, trabalhando o corpo todo. / Aumente a carga aos poucos (progressão). / Aqueça antes e durma bem para recuperar.
sono | Dormir melhor | sono, insonia, dormir | saude | Horário regular para dormir e acordar. / Quarto escuro, silencioso e fresco. / Evite telas e cafeína nas horas antes de dormir. / Se não dormir em 20 min, levante e volte quando tiver sono.
ergonomia | Ergonomia no computador | postura, ergonomia, dor nas costas | saude, trabalho | Topo do monitor na altura dos olhos, a um braço de distância. / Pés apoiados, joelhos a 90°, costas apoiadas. / Pausa a cada 50-60 min; regra 20-20-20 para os olhos. / Pulsos retos no teclado.
viagem | Planejar uma viagem | viagem, viajar, ferias | cotidiano | Compare passagens no Google Voos e Skyscanner; alerte preços. / Reserve hospedagem com cancelamento grátis. / Documentos: RG/passaporte, seguro-viagem, vistos. / Leve cópia digital dos documentos.
""",
}


def main() -> None:
    total = 0
    for category, block in CARDS.items():
        folder = OUT / category
        folder.mkdir(parents=True, exist_ok=True)
        for line in block.strip().splitlines():
            if not line.strip():
                continue
            cid, title, aliases, tags, body = (p.strip() for p in line.split(" | ", 4))
            bullets = "\n".join(f"- {b.strip()}" for b in body.split(" / ") if b.strip())
            text = (f"---\ntitle: {title}\naliases: [{aliases}]\ntags: [{tags}]\n"
                    f"category: {category}\n---\n# {title}\n\n{bullets}\n")
            (folder / f"{cid}.md").write_text(text, encoding="utf-8")
            total += 1
        print(f"{category:14s} {len(block.strip().splitlines()):3d}")
    print(f"{'total':14s} {total:3d}")


if __name__ == "__main__":
    main()
