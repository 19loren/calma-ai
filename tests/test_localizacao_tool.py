from calma_ai.tools import localizacao_tool as lt

def test_localizacao_vazia_pede_referencia():
    r = lt.BuscarRecursosEducacionaisTool().run(localizacao="   ", categoria="biblioteca", limite=5)
    assert "informe uma cidade" in r

def test_busca_formata_resultado(monkeypatch):
    monkeypatch.setattr(lt, "buscar_locais_no_adaptador", lambda **kw: [
        {"nome": "Biblioteca X", "endereco": "Rua Y, Campinas", "categoria": "Bibliotecas públicas",
         "fonte": "Fake", "gratuidade": "Não verificada", "horario": "Não verificado"}
    ])
    r = lt.BuscarRecursosEducacionaisTool().run(localizacao="Campinas, SP", categoria="biblioteca", limite=2)
    assert "Biblioteca X" in r

# --- Adaptador Geoapify (locais.py) -------------------------------------------
import json

import httpx

from calma_ai.tools import locais


def _cliente_falso(chamadas):
    def responder(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        if request.url.path.endswith("/geocode/search"):
            return httpx.Response(200, json={"results": [{"lon": -47.06, "lat": -22.9}]})
        categorias = request.url.params["categories"]
        if "library" in categorias:
            return httpx.Response(200, json={"features": [
                {"properties": {"name": "Biblioteca Municipal", "formatted": "Rua A, Campinas"}},
                {"properties": {"formatted": "sem nome é descartado"}},
            ]})
        return httpx.Response(200, json={"features": [
            {"properties": {"name": "Sesc Campinas", "formatted": "Rua B"}},
            {"properties": {"name": "Clube Qualquer", "formatted": "Rua C"}},
        ]})

    return httpx.Client(transport=httpx.MockTransport(responder))


def test_sem_chave_tool_avisa_que_nao_esta_configurada():
    r = lt.BuscarRecursosEducacionaisTool().run(localizacao="Campinas", categoria="biblioteca", limite=3)
    assert "não está configurada" in r
    assert "Biblioteca" not in r


def test_adaptador_normaliza_resultado_e_nao_inventa_horario():
    chamadas = []
    adaptador = locais.BuscarLocaisEducacaoTool(api_key="k", client=_cliente_falso(chamadas))

    dados = json.loads(adaptador._run(regiao="Campinas, SP", categorias=["biblioteca", "sesc"], max_por_categoria=5))

    assert dados["status"] == "ok"
    assert dados["resultados"]["biblioteca"]["locais"] == [
        {"nome": "Biblioteca Municipal", "endereco": "Rua A, Campinas", "aberto_agora": None}
    ]
    # O filtro de nome do Sesc descarta locais que não são do Sesc.
    assert [l["nome"] for l in dados["resultados"]["sesc"]["locais"]] == ["Sesc Campinas"]
    assert all(req.url.params["apiKey"] == "k" for req in chamadas)


def test_tool_ponta_a_ponta_com_adaptador_real(monkeypatch):
    monkeypatch.setenv("GEOAPIFY_API_KEY", "k")
    original = locais.BuscarLocaisEducacaoTool
    monkeypatch.setattr(
        lt, "BuscarLocaisEducacaoTool", lambda: original(client=_cliente_falso([]))
    )

    r = lt.BuscarRecursosEducacionaisTool().run(localizacao="Campinas", categoria="biblioteca", limite=2)

    assert "Biblioteca Municipal" in r
    assert "Horário: Não verificado" in r
    assert "Gratuidade: Não verificada" in r
