"""Adapta o tutor CrewAI ao contrato público de turnos."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Callable

from calma_ai.crew import CalmaAI, LLMNaoConfigurado, validar_mensagem_final
from calma_ai.knowledge.exemplos_diagnosticador import formatar_exemplos_diagnosticador
from calma_ai.metricas import UsoLLM, modelo_configurado, obter_registro
from calma_ai.models import Diagnostico, RespostaRevisada
from calma_ai.reflexo import decidir
from calma_ai.tools.progresso import registrar_interacao, registrar_turno_reflexo

LOGGER = logging.getLogger(__name__)
CONTEUDO_NAO_INFORMADO = "conteúdo curricular"
CONTEXTO_NAO_INFORMADO = "situação do dia a dia"
ETAPA_PADRAO = "EF"
MATERIA_NAO_INFORMADA = "não informada"
RESPOSTA_SEGURA_FALHA = (
    "Tive um problema técnico para validar a resposta agora. "
    "Você pode tentar novamente em instantes?"
)


@dataclass(frozen=True)
class RespostaTurno:
    student_id: str
    resposta: str
    origem: str
    regra_reflexa: str | None = None
    alerta: bool = False
    topico: str | None = None
    proxima_acao: str | None = None
    sinal_pedagogico: str | None = None
    revisor_ajustou: bool = False


@dataclass(frozen=True)
class ResultadoTurno:
    publico: RespostaTurno
    uso: UsoLLM | None = None
    duracao_llm_ms: float | None = None


ORIGEM_BASICA = "basico"
PERGUNTA_BASICA_PADRAO = (
    "Vamos por partes: o que a questão está pedindo e qual seria o primeiro passo?"
)


def resposta_basica(reflexo: Any) -> str:
    """Resposta determinística (sem LLM), a mesma composição do ``uv run reflexo``."""
    partes = [t for t in (reflexo.resposta, reflexo.pergunta_guia) if t]
    return " ".join(partes) or PERGUNTA_BASICA_PADRAO


def executar_equipe(inputs: dict[str, str]) -> Any:
    return CalmaAI().crew().kickoff(inputs=inputs)


def _resposta_reflexa(student_id: str, pergunta: str, reflexo: Any) -> ResultadoTurno:
    resposta = reflexo.resposta or reflexo.pergunta_guia or ""
    try:
        registrar_turno_reflexo(
            student_id,
            pergunta,
            regra=reflexo.regra,
            acao=reflexo.acao.value,
            resposta_tutor=resposta,
        )
    except Exception:
        LOGGER.exception("Não foi possível salvar o turno reflexo do estudante.")
    return ResultadoTurno(
        RespostaTurno(
            student_id=student_id,
            resposta=resposta,
            origem="reflexo",
            regra_reflexa=reflexo.regra,
            alerta=reflexo.regra == "R1",
        )
    )


def atender_turno(
    inputs: dict[str, str],
    *,
    executar: Callable[[dict[str, str]], Any] | None = None,
    canal: str = "local",
) -> ResultadoTurno:
    """Atende um turno e registra métricas de uso, latência, tokens e custo."""
    inicio = time.perf_counter()
    resultado = _atender_turno(inputs, executar=executar)
    publico = resultado.publico
    try:
        obter_registro().registrar_turno(
            student_id=publico.student_id,
            origem=publico.origem,
            regra_reflexa=publico.regra_reflexa,
            duracao_ms=(time.perf_counter() - inicio) * 1000,
            duracao_llm_ms=resultado.duracao_llm_ms,
            uso=resultado.uso,
            modelo=modelo_configurado() if resultado.uso else None,
            materia=inputs.get("materia"),
            canal=canal,
        )
    except Exception:
        LOGGER.exception("Não foi possível registrar as métricas do turno.")
    return resultado


def _atender_turno(
    inputs: dict[str, str],
    *,
    executar: Callable[[dict[str, str]], Any] | None = None,
) -> ResultadoTurno:
    student_id = inputs["student_id"]
    pergunta = inputs["student_question"]
    reflexo = decidir(
        pergunta,
        assunto_curricular=inputs.get("subject"),
        contexto_cotidiano=inputs.get("everyday_context"),
    )
    if not reflexo.encaminhar_para_equipe:
        return _resposta_reflexa(student_id, pergunta, reflexo)

    contexto = {
        **inputs,
        "etapa_eja": inputs.get("etapa_eja") or ETAPA_PADRAO,
        "materia": inputs.get("materia") or MATERIA_NAO_INFORMADA,
        "reflex_analysis": reflexo.resumo(),
        "reflex_response": reflexo.resposta or "",
        "eja_fewshot_examples": formatar_exemplos_diagnosticador(pergunta),
    }
    inicio_llm = time.perf_counter()
    try:
        resultado = (executar or executar_equipe)(contexto)
    except LLMNaoConfigurado:
        LOGGER.warning("GROQ_API_KEY ausente: respondendo no modo básico (sem LLM).")
        return _resposta_modo_basico(student_id, pergunta, reflexo)
    except Exception:
        LOGGER.exception("Falha ao executar a equipe de tutoria.")
        return ResultadoTurno(
            RespostaTurno(
                student_id=student_id,
                resposta=RESPOSTA_SEGURA_FALHA,
                origem="falha",
                regra_reflexa=reflexo.regra,
            ),
            duracao_llm_ms=(time.perf_counter() - inicio_llm) * 1000,
        )
    medidas = {
        "uso": UsoLLM.de_resultado(resultado),
        "duracao_llm_ms": (time.perf_counter() - inicio_llm) * 1000,
    }

    task_outputs = getattr(resultado, "tasks_output", ())
    resposta = getattr(resultado, "pydantic", None)
    diagnostico = getattr(task_outputs[0], "pydantic", None) if task_outputs else None
    resposta_final = getattr(task_outputs[-1], "pydantic", None) if task_outputs else None
    if (
        not isinstance(diagnostico, Diagnostico)
        or not isinstance(resposta, RespostaRevisada)
        or resposta != resposta_final
    ):
        LOGGER.error("A equipe retornou diagnóstico ou resposta final fora do formato esperado.")
        return ResultadoTurno(
            RespostaTurno(
                student_id=student_id,
                resposta=RESPOSTA_SEGURA_FALHA,
                origem="falha",
                regra_reflexa=reflexo.regra,
            ),
            **medidas,
        )

    valido, motivo = validar_mensagem_final(
        task_outputs[-1],
        resposta_esperada=diagnostico.resposta_esperada,
    )
    if not valido:
        LOGGER.error("Resposta do tutor bloqueada pelo guardrail: %s", motivo)
        return ResultadoTurno(
            RespostaTurno(
                student_id=student_id,
                resposta=RESPOSTA_SEGURA_FALHA,
                origem="falha",
                regra_reflexa=reflexo.regra,
            ),
            **medidas,
        )

    try:
        registrar_interacao(
            student_id,
            pergunta,
            diagnostico,
            resposta_tutor=resposta.mensagem,
            origem="equipe",
        )
    except OSError:
        LOGGER.exception("Não foi possível salvar o progresso do estudante.")

    return ResultadoTurno(
        RespostaTurno(
            student_id=student_id,
            resposta=resposta.mensagem,
            origem="equipe",
            regra_reflexa=reflexo.regra,
            topico=diagnostico.topico,
            proxima_acao=diagnostico.proxima_acao.value,
            sinal_pedagogico=diagnostico.sinal_pedagogico,
            revisor_ajustou=resposta.revelava_resposta,
        ),
        **medidas,
    )


def _resposta_modo_basico(student_id: str, pergunta: str, reflexo: Any) -> ResultadoTurno:
    resposta = resposta_basica(reflexo)
    try:
        registrar_turno_reflexo(
            student_id,
            pergunta,
            regra=reflexo.regra,
            acao=reflexo.acao.value,
            resposta_tutor=resposta,
        )
    except Exception:
        LOGGER.exception("Não foi possível salvar o turno no modo básico.")
    return ResultadoTurno(
        RespostaTurno(
            student_id=student_id,
            resposta=resposta,
            origem=ORIGEM_BASICA,
            regra_reflexa=reflexo.regra,
        )
    )


def responder_estudante(
        student_id: str,
        pergunta: str,
        etapa_eja: str | None = None,
        materia: str | None = None,
        canal: str = "local",
        ) -> ResultadoTurno:
    return atender_turno(
        {
            "student_id": student_id,
            "student_question": pergunta,
            "subject": CONTEUDO_NAO_INFORMADO,
            "everyday_context": CONTEXTO_NAO_INFORMADO,
            "etapa_eja": etapa_eja,
            "materia": materia,
        },
        canal=canal,
    )
