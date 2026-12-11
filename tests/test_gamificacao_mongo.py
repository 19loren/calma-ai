import os
import uuid
from datetime import date

import pytest
from pymongo import MongoClient

from concurrent.futures import ThreadPoolExecutor

import calma_ai.tools.progresso as progresso


@pytest.fixture
def mongo_teste(monkeypatch):
    uri = os.getenv("MONGODB_TEST_URI", "").strip()

    if not uri:
        # No CI os testes de Mongo são obrigatórios: pular em silêncio
        # esconderia uma regressão na gamificação.
        if os.getenv("CALMA_EXIGIR_MONGO") == "1":
            pytest.fail("MONGODB_TEST_URI é obrigatória quando CALMA_EXIGIR_MONGO=1.")
        pytest.skip("MONGODB_TEST_URI não configurada.")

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

def test_quebra_streak_aplica_penalidade_limitada_mongo(
    mongo_teste, monkeypatch
):
    db = mongo_teste
    inserir_aulas_teste(db)

    estudante_id = f"teste_{uuid.uuid4().hex}"

    db["progresso"].insert_one({
        "estudante_id": estudante_id,
        "gamificacao": {
            "moedas": 3,
            "total_moedas_ganhas": 3,
            "total_moedas_perdidas": 0,
            "streak_atual": 5,
            "maior_streak": 5,
            "marcos_streak_premiados": [14],
            "ultima_data_estudo": "2026-01-01",
        },
        "aulas_concluidas": [],
    })

    monkeypatch.setattr(
        progresso,
        "_data_atual_brasilia",
        lambda: date(2026, 1, 3),
    )

    resultado = progresso.submeter_exercicios_aula(
        estudante_id, "AULA-1", [1]
    )

    assert resultado["aprovado"] is True

    perfil = progresso.carregar_perfil(estudante_id)
    gamificacao = perfil["gamificacao"]

    assert gamificacao["moedas"] == 0
    assert gamificacao["total_moedas_ganhas"] == 8
    assert gamificacao["total_moedas_perdidas"] == 8
    assert gamificacao["streak_atual"] == 1
    assert gamificacao["maior_streak"] == 5

    penalidade = db["transacoes_moedas"].find_one({
        "estudante_id": estudante_id,
        "tipo": "penalidade_quebra_streak",
    })

    assert penalidade is not None
    assert penalidade["valor"] == -8

def test_penalidade_nao_se_repete_no_mesmo_dia(
    mongo_teste, monkeypatch
):
    db = mongo_teste
    inserir_aulas_teste(db)

    estudante_id = f"teste_{uuid.uuid4().hex}"

    db["progresso"].insert_one({
        "estudante_id": estudante_id,
        "gamificacao": {
            "moedas": 3,
            "total_moedas_ganhas": 3,
            "total_moedas_perdidas": 0,
            "streak_atual": 5,
            "maior_streak": 5,
            "marcos_streak_premiados": [],
            "ultima_data_estudo": "2026-01-01",
        },
        "aulas_concluidas": [],
    })

    monkeypatch.setattr(
        progresso,
        "_data_atual_brasilia",
        lambda: date(2026, 1, 3),
    )

    progresso.submeter_exercicios_aula(
        estudante_id, "AULA-1", [1]
    )

    progresso.submeter_exercicios_aula(
        estudante_id, "AULA-2", [1]
    )

    perfil = progresso.carregar_perfil(estudante_id)
    gamificacao = perfil["gamificacao"]

    assert gamificacao["moedas"] == 5
    assert gamificacao["total_moedas_ganhas"] == 13
    assert gamificacao["total_moedas_perdidas"] == 8
    assert gamificacao["streak_atual"] == 1

    penalidades = db["transacoes_moedas"].count_documents({
        "estudante_id": estudante_id,
        "tipo": "penalidade_quebra_streak",
    })

    assert penalidades == 1


def test_historico_moedas_corresponde_ao_perfil(
    mongo_teste, monkeypatch
):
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
        "aulas_concluidas": [],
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

    historico = list(
        db["transacoes_moedas"].find({
            "estudante_id": estudante_id
        })
    )

    assert len(historico) == 2

    assert {
        (item["tipo"], item["valor"])
        for item in historico
    } == {
        ("recompensa_aula", 5),
        ("bonus_streak", 30),
    }

    assert any(
        item["referencia_id"] == "AULA-1"
        for item in historico
        if item["tipo"] == "recompensa_aula"
    )

    total_historico = sum(
        item["valor"] for item in historico
    )

    assert total_historico == (
        gamificacao["total_moedas_ganhas"]
        - gamificacao["total_moedas_perdidas"]
    )

    assert total_historico == gamificacao["moedas"]


def test_submissao_concorrente_em_materias_diferentes(mongo_teste):
    db = mongo_teste
    inserir_aulas_teste(db)

    db["trilhas"].insert_one({
        "aula_id": "AULA-PORT-1",
        "materia": "portugues",
        "modulo_ordem": 1,
        "aula_ordem": 1,
        "titulo": "Aula teste português",
        "nota_minima_aprovacao": 0.7,
        "exercicios": [
            {
                "exercicio_id": "EX-PORT-1",
                "enunciado": "Qual é a resposta correta?",
                "alternativas": ["Errada", "Correta"],
                "correta_index": 1,
            }
        ],
    })

    estudante_id = f"teste_{uuid.uuid4().hex}"

    with ThreadPoolExecutor(max_workers=2) as executor:
        tarefa_matematica = executor.submit(
            progresso.submeter_exercicios_aula,
            estudante_id,
            "AULA-1",
            [1],
        )

        tarefa_portugues = executor.submit(
            progresso.submeter_exercicios_aula,
            estudante_id,
            "AULA-PORT-1",
            [1],
        )

        resultado_matematica = tarefa_matematica.result()
        resultado_portugues = tarefa_portugues.result()

    assert resultado_matematica["aprovado"] is True
    assert resultado_portugues["aprovado"] is True

    perfil = progresso.carregar_perfil(estudante_id)
    gamificacao = perfil["gamificacao"]

    assert "AULA-1" in perfil["aulas_concluidas"]
    assert "AULA-PORT-1" in perfil["aulas_concluidas"]

    assert gamificacao["moedas"] == 10
    assert gamificacao["total_moedas_ganhas"] == 10
    assert gamificacao["streak_atual"] == 1

    recompensas = db["transacoes_moedas"].count_documents({
        "estudante_id": estudante_id,
        "tipo": "recompensa_aula",
    })

    assert recompensas == 2


def test_trilha_usa_arquivos_versionados_quando_mongo_nao_tem_aulas(mongo_teste):
    # Banco novo: nenhuma aula sincronizada na coleção 'trilhas'.
    trilha = progresso.listar_trilha_materia("matematica", "aluno_sem_sync")
    assert trilha and trilha[0]["aula_id"] == "MAT-M01-A01"
    assert trilha[0]["status"] != "bloqueada"

    resultado = progresso.submeter_exercicios_aula("aluno_sem_sync", "MAT-M01-A01", [1, 2])

    assert resultado["aprovado"] is True
    # A nota vai para o Mongo mesmo com as aulas vindas dos arquivos.
    documento = mongo_teste["progresso"].find_one({"estudante_id": "aluno_sem_sync"})
    assert documento is not None
    assert "MAT-M01-A01" in documento["aulas_concluidas"]
