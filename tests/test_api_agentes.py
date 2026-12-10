from types import SimpleNamespace

from fastapi.testclient import TestClient

import calma_ai.api.agentes as agentes
from calma_ai.api.contratos import ContextoTurno
from calma_ai.models import Diagnostico, ProximaAcao

CONTEXTO = ContextoTurno(
    student_id="a1", student_question="Quanto é 20% de 90?", subject="mat", everyday_context="mercado"
).model_dump()


def test_health_nao_exige_token():
    assert TestClient(agentes.tutor_app).get("/health").status_code == 200


def test_agente_recusa_chamada_sem_token_valido(monkeypatch):
    monkeypatch.setenv("CALMA_INTERNAL_TOKEN", "segredo")
    cliente = TestClient(agentes.diagnosticador_app)
    assert cliente.post("/diagnosticar", json=CONTEXTO).status_code == 401
    assert cliente.post("/diagnosticar", json=CONTEXTO, headers={"X-Internal-Token": "errado"}).status_code == 401


def test_agente_falha_fechado_sem_token_configurado(monkeypatch):
    monkeypatch.delenv("CALMA_INTERNAL_TOKEN", raising=False)
    resposta = TestClient(agentes.diagnosticador_app).post(
        "/diagnosticar", json=CONTEXTO, headers={"X-Internal-Token": "qualquer"}
    )
    assert resposta.status_code == 503


def test_diagnosticar_devolve_diagnostico(monkeypatch):
    monkeypatch.setenv("CALMA_INTERNAL_TOKEN", "segredo")
    diag = Diagnostico(
        topico="porcentagem", dificuldade_principal="nenhuma", resposta_esperada="18",
        proxima_acao=ProximaAcao.FAZER_PERGUNTA, justificativa="x",
    )
    falsa_equipe = SimpleNamespace(
        tasks_config={"diagnosticar": {"description": "d", "expected_output": "e"}},
        diagnosticador=lambda: object(),
    )
    monkeypatch.setattr(agentes, "CalmaAI", lambda: falsa_equipe)
    monkeypatch.setattr(agentes, "_executar", lambda *a, **k: SimpleNamespace(pydantic=diag))

    resposta = TestClient(agentes.diagnosticador_app).post(
        "/diagnosticar", json=CONTEXTO, headers={"X-Internal-Token": "segredo"}
    )
    assert resposta.status_code == 200
    assert resposta.json()["topico"] == "porcentagem"
