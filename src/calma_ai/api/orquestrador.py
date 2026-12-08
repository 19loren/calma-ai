"""Coordena os microsserviços HTTP dos agentes da equipe de tutoria."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from types import SimpleNamespace
from typing import TypeVar

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel

from calma_ai.api.contratos import (
    PADRAO_COTIDIANO,
    PADRAO_SUBJECT,
    ContextoTurno,
    OrientacaoResposta,
    PedidoOrientacao,
    PedidoRevisao,
    TurnoRequest,
    TurnoResponse,
)
from calma_ai.crew import validar_mensagem_final
from calma_ai.knowledge.exemplos_diagnosticador import formatar_exemplos_diagnosticador
from calma_ai.models import Diagnostico, RespostaRevisada
from calma_ai.reflexo import AcaoReflexa, decidir
from calma_ai.tools.progresso import registrar_interacao, registrar_turno_reflexo

load_dotenv()
LOGGER = logging.getLogger(__name__)
M = TypeVar("M", bound=BaseModel)
RESPOSTA_SEGURA_FALHA = (
    "Tive um problema técnico para validar a resposta agora. "
    "Você pode tentar novamente em instantes?"
)
MAX_TENTATIVAS_REVISAO = 3


class FalhaAgente(RuntimeError):
    """Um agente ficou fora do ar, excedeu o tempo ou violou o contrato."""


def _url(nome: str, padrao: str) -> str:
    return os.getenv(f"CALMA_{nome}_URL", padrao).rstrip("/")


def _urls() -> dict[str, str]:
    return {
        "diagnosticador": _url("DIAGNOSTICADOR", "http://localhost:8101"),
        "tutor": _url("TUTOR", "http://localhost:8102"),
        "revisor": _url("REVISOR", "http://localhost:8103"),
    }


def _assunto_opcional(valor: str, padrao: str) -> str | None:
    limpo = valor.strip()
    return None if not limpo or limpo == padrao else limpo


async def _chamar(
    http: httpx.AsyncClient, url: str, corpo: BaseModel, modelo: type[M]
) -> M:
    try:
        resposta = await http.post(url, json=corpo.model_dump(mode="json"))
        resposta.raise_for_status()
        return modelo.model_validate(resposta.json())
    except (httpx.HTTPError, ValueError) as exc:
        raise FalhaAgente(f"{url}: {exc}") from exc


async def _revisar_com_guardrail(
    http: httpx.AsyncClient,
    urls: dict[str, str],
    contexto: ContextoTurno,
    diagnostico: Diagnostico,
    mensagem: str,
) -> tuple[RespostaRevisada | None, int]:
    feedback: str | None = None
    for tentativa in range(1, MAX_TENTATIVAS_REVISAO + 1):
        revisada = await _chamar(
            http,
            f"{urls['revisor']}/revisar",
            PedidoRevisao(
                contexto=contexto,
                diagnostico=diagnostico.model_dump(mode="json"),
                mensagem_tutor=mensagem,
                feedback_guardrail=feedback,
            ),
            RespostaRevisada,
        )
        valido, motivo = validar_mensagem_final(
            SimpleNamespace(pydantic=revisada, raw=revisada.model_dump_json()),
            resposta_esperada=diagnostico.resposta_esperada,
        )
        if valido:
            return revisada, tentativa
        LOGGER.warning("Guardrail barrou a tentativa %d: %s", tentativa, motivo)
        feedback, mensagem = str(motivo), revisada.mensagem
    return None, MAX_TENTATIVAS_REVISAO


async def ping_agentes(http: httpx.AsyncClient) -> dict[str, str]:
    async def ping(url: str) -> str:
        try:
            resposta = await http.get(f"{url}/health", timeout=3)
            return "ok" if resposta.is_success else "erro"
        except httpx.HTTPError:
            return "fora_do_ar"

    nomes, urls = zip(*_urls().items())
    status = await asyncio.gather(*(ping(url) for url in urls))
    return dict(zip(nomes, status))


async def atender_turno(req: TurnoRequest, http: httpx.AsyncClient) -> TurnoResponse:
    inicio = time.perf_counter()
    reflexo = decidir(
        req.message,
        assunto_curricular=_assunto_opcional(req.subject, PADRAO_SUBJECT),
        contexto_cotidiano=_assunto_opcional(req.everyday_context, PADRAO_COTIDIANO),
    )
    if not reflexo.encaminhar_para_equipe:
        resposta = reflexo.resposta or reflexo.pergunta_guia or ""
        try:
            await asyncio.to_thread(
                registrar_turno_reflexo,
                req.student_id,
                req.message,
                regra=reflexo.regra,
                acao=reflexo.acao.value,
                resposta_tutor=resposta,
            )
        except Exception:
            LOGGER.exception("Não foi possível salvar o turno reflexo do estudante.")
        return TurnoResponse(
            origem="reflexo",
            mensagem=resposta,
            regra_reflexa=reflexo.regra,
            acao=reflexo.acao.value,
            abrir_apoio=reflexo.acao == AcaoReflexa.ENCAMINHAR_APOIO,
        )

    contexto = ContextoTurno(
        student_id=req.student_id,
        student_question=req.message,
        subject=req.subject,
        everyday_context=req.everyday_context,
        reflex_analysis=reflexo.resumo(),
        reflex_response=reflexo.resposta or "",
        eja_fewshot_examples=formatar_exemplos_diagnosticador(req.message),
    )
    urls = _urls()
    falha = TurnoResponse(
        origem="falha", mensagem=RESPOSTA_SEGURA_FALHA, regra_reflexa=reflexo.regra
    )
    try:
        diagnostico = await _chamar(
            http, f"{urls['diagnosticador']}/diagnosticar", contexto, Diagnostico
        )
        orientacao = await _chamar(
            http,
            f"{urls['tutor']}/orientar",
            PedidoOrientacao(
                contexto=contexto,
                diagnostico=diagnostico.model_dump(mode="json"),
            ),
            OrientacaoResposta,
        )
        revisada, tentativas = await _revisar_com_guardrail(
            http, urls, contexto, diagnostico, orientacao.mensagem
        )
    except FalhaAgente:
        LOGGER.exception("Falha na comunicação com os agentes.")
        return falha
    if revisada is None:
        LOGGER.error("Todas as tentativas de revisão foram barradas pelo guardrail.")
        return falha

    try:
        await asyncio.to_thread(
            registrar_interacao,
            req.student_id,
            req.message,
            diagnostico,
            resposta_tutor=revisada.mensagem,
            origem="equipe",
        )
    except Exception:
        LOGGER.exception("Não foi possível salvar o progresso do estudante.")

    LOGGER.info(
        "turno regra=%s acao=%s topico=%s tentativas_revisao=%d latencia_ms=%d",
        reflexo.regra,
        diagnostico.proxima_acao.value,
        diagnostico.topico,
        tentativas,
        (time.perf_counter() - inicio) * 1000,
    )
    return TurnoResponse(
        origem="equipe",
        mensagem=revisada.mensagem,
        regra_reflexa=reflexo.regra,
        acao=diagnostico.proxima_acao.value,
        topico=diagnostico.topico,
        sinal_pedagogico=diagnostico.sinal_pedagogico,
        revisor_ajustou=revisada.revelava_resposta,
    )


def criar_cliente_http() -> httpx.AsyncClient:
    token = os.getenv("CALMA_INTERNAL_TOKEN", "")
    if not token:
        LOGGER.warning("CALMA_INTERNAL_TOKEN não configurado: os agentes recusarão as chamadas.")
    return httpx.AsyncClient(
        headers={"X-Internal-Token": token},
        timeout=httpx.Timeout(180.0, connect=5.0),
    )
