# syntax=docker/dockerfile:1.7
# Imagem única do Calma.AI: API FastAPI + interface React na mesma porta.
#   docker build -t calma-ai .
#   docker run -p 8000:8000 --env-file .env -v calma-dados:/app/data calma-ai

# ---------- 1. Build da interface ----------
FROM node:20-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---------- 2. Aplicação Python ----------
FROM python:3.11-slim AS runtime

COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    HF_HOME=/opt/hf \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Dependências primeiro (camada reaproveitada enquanto o uv.lock não muda).
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

# Código e dados que a aplicação lê em tempo de execução.
COPY src ./src
COPY data/faq ./data/faq
COPY notebooks/eja_diagnosticador_dataset/data/final/train.jsonl \
     ./notebooks/eja_diagnosticador_dataset/data/final/train.jsonl
COPY scripts/deploy/baixar_modelos.py ./scripts/deploy/baixar_modelos.py
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

# Modelos do Hugging Face embutidos na imagem (BAIXAR_MODELOS=0 para pular).
ARG BAIXAR_MODELOS=1
RUN if [ "$BAIXAR_MODELOS" = "1" ]; then python scripts/deploy/baixar_modelos.py; fi

COPY --from=frontend /app/frontend/dist ./frontend/dist

# Usuário sem privilégios; /app/data guarda progresso (sem Mongo) e métricas.
RUN useradd --create-home --uid 10001 calma \
 && mkdir -p /app/data/estudantes /app/data/metricas \
 && chown -R calma:calma /app/data /opt/hf
USER calma

ARG VERSAO=dev
ENV CALMA_HOST=0.0.0.0 \
    PORT=8000 \
    CALMA_VERSAO=$VERSAO
LABEL org.opencontainers.image.title="calma-ai" \
      org.opencontainers.image.source="https://github.com/19loren/calma-ai" \
      org.opencontainers.image.revision=$VERSAO

EXPOSE 8000
VOLUME ["/app/data"]
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/api/health', timeout=4)"

CMD ["api"]
