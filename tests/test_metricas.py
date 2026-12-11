import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from crewai.types.usage_metrics import UsageMetrics
from fastapi import FastAPI
from fastapi.testclient import TestClient

import calma_ai.api as api
import calma_ai.orquestrador as orquestrador
from calma_ai import metricas
from calma_ai.metricas import RegistroMetricas, UsoLLM, calcular_custo_usd, percentil
from calma_ai.models import Diagnostico, ProximaAcao, RespostaRevisada


# ------------------------------------------------------------- unidades
def test_uso_llm_le_token_usage_do_crewai():
    resultado = SimpleNamespace(
        token_usage=UsageMetrics(
            total_tokens=1500, prompt_tokens=1200, cached_prompt_tokens=200,
            completion_tokens=300, successful_requests=3,
        )
    )
    assert UsoLLM.de_resultado(resultado) == UsoLLM(
        prompt_tokens=1200, completion_tokens=300, cached_prompt_tokens=200,
        total_tokens=1500, requisicoes=3,
    )


def test_uso_llm_aceita_dict_e_ausencia():
    uso = UsoLLM.de_resultado(SimpleNamespace(token_usage={"prompt_tokens": 10, "completion_tokens": 5}))
    assert uso.total_tokens == 15
    assert UsoLLM.de_resultado(SimpleNamespace()) is None


def test_custo_usa_precos_por_milhao_e_exige_os_dois_precos():
    uso = UsoLLM(prompt_tokens=1_000_000, completion_tokens=500_000, total_tokens=1_500_000)
    assert calcular_custo_usd(uso, 0.10, 0.40) == pytest.approx(0.30)
    assert calcular_custo_usd(uso, 0.10, None) is None
    assert calcular_custo_usd(None, 0.10, 0.40) is None


def test_percentil_ranque_mais_proximo():
    valores = list(range(1, 101))
    assert percentil(valores, 50) == 50
    assert percentil(valores, 95) == 95
    assert percentil([], 95) is None


def test_turnos_persistem_sem_identificador_do_estudante(tmp_path, monkeypatch):
    monkeypatch.setenv("CALMA_PRECO_ENTRADA_USD_POR_1M", "1")
    monkeypatch.setenv("CALMA_PRECO_SAIDA_USD_POR_1M", "2")
    registro = RegistroMetricas(tmp_path)
    registro.registrar_turno(
        student_id="maria_01", origem="equipe", duracao_ms=1200, duracao_llm_ms=1100,
        uso=UsoLLM(prompt_tokens=1000, completion_tokens=500, total_tokens=1500, requisicoes=3),
        modelo="modelo-x", materia="matematica",
    )
    registro.registrar_turno(student_id="maria_01", origem="reflexo", duracao_ms=5, regra_reflexa="R3")

    conteudo = (tmp_path / "turnos.jsonl").read_text(encoding="utf-8")
    assert "maria_01" not in conteudo
    linhas = [json.loads(l) for l in conteudo.splitlines()]
    assert linhas[0]["custo_usd"] == pytest.approx(0.002)
    assert linhas[0]["preco_entrada_usd_por_1m"] == 1.0  # preço fica gravado no turno

    # Um novo processo recarrega o histórico das métricas.
    resumo = RegistroMetricas(tmp_path).resumo()
    assert resumo["uso"]["turnos"] == 2
    assert resumo["uso"]["estudantes_unicos"] == 1
    assert resumo["uso"]["por_origem"] == {"equipe": 1, "reflexo": 1}
    assert resumo["tokens"]["total"] == 1500
    assert resumo["tokens"]["media_por_turno_llm"] == 1500
    assert resumo["custo"]["total"] == pytest.approx(0.002)
    assert resumo["latencia"]["llm"]["p50_ms"] == 1100


def test_sem_precos_conta_tokens_e_deixa_custo_nulo(tmp_path, monkeypatch):
    monkeypatch.delenv("CALMA_PRECO_ENTRADA_USD_POR_1M", raising=False)
    monkeypatch.delenv("CALMA_PRECO_SAIDA_USD_POR_1M", raising=False)
    registro = RegistroMetricas(tmp_path)
    registro.registrar_turno(
        student_id="x", origem="equipe", duracao_ms=10,
        uso=UsoLLM(prompt_tokens=10, completion_tokens=5, total_tokens=15),
    )
    resumo = registro.resumo()
    assert resumo["tokens"]["total"] == 15
    assert resumo["custo"]["total"] is None
    assert resumo["custo"]["turnos_sem_preco"] == 1
    assert resumo["custo"]["precos_configurados"] is False


def test_linha_corrompida_nao_derruba_o_carregamento(tmp_path):
    (tmp_path / "turnos.jsonl").write_text('{"origem": "reflexo", "duracao_ms": 1}\nnão é json\n', encoding="utf-8")
    assert RegistroMetricas(tmp_path).resumo()["uso"]["turnos"] == 1


# ------------------------------------------------------------- API
def _resultado_equipe_com_tokens():
    diagnostico = Diagnostico(
        topico="porcentagem", dificuldade_principal="aplicar a taxa",
        resposta_esperada="85", proxima_acao=ProximaAcao.FAZER_PERGUNTA,
        justificativa="teste",
    )
    resposta = RespostaRevisada(mensagem="Boa! E se fossem 200 reais, como ficaria?", revelava_resposta=False)
    return SimpleNamespace(
        tasks_output=[SimpleNamespace(pydantic=diagnostico), SimpleNamespace(pydantic=resposta)],
        pydantic=resposta,
        raw=resposta.mensagem,
        token_usage=UsageMetrics(total_tokens=900, prompt_tokens=700, completion_tokens=200, successful_requests=3),
    )


@pytest.fixture
def client():
    with TestClient(api.app) as test_client:
        yield test_client


def test_chat_registra_latencia_tokens_e_custo(client, monkeypatch):
    monkeypatch.setenv("CALMA_PRECO_ENTRADA_USD_POR_1M", "0.5")
    monkeypatch.setenv("CALMA_PRECO_SAIDA_USD_POR_1M", "1.5")
    monkeypatch.setattr(orquestrador, "executar_equipe", Mock(return_value=_resultado_equipe_com_tokens()))

    assert client.post("/api/chat", json={"student_id": "ana", "mensagem": "Quanto é 15% de 100?", "materia": "matematica"}).status_code == 200
    assert client.post("/chat", json={"student_id": "ana", "mensagem": "oi"}).status_code == 200

    resumo = client.get("/api/metricas").json()
    assert resumo["uso"]["turnos"] == 2
    assert resumo["uso"]["por_origem"] == {"equipe": 1, "reflexo": 1}
    assert resumo["uso"]["por_materia"]["matematica"] == 1
    assert resumo["tokens"] == {
        "turnos_com_llm": 1, "prompt": 700, "completion": 200, "cached_prompt": 0,
        "total": 900, "requisicoes_llm": 3, "media_por_turno_llm": 900.0,
    }
    assert resumo["custo"]["total"] == pytest.approx((700 * 0.5 + 200 * 1.5) / 1e6)
    assert resumo["latencia"]["turno"]["p95_ms"] is not None
    rotas = {(r["metodo"], r["rota"]): r for r in resumo["http"]["rotas"]}
    # /chat e /api/chat são o mesmo endpoint lógico e são agregados juntos.
    assert rotas[("POST", "/chat")]["requisicoes"] == 2
    assert rotas[("POST", "/chat")]["p95_ms"] >= 0


def test_guardrail_bloqueado_ainda_conta_tokens_gastos(client, monkeypatch):
    resultado = _resultado_equipe_com_tokens()
    vazou = RespostaRevisada(mensagem="A resposta é 85. Entendeu?", revelava_resposta=False)
    resultado.pydantic = vazou
    resultado.tasks_output[-1] = SimpleNamespace(pydantic=vazou, raw=vazou.model_dump_json())
    monkeypatch.setattr(orquestrador, "executar_equipe", Mock(return_value=resultado))

    corpo = client.post("/chat", json={"student_id": "ana", "mensagem": "Quanto é 15% de 100?"}).json()

    assert corpo["origem"] == "falha"
    resumo = client.get("/metricas").json()
    assert resumo["tokens"]["total"] == 900
    assert resumo["uso"]["taxa_falha"] == 1.0


def test_sem_chave_groq_responde_no_modo_basico(client, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr("calma_ai.crew.load_dotenv", lambda **_: False)  # ignora .env local

    saude = client.get("/api/health").json()
    corpo = client.post("/api/chat", json={"student_id": "ana", "mensagem": "Como calculo 15% de 80?"}).json()

    assert saude["modo_tutor"] == "basico"
    assert corpo["origem"] == orquestrador.ORIGEM_BASICA
    assert "?" in corpo["resposta"]
    historico = client.get("/historico/ana").json()["historico"]
    assert historico and historico[-1]["resposta_tutor"] == corpo["resposta"]


def test_prometheus_e_token_de_metricas(client, monkeypatch):
    client.post("/chat", json={"student_id": "ana", "mensagem": "oi"})
    texto = client.get("/metricas/prometheus").text
    assert 'calma_turnos_total{origem="reflexo"} 1' in texto
    assert 'calma_http_requisicoes_total{metodo="POST",rota="/chat"} 1' in texto

    monkeypatch.setenv("CALMA_METRICAS_TOKEN", "segredo")
    assert client.get("/metricas").status_code == 401
    assert client.get("/metricas?token=errado").status_code == 401
    assert client.get("/metricas", headers={"X-Metricas-Token": "segredo"}).status_code == 200


def test_metricas_nao_expoem_identificador(client):
    client.post("/chat", json={"student_id": "joana_silva", "mensagem": "oi"})
    assert "joana_silva" not in client.get("/metricas").text


def test_api_serve_o_build_do_frontend(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<div id=root></div>", encoding="utf-8")
    (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "favicon.svg").write_text("<svg/>", encoding="utf-8")
    aplicacao = FastAPI()
    aplicacao.include_router(api.router, prefix="/api")
    api.montar_frontend(aplicacao, tmp_path)
    cliente = TestClient(aplicacao)

    assert cliente.get("/").text == "<div id=root></div>"
    assert cliente.get("/matematica/qualquer-rota-do-spa").text == "<div id=root></div>"
    assert cliente.get("/assets/app.js").text == "console.log(1)"
    assert cliente.get("/favicon.svg").text == "<svg/>"
    assert cliente.get("/api/health").json()["status"] == "ok"
    assert cliente.get("/api/nao-existe").status_code == 404
    assert cliente.get("/../pyproject.toml").text == "<div id=root></div>"


def test_registro_por_pasta_isolado(monkeypatch, tmp_path):
    monkeypatch.setenv("CALMA_METRICAS_DIR", str(tmp_path / "a"))
    a = metricas.obter_registro()
    monkeypatch.setenv("CALMA_METRICAS_DIR", "")
    sem_disco = metricas.obter_registro()
    assert a is not sem_disco and sem_disco.arquivo_turnos is None
