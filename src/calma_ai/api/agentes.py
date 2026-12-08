"""Microsserviços opcionais e autenticados para cada agente da equipe."""

from __future__ import annotations

import asyncio
import hmac
import os
from typing import Any

from crewai import Crew, Process, Task
from fastapi import Depends, FastAPI, Header, HTTPException

from calma_ai.api.contratos import (
    ContextoTurno,
    OrientacaoResposta,
    PedidoOrientacao,
    PedidoRevisao,
)
from calma_ai.crew import CalmaAI
from calma_ai.models import Diagnostico, RespostaRevisada


def _autorizar(x_internal_token: str | None = Header(default=None)) -> None:
    esperado = os.getenv("CALMA_INTERNAL_TOKEN", "")
    if not esperado:
        raise HTTPException(status_code=503, detail="Serviço interno não configurado.")
    if not x_internal_token or not hmac.compare_digest(x_internal_token, esperado):
        raise HTTPException(status_code=401, detail="Token interno inválido.")


def _executar(
    agente: Any,
    tarefa: Task | dict[str, Any],
    inputs: dict[str, Any],
    output_model: type | None = None,
) -> Any:
    if isinstance(tarefa, dict):
        tarefa = Task(
            config=tarefa,
            agent=agente,
            output_pydantic=output_model,
        )
    return Crew(
        agents=[agente],
        tasks=[tarefa],
        process=Process.sequential,
        verbose=False,
    ).kickoff(inputs=inputs)


def _saida_pydantic(saida: Any, modelo: type) -> Any:
    valor = getattr(saida, "pydantic", None)
    if not isinstance(valor, modelo):
        raise HTTPException(status_code=502, detail="O agente devolveu uma resposta inválida.")
    return valor


def _app_agente(nome: str) -> FastAPI:
    instancia = FastAPI(title=f"Calma.AI - {nome}")

    @instancia.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return instancia


diagnosticador_app = _app_agente("Diagnosticador")
tutor_app = _app_agente("Tutor")
revisor_app = _app_agente("Revisor")


@diagnosticador_app.post("/diagnosticar", response_model=Diagnostico)
async def diagnosticar(
    contexto: ContextoTurno, _: None = Depends(_autorizar)
) -> Diagnostico:
    equipe = CalmaAI()
    agente = equipe.diagnosticador()
    saida = await asyncio.to_thread(
        _executar,
        agente,
        equipe.tasks_config["diagnosticar"],
        contexto.model_dump(),
        Diagnostico,
    )
    return _saida_pydantic(saida, Diagnostico)


@tutor_app.post("/orientar", response_model=OrientacaoResposta)
async def orientar(
    pedido: PedidoOrientacao, _: None = Depends(_autorizar)
) -> OrientacaoResposta:
    equipe = CalmaAI()
    agente = equipe.tutor()
    contexto = pedido.contexto.model_dump()
    contexto["diagnostico"] = pedido.diagnostico
    tarefa = Task(
        description=(
            "Mensagem do estudante: {student_question}\n"
            "Conteúdo: {subject}; contexto cotidiano: {everyday_context}.\n"
            "Diagnóstico: {diagnostico}\n"
            "Pergunta-guia reflexa: {reflex_analysis}\n"
            "Responda em português brasileiro, com empatia e em até 5 frases. "
            "Não revele a resposta final e termine com uma pergunta orientadora."
        ),
        expected_output="Mensagem curta do tutor para o estudante.",
        agent=agente,
    )
    saida = await asyncio.to_thread(_executar, agente, tarefa, contexto)
    mensagem = getattr(saida, "raw", "")
    if not isinstance(mensagem, str) or not mensagem.strip():
        raise HTTPException(status_code=502, detail="O tutor devolveu uma mensagem vazia.")
    return OrientacaoResposta(mensagem=mensagem.strip())


@revisor_app.post("/revisar", response_model=RespostaRevisada)
async def revisar(
    pedido: PedidoRevisao, _: None = Depends(_autorizar)
) -> RespostaRevisada:
    equipe = CalmaAI()
    agente = equipe.revisor()
    tarefa = Task(
        description=(
            "Revise esta mensagem do tutor para garantir que não revele a resposta final, "
            "seja respeitosa, breve e termine com uma pergunta orientadora.\n"
            "Mensagem: {mensagem_tutor}\n"
            "Diagnóstico: {diagnostico}\n"
            "Feedback do guardrail: {feedback_guardrail}\n"
            "Retorne a mensagem revisada e indique se a versão original revelava a resposta."
        ),
        expected_output=(
            "Resposta estruturada com mensagem, revelava_resposta e ajustes."
        ),
        agent=agente,
        output_pydantic=RespostaRevisada,
    )
    saida = await asyncio.to_thread(
        _executar,
        agente,
        tarefa,
        {
            "mensagem_tutor": pedido.mensagem_tutor,
            "diagnostico": pedido.diagnostico,
            "feedback_guardrail": pedido.feedback_guardrail or "Nenhum.",
        },
    )
    return _saida_pydantic(saida, RespostaRevisada)
