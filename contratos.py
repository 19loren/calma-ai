"""Contratos HTTP do Calma.AI.

Dois grupos, de propósito separados:

* Contrato PÚBLICO (``TurnoRequest`` / ``TurnoResponse``): o que o frontend vê.
  Nunca carrega ``resposta_esperada``, ``justificativa`` ou ``emocao``.
* Contrato INTERNO (``ContextoTurno`` e ``Pedido*``): orquestrador <-> agentes.
  Carrega o ``Diagnostico`` completo e por isso só trafega na rede interna,
  protegido por ``X-Internal-Token``.
"""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from calma_ai.models import Diagnostico

PADRAO_SUBJECT = "conteúdo curricular"
PADRAO_COTIDIANO = "contas domésticas, salário, horas extras ou rotina de trabalho"


def validar_student_id(valor: str) -> str:
    """Remove espaços nas pontas e garante um identificador não vazio."""
    limpo = valor.strip()
    if not limpo:
        raise ValueError("student_id não pode ficar vazio.")
    return limpo


# ---------------------------------------------------------------- público
class TurnoRequest(BaseModel):
    student_id: str = Field(
        min_length=1,
        max_length=64,
        description="Código pseudônimo do estudante (nunca o nome real).",
    )
    message: str = Field(max_length=2000, description="Mensagem digitada pelo estudante.")
    subject: str = Field(default=PADRAO_SUBJECT, max_length=200)
    everyday_context: str = Field(default=PADRAO_COTIDIANO, max_length=300)

    @field_validator("student_id")
    @classmethod
    def _student_id_valido(cls, valor: str) -> str:
        return validar_student_id(valor)


class TurnoResponse(BaseModel):
    origem: Literal["reflexo", "equipe", "falha"]
    mensagem: str
    regra_reflexa: str = Field(description="Regra reflexa que decidiu o turno (R1..R7).")
    acao: str | None = None
    topico: str | None = None
    sinal_pedagogico: str | None = None
    abrir_apoio: bool = Field(
        default=False,
        description="True na R1 (crise): a interface deve abrir o card/modal do CVV 188.",
    )
    revisor_ajustou: bool = False


# ---------------------------------------------------------------- interno
class ContextoTurno(BaseModel):
    """Entrada comum aos agentes; espelha as variáveis dos YAMLs de agents/tasks."""

    student_id: str
    student_question: str
    subject: str
    everyday_context: str
    reflex_analysis: str = ""
    reflex_response: str = ""
    eja_fewshot_examples: str = ""


class PedidoOrientacao(BaseModel):
    contexto: ContextoTurno
    diagnostico: Diagnostico


class OrientacaoResposta(BaseModel):
    mensagem: str


class PedidoRevisao(BaseModel):
    contexto: ContextoTurno
    diagnostico: Diagnostico
    mensagem_tutor: str
    feedback_guardrail: str | None = Field(
        default=None,
        description="Motivo pelo qual a tentativa anterior foi barrada pelo guardrail.",
    )
