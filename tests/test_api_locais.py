"""Rota GET /locais: busca de bibliotecas, escolas e Sesc pelo Geoapify, sem LLM."""

from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

import calma_ai.api as api
from calma_ai.api import app
from calma_ai.tools import locais


def _geoapify_falso(chamadas, *, geocode=None, falhar=False):
    def responder(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        if falhar:
            raise httpx.ConnectTimeout("sem rede", request=request)
        if request.url.path.endswith("/geocode/search"):
            return httpx.Response(200, json=geocode if geocode is not None else {
                "results": [{"lon": -47.06, "lat": -22.9}]
            })
        categorias = request.url.params["categories"]
        if "library" in categorias:
            return httpx.Response(200, json={"features": [
                {"properties": {"name": "Biblioteca Municipal", "formatted": "Rua A, 10, Campinas"}},
            ]})
        if "education.school" in categorias:
            return httpx.Response(200, json={"features": [
                {"properties": {"name": "EE Professor X", "formatted": "Rua B, Campinas"}},
            ]})
        return httpx.Response(200, json={"features": [
            {"properties": {"name": "Sesc Campinas", "formatted": "Rua C, Campinas"}},
        ]})

    return httpx.Client(transport=httpx.MockTransport(responder))


@pytest.fixture
def chamadas(monkeypatch):
    """Liga a rota a um Geoapify falso com chave configurada."""
    registro = []
    monkeypatch.setenv("GEOAPIFY_API_KEY", "chave-teste")
    monkeypatch.setattr(
        api,
        "BuscarLocaisEducacaoTool",
        lambda: locais.BuscarLocaisEducacaoTool(client=_geoapify_falso(registro)),
    )
    return registro


def test_health_informa_se_a_localizacao_esta_configurada(monkeypatch):
    cliente = TestClient(app)
    assert cliente.get("/api/health").json()["localizacao_configurada"] is False
    monkeypatch.setenv("GEOAPIFY_API_KEY", "chave-teste")
    assert cliente.get("/api/health").json()["localizacao_configurada"] is True


def test_sem_chave_responde_503_sem_inventar_locais():
    resposta = TestClient(app).get("/api/locais", params={"regiao": "Campinas, SP"})
    assert resposta.status_code == 503
    assert "GEOAPIFY_API_KEY" in resposta.json()["detail"]


def test_busca_todas_as_categorias_com_link_de_mapa(chamadas):
    resposta = TestClient(app).get("/api/locais", params={"regiao": "  Campinas,   SP "})

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["regiao"] == "Campinas, SP"
    assert "Confirme horário" in dados["aviso"]
    assert [c["categoria"] for c in dados["categorias"]] == ["biblioteca", "curso_gratuito", "sesc"]
    biblioteca = dados["categorias"][0]["locais"][0]
    assert biblioteca["nome"] == "Biblioteca Municipal"
    assert biblioteca["endereco"] == "Rua A, 10, Campinas"
    consulta = parse_qs(urlparse(biblioteca["mapa_url"]).query)["query"][0]
    assert consulta == "Biblioteca Municipal, Rua A, 10, Campinas"
    # A chave só vai para o Geoapify, nunca para a resposta.
    assert "chave-teste" not in resposta.text
    assert all(req.url.params["apiKey"] == "chave-teste" for req in chamadas)


def test_uma_categoria_e_limite_vao_para_o_geoapify(chamadas):
    resposta = TestClient(app).get(
        "/locais", params={"regiao": "Campinas", "categoria": "biblioteca", "limite": 3}
    )

    assert resposta.status_code == 200
    assert [c["categoria"] for c in resposta.json()["categorias"]] == ["biblioteca"]
    busca = [r for r in chamadas if r.url.path.endswith("/places")]
    assert len(busca) == 1 and busca[0].url.params["limit"] == "3"


def test_regiao_desconhecida_responde_404(monkeypatch):
    monkeypatch.setenv("GEOAPIFY_API_KEY", "chave-teste")
    monkeypatch.setattr(
        api,
        "BuscarLocaisEducacaoTool",
        lambda: locais.BuscarLocaisEducacaoTool(client=_geoapify_falso([], geocode={"results": []})),
    )
    resposta = TestClient(app).get("/api/locais", params={"regiao": "Xyzlândia"})
    assert resposta.status_code == 404
    assert "Xyzlândia" in resposta.json()["detail"]


def test_geoapify_fora_do_ar_responde_502(monkeypatch):
    monkeypatch.setenv("GEOAPIFY_API_KEY", "chave-teste")
    monkeypatch.setattr(
        api,
        "BuscarLocaisEducacaoTool",
        lambda: locais.BuscarLocaisEducacaoTool(client=_geoapify_falso([], falhar=True)),
    )
    resposta = TestClient(app).get("/api/locais", params={"regiao": "Campinas"})
    assert resposta.status_code == 502


@pytest.mark.parametrize(
    "params",
    [{}, {"regiao": "a"}, {"regiao": "Campinas", "categoria": "padaria"}, {"regiao": "Campinas", "limite": 50}],
)
def test_parametros_invalidos_respondem_422(params, monkeypatch):
    monkeypatch.setenv("GEOAPIFY_API_KEY", "chave-teste")
    assert TestClient(app).get("/api/locais", params=params).status_code == 422
