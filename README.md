# calma-ai

Tutor socrático para estudantes adultos da EJA. Ele não entrega respostas prontas:
ajuda o estudante a chegar nelas, um passo de cada vez.

## Arquitetura

```
mensagem do estudante
   │
   ├── contexto: conteúdo curricular e situação do dia a dia
   ▼
Agente reflexivo (regras if/else + regex, sem chamada ao LLM) src/calma_ai/reflexo.py
   │  R1 crise → CVV 188 (para aqui)
   │  R2 vazia / R3 saudação → resposta fixa (para aqui)
   │  R4 desânimo → acolhe e encaminha
   │  R5 pede resposta pronta → recusa e encaminha
   │  R6 dúvida de conteúdo (pergunta, número ou tentativa) → encaminha
   │  R7 nenhuma dúvida identificada (ex.: só um nome) → pede a dúvida (para aqui)
   ▼
Equipe CrewAI (Groq API)                                    src/calma_ai/crew.py
   1. Diagnosticador: consulta histórico, base de conteúdo e calculadora;
      decide a próxima ação (fazer_pergunta, dar_dica, validar_e_avancar,
      propor_exercicio) e devolve um diagnóstico estruturado.
   2. Tutor: escreve a mensagem executando a ação decidida.
   3. Revisor: garante que a mensagem não revela a resposta final.
      Um guardrail em código exige que a mensagem tenha uma pergunta.
   ▼
Progresso do estudante salvo em data/estudantes/<id>.json
```

## Estrutura do projeto

```text
.
├── .env                   # Configuração local (não versionar)
├── .env.example           # Todas as variáveis, comentadas (copie para .env)
├── .gitignore             # Arquivos locais e saídas que não entram no Git
├── src/calma_ai/          # Aplicação do tutor
│   ├── config/            # Instruções dos agentes e tarefas
│   ├── knowledge/         # Dados curriculares, consulta e recuperação de FAQs
│   ├── tools/             # Calculadora, conteúdo, emoção, progresso e locais
│   ├── api/               # API HTTP (FastAPI) e modo de microsserviços
│   └── metricas.py        # Métricas de uso, latência, tokens e custo
├── frontend/              # Interface React (Vite + Tailwind) e testes E2E
├── data/
│   ├── faq/               # Base de FAQs usada pelo RAG
│   └── datasets/
│       └── faq_qa/        # Exemplos JSONL para QA com recuperação de FAQs
├── scripts/ml/            # Pré-processamento e treinamento opcionais de slides
├── scripts/deploy/        # Download dos modelos para a imagem e smoke test
├── scripts/ci/            # MongoDB em replica set para os testes
├── notebooks/             # Geração do dataset do diagnosticador e experimentos
├── tests/                 # Testes automatizados
├── docs/                  # Exemplos e material de apoio
├── pyproject.toml         # Dependências, comandos e configuração do projeto
├── uv.lock                # Versões resolvidas das dependências
├── Dockerfile             # Imagem única: interface + API + modelos de IA
├── docker-compose.yml     # App + MongoDB, pronto para um servidor
├── render.yaml            # Blueprint para deploy no Render
└── README.md              # Este guia
```

### O que é usado por cada parte

- **Tutor:** `src/calma_ai/`; o comando `uv run reflexo` usa regras determinísticas,
  enquanto `uv run crewai run` também usa os agentes configurados em `config/`.
- **Base de conhecimento:** `src/calma_ai/knowledge/conteudos.json` contém o conteúdo
  curricular, carregado por `src/calma_ai/knowledge/conteudos.py`;
  `src/calma_ai/knowledge/faqs.py` recupera FAQs de
  `data/faq/FAQ_CONSOLIDADO.md`.
- **Progresso:** os históricos dos estudantes são gravados em `data/estudantes/`.
- **Classificação de slides:** `scripts/ml/` é um fluxo opcional e separado do tutor.
  Ele lê apresentações `.pptx`, gera dados em `data/processed/` e salva gráficos em
  `resultados/`.
- **Dataset de QA:** `data/datasets/faq_qa/` contém conjuntos `train`, `val` e
  `test` de conversas com respostas apoiadas ou não pelas FAQs. O README dessa pasta
  explica o formato, os rótulos e as divisões. Nenhum pipeline atual do repositório
  carrega esses arquivos para treinar ou avaliar um modelo.
- **Exemplos do Diagnosticador EJA:** o fluxo usa somente `train.jsonl` de
  `notebooks/eja_diagnosticador_dataset/data/final/` para recuperar até dois
  exemplos `chosen` lexicalmente semelhantes e incluí-los como referência de estilo
  no diagnóstico. Isso não treina nem altera os pesos do LLM; `val.jsonl` e
  `test.jsonl` não são enviados ao modelo.
- **Classificador de emoções:** `notebooks/experimentos_emocao/rede_neural_tfidf.ipynb` continua sendo um
  experimento separado e não faz parte do fluxo do tutor. Os CSVs de emoções e os
  pesos/preprocessadores treinados precisam ser disponibilizados antes de integrá-lo.
- **Exemplos para testar o tutor:** [`docs/exemplos_perguntas.md`](docs/exemplos_perguntas.md).

As bases em `data/faq/` e `data/datasets/` são versionadas. Já `data/raw/`,
`data/processed/`, `data/estudantes/`, `resultados/`, `state/` e o ambiente virtual
são pastas locais/de saída e ficam fora do Git, assim como `data/metricas/` e
`.crewai/` (metadados locais do CLI CrewAI).

No fluxo completo, acolhimentos e limites do agente reflexivo são incorporados à
orientação do tutor em uma única resposta. Perguntas-guia são sugestões: o tutor deve
adaptá-las à dúvida, à tentativa e ao contexto reais do estudante.

- Agentes e tarefas: `src/calma_ai/config/agents.yaml` e `tasks.yaml`.
- Ferramentas: `src/calma_ai/tools/` (calculadora segura, conteúdo e perfil do estudante).
- Base curricular: `src/calma_ai/knowledge/conteudos.json`.
- Recuperação de FAQs e metadados dos materiais: `src/calma_ai/knowledge/faqs.py`.

## Setup

Requer Python 3.10 ou 3.11, [uv](https://docs.astral.sh/uv/), Node 20+ (interface)
e, para o tutor completo, uma chave da API Groq. Sem a chave, o tutor funciona no
**modo básico** (agente reflexivo e perguntas-guia, sem IA generativa).

```powershell
pip install uv
uv sync                      # dependências travadas no uv.lock
copy .env.example .env       # Linux/macOS: cp .env.example .env
```

```dotenv
GROQ_API_KEY=suachave
CALMA_GROQ_MODEL=qwen/qwen3.8-27b
CALMA_PRECO_ENTRADA_USD_POR_1M=   # preços do modelo, para o custo nas métricas
CALMA_PRECO_SAIDA_USD_POR_1M=
```

O torch é instalado na versão CPU (índice `pytorch-cpu` no `pyproject.toml`), sem
os pacotes de CUDA. Grupos opcionais: `uv sync --group ml` (classificação de
slides), `uv sync --group curadoria` (extração de PDFs) e `uv sync --all-groups`
(tudo, inclusive testes).

`CALMA_GROQ_MODEL` é opcional; esse é o padrão usado pelo projeto. A chave permanece
no `.env` e não deve ser adicionada ao Git. O fluxo reflexivo continua aplicando
regras determinísticas antes de encaminhar a dúvida; no fluxo completo, a pergunta,
o contexto e o identificador informado são enviados à Groq junto com o diagnóstico
e os exemplos de treino.

Cada chamada ao modelo limita a saída a 900 tokens, abaixo do limite de 1.000 tokens
por minuto informado no plano usado nos testes. Esse limite é compartilhado entre
chamadas: várias etapas do tutor ou outras requisições ainda podem esgotar a cota
temporariamente. Respostas longas também podem ser truncadas.

## Uso

Somente o agente reflexivo (não usa LLM nem chave de API):

```powershell
uv run reflexo
```
Este modo usa regras fixas e perguntas-guia da base; ele não mantém histórico e não
gera respostas personalizadas com um modelo. Para uma conversa mais adaptativa, use
o fluxo completo abaixo. Para exibir informações técnicas de diagnóstico no terminal,
defina `CALMA_DEBUG=1` antes de iniciar.

Fluxo completo (agente reflexivo + equipe de agentes):

```powershell
uv run crewai run
```

O CLI pede o identificador do estudante, a dúvida (ou tentativa) e, opcionalmente,
o conteúdo curricular e o contexto do dia a dia.
Depois de cada resposta, a conversa continua; digite `sair` no campo da dúvida para
encerrar. O histórico é consultado para contextualizar os próximos turnos.
Na primeira consulta a uma FAQ, os pesos do modelo de embeddings são baixados para
`.venv/hf-cache` (ou para o caminho definido por `HF_HOME`).

### Interface web e API

Configure `GROQ_API_KEY` no `.env` da raiz para habilitar as respostas completas do
tutor. Inicie a API em um terminal, na raiz do repositório:

```powershell
uv run api
```

Inicie a interface em outro terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Abra o endereço mostrado pelo Vite (normalmente `http://localhost:5173`). A interface
chama a API pelo prefixo `/api`, que o Vite repassa para `http://127.0.0.1:8000`;
para apontar a outro endereço, defina `VITE_API_BASE_URL` antes de iniciar o Vite. As tentativas e os pedidos de ajuda são
enviados a `/chat`, e o histórico salvo no servidor é consultado em `/historico`.
Em Matemática, a aba "Questões da trilha da API" carrega as aulas de
`/trilhas/matematica` e envia as respostas para registrar a nota e desbloquear
as próximas aulas; a prática com respostas escritas continua disponível na outra aba.
O estado da conexão aparece no cabeçalho; o identificador pseudônimo do estudante
pode ser alterado em Configurações. A documentação interativa da API fica em
`http://127.0.0.1:8000/docs`.

**Como em produção (uma porta só):** `cd frontend && npm run build` e depois
`uv run api`. A API passa a servir a interface em `http://127.0.0.1:8000/` e as
rotas em `/api/...`. É assim que a imagem Docker roda.

O botão **📊** no cabeçalho abre o painel de métricas (uso, latência, tokens e
custo); veja [Métricas](#métricas).

O catálogo original de exercícios e a gamificação da interface continuam locais; as
aulas da trilha, o tutor e o histórico de conversas usam a API.
O RAG consulta a base curricular e as FAQs quando a dúvida é encaminhada à equipe
CrewAI; respostas reflexas e o carregamento/correção das questões da trilha não
executam essa recuperação.

## Testes

Todos rodam no GitHub Actions a cada push (`.github/workflows/tests.yml` e
`docker.yml`), com relatórios JUnit, cobertura e do Playwright como artefatos.

```bash
uv sync --all-groups
uv run pytest                      # unidade e integração (sem rede, sem chaves)
```

Os testes não chamam Groq, Qdrant nem Hugging Face: `tests/conftest.py` isola cada
teste com uma chave fictícia e pastas temporárias. Os testes de gamificação usam um
MongoDB **em replica set** (o progresso usa transações):

```bash
scripts/ci/iniciar_mongo_replicaset.sh     # requer Docker
MONGODB_TEST_URI="mongodb://localhost:27017/?replicaSet=rs0" CALMA_EXIGIR_MONGO=1 uv run pytest
```

Sem `MONGODB_TEST_URI` esses 9 testes são pulados localmente; no CI,
`CALMA_EXIGIR_MONGO=1` faz o pulo virar falha.

Testes ponta a ponta da interface (sobem a API real servindo o build, em desktop
e celular):

```bash
cd frontend && npm ci && npx playwright install chromium
npm run build && npm run e2e
```

A imagem Docker é testada com a pilha completa (app + Mongo) e
`scripts/deploy/smoke_test.sh`.

## Métricas

Cada turno registra origem da resposta, latência (total e do LLM), tokens e custo
estimado; cada rota HTTP registra volume, erros e latência. Veja no painel **📊**
da interface, em `GET /api/metricas` ou em `GET /api/metricas/prometheus`.
Os turnos ficam em `data/metricas/turnos.jsonl` (sobrevivem a reinícios) e o
estudante é registrado só como hash. Definições exatas, fórmulas e como
reproduzir os números: [`docs/metricas.md`](docs/metricas.md).

## Deploy

```bash
cp .env.example .env      # GROQ_API_KEY, preços, CALMA_METRICAS_SALT
docker compose up -d --build
scripts/deploy/smoke_test.sh http://localhost:8000
```

Sobe interface + API (porta 8000) e MongoDB. A cada push na `main`, o CI publica a
imagem testada em `ghcr.io/19loren/calma-ai`. Opções (VPS, imagem pronta, Render),
requisitos de memória e HTTPS: [`docs/deploy.md`](docs/deploy.md).

## Classificação de materiais da EJA

Coloque os arquivos `.pptx` em `data/raw` ou informe outra pasta para extrair
títulos e textos dos slides e gerar os embeddings:

```powershell
uv sync --group ml
uv run python scripts/ml/prep_eja.py
uv run python scripts/ml/prep_eja.py --input-dir "C:\caminho\para\apresentacoes"
```

O pré-processamento grava a planilha estruturada e os conjuntos de embeddings
em `data/processed`. Para supervisionar o modelo, preencha a coluna `categoria`
na planilha gerada e rode o pré-processamento novamente; os rótulos anotados
para os slides correspondentes serão preservados. Os conjuntos são separados por
apresentação com `StratifiedGroupKFold`: slides de um mesmo arquivo não podem
aparecer em treino, validação e teste. São necessárias pelo menos três
apresentações distintas por categoria. O script salva também os grupos de cada
conjunto para auditoria. Depois, treine e avalie o MLP:

```powershell
uv run python scripts/ml/treino_mlp_eja.py
```

Os gráficos são salvos em `resultados/sup/graficos` e o modelo em
`data/processed/modelo_mlp_eja.pkl`. A categoria inicial de cada slide é `0`.
O modelo é avaliado na validação e no teste final com F1-macro; o teste não é
usado para ajuste. A curva de aprendizado também usa folds agrupados por
apresentação. O SMOTE é aplicado somente ao treino e ignorado com aviso quando
não há classes suficientes para balancear.
As dependências desses utilitários ficam no grupo `ml` (`uv sync --group ml`); elas
não são necessárias para executar o tutor.

## Recuperação de FAQs (RAG)

O tool `consultar_conteudo_eja` mantém a busca curricular existente e também pode
recuperar até três FAQs completas da base consolidada. Cada pergunta, resposta e
metadados (ID, tema, fonte, PDF, páginas e origem) formam um único registro: as
203 FAQs atuais têm perguntas de até 98 caracteres e respostas de até 327, então
dividi-las ou sobrepor fragmentos separaria informações que já são unidades
semânticas completas. Não há chunking adicional nem overlap.

A recuperação usa embeddings do modelo
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, similaridade de
cosseno e cache em memória do índice. O modelo multilíngue atende consultas em
português; os pesos são carregados sob demanda. O padrão é salvar os pesos em
`.venv/hf-cache` quando a aplicação roda dentro de um ambiente virtual. Defina
`HF_HOME` para escolher outro cache e `CALMA_EMBEDDING_MODEL` para substituir o
modelo. O BERT de `prep_eja.py` permanece separado e é usado na classificação de
slides.

O limiar mínimo padrão (`CALMA_FAQ_MIN_SIMILARITY`) e a margem de ambiguidade
(`CALMA_FAQ_AMBIGUITY_MARGIN_RATIO`) foram calibrados com o conjunto `val` do
dataset. Para repetir a avaliação:

```powershell
uv run python scripts/avaliar_faqs.py
```

O script mede P@1, R@1 e F1@1 em `train`, `val` e `test`; calibra os dois
limiares somente em `val` e deixa `test` para avaliação final. Alvos cujo ID não
existe na base FAQ são contabilizados à parte, pois não podem ser recuperados por
este corpus. `meta.tipo` indica suporte no contexto original, não
relevância para a busca: IDs presentes no corpus são alvos de recuperação nos dois
rótulos. O dataset não contém rótulos específicos de ambiguidade; a margem é
escolhida pelo F1 da decisão de recuperação/abstenção e precisa ser reavaliada
quando a base ou o modelo mudar. O agente deve apoiar fatos do material apenas
nas FAQs retornadas. Para detalhes do fluxo e dos componentes, consulte
[`docs/arquitetura_rag.md`](docs/arquitetura_rag.md).

O arquivo `data/faq/FAQ_CONSOLIDADO.md` é a base versionada usada por padrão. Para
usar outra localização, defina `CALMA_FAQ_PATH`; se o arquivo não estiver disponível,
o tool informa que não pode recuperar FAQs e mantém a busca curricular existente.

## Privacidade

Nunca faça commit do `.env` nem compartilhe sua chave de API. O histórico dos
estudantes fica em `data/estudantes/`, uma pasta local ignorada pelo Git. Não coloque
informações pessoais de estudantes nas bases versionadas de `data/faq/` ou
`data/datasets/`. Como o fluxo completo usa a API Groq, não envie dados pessoais
identificáveis na dúvida ou no identificador do estudante; prefira um código
pseudônimo.
