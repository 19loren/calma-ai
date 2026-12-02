import os
import uuid
from datetime import date

import pytest
from pymongo import MongoClient

from concurrent.futures import ThreadPoolExecutor

import calma_ai.tools.progresso as progresso


@pytest.fixture
def mongo_teste(monkeypatch):
    uri = os.getenv("MONGODB_URI", "").strip()

    if not uri:
        pytest.skip("MONGODB_URI não configurada.")

    cliente = MongoClient(uri, serverSelectionTimeoutMS=10000)
    cliente.admin.command("ping")

    nome_banco = f"calma_test_{uuid.uuid4().hex[:16]}"
    db = cliente[nome_banco]

    monkeypatch.setattr(progresso, "_db", lambda: db)

    try:
        yield db
    finally:
        for nome_colecao in db.list_collection_names():
            db[nome_colecao].drop()
        cliente.close()


def inserir_aulas_teste(db):
    db["trilhas"].insert_many([
        {
            "aula_id": "AULA-1",
            "materia": "matematica",
            "modulo_ordem": 1,
            "aula_ordem": 1,
            "titulo": "Aula teste 1",
            "nota_minima_aprovacao": 0.7,
            "exercicios": [
                {
                    "exercicio_id": "EX-1",
                    "enunciado": "Quanto é 1 + 1?",
                    "alternativas": ["1", "2"],
                    "correta_index": 1,
                }
            ],
        },
        {
            "aula_id": "AULA-2",
            "materia": "matematica",
            "modulo_ordem": 1,
            "aula_ordem": 2,
            "titulo": "Aula teste 2",
            "nota_minima_aprovacao": 0.7,
            "exercicios": [
                {
                    "exercicio_id": "EX-2",
                    "enunciado": "Quanto é 2 + 2?",
                    "alternativas": ["3", "4"],
                    "correta_index": 1,
                }
            ],
        },
    ])


def test_aprovacao_garante_recompensa_unica(mongo_teste):
    db = mongo_teste
    inserir_aulas_teste(db)

    estudante_id = f"teste_{uuid.uuid4().hex}"

    resultado = progresso.submeter_exercicios_aula(
        estudante_id, "AULA-1", [1]
    )

    assert resultado["aprovado"] is True
    assert resultado["proxima_aula_id"] == "AULA-2"

    perfil = progresso.carregar_perfil(estudante_id)

    assert "AULA-1" in perfil["aulas_concluidas"]
    assert perfil["gamificacao"]["moedas"] == 5
    assert perfil["gamificacao"]["total_moedas_ganhas"] == 5
    assert perfil["gamificacao"]["streak_atual"] == 1

    resultado_repetido = progresso.submeter_exercicios_aula(
        estudante_id, "AULA-1", [1]
    )

    assert resultado_repetido["aprovado"] is True

    perfil = progresso.carregar_perfil(estudante_id)

    assert perfil["gamificacao"]["moedas"] == 5
    assert perfil["gamificacao"]["total_moedas_ganhas"] == 5
    assert perfil["gamificacao"]["streak_atual"] == 1

    recompensas = db["transacoes_moedas"].count_documents({
        "estudante_id": estudante_id,
        "tipo": "recompensa_aula",
    })

    assert recompensas == 1


def test_bloqueia_aula_futura(mongo_teste):
    db = mongo_teste
    inserir_aulas_teste(db)

    estudante_id = f"teste_{uuid.uuid4().hex}"

    with pytest.raises(PermissionError):
        progresso.submeter_exercicios_aula(
            estudante_id, "AULA-2", [1]
        )

    assert db["progresso"].count_documents({
        "estudante_id": estudante_id
    }) == 0

    assert db["transacoes_moedas"].count_documents({
        "estudante_id": estudante_id
    }) == 0


def test_bonus_de_30_moedas_no_dia_14(mongo_teste, monkeypatch):
    db = mongo_teste
    inserir_aulas_teste(db)

    estudante_id = f"teste_{uuid.uuid4().hex}"

    db["progresso"].insert_one({
        "estudante_id": estudante_id,
        "gamificacao": {
            "moedas": 0,
            "total_moedas_ganhas": 0,
            "total_moedas_perdidas": 0,
            "streak_atual": 13,
            "maior_streak": 13,
            "marcos_streak_premiados": [],
            "ultima_data_estudo": "2026-01-01",
        },
    })

    monkeypatch.setattr(
        progresso,
        "_data_atual_brasilia",
        lambda: date(2026, 1, 2),
    )

    progresso.submeter_exercicios_aula(
        estudante_id, "AULA-1", [1]
    )

    perfil = progresso.carregar_perfil(estudante_id)
    gamificacao = perfil["gamificacao"]

    assert gamificacao["moedas"] == 35
    assert gamificacao["total_moedas_ganhas"] == 35
    assert gamificacao["streak_atual"] == 14

    bonus = db["transacoes_moedas"].find_one({
        "estudante_id": estudante_id,
        "tipo": "bonus_streak",
    })

    assert bonus is not None
    assert bonus["valor"] == 30

def test_submissao_concorrente_garante_recompensa_unica(mongo_teste):
    db = mongo_teste
    inserir_aulas_teste(db)

    estudante_id = f"teste_{uuid.uuid4().hex}"

    with ThreadPoolExecutor(max_workers=2) as executor:
        tarefas = [
            executor.submit(
                progresso.submeter_exercicios_aula,
                estudante_id,
                "AULA-1",
                [1],
            )
            for _ in range(2)
        ]

        resultados = [tarefa.result() for tarefa in tarefas]

    assert all(resultado["aprovado"] for resultado in resultados)

    perfil = progresso.carregar_perfil(estudante_id)
    gamificacao = perfil["gamificacao"]

    assert gamificacao["moedas"] == 5
    assert gamificacao["total_moedas_ganhas"] == 5
    assert gamificacao["streak_atual"] == 1

    recompensas = db["transacoes_moedas"].count_documents({
        "estudante_id": estudante_id,
        "tipo": "recompensa_aula",
    })

    assert recompensas == 1