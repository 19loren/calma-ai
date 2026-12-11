from __future__ import annotations

import logging
import os
from typing import Any

from qdrant_client.models import FieldCondition, Filter, MatchValue

from calma_ai.knowledge.faqs import (
    _encode,
    _get_qdrant_client,
    _load_model,
    _model_name,
)

LOGGER = logging.getLogger(__name__)

COLECAO_PADRAO = "eja_apostilas"
ETAPAS_VALIDAS = {"EF", "EM"}
MATERIAS_VALIDAS = {"matematica", "portugues"}

# recupera frag das apostilas com filtros de etapa e materia
def buscar_fragmentos_apostilas(
    consulta: str,
    *,
    etapa_eja: str,
    materia: str,
    limite: int = 5,
) -> list[dict[str, Any]]:

    if not isinstance(consulta, str) or not consulta.strip():
        raise ValueError("A consulta precisa ser um texto não vazio.")

    etapa = etapa_eja.strip().upper()
    disciplina = materia.strip().lower()

    if etapa not in ETAPAS_VALIDAS:
        raise ValueError("A etapa da EJA precisa ser EF ou EM.")

    if disciplina not in MATERIAS_VALIDAS:
        raise ValueError("A matéria precisa ser matematica ou portugues.")

    if limite < 1:
        raise ValueError("O limite de resultados precisa ser positivo.")

    url = os.getenv("QDRANT_URL", "").strip()
    chave = os.getenv("QDRANT_API_KEY", "").strip()

    if not url or not chave:
        raise RuntimeError(
            "QDRANT_URL ou QDRANT_API_KEY não configurados."
        )

    colecao = os.getenv(
        "CALMA_APOSTILAS_COLLECTION",
        COLECAO_PADRAO,
    ).strip()

    try:
        client = _get_qdrant_client(url, chave)
        modelo = _load_model(_model_name())

        embedding = _encode(modelo, [consulta])[0]

        filtro = Filter(
            must=[
                FieldCondition(
                    key="etapa_eja",
                    match=MatchValue(value=etapa),
                ),
                FieldCondition(
                    key="materia",
                    match=MatchValue(value=disciplina),
                ),
            ]
        )

        limiar = float(
            os.getenv("CALMA_APOSTILAS_MIN_SIMILARITY", "0")
        )

        if not 0 <= limiar <= 1:
            raise ValueError(
                "CALMA_APOSTILAS_MIN_SIMILARITY precisa estar entre 0 e 1."
            )

        pontos = client.query_points(
            collection_name=colecao,
            query=embedding.tolist(),
            query_filter=filtro,
            limit=limite,
            score_threshold=limiar if limiar > 0 else None,
            with_payload=True,
        ).points

        resultados = []

        for ponto in pontos:
            payload = ponto.payload or {}

            resultados.append(
                {
                    "id_fragmento": str(payload.get("id_fragmento", ponto.id)),
                    "etapa_eja": payload.get("etapa_eja"),
                    "materia": payload.get("materia"),
                    "volume": payload.get("volume"),
                    "unidade_id": payload.get("unidade_id"),
                    "unidade": payload.get("unidade"),
                    "tema_id": payload.get("tema_id"),
                    "tema": payload.get("tema"),
                    "tema_id_completo": payload.get("tema_id_completo"),
                    "pagina_inicio": payload.get("pagina_inicio"),
                    "pagina_fim": payload.get("pagina_fim"),
                    "arquivo_pdf": payload.get("arquivo_pdf"),
                    "texto": payload.get("texto", ""),
                    "similaridade": round(float(ponto.score), 4),
                }
            )

        return resultados

    except Exception:
        LOGGER.exception(
            "Falha ao consultar a coleção de apostilas do Qdrant."
        )
        raise
