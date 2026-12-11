from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from calma_ai.knowledge import apostilas


def test_busca_filtra_por_etapa_e_materia(monkeypatch):
    ponto = SimpleNamespace(
        id="fragmento-1",
        score=0.87,
        payload={
            "id_fragmento": "EF_MATEMATICA_V01_U01_T01_P017_C001",
            "etapa_eja": "EF",
            "materia": "matematica",
            "volume": 1,
            "unidade": "Os números ao nosso redor",
            "tema": "Utilização dos números",
            "pagina_inicio": 17,
            "pagina_fim": 17,
            "texto": "Texto real da apostila.",
        },
    )

    client = Mock()
    client.query_points.return_value = SimpleNamespace(points=[ponto])

    monkeypatch.setattr(
        apostilas, "_get_qdrant_client", Mock(return_value=client)
    )
    monkeypatch.setattr(apostilas, "_load_model", Mock(return_value=object()))
    monkeypatch.setattr(apostilas, "_model_name", Mock(return_value="modelo-teste"))
    monkeypatch.setattr(
        apostilas,
        "_encode",
        Mock(return_value=np.array([[0.1, 0.2, 0.3]], dtype=np.float32)),
    )
    monkeypatch.setenv("QDRANT_URL", "https://qdrant-teste")
    monkeypatch.setenv("QDRANT_API_KEY", "chave-teste")

    resultados = apostilas.buscar_fragmentos_apostilas(
        "Como usar os números?",
        etapa_eja="EF",
        materia="matematica",
    )

    chamada = client.query_points.call_args.kwargs
    condicoes = chamada["query_filter"].must

    filtros = {
        condicao.key: condicao.match.value
        for condicao in condicoes
    }

    assert chamada["collection_name"] == "eja_apostilas"
    assert filtros == {
        "etapa_eja": "EF",
        "materia": "matematica",
    }
    assert len(resultados) == 1
    assert resultados[0]["texto"] == "Texto real da apostila."
    assert resultados[0]["pagina_inicio"] == 17
    assert resultados[0]["similaridade"] == 0.87

@pytest.mark.parametrize("etapa", ["", "XX", "E F ", "EM/EF"])
def test_busca_rejeita_etapa_invalida(etapa):
    with pytest.raises(ValueError, match="etapa"):
        apostilas.buscar_fragmentos_apostilas(
            "porcentagem",
            etapa_eja=etapa,
            materia="matematica",
        )

@pytest.mark.parametrize("materia", ["", "historia", "Matemática escolar"])
def test_busca_rejeita_materia_invalida(materia):
    with pytest.raises(ValueError, match="matéria"):
        apostilas.buscar_fragmentos_apostilas(
            "porcentagem",
            etapa_eja="EF",
            materia=materia,
        )

def test_busca_rejeita_consulta_vazia():
    with pytest.raises(ValueError, match="consulta"):
        apostilas.buscar_fragmentos_apostilas(
            "   ",
            etapa_eja="EF",
            materia="matematica",
        )

def test_busca_rejeita_limite_invalido():
    with pytest.raises(ValueError, match="limite"):
        apostilas.buscar_fragmentos_apostilas(
            "porcentagem",
            etapa_eja="EF",
            materia="matematica",
            limite=0,
        )
