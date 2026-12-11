"""API pública HTTP do Calma.AI."""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from calma_ai.api.contratos import (
    PADRAO_COTIDIANO,
    PADRAO_SUBJECT,
    TurnoRequest,
    TurnoResponse,
    validar_student_id,
)
from calma_ai.api.orquestrador import (
    atender_turno as atender_turno_http,
    criar_cliente_http,
    ping_agentes,
)
import calma_ai.orquestrador as orquestrador_local
from calma_ai.orquestrador import (
    CONTEUDO_NAO_INFORMADO,
    CONTEXTO_NAO_INFORMADO,
    RespostaTurno,
)
from calma_ai.tools.progresso import (
    carregar_perfil,
    listar_trilha_materia,
    submeter_exercicios_aula,
)

load_dotenv()
LOGGER = logging.getLogger(__name__)
CAMPOS_GABARITO = {"correta_index", "resposta_correta", "gabarito"}


def _usar_agentes_http() -> bool:
    flag = os.getenv("CALMA_USAR_AGENTES_HTTP", "").strip().lower()
    if flag in {"1", "true", "sim"}:
        return True
    if flag in {"0", "false", "nao", "não"}:
        return False
    return any(
        bool(os.getenv(var, "").strip())
        for var in ("CALMA_DIAGNOSTICADOR_URL", "CALMA_TUTOR_URL", "CALMA_REVISOR_URL")
    )


def _validar_id_param(student_id: str) -> str:
    try:
        return validar_student_id(student_id)
    except ValueError as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro


@asynccontextmanager
async def lifespan(app_instancia: FastAPI):
    if os.getenv("CALMA_AQUECER_MODELOS", "1") == "1" and not _usar_agentes_http():
        try:
            from calma_ai.tools.emocao import aquecer_modelo

            await asyncio.to_thread(aquecer_modelo)
        except Exception as erro:
            LOGGER.warning("Não foi possível pré-carregar o modelo de emoções: %s", erro)
    async with criar_cliente_http() as http:
        app_instancia.state.http = http
        yield


app = FastAPI(title="Calma.AI API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class MensagemEstudante(BaseModel):
    student_id: str = Field(min_length=1, max_length=64, examples=["maria_01"])
    mensagem: str = Field(max_length=2000)
    subject: str | None = Field(default=None, max_length=200)
    everyday_context: str | None = Field(default=None, max_length=300)
    etapa_eja: Literal["EF", "EM"] | None = None
    materia: Literal["matematica", "portugues"] | None = None

    @field_validator("student_id")
    @classmethod
    def _validar_student_id(cls, valor: str) -> str:
        return validar_student_id(valor)


class RespostasAula(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    respostas: list[int]

    @field_validator("student_id")
    @classmethod
    def _validar_student_id(cls, valor: str) -> str:
        return validar_student_id(valor)

    @field_validator("respostas")
    @classmethod
    def _validar_respostas_nao_negativas(cls, valores: list[int]) -> list[int]:
        if any(indice < 0 for indice in valores):
            raise ValueError("Os índices das alternativas devem ser maiores ou iguais a zero.")
        return valores


def _sem_gabarito(valor: Any) -> Any:
    if isinstance(valor, dict):
        return {k: _sem_gabarito(v) for k, v in valor.items() if k not in CAMPOS_GABARITO}
    if isinstance(valor, list):
        return [_sem_gabarito(item) for item in valor]
    return valor


def _para_resposta_turno(student_id: str, resp: TurnoResponse) -> RespostaTurno:
    return RespostaTurno(
        student_id=student_id,
        resposta=resp.mensagem,
        origem=resp.origem,
        regra_reflexa=resp.regra_reflexa,
        alerta=resp.abrir_apoio,
        topico=resp.topico,
        proxima_acao=resp.acao,
        sinal_pedagogico=resp.sinal_pedagogico,
        revisor_ajustou=resp.revisor_ajustou,
    )


def _para_turno_response(pub: RespostaTurno) -> TurnoResponse:
    return TurnoResponse(
        origem=pub.origem,
        mensagem=pub.resposta,
        regra_reflexa=pub.regra_reflexa,
        acao=pub.proxima_acao,
        topico=pub.topico,
        sinal_pedagogico=pub.sinal_pedagogico,
        abrir_apoio=pub.alerta,
        revisor_ajustou=pub.revisor_ajustou,
    )


@app.get("/health")
async def health(request: Request, verificar_agentes: bool = Query(default=False)) -> dict[str, Any]:
    modo_http = _usar_agentes_http()
    resposta: dict[str, Any] = {
        "status": "ok",
        "groq_configurado": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "modo_agentes": "http" if modo_http else "local",
    }
    if modo_http or verificar_agentes:
        resposta["agentes"] = await ping_agentes(request.app.state.http)
    return resposta


@app.post("/chat", response_model=RespostaTurno)
async def chat(entrada: MensagemEstudante, request: Request) -> RespostaTurno:
    if _usar_agentes_http():
        turno = TurnoRequest(
            student_id=entrada.student_id,
            message=entrada.mensagem,
            subject=entrada.subject or PADRAO_SUBJECT,
            everyday_context=entrada.everyday_context or PADRAO_COTIDIANO,
        )
        resposta_http = await atender_turno_http(turno, request.app.state.http)
        return _para_resposta_turno(entrada.student_id, resposta_http)

    if entrada.subject is None and entrada.everyday_context is None:
        resultado = await asyncio.to_thread(
            orquestrador_local.responder_estudante,
            entrada.student_id,
            entrada.mensagem,
            entrada.etapa_eja,
            entrada.materia,
        )
    else:
        resultado = await asyncio.to_thread(
            orquestrador_local.atender_turno,
            {
                "student_id": entrada.student_id,
                "student_question": entrada.mensagem,
                "subject": entrada.subject or CONTEUDO_NAO_INFORMADO,
                "everyday_context": entrada.everyday_context or CONTEXTO_NAO_INFORMADO,
                "etapa_eja": entrada.etapa_eja,
                "materia": entrada.materia,
            },
            executar=orquestrador_local.executar_equipe,
        )
    return resultado.publico

@app.post("/api/v1/turnos", response_model=TurnoResponse)
async def criar_turno(req: TurnoRequest, request: Request) -> TurnoResponse:
    if _usar_agentes_http():
        return await atender_turno_http(req, request.app.state.http)

    subject = CONTEUDO_NAO_INFORMADO if req.subject == PADRAO_SUBJECT else req.subject
    context = CONTEXTO_NAO_INFORMADO if req.everyday_context == PADRAO_COTIDIANO else req.everyday_context
    resultado = await asyncio.to_thread(
        orquestrador_local.atender_turno,
        {
            "student_id": req.student_id,
            "student_question": req.message,
            "subject": subject,
            "everyday_context": context,
        },
        executar=orquestrador_local.executar_equipe,
    )
    return _para_turno_response(resultado.publico)


@app.get("/historico/{student_id}")
def historico(student_id: str) -> dict[str, Any]:
    return carregar_perfil(_validar_id_param(student_id))


@app.get("/trilhas/{materia}")
def trilha(materia: str, student_id: str = Query(..., min_length=1, max_length=64)):
    materia_limpa = materia.strip()
    if not materia_limpa:
        raise HTTPException(status_code=422, detail="materia não pode ficar vazia.")
    id_limpo = _validar_id_param(student_id)
    return _sem_gabarito(listar_trilha_materia(materia_limpa, id_limpo))


@app.post("/trilhas/{aula_id}/submeter")
def submeter(aula_id: str, entrada: RespostasAula):
    try:
        return submeter_exercicios_aula(entrada.student_id, aula_id, entrada.respostas)
    except PermissionError as erro:
        raise HTTPException(status_code=403, detail=str(erro)) from erro
    except ValueError as erro:
        status = 404 if "não encontrada" in str(erro) else 422
        raise HTTPException(status_code=status, detail=str(erro)) from erro


def run() -> None:
    import uvicorn

    uvicorn.run("calma_ai.api:app", host="127.0.0.1", port=8000)
