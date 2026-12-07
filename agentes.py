"""Cada agente da equipe exposto como um microsserviço REST.

Suba um processo por agente (portas sugeridas 8101/8102/8103):

    uvicorn calma_ai.api.agentes:diagnosticador_app --port 8101
    uvicorn calma_ai.api.agentes:tutor_app          --port 8102
    uvicorn calma_ai.api.agentes:revisor_app        --port 8103

Os endpoints são ``def`` (síncronos) de propósito: ``Crew.kickoff()`` bloqueia, e
o FastAPI executa funções síncronas em threadpool, então um estudante não trava os outros.
"""

from __future__ import annotations

import asyncio
import logging
import os
import secrets
from contextlib import asynccontextmanager
from typing import Any

from crewai import Agent, Crew, Process, Task
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from calma_ai.api.contratos import (
    ContextoTurno,
    OrientacaoResposta,
    PedidoOrientacao,
    PedidoRevisao,
)
from calma_ai.crew import CalmaAI
from calma_ai.models import Diagnostico, RespostaRevisada

load_dotenv()
LOGGER = logging.getLogger(__name__)


# ------------------------------------------------------------ segurança
def verificar_token_interno(x_internal_token: str | None = Header(default=None)) -> None:
    """Os agentes recebem/devolvem ``resposta_esperada``: só o orquestrador pode chamá-los."""
    esperado = os.getenv("CALMA_INTERNAL_TOKEN", "")
    if not esperado:
        raise HTTPException(503, "CALMA_INTERNAL_TOKEN não configurado no serviço.")
    recebido = x_internal_token or ""
    if not secrets.compare_digest(recebido.encode(), esperado.encode()):
        raise HTTPException(401, "Token interno inválido.")


# ------------------------------------------------------------ utilidades
def _diagnostico_texto(diagnostico: Diagnostico) -> str:
    """Texto simples (sem chaves) para não conflitar com a interpolação {var} do CrewAI."""
    dados = diagnostico.model_dump(mode="json")
    return "\n".join(f"- {campo}: {valor}" for campo, valor in dados.items())


def _executar(
    agente: Agent,
    descricao: str,
    esperado: str,
    inputs: dict[str, Any],
    saida: type[BaseModel] | None = None,
):
    """Roda um único agente como uma crew de 1 tarefa."""
    opcoes: dict[str, Any] = {"output_pydantic": saida} if saida else {}
    tarefa = Task(description=descricao, expected_output=esperado, agent=agente, **opcoes)
    equipe = Crew(agents=[agente], tasks=[tarefa], process=Process.sequential, verbose=False)
    try:
        return equipe.kickoff(inputs=inputs)
    except Exception as exc:
        LOGGER.exception("Falha ao executar o agente.")
        raise HTTPException(502, "Falha ao executar o agente.") from exc


def _criar_app(titulo: str, aquecer_emocao: bool = False) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if aquecer_emocao and os.getenv("CALMA_AQUECER_MODELOS", "1") == "1":
            try:
                from calma_ai.tools.emocao import aquecer_modelo

                await asyncio.to_thread(aquecer_modelo)
            except Exception:
                LOGGER.exception("Não foi possível pré-carregar o modelo de emoções.")
        yield

    app = FastAPI(title=titulo, lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "servico": titulo}

    return app


# ------------------------------------------------------------ diagnosticador
diagnosticador_app = _criar_app("Calma.AI - Diagnosticador", aquecer_emocao=True)


@diagnosticador_app.post(
    "/diagnosticar",
    response_model=Diagnostico,
    dependencies=[Depends(verificar_token_interno)],
)
def diagnosticar(contexto: ContextoTurno) -> Diagnostico:
    equipe = CalmaAI()  # instância nova por requisição: agentes não compartilham estado
    cfg = equipe.tasks_config["diagnosticar"]
    resultado = _executar(
        equipe.diagnosticador(),
        cfg["description"],
        cfg["expected_output"],
        contexto.model_dump(),
        saida=Diagnostico,
    )
    diagnostico = getattr(resultado, "pydantic", None)
    if not isinstance(diagnostico, Diagnostico):
        raise HTTPException(502, "O diagnosticador não devolveu um Diagnostico válido.")
    return diagnostico


# ------------------------------------------------------------ tutor
tutor_app = _criar_app("Calma.AI - Tutor")


@tutor_app.post(
    "/orientar",
    response_model=OrientacaoResposta,
    dependencies=[Depends(verificar_token_interno)],
)
def orientar(pedido: PedidoOrientacao) -> OrientacaoResposta:
    equipe = CalmaAI()
    cfg = equipe.tasks_config["orientar"]
    # No crew original o diagnóstico chegava via `context: [diagnosticar]`;
    # aqui ele chega no corpo da requisição e é anexado à descrição.
    descricao = (
        cfg["description"]
        + "\n\nDiagnóstico do turno (uso interno; não revele ao estudante):\n"
        + "{diagnostico_texto}"
    )
    inputs = {**pedido.contexto.model_dump(), "diagnostico_texto": _diagnostico_texto(pedido.diagnostico)}
    resultado = _executar(equipe.tutor(), descricao, cfg["expected_output"], inputs)
    mensagem = str(getattr(resultado, "raw", "") or "").strip()
    if not mensagem:
        raise HTTPException(502, "O tutor devolveu uma mensagem vazia.")
    return OrientacaoResposta(mensagem=mensagem)


# ------------------------------------------------------------ revisor
revisor_app = _criar_app("Calma.AI - Revisor")


@revisor_app.post(
    "/revisar",
    response_model=RespostaRevisada,
    dependencies=[Depends(verificar_token_interno)],
)
def revisar(pedido: PedidoRevisao) -> RespostaRevisada:
    equipe = CalmaAI()
    cfg = equipe.tasks_config["revisar"]
    descricao = (
        cfg["description"]
        + "\n\nDiagnóstico (inclui a resposta esperada):\n{diagnostico_texto}"
        + "\n\nMensagem do tutor a revisar:\n{mensagem_tutor}"
        + "\n\nProblema apontado pelo guardrail na tentativa anterior: {feedback_guardrail}"
    )
    inputs = {
        **pedido.contexto.model_dump(),
        "diagnostico_texto": _diagnostico_texto(pedido.diagnostico),
        "mensagem_tutor": pedido.mensagem_tutor,
        "feedback_guardrail": pedido.feedback_guardrail or "nenhum",
    }
    resultado = _executar(
        equipe.revisor(), descricao, cfg["expected_output"], inputs, saida=RespostaRevisada
    )
    resposta = getattr(resultado, "pydantic", None)
    if not isinstance(resposta, RespostaRevisada):
        raise HTTPException(502, "O revisor não devolveu uma RespostaRevisada válida.")
    return resposta
