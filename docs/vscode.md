# Rodar o Calma.AI no VS Code

Guia para rodar, depurar e testar o projeto localmente no VS Code, e para usar
as métricas no relatório do projeto. A pasta `.vscode/` do repositório já traz
as tarefas, as configurações de depuração e as extensões recomendadas.

## 1. Instalar as ferramentas (uma vez por computador)

| Ferramenta | Para quê | Como instalar |
| --- | --- | --- |
| [VS Code](https://code.visualstudio.com/) | Editor | Instalador do site |
| [Git](https://git-scm.com/downloads) | Clonar o repositório | Instalador do site |
| [uv](https://docs.astral.sh/uv/) | Python e dependências travadas no `uv.lock` | Comandos abaixo |
| [Node.js 20 LTS](https://nodejs.org/) | Interface React | Instalador do site |

Instalar o uv no Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

No macOS ou Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Feche e abra o terminal depois de instalar. Não é preciso instalar Python à
parte: o uv baixa um Python compatível (3.10 ou 3.11) se o computador não tiver.

O computador precisa de cerca de **4 GB de RAM livres** e **5 GB de disco**:
o tutor carrega o PyTorch, o modelo de embeddings e o classificador de emoções.

## 2. Abrir o projeto

**No Windows, não clone dentro do OneDrive** (`Documentos`, `Área de Trabalho`
e `Imagens` costumam estar dentro dele). O OneDrive sincroniza e trava os
milhares de arquivos de `.venv/`, e o `uv sync` falha com `Acesso negado. (os
error 5)`. Use uma pasta fora dele, como `C:\dev`.

No Windows (PowerShell):

```powershell
mkdir C:\dev
```

```powershell
cd C:\dev
```

Em todos os sistemas:

```bash
git clone https://github.com/19loren/calma-ai.git
```

```bash
cd calma-ai
```

```bash
code .
```

Rode o `git clone` uma vez só, fora de qualquer pasta `calma-ai`: clonar de
dentro do projeto cria uma cópia aninhada em `calma-ai\calma-ai`.

Ao abrir, o VS Code oferece instalar as **extensões recomendadas** (Python,
Debugpy, Ruff, Tailwind, Playwright, DotENV). Aceite.

## 3. Instalar as dependências

**Terminal > Run Task... > Calma: instalar dependências**

A tarefa roda `uv sync --locked --all-groups` (cria `.venv/` com as versões
exatas do `uv.lock`) e `npm ci` em `frontend/`. A primeira vez baixa cerca de
1 GB e leva alguns minutos.

Pelo terminal, o mesmo comando:

```bash
uv sync --locked --all-groups
```

Depois, aperte `Ctrl+Shift+P` > **Python: Select Interpreter** e escolha o
`.venv` do projeto (o VS Code costuma escolhê-lo sozinho).

Não é preciso ativar o `.venv` (`Activate.ps1`): o `uv run` usa o ambiente
certo sozinho. Os comandos deste guia começam com `uv run` por isso.

## 4. Configurar o `.env`

Copie o exemplo uma vez (no Windows, `cp` também funciona no PowerShell):

```bash
cp .env.example .env
```

Abra o `.env` no VS Code e preencha as chaves que tiver.

| Variável | Obrigatória? | Sem ela |
| --- | --- | --- |
| `GROQ_API_KEY` | Não | O tutor responde em **modo básico** (agente reflexo + pergunta-guia), sem LLM |
| `CALMA_PRECO_ENTRADA_USD_POR_1M`, `CALMA_PRECO_SAIDA_USD_POR_1M` | Não | Tokens são contados, custo aparece como "—" |
| `QDRANT_URL`, `QDRANT_API_KEY` | Não | A busca nas apostilas fica desligada; as FAQs locais continuam |
| `MONGODB_URI` | Não | O progresso fica em arquivos JSON em `data/` |
| `GEOAPIFY_API_KEY` | Não | O botão **📍 Onde estudar** (bibliotecas, escolas e Sesc por perto) não aparece |

O `.env` está no `.gitignore`: nunca faça commit dele nem cole chaves no chat
ou em issues.

## 5. Rodar

### Opção A: API + interface em modo desenvolvimento (recomendado)

**Terminal > Run Task... > Calma: rodar tudo** (ou `Ctrl+Shift+B`).

Abre dois terminais lado a lado:

- **Calma: API**, em `http://127.0.0.1:8000` (documentação em `http://127.0.0.1:8000/docs`).
- **Calma: interface (Vite)**, em `http://localhost:5173`, com `/api`
  encaminhado para a porta 8000.

Sem as tarefas, rode cada um num terminal. Na raiz do projeto:

```bash
uv run api
```

Em outro terminal:

```bash
cd frontend
```

```bash
npm run dev
```

Abra `http://localhost:5173`. Mudanças no código da interface aparecem na hora;
mudanças no Python pedem reiniciar a tarefa da API (lixeira no terminal e rodar
de novo).

### Opção B: tudo numa porta só (como no servidor)

1. **Run Task > Calma: build da interface** (gera `frontend/dist`).
2. **Run Task > Calma: API**.
3. Abra `http://127.0.0.1:8000`.

### Opção C: só o terminal, sem interface

Na aba **Run and Debug** (`Ctrl+Shift+D`):

- **Agente reflexo (terminal, sem LLM)**: responde na hora, sem chave nenhuma.
- **Tutor completo (terminal, com Groq)**: os três agentes; precisa da `GROQ_API_KEY`.

## 6. Depurar (breakpoints)

Na aba **Run and Debug**, escolha e aperte `F5`:

| Configuração | O que faz |
| --- | --- |
| **API (debug)** | Sobe a API sob o debugger. Ponha breakpoints em `src/calma_ai/api/__init__.py` ou `orquestrador.py` |
| **Interface no Chrome (debug)** | Sobe o Vite e abre um Chrome ligado ao VS Code; breakpoints nos `.jsx` |
| **Calma: API + interface (debug)** | As duas juntas; parar uma para a outra |
| **Pytest: arquivo aberto** | Roda o arquivo de teste aberto no editor, com breakpoints |

Não rode a tarefa **Calma: API** e a configuração **API (debug)** ao mesmo
tempo: as duas usam a porta 8000.

## 7. Testar

| Como | O que roda |
| --- | --- |
| Aba **Testing** (tubo de ensaio) | Lista os testes do `tests/` e roda um a um, com ▶ |
| **Run Task > Calma: testes do backend** | `uv run pytest` (cerca de 160 testes, sem chamar Groq, Qdrant nem Hugging Face) |
| **Run Task > Calma: testes da interface (e2e)** | Playwright no Chrome e no Pixel 7 emulado; sobe a própria API na porta 8765 |

Os testes que precisam de MongoDB pulam sozinhos se não houver Mongo. No
GitHub Actions eles rodam com um replica set de verdade, em Python 3.10 e 3.11.

### Checklist manual da interface

- [ ] O cabeçalho mostra **Tutor conectado** (ou **modo básico**, sem chave da Groq)
- [ ] "me dá a resposta logo" faz o tutor recusar e devolver uma pergunta
- [ ] A trilha de Matemática abre, a aula aceita respostas e mostra a nota
- [ ] O botão **📊** abre o painel de métricas com os turnos que você acabou de fazer
- [ ] Com `GEOAPIFY_API_KEY`: **📍 Onde estudar** com "Campinas, SP" lista lugares e o "Ver no mapa" abre o endereço
- [ ] Parar a tarefa da API mostra o aviso de conexão; rodar de novo, a interface volta sozinha

## 8. Métricas

As métricas já estão implementadas em `src/calma_ai/metricas.py`. Não é
preciso criar nada para elas funcionarem: cada mensagem atendida grava uma
linha em `data/metricas/turnos.jsonl`, sem o texto da mensagem e com o
estudante pseudonimizado.

| Pedido do projeto | O que é medido | Onde ver |
| --- | --- | --- |
| Métricas de uso | Turnos, estudantes únicos, origem da resposta (reflexo, equipe, básico, falha), matéria, regra reflexa, turnos por dia, taxa de falha | Painel 📊, `GET /api/metricas` |
| Latência | Turno completo e só o LLM: média, p50, p95, p99 e máximo; latência por rota HTTP | Painel 📊, `GET /api/metricas` |
| Tokens | Entrada, saída, cache, total e chamadas ao LLM, somados entre os três agentes | Painel 📊, `GET /api/metricas` |
| Custo | Tokens × preço por milhão do `.env`, em USD, gravado por turno | Painel 📊, `GET /api/metricas` |
| Monitoramento | As mesmas séries em formato Prometheus | `GET /api/metricas/prometheus` |

As fórmulas e definições estão em [`metricas.md`](metricas.md).

### Passo a passo para ter números no relatório

1. **Configure os preços.** Copie os preços de entrada e saída do modelo em
   `CALMA_GROQ_MODEL` da página de preços da Groq para
   `CALMA_PRECO_ENTRADA_USD_POR_1M` e `CALMA_PRECO_SAIDA_USD_POR_1M`. Sem isso,
   o custo fica "—".
2. **Configure a `GROQ_API_KEY`.** Sem ela só aparecem turnos de modo básico, sem
   tokens e sem custo.
3. **Gere uso real.** Rode o projeto (seção 5) e converse com o tutor. As
   perguntas de [`exemplos_perguntas.md`](exemplos_perguntas.md) cobrem as
   regras do reflexo e a equipe de agentes. Use alguns `student_id` diferentes
   para a métrica de estudantes únicos.
4. **Confira no painel 📊** da interface.
5. **Gere o relatório:** **Run Task > Calma: relatório de métricas**. A tarefa
   grava `reports/metricas.md` com as tabelas de uso, latência, tokens, custo e
   turnos por dia, prontas para colar no relatório do projeto.

O mesmo relatório pelo terminal:

```bash
uv run python -m scripts.metricas.relatorio --saida reports/metricas.md
```

Para medir a versão em Docker, copie o arquivo do container e aponte o
relatório para ele:

```bash
docker compose cp app:/app/data/metricas/turnos.jsonl data/metricas-servidor/turnos.jsonl
```

```bash
uv run python -m scripts.metricas.relatorio --pasta data/metricas-servidor
```

`data/metricas/` e `reports/` estão no `.gitignore`: os números ficam no
computador de quem rodou.

### Como acrescentar uma métrica nova

Exemplo: contar quantas vezes o tutor sugeriu abrir o apoio emocional.

1. **Registrar:** em `RegistroMetricas.registrar_turno` (`metricas.py`), aceite
   o novo campo e inclua-o no dicionário do turno. Ele passa a ser gravado no
   `turnos.jsonl`.
2. **Passar o dado:** em `orquestrador.atender_turno`, envie o campo a partir do
   resultado do turno.
3. **Resumir:** em `RegistroMetricas.resumo`, some o campo no bloco `uso`. Se
   for série numérica, exponha também em `prometheus()`.
4. **Mostrar:** acrescente um quadro em `frontend/src/components/MetricsModal.jsx`
   e uma linha em `scripts/metricas/relatorio.py`.
5. **Testar:** um caso em `tests/test_metricas.py`, no estilo dos existentes.
6. **Documentar:** a definição em `docs/metricas.md`.

Nunca grave o texto da mensagem nem o `student_id` puro nas métricas: use o
pseudônimo que o registro já calcula.

## 9. Colocar num servidor

O projeto já tem três caminhos prontos, descritos em [`deploy.md`](deploy.md):

| Caminho | Comando | Quando usar |
| --- | --- | --- |
| Docker Compose | `docker compose up -d --build` | Qualquer máquina ou VPS com Docker e 2 GB de RAM para o app |
| Imagem pronta | `docker run -d -p 8000:8000 --env-file .env ghcr.io/19loren/calma-ai:latest` | Servidor que não deve compilar nada; a imagem é publicada a cada push na `main` |
| Esta máquina | Opção B da seção 5 | Demonstração na apresentação, com o computador ligado |

Depois de subir, confira com (no Windows, pelo **Git Bash** que vem com o Git):

```bash
scripts/deploy/smoke_test.sh http://localhost:8000
```

No PowerShell, um teste rápido é abrir `http://localhost:8000/api/health` no
navegador: deve aparecer `"status": "ok"`.

O `/api/health` informa o commit que está rodando, para saber qual versão está
no ar.

## 10. Problemas comuns

| Sintoma | Causa provável | O que fazer |
| --- | --- | --- |
| `uv: command not found` | Terminal aberto antes de instalar o uv | Feche e abra o VS Code |
| `failed to remove directory ... Acesso negado. (os error 5)` no `uv sync` ou `uv run` | Projeto dentro do OneDrive, ou um Python do `.venv` ainda aberto (API, testes, debug) | Clone fora do OneDrive (seção 2). Na pasta atual: feche o VS Code e os terminais, apague `.venv` e rode `uv sync --locked --all-groups` de novo |
| `Failed to uninstall package ... missing RECORD file` | `.venv` corrompido por uma instalação interrompida | Apague a pasta `.venv` e rode `uv sync --locked --all-groups` |
| `No module named scripts.metricas` | Código antigo, sem o relatório | `git pull` na `main` |
| `O token '&&' não é um separador de instrução válido` | PowerShell 5.1 do Windows | Rode um comando por vez, como neste guia |
| `Address already in use` na porta 8000 | API rodando duas vezes (tarefa e debug) | Pare um dos dois terminais |
| Interface mostra "Não foi possível conectar à API" | A API não está rodando ou ainda carrega os modelos | Espere a linha `Application startup complete` no terminal da API |
| Cabeçalho mostra **modo básico** | Sem `GROQ_API_KEY` no `.env` | Preencha a chave e reinicie a API |
| Aviso `CALMA_INTERNAL_TOKEN não configurado` | Só vale para o modo de microsserviços | Pode ignorar na execução local |
| Primeira mensagem demora | Modelos carregando | Normal; as seguintes são mais rápidas. `CALMA_AQUECER_MODELOS=1` (padrão) carrega na subida |
| Custo "—" no painel | Preços não configurados | Seção 8, passo 1 |
| `npm ci` falha | Node antigo | Instale o Node 20 LTS |
