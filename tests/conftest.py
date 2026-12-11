"""Isolamento comum a todos os testes.

Os módulos do projeto chamam ``load_dotenv`` ao serem importados. Sem este
isolamento, um ``.env`` local com chaves reais faria os testes chamarem Groq,
Qdrant ou Mongo de verdade, e um ambiente sem ``.env`` (como o CI) quebraria
testes que só constroem a equipe CrewAI. Cada teste começa com:

- uma chave Groq fictícia (nenhum teste faz chamada real ao LLM);
- Qdrant e Mongo de produção desligados (os testes de Mongo usam
  ``MONGODB_TEST_URI`` e um banco descartável);
- histórico e métricas gravados em pastas temporárias;
- sem pré-carregar modelos de Hugging Face no startup da API.
"""

from __future__ import annotations

import pytest

VARIAVEIS_DE_SERVICOS_REAIS = (
    "MONGODB_URI",
    "QDRANT_URL",
    "QDRANT_API_KEY",
    "CALMA_USAR_AGENTES_HTTP",
    "CALMA_DIAGNOSTICADOR_URL",
    "CALMA_TUTOR_URL",
    "CALMA_REVISOR_URL",
    "GEOAPIFY_API_KEY",
)


@pytest.fixture(autouse=True)
def ambiente_isolado(monkeypatch, tmp_path_factory):
    for nome in VARIAVEIS_DE_SERVICOS_REAIS:
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setenv("CALMA_AQUECER_MODELOS", "0")
    monkeypatch.setenv("CALMA_DATA_DIR", str(tmp_path_factory.mktemp("estudantes")))
    monkeypatch.setenv("CALMA_METRICAS_DIR", str(tmp_path_factory.mktemp("metricas")))
