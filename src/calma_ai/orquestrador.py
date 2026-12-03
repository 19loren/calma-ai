"Orquestrador do Calma.AI: recebe a mensagem e devolve a resposta."

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal

from pydantic import BaseModel

from calma_ai.crew import CalmaAI, validar_mensagem_final
from calma_ai.knowledge.exemplos_diagnosticador import formatar_exemplos_diagnosticador
from calma_ai.models import Diagnostico, RespostaRevisada
from calma_ai.reflexo import DecisaoReflexa, decidir
from calma_ai.tools.progresso import registrar_interacao, registrar_turno_reflexo

LOGGER = logging.getLogger(__name__)

RESPOSTA_SEGURA_FALHA = (
    "Tive um problema técnico para validar a resposta agora. "
    "Você pode tentar novamente em instantes?"
)

# Quando o estudante manda tudo num texto só, ninguém informa a matéria
# nem o contexto. Estes textos avisam os agentes para descobrir na mensagem.
CONTEUDO_NAO_INFORMADO = "não informado; identifique o conteúdo pela própria mensagem do estudante"
CONTEXTO_NAO_INFORMADO = "não informado; use a situação do dia a dia que o estudante contar na mensagem, se houver"

from typing import Literal
from pydantic import BaseModel

class RespostaTurno(BaseModel):
    student_id: str
    resposta: str
    origem: Literal["reflexo", "equipe", "falha"]
    regra_reflexa: str
    alerta: bool = False
    topico: str | None = None
    proxima_acao: str | None = None
    sinal_pedagogico: str | None = None
    revisor_ajustou: bool = False

@dataclass
class ResultadoTurno:
    publico: RespostaTurno
    reflexo: DecisaoReflexa
    diagnostico: Diagnostico | None = None
    arquivo_progresso: Path | None = None

def executar_equipe(inputs: dict[str, str]) -> Any:
    """Liga a equipe CrewAI (diagnosticador -> tutor -> revisor)."""
    return CalmaAI().crew().kickoff(inputs=inputs)


def _informado(valor: str | None, padrao: str) -> str | None:
    """Devolve o valor só se alguém realmente informou (não é o texto padrão)."""
    if not valor or valor == padrao:
        return None
    return valor

def _salvar_turno_reflexo(student_id: str, pergunta: str, reflexo: DecisaoReflexa, resposta: str) -> Path | None:
    try:
        return registrar_turno_reflexo(
            student_id, pergunta, regra=reflexo.regra, acao=reflexo.acao.value, resposta_tutor=resposta
        )
    except OSError:
        LOGGER.exception("Não foi possível salvar o turno reflexo do estudante.")
        return None


def atender_turno(
    inputs: dict[str, str],
    *,
    executar: Callable[[dict[str, str]], Any] = executar_equipe,
) -> ResultadoTurno:
    student_id = inputs["student_id"]
    pergunta = inputs["student_question"]
    # setdefault: se a chave não existir, cria com o texto padrão.
    inputs.setdefault("subject", CONTEUDO_NAO_INFORMADO)
    inputs.setdefault("everyday_context", CONTEXTO_NAO_INFORMADO)

    # 1) Agente reflexivo: regras R1 a R7, sem LLM.
    reflexo = decidir(
        pergunta,
        assunto_curricular=_informado(inputs["subject"], CONTEUDO_NAO_INFORMADO),
        contexto_cotidiano=_informado(inputs["everyday_context"], CONTEXTO_NAO_INFORMADO),
    )

    def falha() -> ResultadoTurno:
        """Resposta segura quando algo dá errado."""
        return ResultadoTurno(
            publico=RespostaTurno(
                student_id=student_id,
                resposta=RESPOSTA_SEGURA_FALHA,
                origem="falha",
                regra_reflexa=reflexo.regra,
            ),
            reflexo=reflexo,
        )

    # Crise, saudação, mensagem vazia ou sem dúvida: o reflexo responde na hora.
    if not reflexo.encaminhar_para_equipe:
        resposta = reflexo.resposta or ""
        return ResultadoTurno(
            publico=RespostaTurno(
                student_id=student_id,
                resposta=resposta,
                origem="reflexo",
                regra_reflexa=reflexo.regra,
                alerta=reflexo.regra == "R1",
            ),
            reflexo=reflexo,
            arquivo_progresso=_salvar_turno_reflexo(student_id, pergunta, reflexo, resposta),
        )

    # 2) Equipe CrewAI. Completa os dados que as tarefas do tasks.yaml usam.
    inputs["reflex_analysis"] = reflexo.resumo()
    inputs["reflex_response"] = reflexo.resposta or ""
    inputs["eja_fewshot_examples"] = formatar_exemplos_diagnosticador(pergunta)

    try:
        resultado = executar(inputs)
    except Exception:
        LOGGER.exception("Falha ao executar a equipe de tutoria.")
        return falha()

    task_outputs = getattr(resultado, "tasks_output", ())
    resposta_final = getattr(resultado, "pydantic", None)
    if not task_outputs:
        LOGGER.error("A equipe não retornou resultados de tarefas.")
        return falha()

    diagnostico = getattr(task_outputs[0], "pydantic", None)
    resposta_ultima_tarefa = getattr(task_outputs[-1], "pydantic", None)
    if (
        not isinstance(diagnostico, Diagnostico)
        or not isinstance(resposta_final, RespostaRevisada)
        or not isinstance(resposta_ultima_tarefa, RespostaRevisada)
        or resposta_final != resposta_ultima_tarefa
    ):
        LOGGER.error("A equipe retornou diagnóstico ou resposta fora do formato esperado.")
        return falha()

    # 3) Guardrail: bloqueia se a mensagem entregar a resposta.
    valido, motivo = validar_mensagem_final(
        task_outputs[-1], resposta_esperada=diagnostico.resposta_esperada
    )
    if not valido:
        LOGGER.error("Resposta do tutor bloqueada pelo guardrail: %s", motivo)
        return falha()

    # 4) Salva o progresso do estudante (agora com a fala do tutor).
    arquivo = None
    try:
        arquivo = registrar_interacao(
        student_id, pergunta, diagnostico, resposta_tutor=resposta_final.mensagem
        )
    except OSError:
        LOGGER.exception("Não foi possível salvar o progresso do estudante.")

    return ResultadoTurno(
        publico=RespostaTurno(
            student_id=student_id,
            resposta=resposta_final.mensagem,
            origem="equipe",
            regra_reflexa=reflexo.regra,
            topico=diagnostico.topico,
            proxima_acao=diagnostico.proxima_acao.value,
            sinal_pedagogico=diagnostico.sinal_pedagogico,
            revisor_ajustou=resposta_final.revelava_resposta,
        ),
        reflexo=reflexo,
        diagnostico=diagnostico,
        arquivo_progresso=arquivo,
    )

def responder_estudante(
    student_id: str,
    mensagem: str,
    *,
    executar: Callable[[dict[str, str]], Any] | None = None,
) -> ResultadoTurno:
    """Recebe um único texto (dúvida + contexto) e devolve o resultado do turno."""
    inputs = {
        "student_id": student_id,
        "student_question": mensagem,
        "subject": CONTEUDO_NAO_INFORMADO,
        "everyday_context": CONTEXTO_NAO_INFORMADO,
    }
    return atender_turno(inputs, executar=executar or executar_equipe)