# Colocando o Calma.AI no ar

O projeto vira **uma única imagem Docker** que serve a interface em `/` e a API em
`/api`, na mesma porta (sem CORS, uma URL só). Os modelos de IA (embeddings e
emoções) já vêm dentro da imagem.

| Recurso | Mínimo recomendado |
|---|---|
| RAM | 2 GB (torch + 2 modelos BERT carregados) |
| Disco | ~5 GB para a imagem |
| CPU | 1–2 vCPU (o LLM roda na Groq, não no servidor) |

Sem `GROQ_API_KEY` tudo funciona no **modo básico** (reflexo + perguntas-guia).
Com a chave, a equipe de agentes completa é usada.

## Opção 1 — Qualquer servidor com Docker (VPS, máquina da faculdade, nuvem)

```bash
git clone https://github.com/19loren/calma-ai.git && cd calma-ai
cp .env.example .env        # preencha GROQ_API_KEY, preços e CALMA_METRICAS_SALT
docker compose up -d --build
scripts/deploy/smoke_test.sh http://localhost:8000
```

Sobe o app e um MongoDB 7 em replica set (o progresso usa transações). Os dados
ficam nos volumes `calma-dados` (métricas) e `mongo-dados` (progresso).
Para HTTPS, coloque um proxy reverso na frente (Caddy, Nginx ou o balanceador do
provedor) apontando para a porta 8000.

Atualizar para a versão mais nova:

```bash
git pull && docker compose up -d --build
```

## Opção 2 — Imagem pronta do GitHub Container Registry

A cada push na `main`, o workflow **Imagem Docker** testa a pilha e publica
`ghcr.io/19loren/calma-ai:latest` e `ghcr.io/19loren/calma-ai:sha-<commit>`.
Qualquer serviço que rode containers (Railway, Fly.io, Azure Container Apps,
Google Cloud Run, AWS App Runner) pode usá-la:

```bash
docker run -d -p 8000:8000 --env-file .env -v calma-dados:/app/data ghcr.io/19loren/calma-ai:latest
```

Para rastrear o que está no ar, `GET /api/health` devolve `versao` = commit da imagem.
Para fixar uma versão (reprodutível), use a tag `sha-<commit>` em vez de `latest`.

> O pacote no ghcr.io nasce **privado**. Para servidores externos baixarem sem
> login, torne-o público em GitHub → Packages → calma-ai → Package settings.

## Opção 3 — Render (deploy a partir do GitHub)

O `render.yaml` da raiz é um *Blueprint*: no Render, **New + → Blueprint**, escolha
o repositório e preencha as variáveis pedidas (`GROQ_API_KEY`, preços). O serviço
usa o plano *standard* (2 GB): o plano gratuito (512 MB) não comporta o torch.
O disco persistente guarda métricas e progresso (sem Mongo). Para usar Mongo,
informe `MONGODB_URI` de um cluster em replica set (o MongoDB Atlas é replica set).

## Variáveis

Todas estão documentadas em [`.env.example`](../.env.example). As essenciais em produção:

- `GROQ_API_KEY` — sem ela, modo básico.
- `CALMA_PRECO_ENTRADA_USD_POR_1M` / `CALMA_PRECO_SAIDA_USD_POR_1M` — custo nas métricas.
- `CALMA_METRICAS_SALT` — troque o valor padrão.
- `CALMA_METRICAS_TOKEN` — se as métricas não devem ser públicas.
- `MONGODB_URI` — progresso no Mongo (já configurado no `docker-compose.yml`).

## Verificação

```bash
scripts/deploy/smoke_test.sh https://seu-dominio
```

Confere interface, API, tutor, trilha (com gravação de nota) e métricas. O mesmo
script roda no CI contra a pilha Docker a cada push.
