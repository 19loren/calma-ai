from __future__ import annotations

import json
import logging
import os
import re
import socket
import tempfile
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from functools import lru_cache
from pathlib import Path
from typing import Any

from crewai.tools import BaseTool
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from calma_ai.models import Diagnostico

LOGGER = logging.getLogger(__name__)
ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(dotenv_path=ROOT_DIR / ".env")

LIMITE_HISTORICO = 50
DEFAULT_DB_NAME = "calma_ai_db"
FUSO_HORARIO = ZoneInfo("America/Sao_Paulo")

# retorna a data atual considerando o horario de brasilia
def _data_atual_brasilia() -> date:

    return datetime.now(FUSO_HORARIO).date()

# atualiza o streak e registra bonus ou penalidade
def _atualizar_streak(perfil: dict[str, Any]) -> list[dict[str, Any]]:

    gamificacao = perfil.setdefault("gamificacao", {})

    gamificacao.setdefault("moedas", 0)
    gamificacao.setdefault("total_moedas_ganhas", 0)
    gamificacao.setdefault("total_moedas_perdidas", 0)
    gamificacao.setdefault("streak_atual", 0)
    gamificacao.setdefault("maior_streak", 0)
    gamificacao.setdefault("marcos_streak_premiados", [])

    hoje = _data_atual_brasilia()
    hoje_texto = hoje.isoformat()

    ultima_data_texto = gamificacao.get("ultima_data_estudo")
    transacoes = []

    if ultima_data_texto:
        ultima_data = date.fromisoformat(ultima_data_texto)
        diferenca = (hoje - ultima_data).days

        if diferenca == 0:
            return transacoes

        if diferenca < 0:
            return transacoes

        if diferenca == 1:
            gamificacao["streak_atual"] += 1

        elif diferenca > 1:
            # penalidade limitada ao saldo disponivel
            perda = min(gamificacao["moedas"], 10)

            gamificacao["moedas"] -= perda
            gamificacao["total_moedas_perdidas"] += perda
            gamificacao["streak_atual"] = 1
            gamificacao["marcos_streak_premiados"] = []

            if perda > 0:
                transacoes.append({
                    "tipo": "penalidade_quebra_streak",
                    "valor": -perda,
                    "referencia_id": f"penalidade_{hoje_texto}",
                })

    else:
        gamificacao["streak_atual"] = 1

    streak = gamificacao["streak_atual"]

    gamificacao["maior_streak"] = max(
        gamificacao["maior_streak"],
        streak,
    )

    # concede 30 moedas a cada 14 dias consecutivos
    marcos = gamificacao["marcos_streak_premiados"]

    if streak % 14 == 0 and streak not in marcos:
        gamificacao["moedas"] += 30
        gamificacao["total_moedas_ganhas"] += 30
        marcos.append(streak)

        transacoes.append({
            "tipo": "bonus_streak",
            "valor": 30,
            "referencia_id": f"bonus_streak_{streak}_{hoje_texto}",
        })

    gamificacao["ultima_data_estudo"] = hoje_texto

    return transacoes


def _force_ipv4() -> None:
    old_getaddrinfo = socket.getaddrinfo
    if getattr(old_getaddrinfo, "_ipv4_forced", False):
        return

    def new_getaddrinfo(*args: Any, **kwargs: Any) -> list[Any]:
        responses = old_getaddrinfo(*args, **kwargs)
        return [r for r in responses if r[0] == socket.AF_INET]

    new_getaddrinfo._ipv4_forced = True  # type: ignore[attr-defined]
    socket.getaddrinfo = new_getaddrinfo


def _usar_mongo() -> bool:
    return bool(os.getenv("MONGODB_URI", "").strip()) and os.getenv("CALMA_DATA_DIR") is None


@lru_cache(maxsize=2)
def _get_mongo_db(uri: str, db_name: str) -> Any:
    from pymongo import MongoClient

    _force_ipv4()
    client = MongoClient(uri, serverSelectionTimeoutMS=10000)
    return client[db_name]


def _db() -> Any | None:
    if not _usar_mongo():
        return None

    uri = os.getenv("MONGODB_URI", "").strip()
    db_name = os.getenv("MONGODB_DB_NAME", DEFAULT_DB_NAME).strip()

    return _get_mongo_db(uri, db_name)


def pasta_dados() -> Path:
    return Path(os.getenv("CALMA_DATA_DIR", ROOT_DIR / "data" / "estudantes"))


def _arquivo_perfil(estudante_id: str) -> Path:
    seguro = re.sub(r"[^a-z0-9_-]+", "-", estudante_id.strip().lower()).strip("-") or "estudante"
    return pasta_dados() / f"{seguro}.json"


def _perfil_padrao(estudante_id: str) -> dict[str, Any]:
    return {
        "estudante_id": estudante_id,
        "conceitos_dominados": [],
        "dificuldades": {},
        "historico": [],
        "aulas_concluidas": [],
        "aula_atual_por_materia": {},
        "notas_exercicios": {},
        "gamificacao": {
            "moedas": 0,
            "total_moedas_ganhas": 0,
            "total_moedas_perdidas": 0,
            "streak_atual": 0,
            "maior_streak": 0,
            "ultima_data_estudo": None,
            "marcos_streak_premiados": [],
        },
    }



def _garantir_campos_perfil(
    perfil: dict[str, Any],
    estudante_id: str,
) -> dict[str, Any]:
    base = _perfil_padrao(estudante_id)
    base.update(perfil)

    gamificacao_base = base["gamificacao"]
    gamificacao_base.update(perfil.get("gamificacao", {}))

    base["gamificacao"] = gamificacao_base

    return base

### revisar + 1x

def _salvar_local_atomico(estudante_id: str, perfil: dict[str, Any]) -> Path:
    arquivo = _arquivo_perfil(estudante_id)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo_temporario: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=arquivo.parent,
            prefix=f".{arquivo.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporario:
            arquivo_temporario = Path(temporario.name)
            json.dump(perfil, temporario, ensure_ascii=False, indent=2)
            temporario.flush()
            os.fsync(temporario.fileno())
        os.replace(arquivo_temporario, arquivo)
    finally:
        if arquivo_temporario is not None and arquivo_temporario.exists():
            arquivo_temporario.unlink()
    return arquivo


# registra as movimentaçoes de moedas no mongo
def _registrar_transacoes_moedas(
    db: Any,
    estudante_id: str,
    transacoes: list[dict[str, Any]],
) -> None:
    
    if not transacoes:
        return

    from pymongo.errors import DuplicateKeyError

    colecao = db["transacoes_moedas"]

    colecao.create_index(
        [
            ("estudante_id", 1),
            ("tipo", 1),
            ("referencia_id", 1),
        ],
        unique=True,
        name="indice_transacoes_gamificacao",
    )

    for transacao in transacoes:
        documento = {
            "estudante_id": estudante_id,
            **transacao,
            "data": datetime.now(FUSO_HORARIO).isoformat(
                timespec="seconds"
            ),
        }

        try:
            colecao.insert_one(documento)
        except DuplicateKeyError:
            LOGGER.info(
                "Transação já registrada: %s",
                transacao["referencia_id"],
            )

def carregar_perfil(estudante_id: str) -> dict[str, Any]:
    db = _db()

    if db is not None:
        doc = db["progresso"].find_one(
            {"estudante_id": estudante_id},
            {"_id": 0},
        )

        perfil = _garantir_campos_perfil(doc or {}, estudante_id)

        aluno = db["alunos"].find_one(
            {"estudante_id": estudante_id},
            {"_id": 0},
        )

        if aluno:
            perfil["dados_cadastrais"] = {
                k: v
                for k, v in aluno.items()
                if k in ("nome_preferido", "profissao", "observacao")
            }

        return perfil

    arquivo = _arquivo_perfil(estudante_id)

    if not arquivo.exists():
        return _perfil_padrao(estudante_id)

    return _garantir_campos_perfil(
        json.loads(arquivo.read_text(encoding="utf-8")),
        estudante_id,
    )

def registrar_interacao(
    estudante_id: str,
    pergunta: str,
    diagnostico: Diagnostico,
    *,
    resposta_tutor: str | None = None,
    origem: str | None = None,
) -> Path | None:
    registro_turno = {
        "data": datetime.now(FUSO_HORARIO).isoformat(timespec="seconds"),
        "topico": diagnostico.topico,
        "pergunta": pergunta,
        "raciocinio_correto": diagnostico.raciocinio_do_estudante_correto,
        "acao": diagnostico.proxima_acao.value,
        "emocao": diagnostico.emocao,
        "sinal_pedagogico": diagnostico.sinal_pedagogico,
    }
    if resposta_tutor is not None:
        registro_turno["resposta_tutor"] = resposta_tutor
    if origem is not None:
        registro_turno["origem"] = origem

    def atualizar_perfil(perfil: dict[str, Any]) -> None:
        dominados = set(perfil.get("conceitos_dominados", []))
        dominados.update(diagnostico.conceitos_dominados)
        perfil["conceitos_dominados"] = sorted(dominados)

        dificuldade = diagnostico.dificuldade_principal.strip()

        if dificuldade and dificuldade.lower() != "nenhuma":
            dificuldades = perfil.setdefault("dificuldades", {})
            dificuldades[dificuldade] = dificuldades.get(dificuldade, 0) + 1

        historico = perfil.setdefault("historico", [])
        historico.append(registro_turno)
        perfil["historico"] = historico[-LIMITE_HISTORICO:]

    db = _db()

    if db is not None:
        def operacao(session: Any) -> None:
            documento = db["progresso"].find_one(
                {"estudante_id": estudante_id},
                {"_id": 0},
                session=session,
            )

            perfil = _garantir_campos_perfil(
                documento or {},
                estudante_id,
            )

            atualizar_perfil(perfil)

            para_salvar = {
                chave: valor
                for chave, valor in perfil.items()
                if chave != "dados_cadastrais"
            }

            db["progresso"].update_one(
                {"estudante_id": estudante_id},
                {"$set": para_salvar},
                upsert=True,
                session=session,
            )

            db["sessoes_tutoria"].insert_one(
                {
                    "estudante_id": estudante_id,
                    **registro_turno,
                },
                session=session,
            )

        with db.client.start_session() as session:
            session.with_transaction(operacao)

        return None

    perfil = carregar_perfil(estudante_id)
    atualizar_perfil(perfil)

    return _salvar_local_atomico(estudante_id, perfil)


def registrar_turno_reflexo(
    estudante_id: str,
    pergunta: str,
    *,
    regra: str,
    acao: str,
    resposta_tutor: str,
) -> Path | None:
    """Registra uma resposta reflexa sem salvar o conteúdo de mensagens de crise."""
    pergunta_salva = "[mensagem de crise omitida]" if regra == "R1" else pergunta
    registro = {
        "data": datetime.now(FUSO_HORARIO).isoformat(timespec="seconds"),
        "pergunta": pergunta_salva,
        "resposta_tutor": resposta_tutor,
        "origem": "reflexo",
        "regra_reflexa": regra,
        "acao": acao,
    }

    db = _db()
    if db is not None:
        db["progresso"].update_one(
            {"estudante_id": estudante_id},
            {
                "$setOnInsert": {"estudante_id": estudante_id},
                "$push": {
                    "historico": {
                        "$each": [registro],
                        "$slice": -LIMITE_HISTORICO,
                    }
                },
            },
            upsert=True,
        )
        db["sessoes_tutoria"].insert_one(
            {"estudante_id": estudante_id, **registro}
        )
        return None

    perfil = carregar_perfil(estudante_id)
    historico = perfil.setdefault("historico", [])
    historico.append(registro)
    perfil["historico"] = historico[-LIMITE_HISTORICO:]
    return _salvar_local_atomico(estudante_id, perfil)


def _carregar_aulas_locais(materia: str | None = None) -> list[dict[str, Any]]:
    pasta_lotes = Path(os.getenv("CALMA_LOTES_DIR", ROOT_DIR / "data" / "faq" / "lotes"))
    if not pasta_lotes.exists():
        return []
    aulas: list[dict[str, Any]] = []
    for arquivo in sorted(pasta_lotes.rglob("exercicios.json")):
        conteudo = json.loads(arquivo.read_text(encoding="utf-8"))
        for aula in conteudo.get("aulas", []):
            if materia is None or aula.get("materia") == materia:
                aulas.append(aula)
    aulas.sort(key=lambda a: (int(a.get("modulo_ordem", 0)), int(a.get("aula_ordem", 0))))
    return aulas


def _buscar_aulas_materia(materia: str) -> list[dict[str, Any]]:
    db = _db()

    if db is not None:
        docs = list(
            db["trilhas"]
            .find({"materia": materia}, {"_id": 0})
            .sort([("modulo_ordem", 1), ("aula_ordem", 1)])
        )
        if docs:
            return docs
        # Mongo ainda sem a coleção 'trilhas' sincronizada (ex.: servidor novo):
        # usa os arquivos versionados, que são a fonte de onde a sincronização copia.

    return _carregar_aulas_locais(materia)


def listar_trilha_materia(materia: str, estudante_id: str) -> list[dict[str, Any]]:
    """Retorna as aulas da matéria em ordem sequencial com status de progressão."""
    aulas = _buscar_aulas_materia(materia)
    perfil = carregar_perfil(estudante_id)
    concluidas = set(perfil.get("aulas_concluidas", []))

    resultado: list[dict[str, Any]] = []
    anterior_concluida = True
    for aula in aulas:
        aula_id = aula["aula_id"]
        if aula_id in concluidas:
            status = "concluida"
            anterior_concluida = True
        elif anterior_concluida:
            status = "disponivel"
            anterior_concluida = False
        else:
            status = "bloqueada"
            anterior_concluida = False

        resultado.append({**aula, "status": status})
    return resultado

def _salvar_submissao_mongo(
    db: Any,
    estudante_id: str,
    aula_id: str,
    materia: str,
    trilha: list[dict[str, Any]],
    aprovado: bool,
    nota: dict[str, Any],
) -> str | None:
    progresso = db["progresso"]
    ledger = db["transacoes_moedas"]

    # garante que cada estudante tenha apenas um perfil
    progresso.create_index(
        [("estudante_id", 1)],
        unique=True,
        name="indice_perfil_estudante",
    )

    # impede transaçoes de moedas duplicadas
    ledger.create_index(
        [
            ("estudante_id", 1),
            ("tipo", 1),
            ("referencia_id", 1),
        ],
        unique=True,
        name="indice_transacoes_gamificacao",
    )

    ids_ordenados = [a["aula_id"] for a in trilha]

    if aula_id not in ids_ordenados:
        raise ValueError(f"Aula '{aula_id}' não encontrada na trilha.")

    def operacao(session: Any) -> str | None:
        documento = progresso.find_one(
            {"estudante_id": estudante_id},
            {"_id": 0},
            session=session,
        )

        perfil = _garantir_campos_perfil(
            documento or {},
            estudante_id,
        )

        perfil.setdefault("notas_exercicios", {})[aula_id] = nota

        transacoes: list[dict[str, Any]] = []
        proxima_aula_id = None

        if aprovado:
            concluidas = perfil.setdefault("aulas_concluidas", [])

            if aula_id not in concluidas:
                indice = ids_ordenados.index(aula_id)

                # confere novamente o desbloqueio dentro da transaçao
                anteriores_pendentes = [
                    anterior
                    for anterior in ids_ordenados[:indice]
                    if anterior not in concluidas
                ]

                if anteriores_pendentes:
                    raise PermissionError(
                        f"A aula '{aula_id}' ainda está bloqueada "
                        f"para '{estudante_id}'."
                    )

                concluidas.append(aula_id)

                gamificacao = perfil.setdefault("gamificacao", {})
                gamificacao["moedas"] = gamificacao.get("moedas", 0) + 5
                gamificacao["total_moedas_ganhas"] = (
                    gamificacao.get("total_moedas_ganhas", 0) + 5
                )

                transacoes.append({
                    "tipo": "recompensa_aula",
                    "valor": 5,
                    "referencia_id": aula_id,
                })

                transacoes.extend(_atualizar_streak(perfil))

            indice = ids_ordenados.index(aula_id)

            if indice + 1 < len(ids_ordenados):
                proxima_aula_id = ids_ordenados[indice + 1]
                perfil.setdefault("aula_atual_por_materia", {})[
                    materia
                ] = proxima_aula_id

        para_salvar = {
            chave: valor
            for chave, valor in perfil.items()
            if chave not in ("dados_cadastrais", "_id")
        }

        progresso.update_one(
            {"estudante_id": estudante_id},
            {"$set": para_salvar},
            upsert=True,
            session=session,
        )

        for transacao in transacoes:
            ledger.insert_one(
                {
                    "estudante_id": estudante_id,
                    **transacao,
                    "data": datetime.now(FUSO_HORARIO).isoformat(
                        timespec="seconds"
                    ),
                },
                session=session,
            )

        return proxima_aula_id

    # o pymongo tenta novamente a transaçao em caso de conflito transitorio
    with db.client.start_session() as session:
        return session.with_transaction(operacao)

def submeter_exercicios_aula(
    estudante_id: str,
    aula_id: str,
    respostas_indices: list[int],
) -> dict[str, Any]:
    """Corrige exercícios, registra a nota e desbloqueia a próxima aula."""

    db = _db()
    aula_encontrada: dict[str, Any] | None = None

    if db is not None:
        aula_encontrada = db["trilhas"].find_one(
            {"aula_id": aula_id},
            {"_id": 0},
        )
    if aula_encontrada is None:
        todas_aulas = _carregar_aulas_locais()
        aula_encontrada = next(
            (a for a in todas_aulas if a["aula_id"] == aula_id),
            None,
        )

    if aula_encontrada is None:
        raise ValueError(f"Aula '{aula_id}' não encontrada na trilha.")

    materia = aula_encontrada["materia"]
    trilha = listar_trilha_materia(materia, estudante_id)
    item_trilha = next(
        (a for a in trilha if a["aula_id"] == aula_id),
        None,
    )

    if item_trilha and item_trilha["status"] == "bloqueada":
        raise PermissionError(
            f"A aula '{aula_id}' ainda está bloqueada para '{estudante_id}'."
        )

    exercicios = aula_encontrada.get("exercicios", [])

    if len(respostas_indices) != len(exercicios):
        raise ValueError(
            f"Esperadas {len(exercicios)} respostas, "
            f"mas foram enviadas {len(respostas_indices)}."
        )

    acertos = 0
    detalhes: list[dict[str, Any]] = []

    for exercicio, resp in zip(exercicios, respostas_indices):
        correta = int(exercicio["correta_index"])
        acertou = int(resp) == correta

        if acertou:
            acertos += 1

        detalhes.append(
            {
                "exercicio_id": exercicio["exercicio_id"],
                "acertou": acertou,
                "resposta_enviada": int(resp),
                "correta_index": correta,
                "dica": "" if acertou else exercicio.get("dica", ""),
            }
        )

    total = len(exercicios)
    aproveitamento = (acertos / total) if total > 0 else 1.0
    nota_minima = float(aula_encontrada.get("nota_minima_aprovacao", 0.7))
    aprovado = aproveitamento >= nota_minima

    
    nota = {
        "acertos": acertos,
        "total": total,
        "aproveitamento": round(aproveitamento, 2),
        "aprovado": aprovado,
        "data": datetime.now(FUSO_HORARIO).isoformat(timespec="seconds"),
    }

    proxima_aula_id: str | None = None

    if db is not None:
        proxima_aula_id = _salvar_submissao_mongo(
            db=db,
            estudante_id=estudante_id,
            aula_id=aula_id,
            materia=materia,
            trilha=trilha,
            aprovado=aprovado,
            nota=nota,
        )

    else:
        # mantem o funcionamento com JSON
        perfil = carregar_perfil(estudante_id)
        perfil.setdefault("notas_exercicios", {})[aula_id] = nota

        if aprovado:
            concluidas = perfil.setdefault("aulas_concluidas", [])

            if aula_id not in concluidas:
                concluidas.append(aula_id)

                gamificacao = perfil.setdefault("gamificacao", {})
                gamificacao["moedas"] = gamificacao.get("moedas", 0) + 5
                gamificacao["total_moedas_ganhas"] = (
                    gamificacao.get("total_moedas_ganhas", 0) + 5
                )

                transacoes_gamificacao = [
                    {
                        "tipo": "recompensa_aula",
                        "valor": 5,
                        "referencia_id": aula_id,
                    }
                ]

                transacoes_gamificacao.extend(_atualizar_streak(perfil))

            ids_ordenados = [a["aula_id"] for a in trilha]
            idx = ids_ordenados.index(aula_id)

            if idx + 1 < len(ids_ordenados):
                proxima_aula_id = ids_ordenados[idx + 1]
                perfil.setdefault("aula_atual_por_materia", {})[
                    materia
                ] = proxima_aula_id

        _salvar_local_atomico(estudante_id, perfil)


    return {
        "aula_id": aula_id,
        "aprovado": aprovado,
        "acertos": acertos,
        "total": total,
        "aproveitamento": round(aproveitamento, 2),
        "proxima_aula_id": proxima_aula_id,
        "detalhes": detalhes,
    }


class PerfilEstudanteInput(BaseModel):
    estudante_id: str = Field(description="Identificador do estudante.")


class PerfilEstudanteTool(BaseTool):
    name: str = "consultar_perfil_estudante"
    description: str = (
        "Retorna o histórico do estudante: conceitos que já domina, dificuldades "
        "recorrentes (com contagem) e as últimas interações. Use para adaptar o "
        "diagnóstico e evitar repetir abordagens que não funcionaram."
    )
    args_schema: type[BaseModel] = PerfilEstudanteInput

    def _run(self, estudante_id: str) -> str:
        perfil = carregar_perfil(estudante_id)

        if not perfil["historico"]:
            return (
                f"Estudante '{estudante_id}' ainda não tem histórico. "
                "Esta é a primeira interação."
            )

        resumo = {**perfil, "historico": perfil["historico"][-5:]}
        return json.dumps(resumo, ensure_ascii=False, indent=2)
