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