
# CalmaAI — Tutoria inteligente para a EJA

O **CalmaAI** é uma plataforma de tutoria educacional desenvolvida para estudantes da **Educação de Jovens e Adultos (EJA)**, contemplando o Ensino Fundamental (EF) e o Ensino Médio (EM).

O projeto utiliza inteligência artificial para oferecer um acompanhamento pedagógico acolhedor e personalizado, respeitando o ritmo, a linguagem e a realidade de cada estudante.

Em vez de fornecer respostas prontas, o CalmaAI utiliza o **método socrático** para estimular o raciocínio, orientar a resolução de problemas e incentivar a autonomia na aprendizagem.

A plataforma combina uma equipe de agentes especializados, mecanismos de decisão baseados em regras e recuperação de informações em materiais didáticos reais da EJA.

## Objetivos

- Oferecer apoio educacional acessível e adaptado à realidade de estudantes da EJA.
- Incentivar o raciocínio e a autonomia, evitando a entrega direta de respostas.
- Identificar dificuldades e adaptar as orientações ao progresso de cada estudante.
- Fundamentar o conteúdo pedagógico em materiais didáticos reais.
- Acompanhar a evolução por meio de histórico, exercícios e trilhas de aprendizagem.

## Como funciona

O atendimento começa com um mecanismo reflexivo baseado em regras determinísticas. Quando necessário, a mensagem é encaminhada a uma equipe de três agentes de inteligência artificial, orquestrada pelo CrewAI.

### Mecanismo reflexivo

Antes de acionar os modelos de linguagem, o sistema analisa a mensagem por meio de regras `if/else` e expressões regulares, sem realizar chamadas a LLM.

Esse mecanismo identifica situações como:

- Saudações e mensagens vazias.
- Sinais de desânimo ou dificuldade.
- Pedidos de respostas prontas.
- Dúvidas e tentativas de resolução.
- Mensagens que precisam de esclarecimento.
- Situações que exigem acolhimento ou encaminhamento.

Dependendo da situação, o sistema responde diretamente ou encaminha a mensagem para a equipe de agentes.

Essa etapa evita chamadas desnecessárias aos modelos de linguagem e permite tratar situações específicas de maneira rápida e previsível.

### Equipe de agentes

Quando a mensagem exige acompanhamento pedagógico, três agentes especializados trabalham em sequência:

| Agente | Responsabilidade |
|---|---|
| **Diagnosticador pedagógico** | Analisa a dúvida, consulta o histórico do estudante e as fontes de conteúdo, verifica cálculos e identifica a próxima ação pedagógica. |
| **Tutor socrático** | Transforma o diagnóstico em uma orientação clara e acolhedora, utilizando perguntas progressivas para estimular o raciocínio. |
| **Revisor pedagógico** | Avalia a mensagem antes do envio, verificando clareza, coerência, respeito e se a resposta final foi revelada. |

Além da revisão realizada pelo agente, o sistema possui validações determinísticas (*guardrails*) para bloquear mensagens que revelem a resposta esperada, apresentem contas resolvidas ou não contenham uma pergunta orientadora.

### Fluxo de atendimento

```text
Mensagem do estudante
        |
        v
Mecanismo reflexivo
    (regras)
        |
        +----> Resposta direta
        |
        v
Diagnosticador pedagógico
        |
        v
Tutor socrático
        |
        v
Revisor pedagógico
        |
        v
Resposta ao estudante
```

Nem toda mensagem passa pelos três agentes. Situações que podem ser resolvidas pelo mecanismo reflexivo recebem uma resposta sem acionar os modelos de linguagem.

## Base de conhecimento e RAG

O CalmaAI utiliza recuperação aumentada por geração (*Retrieval-Augmented Generation — RAG*) para fornecer referências pedagógicas aos agentes durante o atendimento.

A ferramenta `consultar_conteudo_eja` combina três fontes:

**1. Conteúdo curricular local**

Contém tópicos, explicações, palavras-chave e orientações pedagógicas organizadas pelo projeto.

**2. FAQs**

Base de perguntas e respostas estruturadas a partir dos materiais didáticos, acompanhadas de metadados como tema, fonte, documento e páginas.

A recuperação utiliza embeddings gerados pelo modelo `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, permitindo localizar perguntas semanticamente relacionadas à dúvida do estudante.

As FAQs podem ser consultadas no Qdrant Cloud, na coleção `eja_conhecimento`. Quando o Qdrant não está configurado ou disponível, o sistema utiliza a recuperação local.

**3. Apostilas reais da EJA**

O sistema também recupera fragmentos das apostilas utilizadas na Educação de Jovens e Adultos.

Os embeddings desses fragmentos são armazenados no Qdrant Cloud, na coleção `eja_apostilas`.

A busca considera filtros de:

- Etapa: Ensino Fundamental (EF) ou Ensino Médio (EM).
- Matéria: Matemática ou Português.

Os resultados incluem informações de rastreabilidade, como volume, unidade, tema, arquivo PDF e intervalo de páginas.

Dessa forma, os agentes recebem referências relacionadas ao conteúdo solicitado e podem utilizá-las como apoio para elaborar as orientações pedagógicas.

O modelo de embeddings é utilizado para representar semanticamente os textos e recuperar referências relevantes. A geração da resposta continua sendo responsabilidade dos agentes LLM.

A recuperação de conteúdo auxilia na fundamentação das respostas, mas não representa uma garantia absoluta de correção factual.

## Tecnologias utilizadas

| Tecnologia | Aplicação |
|---|---|
| **Python 3.11** | Linguagem principal do backend e da lógica de tutoria. |
| **CrewAI** | Orquestração dos agentes e das tarefas pedagógicas. |
| **Groq** | Provedor de inferência dos modelos de linguagem. |
| **Sentence Transformers** | Geração de embeddings para recuperação semântica. |
| **Qdrant Cloud** | Armazenamento e busca vetorial das FAQs e dos fragmentos das apostilas. |
| **FastAPI** | Construção da API e comunicação entre backend e interface. |
| **React** | Desenvolvimento da interface web. |
| **Vite** | Ferramenta de desenvolvimento e build do frontend. |
| **MongoDB** | Persistência opcional de perfis, histórico, progresso e dados de gamificação. |
| **Docker** | Empacotamento e execução da aplicação em ambientes de deploy. |

## Funcionalidades

- Tutoria baseada no método socrático.
- Diagnóstico pedagógico e orientação adaptativa.
- Mecanismo reflexivo para tratamento de situações específicas.
- Recuperação semântica de FAQs e fragmentos das apostilas da EJA.
- Histórico de interações e acompanhamento de dificuldades.
- Trilhas sequenciais de aprendizagem.
- Exercícios com correção e desbloqueio progressivo de aulas.
- Sistema de gamificação, com moedas e sequência de estudos.
- Painel de métricas de uso, latência, tokens e custo estimado.
- Busca de bibliotecas, escolas e unidades do Sesc perto do estudante (botão **Onde estudar**, com `GEOAPIFY_API_KEY`).

## Métricas e monitoramento

O sistema registra informações operacionais para acompanhar o funcionamento da aplicação e o consumo dos recursos computacionais.

Entre as métricas disponíveis estão:

- Quantidade de turnos atendidos.
- Estudantes únicos.
- Origem das respostas: mecanismo reflexivo, equipe de agentes, modo básico ou falha.
- Tempo de resposta e latência das chamadas ao modelo.
- Tokens de entrada e saída.
- Quantidade de chamadas ao modelo.
- Custo estimado de inferência, quando os preços estão configurados.
- Volume, erros e latência das requisições HTTP.

As métricas podem ser consultadas pelo painel da interface, pelo endpoint `GET /api/metricas` ou pelo endpoint `GET /api/metricas/prometheus`.

Os registros de turnos são armazenados em `data/metricas/turnos.jsonl`, e a identificação dos estudantes nas métricas utiliza hash.

Para gerar um relatório em Markdown com esses números, execute `uv run python -m scripts.metricas.relatorio --saida reports/metricas.md`.

Para conhecer as definições, fórmulas e procedimentos de reprodução dos indicadores, consulte [`docs/metricas.md`](docs/metricas.md).

## Arquitetura e estrutura do projeto

```text
calma-ai/
├── src/
│   └── calma_ai/
│       ├── api/              # API FastAPI e contratos
│       ├── config/           # Configurações dos agentes e tarefas
│       ├── knowledge/        # Conteúdo curricular, FAQs e apostilas
│       ├── tools/             # Ferramentas dos agentes e progresso
│       ├── crew.py            # Equipe CrewAI
│       ├── reflexo.py         # Mecanismo reflexivo
│       ├── orquestrador.py    # Fluxo de atendimento
│       └── metricas.py        # Registro e cálculo de métricas
├── frontend/                 # Interface React
├── data/
│   ├── faq/                   # Base de FAQs
│   └── datasets/              # Conjuntos de dados para avaliação
├── scripts/
│   ├── ml/                    # Experimentos de classificação de slides
│   ├── deploy/                # Scripts de deploy e smoke tests
│   └── ci/                    # Configuração de testes
├── notebooks/                 # Datasets e experimentos
├── tests/                     # Testes automatizados
├── docs/                      # Documentação técnica
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

Os experimentos de classificação de slides e os notebooks são frentes separadas do fluxo principal de tutoria.

## Como executar localmente

Para usar o VS Code, com tarefas de um clique, depuração e o relatório de métricas, siga o guia [`docs/vscode.md`](docs/vscode.md).

### Pré-requisitos

- Python 3.10 ou 3.11.
- [uv](https://docs.astral.sh/uv/).
- Node.js 20 ou superior, para executar a interface.
- Chave da API Groq, para habilitar a tutoria completa.
- Credenciais do Qdrant Cloud, para recuperar fragmentos das apostilas.

O MongoDB é opcional na execução local. Sem `MONGODB_URI`, o progresso é armazenado em arquivos JSON locais.

### 1. Clonar o repositório

```bash
git clone https://github.com/19loren/calma-ai.git
cd calma-ai
```

### 2. Instalar as dependências

```bash
pip install uv
uv sync
```

### 3. Configurar as variáveis de ambiente

Copie o arquivo de exemplo:

```bash
cp .env.example .env
```

No Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure no `.env` as credenciais necessárias:

```dotenv
GROQ_API_KEY=sua_chave
CALMA_GROQ_MODEL=qwen/qwen3.8-27b

QDRANT_URL=sua_url
QDRANT_API_KEY=sua_chave
```

Para calcular o custo estimado nas métricas, configure também os preços do modelo:

```dotenv
CALMA_PRECO_ENTRADA_USD_POR_1M=
CALMA_PRECO_SAIDA_USD_POR_1M=
```

Os valores devem corresponder aos preços de entrada e saída do modelo utilizado, em dólares por milhão de tokens.

As credenciais devem permanecer no `.env` e nunca devem ser adicionadas ao repositório.

### 4. Executar o tutor

Para executar somente o mecanismo reflexivo, sem chamadas a modelos de linguagem:

```bash
uv run reflexo
```

Para executar o fluxo completo, com os três agentes:

```bash
uv run crewai run
```

O CLI solicita o identificador do estudante, a dúvida ou tentativa e, opcionalmente, o conteúdo curricular e o contexto do dia a dia.

Para encerrar a conversa, digite `sair` no campo da dúvida.

### 5. Executar a API

Na raiz do projeto, inicie a API:

```bash
uv run api
```

Por padrão, a API ficará disponível em:

`http://127.0.0.1:8000`

A documentação interativa pode ser acessada em:

`http://127.0.0.1:8000/docs`

### 6. Executar a interface web

Em outro terminal:

```bash
cd frontend
npm ci
npm run dev
```

Acesse o endereço apresentado pelo Vite, normalmente:

`http://localhost:5173`

A interface se comunica com a API pelo prefixo `/api`, encaminhado pelo proxy de desenvolvimento para `http://127.0.0.1:8000`.

Para apontar a interface para outro endereço de API, configure `VITE_API_BASE_URL`.

### Execução em uma única porta

Para executar a aplicação servindo a interface e a API na mesma porta, gere primeiro o build do frontend:

```bash
cd frontend
npm ci
npm run build
```

Depois, retorne à raiz do projeto e execute:

```bash
uv run api
```

A interface ficará disponível em `http://127.0.0.1:8000/`, e a API continuará disponível pelas rotas `/api/...`.

## Testes

Os testes automatizados podem ser executados com:

```bash
uv sync --all-groups
uv run pytest
```

Os testes de unidade e integração isolam as dependências externas e não precisam realizar chamadas reais à Groq, ao Qdrant ou ao Hugging Face.

Os testes que dependem de MongoDB utilizam um replica set, necessário para as operações transacionais de progresso e gamificação.

Para executá-los localmente:

```bash
scripts/ci/iniciar_mongo_replicaset.sh
```

Em seguida:

```bash
MONGODB_TEST_URI="mongodb://localhost:27017/?replicaSet=rs0" CALMA_EXIGIR_MONGO=1 uv run pytest
```

### Testes ponta a ponta da interface

```bash
cd frontend
npm ci
npx playwright install chromium
npm run build
npm run e2e
```

Os testes e verificações de integração também são executados pelos fluxos de CI do GitHub Actions.

## Deploy

O projeto possui configuração para execução com Docker Compose, utilizando uma imagem da aplicação e um serviço MongoDB.

Configure as variáveis de ambiente no `.env` e execute:

```bash
docker compose up -d --build
```

A aplicação disponibiliza a interface e a API na porta `8000`, enquanto o MongoDB utiliza um replica set para permitir as operações transacionais de progresso e gamificação.

Os dados persistentes são armazenados nos volumes configurados pelo Docker Compose.

A cada push na branch `main`, o fluxo de CI testa e publica a imagem Docker no GitHub Container Registry.

Para conhecer as opções de deploy, requisitos de infraestrutura e configurações adicionais, consulte [`docs/deploy.md`](docs/deploy.md).

## Documentação complementar

- [Rodar no VS Code](docs/vscode.md)
- [Documentação da API](docs/api_rest.md)
- [Arquitetura do RAG](docs/arquitetura_rag.md)
- [Métricas e monitoramento](docs/metricas.md)
- [Instruções de deploy](docs/deploy.md)
- [Exemplos de perguntas para testar o tutor](docs/exemplos_perguntas.md)

---

**CalmaAI — tecnologia para apoiar a aprendizagem, respeitando o tempo e a trajetória de cada estudante.**
