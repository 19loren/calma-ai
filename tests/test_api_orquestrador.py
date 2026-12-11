import asyncio
import json

import httpx
import pytest

import calma_ai.api.orquestrador as orq
from calma_ai.api.contratos import TurnoRequest

DIAGNOSTICO = {
    "topico": "porcentagem",
    "dificuldade_principal": "nenhuma",
    "raciocinio_do_estudante_correto": None,
    "resposta_esperada": "18",
    "proxima_acao": "fazer_pergunta",
    "justificativa": "identificar o primeiro passo",
}


@pytest.fixture(autouse=True)
def sem_persistencia(monkeypatch):
    monkeypatch.setattr(orq, "registrar_interacao", lambda *a, **k: None)
    monkeypatch.setattr(orq, "registrar_turno_reflexo", lambda *a, **k: None)


def _rodar(handler, mensagem):
    async def principal():
        transporte = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transporte) as http:
            return await orq.atender_turno(TurnoRequest(student_id="a1", message=mensagem), http)

    return asyncio.run(principal())


def _agentes(revisoes, chamadas):
    fila = list(revisoes)

    def handler(request: httpx.Request) -> httpx.Response:
        chamadas.append((request.url.path, json.loads(request.content)))
        if request.url.path == "/diagnosticar":
            return httpx.Response(200, json=DIAGNOSTICO)
        if request.url.path == "/orientar":
            return httpx.Response(200, json={"mensagem": "Que valor é 20% de 90? Como começar?"})
        if request.url.path == "/revisar":
            return httpx.Response(
                200, json={"mensagem": fila.pop(0), "revelava_resposta": False}
            )
        return httpx.Response(404)

    return handler


def test_crise_resolve_no_reflexo_sem_chamar_agentes():
    def nao_deve_chamar(request):
        raise AssertionError("o reflexo não deveria acionar agentes")

    resposta = _rodar(nao_deve_chamar, "quero me matar")
    assert resposta.origem == "reflexo"
    assert resposta.regra_reflexa == "R1"
    assert resposta.abrir_apoio is True


def test_fluxo_completo_nao_vaza_campos_internos():
    chamadas = []
    resposta = _rodar(_agentes(["Quanto é 10% de 90? Como você chegaria nisso?"], chamadas), "Quanto é 20% de 90?")

    assert [c[0] for c in chamadas] == ["/diagnosticar", "/orientar", "/revisar"]
    assert resposta.origem == "equipe"
    assert resposta.topico == "porcentagem"
    publico = resposta.model_dump_json()
    for campo in ("resposta_esperada", "justificativa", "ajustes", "emocao"):
        assert campo not in publico


def test_guardrail_barra_vazamento_e_pede_nova_revisao():
    chamadas = []
    revisoes = ["O resultado é 18. Entendeu?", "Quanto é 10% de 90? Como você chegaria nisso?"]
    resposta = _rodar(_agentes(revisoes, chamadas), "Quanto é 20% de 90?")

    revisar = [corpo for caminho, corpo in chamadas if caminho == "/revisar"]
    assert len(revisar) == 2
    assert revisar[0]["feedback_guardrail"] is None
    assert revisar[1]["feedback_guardrail"]  # motivo repassado ao revisor
    assert resposta.origem == "equipe"
    assert "18" not in resposta.mensagem


def test_guardrail_esgotado_devolve_resposta_segura():
    resposta = _rodar(_agentes(["É 18. Certo?"] * 3, []), "Quanto é 20% de 90?")
    assert resposta.origem == "falha"
    assert resposta.mensagem == orq.RESPOSTA_SEGURA_FALHA


def test_agente_fora_do_ar_devolve_resposta_segura():
    def fora_do_ar(request):
        return httpx.Response(503)

    resposta = _rodar(fora_do_ar, "Quanto é 20% de 90?")
    assert resposta.origem == "falha"
