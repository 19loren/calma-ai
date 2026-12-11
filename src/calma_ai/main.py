import logging
import os
import sys

from crewai import CrewOutput
from crewai.types.streaming import CrewStreamingOutput
from dotenv import load_dotenv

import calma_ai.orquestrador as orquestrador
from calma_ai.crew import CalmaAI
from calma_ai.reflexo import normalizar

LOGGER = logging.getLogger(__name__)
RESPOSTA_SEGURA_FALHA = orquestrador.RESPOSTA_SEGURA_FALHA

PADROES = {
    "student_id": "estudante",
    "subject": "conteúdo curricular",
    "etapa_eja": "EF",
    "everyday_context": "contas domésticas, salário, horas extras ou rotina de trabalho",
}


def _debug_ativo() -> bool:
    return os.getenv("CALMA_DEBUG", "").strip().lower() in {"1", "true", "sim"}


def _perguntar(rotulo: str, padrao: str | None = None) -> str:
    sufixo = f" [{padrao}]" if padrao else ""
    while True:
        valor = input(f"{rotulo}{sufixo}: ").strip()
        if valor:
            return valor
        if padrao is not None:
            return padrao
        print("Este campo é obrigatório.")


def coletar_inputs() -> dict[str, str]:
    while True:
        etapa = _perguntar(
            "Etapa da EJA (EF para Ensino Fundamental ou EM para Ensino Médio)"
        ).upper()

        if etapa in {"EF", "EM"}:
            break

        print("Digite EF ou EM.")

    student_id = _perguntar(
        "Nome ou identificador do estudante", PADROES["student_id"]
    )

    while True:
        materia_informada = _perguntar(
            "Matéria (Matemática ou Português)"
        ).strip().lower()

        materias = {
            "matematica": "matematica",
            "matemática": "matematica",
            "portugues": "portugues",
            "português": "portugues",
        }

        if materia_informada in materias:
            materia = materias[materia_informada]
            break

        print("Digite Matemática ou Português.")

    return {
        "student_id": student_id,
        "etapa_eja": etapa,
        "materia": materia,
        "subject": _perguntar(
            "Conteúdo curricular", PADROES["subject"]
        ),
        "everyday_context": _perguntar(
            "Contexto do dia a dia", PADROES["everyday_context"]
        ),
    }


def executar_equipe(inputs: dict[str, str]) -> CrewOutput | CrewStreamingOutput:
    return CalmaAI().crew().kickoff(inputs=inputs)


def processar_turno(inputs: dict[str, str]) -> None:
    """Atende um turno no terminal usando o mesmo fluxo da API (orquestrador)."""
    resultado = orquestrador.atender_turno(inputs, executar=executar_equipe)
    publico = resultado.publico
    if _debug_ativo():
        print(
            f"\n[debug] origem: {publico.origem} | regra: {publico.regra_reflexa} | "
            f"tópico: {publico.topico} | ação: {publico.proxima_acao}"
        )
        if publico.revisor_ajustou:
            print("[debug] o revisor ajustou uma mensagem que revelava a resposta.")
    if publico.resposta:
        print(f"\nTutor:\n{publico.resposta}\n")


def run() -> None:
    load_dotenv()
    try:
        contexto = coletar_inputs()
        print("\nConversa iniciada. Digite 'sair' para encerrar.\n")
        while True:
            pergunta = _perguntar("Dúvida ou tentativa do estudante")
            if normalizar(pergunta) in {"sair", "exit", "quit"}:
                print("Conversa encerrada.")
                return
            processar_turno({**contexto, "student_question": pergunta})
    except (EOFError, KeyboardInterrupt):
        print("\nConversa encerrada.")


if __name__ == "__main__":
    sys.exit(run())
