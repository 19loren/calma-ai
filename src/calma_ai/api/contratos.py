from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

PADRAO_SUBJECT = "conteúdo curricular"
PADRAO_COTIDIANO = "situação do dia a dia"


def validar_student_id(valor: str) -> str:
    if not isinstance(valor, str):
        raise ValueError("student_id precisa ser texto.")
    limpo = valor.strip()
    if not limpo:
        raise ValueError("student_id não pode ficar vazio.")
    if len(limpo) > 64:
        raise ValueError("student_id deve ter no máximo 64 caracteres.")
    return limpo


class TurnoRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=2000)
    subject: str = Field(default=PADRAO_SUBJECT, max_length=200)
    everyday_context: str = Field(default=PADRAO_COTIDIANO, max_length=300)

    @field_validator("student_id")
    @classmethod
    def _validar_student_id(cls, valor: str) -> str:
        return validar_student_id(valor)


class TurnoResponse(BaseModel):
    origem: str
    mensagem: str
    regra_reflexa: str | None = None
    acao: str | None = None
    topico: str | None = None
    sinal_pedagogico: str | None = None
    abrir_apoio: bool = False
    revisor_ajustou: bool = False


class ContextoTurno(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    student_question: str = Field(min_length=1, max_length=2000)
    subject: str = Field(default=PADRAO_SUBJECT, max_length=200)
    everyday_context: str = Field(default=PADRAO_COTIDIANO, max_length=300)
    reflex_analysis: str = ""
    reflex_response: str = ""
    eja_fewshot_examples: str = ""

    @field_validator("student_id")
    @classmethod
    def _validar_student_id(cls, valor: str) -> str:
        return validar_student_id(valor)


class PedidoOrientacao(BaseModel):
    contexto: ContextoTurno
    diagnostico: dict


class OrientacaoResposta(BaseModel):
    mensagem: str


class PedidoRevisao(BaseModel):
    contexto: ContextoTurno
    diagnostico: dict
    mensagem_tutor: str
    feedback_guardrail: str | None = None
