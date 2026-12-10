import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient

import calma_ai.orquestrador as orquestrador
from calma_ai.api import app
from calma_ai.models import Diagnostico, ProximaAcao, RespostaRevisada

ROOT_DIR = Path(__file__).resolve().parents[1]


def _resultado_equipe(mensagem, resposta_esperada="85"):
    diagnostico = Diagnostico(
        topico="porcentagem",
        dificuldade_principal="aplicar a taxa a outros valores",
        raciocinio_do_estudante_correto=True,
        resposta_esperada=resposta_esperada,
        proxima_acao=ProximaAcao.VALIDAR_E_AVANCAR,
        justificativa="acertou o caso de 100 reais",
        sinal_pedagogico="confusao",
    )
    resposta = RespostaRevisada(mensagem=mensagem, revelava_resposta=False)
    return SimpleNamespace(
        tasks_output=[
            SimpleNamespace(pydantic=diagnostico),
            SimpleNamespace(pydantic=None),
            SimpleNamespace(pydantic=resposta),
        ],
        pydantic=resposta,
        raw=mensagem,
    )


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("CALMA_AQUECER_MODELOS", "0")
    monkeypatch.setenv("CALMA_DATA_DIR", str(tmp_path))  # histórico local e isolado
    with TestClient(app) as test_client:
        yield test_client


def _equipe(monkeypatch, mensagem="Boa tentativa! E se a camisa custasse 200 reais, como ficaria?"):
    executar = Mock(return_value=_resultado_equipe(mensagem))
    monkeypatch.setattr(orquestrador, "executar_equipe", executar)
    return executar


def test_health(client):
    resposta = client.get("/health")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "ok"


def test_chat_saudacao_responde_pelo_reflexo_sem_chamar_equipe(client, monkeypatch):
    executar = _equipe(monkeypatch)

    resposta = client.post("/chat", json={"student_id": "maria_01", "mensagem": "Oi, tudo bem?"})

    corpo = resposta.json()
    assert resposta.status_code == 200
    assert corpo["origem"] == "reflexo"
    assert corpo["regra_reflexa"] == "R3"
    assert corpo["alerta"] is False
    executar.assert_not_called()


def test_chat_texto_unico_vai_para_equipe_e_nao_expoe_diagnostico(client, monkeypatch):
    executar = _equipe(monkeypatch)
    texto = (
        "Trabalho em loja e preciso calcular 15% de desconto numa camisa de 100 reais, "
        "tentei subtrair 15 mas fiquei na dúvida se é assim sempre"
    )

    resposta = client.post("/chat", json={"student_id": "maria_01", "mensagem": texto})

    corpo = resposta.json()
    assert resposta.status_code == 200
    assert corpo["origem"] == "equipe"
    assert corpo["resposta"].startswith("Boa tentativa!")
    assert corpo["topico"] == "porcentagem"
    assert corpo["proxima_acao"] == "validar_e_avancar"
    assert "resposta_esperada" not in corpo
    assert "justificativa" not in corpo

    inputs = executar.call_args.args[0]
    assert inputs["student_question"] == texto
    assert inputs["subject"] == orquestrador.CONTEUDO_NAO_INFORMADO
    assert inputs["everyday_context"] == orquestrador.CONTEXTO_NAO_INFORMADO


def test_chat_salva_pergunta_e_resposta_no_historico(client, monkeypatch):
    _equipe(monkeypatch)
    client.post("/chat", json={"student_id": "maria_01", "mensagem": "Como calculo 15% de 100?"})

    historico = client.get("/historico/maria_01").json()["historico"]

    assert historico[-1]["pergunta"] == "Como calculo 15% de 100?"
    assert historico[-1]["resposta_tutor"].startswith("Boa tentativa!")
    assert historico[-1]["origem"] == "equipe"


def test_chat_crise_marca_alerta_e_nao_guarda_o_texto(client, monkeypatch):
    executar = _equipe(monkeypatch)

    corpo = client.post(
        "/chat", json={"student_id": "maria_01", "mensagem": "não quero mais viver"}
    ).json()

    assert corpo["alerta"] is True
    assert corpo["regra_reflexa"] == "R1"
    assert "188" in corpo["resposta"]
    executar.assert_not_called()
    ultimo = client.get("/historico/maria_01").json()["historico"][-1]
    assert "viver" not in ultimo["pergunta"]


def test_chat_bloqueia_vazamento_da_resposta(client, monkeypatch):
    _equipe(monkeypatch, mensagem="O valor final é 85 reais. Entendeu?")

    corpo = client.post(
        "/chat", json={"student_id": "maria_01", "mensagem": "Quanto é 15% de desconto em 100?"}
    ).json()

    assert corpo["origem"] == "falha"
    assert "85" not in corpo["resposta"]


def test_chat_falha_da_equipe_devolve_resposta_segura(client, monkeypatch):
    monkeypatch.setattr(
        orquestrador, "executar_equipe", Mock(side_effect=RuntimeError("Groq fora do ar"))
    )

    corpo = client.post(
        "/chat", json={"student_id": "maria_01", "mensagem": "Como calculo juros simples?"}
    ).json()

    assert corpo["origem"] == "falha"
    assert corpo["resposta"] == orquestrador.RESPOSTA_SEGURA_FALHA


def test_chat_valida_entrada(client):
    assert client.post("/chat", json={"mensagem": "oi"}).status_code == 422
    assert client.post("/chat", json={"student_id": "", "mensagem": "oi"}).status_code == 422


def test_trilha_nao_envia_gabarito(client):
    resposta = client.get("/trilhas/matematica", params={"student_id": "maria_01"})

    aulas = resposta.json()
    assert resposta.status_code == 200
    assert aulas[0]["status"] == "disponivel"
    assert "correta_index" not in json.dumps(aulas)


def test_submeter_aula_corrige_e_libera_proxima(client):
    lote = json.loads(
        (ROOT_DIR / "data/faq/lotes/01_matematica/exercicios.json").read_text(encoding="utf-8")
    )
    aula = lote["aulas"][0]
    respostas = [exercicio["correta_index"] for exercicio in aula["exercicios"]]

    resposta = client.post(
        f"/trilhas/{aula['aula_id']}/submeter",
        json={"student_id": "maria_01", "respostas": respostas},
    )

    corpo = resposta.json()
    assert resposta.status_code == 200
    assert corpo["aprovado"] is True
    assert corpo["acertos"] == len(respostas)


def test_submeter_aula_com_erros_de_entrada(client):
    assert (
        client.post(
            "/trilhas/AULA-INEXISTENTE/submeter",
            json={"student_id": "maria_01", "respostas": [0]},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/trilhas/MAT-M01-A01/submeter",
            json={"student_id": "maria_01", "respostas": [0]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/trilhas/MAT-M01-A01/submeter",
            json={"student_id": "maria_01", "respostas": [-1, 0]},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/trilhas/MAT-M01-A01/submeter",
            json={"student_id": "   ", "respostas": [0, 1]},
        ).status_code
        == 422
    )


def test_validacoes_student_id_em_chat_historico_e_trilhas(client):
    assert client.post("/chat", json={"student_id": "   ", "mensagem": "oi"}).status_code == 422
    assert client.get("/historico/%20%20%20").status_code == 422
    assert client.get("/trilhas/matematica").status_code == 422
    assert client.get("/trilhas/matematica", params={"student_id": "   "}).status_code == 422


def test_turnos_v1_funciona_no_modo_local(client, monkeypatch):
    executar = _equipe(monkeypatch)
    resposta = client.post(
        "/api/v1/turnos",
        json={"student_id": "maria_01", "message": "Como calculo 15% de 100?"},
    )

    corpo = resposta.json()
    assert resposta.status_code == 200
    assert corpo["origem"] == "equipe"
    assert corpo["mensagem"].startswith("Boa tentativa!")
    assert corpo["topico"] == "porcentagem"
    assert corpo["acao"] == "validar_e_avancar"
    assert corpo["abrir_apoio"] is False
    executar.assert_called_once()


def test_chat_delega_para_microsservicos_http_quando_habilitado(client, monkeypatch):
    monkeypatch.setenv("CALMA_USAR_AGENTES_HTTP", "1")
    diagnostico_json = {
        "topico": "porcentagem",
        "dificuldade_principal": "aplicar a taxa",
        "raciocinio_do_estudante_correto": True,
        "resposta_esperada": "85",
        "proxima_acao": "validar_e_avancar",
        "justificativa": "acertou o primeiro passo",
        "sinal_pedagogico": "confusao",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        if request.url.path == "/diagnosticar":
            return httpx.Response(200, json=diagnostico_json)
        if request.url.path == "/orientar":
            return httpx.Response(200, json={"mensagem": "Como ficaria para 200 reais?"})
        if request.url.path == "/revisar":
            return httpx.Response(
                200,
                json={"mensagem": "Muito bem! E se fosse 200 reais?", "revelava_resposta": False},
            )
        return httpx.Response(404)

    monkeypatch.setattr(
        client.app.state,
        "http",
        httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )

    saude = client.get("/health").json()
    assert saude["status"] == "ok"
    assert saude["modo_agentes"] == "http"
    assert saude["agentes"] == {"diagnosticador": "ok", "tutor": "ok", "revisor": "ok"}

    resposta = client.post(
        "/chat",
        json={"student_id": "maria_01", "mensagem": "Como calculo 15% de desconto?"},
    )
    corpo = resposta.json()
    assert resposta.status_code == 200
    assert corpo["origem"] == "equipe"
    assert corpo["resposta"] == "Muito bem! E se fosse 200 reais?"
    assert "resposta_esperada" not in corpo

    historico = client.get("/historico/maria_01").json()["historico"]
    assert historico[-1]["resposta_tutor"] == "Muito bem! E se fosse 200 reais?"
