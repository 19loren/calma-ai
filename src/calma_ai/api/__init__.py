"""API pública HTTP do Calma.AI."""

from __future__ import annotations

import asyncio
import hmac
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote_plus

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from calma_ai.api.contratos import (
    PADRAO_COTIDIANO,
    PADRAO_SUBJECT,
    TurnoRequest,
    TurnoResponse,
    validar_student_id,
)
from calma_ai.api.orquestrador import (
    atender_turno as atender_turno_http,
    criar_cliente_http,
    ping_agentes,
)
import calma_ai.orquestrador as orquestrador_local
from calma_ai.crew import llm_configurado
from calma_ai.metricas import obter_registro
from calma_ai.orquestrador import (
    CONTEUDO_NAO_INFORMADO,
    CONTEXTO_NAO_INFORMADO,
    RespostaTurno,
)
from calma_ai.tools.locais import (
    CATEGORIAS as CATEGORIAS_LOCAIS,
    BuscarLocaisEducacaoTool,
    LocalizacaoIndisponivel,
    localizacao_configurada,
)
from calma_ai.tools.progresso import (
    carregar_perfil,
    listar_trilha_materia,
    submeter_exercicios_aula,
)

load_dotenv()
LOGGER = logging.getLogger(__name__)
CAMPOS_GABARITO = {"correta_index", "resposta_correta", "gabarito"}
ROOT_DIR = Path(__file__).resolve().parents[3]
ORIGENS_CORS_PADRAO = "http://localhost:5173,http://127.0.0.1:5173"


def _origens_cors() -> list[str]:
    bruto = os.getenv("CALMA_CORS_ORIGINS", ORIGENS_CORS_PADRAO)
    return [origem.strip() for origem in bruto.split(",") if origem.strip()]


def _pasta_frontend() -> Path | None:
    """Build do frontend (``npm run build``) servido pela própria API, se existir."""
    pasta = Path(os.getenv("CALMA_FRONTEND_DIR", str(ROOT_DIR / "frontend" / "dist")))
    return pasta if (pasta / "index.html").is_file() else None


def _usar_agentes_http() -> bool:
    flag = os.getenv("CALMA_USAR_AGENTES_HTTP", "").strip().lower()
    if flag in {"1", "true", "sim"}:
        return True
    if flag in {"0", "false", "nao", "não"}:
        return False
    return any(
        bool(os.getenv(var, "").strip())
        for var in ("CALMA_DIAGNOSTICADOR_URL", "CALMA_TUTOR_URL", "CALMA_REVISOR_URL")
    )


def _validar_id_param(student_id: str) -> str:
    try:
        return validar_student_id(student_id)
    except ValueError as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro


@asynccontextmanager
async def lifespan(app_instancia: FastAPI):
    if os.getenv("CALMA_AQUECER_MODELOS", "1") == "1" and not _usar_agentes_http():
        try:
            from calma_ai.tools.emocao import aquecer_modelo

            await asyncio.to_thread(aquecer_modelo)
        except Exception as erro:
            LOGGER.warning("Não foi possível pré-carregar o modelo de emoções: %s", erro)
    async with criar_cliente_http() as http:
        app_instancia.state.http = http
        yield


app = FastAPI(title="Calma.AI API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origens_cors(),
    allow_methods=["*"],
    allow_headers=["*"],
)
# As rotas existem na raiz (compatibilidade, CLI, docs) e sob /api, que é o
# prefixo usado pelo frontend tanto no Vite (proxy) quanto em produção.
router = APIRouter()


@app.middleware("http")
async def medir_latencia(request: Request, call_next):
    inicio = time.perf_counter()
    status = 500
    try:
        resposta = await call_next(request)
        status = resposta.status_code
        return resposta
    finally:
        rota = request.scope.get("route")
        # Arquivos do frontend (rota do SPA) não entram nas métricas da API.
        if isinstance(rota, APIRoute) and rota.name != "spa":
            duracao_ms = (time.perf_counter() - inicio) * 1000
            obter_registro().registrar_requisicao(request.method, rota.path, status, duracao_ms)


class MensagemEstudante(BaseModel):
    student_id: str = Field(min_length=1, max_length=64, examples=["maria_01"])
    mensagem: str = Field(max_length=2000)
    subject: str | None = Field(default=None, max_length=200)
    everyday_context: str | None = Field(default=None, max_length=300)
    etapa_eja: Literal["EF", "EM"] | None = None
    materia: Literal["matematica", "portugues"] | None = None

    @field_validator("student_id")
    @classmethod
    def _validar_student_id(cls, valor: str) -> str:
        return validar_student_id(valor)


class RespostasAula(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    respostas: list[int]

    @field_validator("student_id")
    @classmethod
    def _validar_student_id(cls, valor: str) -> str:
        return validar_student_id(valor)

    @field_validator("respostas")
    @classmethod
    def _validar_respostas_nao_negativas(cls, valores: list[int]) -> list[int]:
        if any(indice < 0 for indice in valores):
            raise ValueError("Os índices das alternativas devem ser maiores ou iguais a zero.")
        return valores


def _sem_gabarito(valor: Any) -> Any:
    if isinstance(valor, dict):
        return {k: _sem_gabarito(v) for k, v in valor.items() if k not in CAMPOS_GABARITO}
    if isinstance(valor, list):
        return [_sem_gabarito(item) for item in valor]
    return valor


def _para_resposta_turno(student_id: str, resp: TurnoResponse) -> RespostaTurno:
    return RespostaTurno(
        student_id=student_id,
        resposta=resp.mensagem,
        origem=resp.origem,
        regra_reflexa=resp.regra_reflexa,
        alerta=resp.abrir_apoio,
        topico=resp.topico,
        proxima_acao=resp.acao,
        sinal_pedagogico=resp.sinal_pedagogico,
        revisor_ajustou=resp.revisor_ajustou,
    )


def _para_turno_response(pub: RespostaTurno) -> TurnoResponse:
    return TurnoResponse(
        origem=pub.origem,
        mensagem=pub.resposta,
        regra_reflexa=pub.regra_reflexa,
        acao=pub.proxima_acao,
        topico=pub.topico,
        sinal_pedagogico=pub.sinal_pedagogico,
        abrir_apoio=pub.alerta,
        revisor_ajustou=pub.revisor_ajustou,
    )


@router.get("/health")
async def health(request: Request, verificar_agentes: bool = Query(default=False)) -> dict[str, Any]:
    modo_http = _usar_agentes_http()
    resposta: dict[str, Any] = {
        "status": "ok",
        "versao": os.getenv("CALMA_VERSAO", "dev"),
        "groq_configurado": llm_configurado(),
        "modo_tutor": "completo" if (modo_http or llm_configurado()) else "basico",
        "modo_agentes": "http" if modo_http else "local",
        "localizacao_configurada": localizacao_configurada(),
    }
    if modo_http or verificar_agentes:
        resposta["agentes"] = await ping_agentes(request.app.state.http)
    return resposta


@router.post("/chat", response_model=RespostaTurno)
async def chat(entrada: MensagemEstudante, request: Request) -> RespostaTurno:
    if _usar_agentes_http():
        turno = TurnoRequest(
            student_id=entrada.student_id,
            message=entrada.mensagem,
            subject=entrada.subject or PADRAO_SUBJECT,
            everyday_context=entrada.everyday_context or PADRAO_COTIDIANO,
        )
        resposta_http = await _turno_http_com_metricas(turno, request, entrada.materia)
        return _para_resposta_turno(entrada.student_id, resposta_http)

    if entrada.subject is None and entrada.everyday_context is None:
        resultado = await asyncio.to_thread(
            orquestrador_local.responder_estudante,
            entrada.student_id,
            entrada.mensagem,
            entrada.etapa_eja,
            entrada.materia,
            "api",
        )
    else:
        resultado = await asyncio.to_thread(
            orquestrador_local.atender_turno,
            {
                "student_id": entrada.student_id,
                "student_question": entrada.mensagem,
                "subject": entrada.subject or CONTEUDO_NAO_INFORMADO,
                "everyday_context": entrada.everyday_context or CONTEXTO_NAO_INFORMADO,
                "etapa_eja": entrada.etapa_eja,
                "materia": entrada.materia,
            },
            executar=orquestrador_local.executar_equipe,
            canal="api",
        )
    return resultado.publico

async def _turno_http_com_metricas(
    turno: TurnoRequest, request: Request, materia: str | None = None
) -> TurnoResponse:
    """Modo microsserviços: mede latência e uso (tokens ficam nos serviços)."""
    inicio = time.perf_counter()
    resposta = await atender_turno_http(turno, request.app.state.http)
    try:
        obter_registro().registrar_turno(
            student_id=turno.student_id,
            origem=resposta.origem,
            regra_reflexa=resposta.regra_reflexa,
            duracao_ms=(time.perf_counter() - inicio) * 1000,
            materia=materia,
            canal="http",
        )
    except Exception:
        LOGGER.exception("Não foi possível registrar as métricas do turno.")
    return resposta


@router.post("/v1/turnos", response_model=TurnoResponse)
async def criar_turno(req: TurnoRequest, request: Request) -> TurnoResponse:
    if _usar_agentes_http():
        return await _turno_http_com_metricas(req, request)

    subject = CONTEUDO_NAO_INFORMADO if req.subject == PADRAO_SUBJECT else req.subject
    context = CONTEXTO_NAO_INFORMADO if req.everyday_context == PADRAO_COTIDIANO else req.everyday_context
    resultado = await asyncio.to_thread(
        orquestrador_local.atender_turno,
        {
            "student_id": req.student_id,
            "student_question": req.message,
            "subject": subject,
            "everyday_context": context,
        },
        executar=orquestrador_local.executar_equipe,
        canal="api",
    )
    return _para_turno_response(resultado.publico)


@router.get("/historico/{student_id}")
def historico(student_id: str) -> dict[str, Any]:
    return carregar_perfil(_validar_id_param(student_id))


@router.get("/trilhas/{materia}")
def trilha(materia: str, student_id: str = Query(..., min_length=1, max_length=64)):
    materia_limpa = materia.strip()
    if not materia_limpa:
        raise HTTPException(status_code=422, detail="materia não pode ficar vazia.")
    id_limpo = _validar_id_param(student_id)
    return _sem_gabarito(listar_trilha_materia(materia_limpa, id_limpo))


@router.post("/trilhas/{aula_id}/submeter")
def submeter(aula_id: str, entrada: RespostasAula):
    try:
        return submeter_exercicios_aula(entrada.student_id, aula_id, entrada.respostas)
    except PermissionError as erro:
        raise HTTPException(status_code=403, detail=str(erro)) from erro
    except ValueError as erro:
        status = 404 if "não encontrada" in str(erro) else 422
        raise HTTPException(status_code=status, detail=str(erro)) from erro


AVISO_LOCAIS = (
    "Endereços do OpenStreetMap. Confirme horário de funcionamento e se é gratuito "
    "antes de ir: essas informações não vêm na busca."
)


def _link_mapa(nome: str, endereco: str) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{nome}, {endereco}")


@router.get("/locais")
def locais(
    regiao: str = Query(..., min_length=2, max_length=120, examples=["Campinas, SP"]),
    categoria: Literal["todas", "biblioteca", "curso_gratuito", "sesc"] = "todas",
    limite: int = Query(default=5, ge=1, le=10),
) -> dict[str, Any]:
    """Bibliotecas, escolas e unidades do Sesc perto de uma cidade ou bairro.

    Chama o Geoapify direto, sem agentes nem LLM: funciona no modo básico,
    só com ``GEOAPIFY_API_KEY``. Nunca inventa horário nem gratuidade.
    """
    regiao_limpa = " ".join(regiao.split())
    if len(regiao_limpa) < 2:
        raise HTTPException(status_code=422, detail="Informe uma cidade ou bairro.")
    categorias = list(CATEGORIAS_LOCAIS) if categoria == "todas" else [categoria]
    try:
        dados = BuscarLocaisEducacaoTool().buscar(regiao_limpa, categorias, limite)
    except LocalizacaoIndisponivel as erro:
        raise HTTPException(
            status_code=503,
            detail="A busca de locais não está configurada neste servidor (GEOAPIFY_API_KEY).",
        ) from erro
    except httpx.HTTPError as erro:
        LOGGER.warning("Geoapify falhou: %s", erro)
        raise HTTPException(
            status_code=502,
            detail="O serviço de mapas não respondeu agora. Tente de novo em instantes.",
        ) from erro

    if dados["status"] == "regiao_nao_encontrada":
        raise HTTPException(
            status_code=404,
            detail=f"Não encontrei \"{regiao_limpa}\". Tente o nome da cidade e o estado, como \"Campinas, SP\".",
        )

    return {
        "regiao": regiao_limpa,
        "fonte": dados["fonte"],
        "aviso": AVISO_LOCAIS,
        "categorias": [
            {
                "categoria": chave,
                "rotulo": grupo["rotulo"],
                "locais": [
                    {
                        "nome": local["nome"],
                        "endereco": local["endereco"],
                        "mapa_url": _link_mapa(local["nome"], local["endereco"]),
                    }
                    for local in grupo["locais"]
                ],
            }
            for chave, grupo in dados["resultados"].items()
        ],
    }


def _autorizar_metricas(
    x_metricas_token: str | None = Header(default=None),
    token: str | None = Query(default=None),
) -> None:
    """Se CALMA_METRICAS_TOKEN estiver definido, exige o token (header ou query)."""
    esperado = os.getenv("CALMA_METRICAS_TOKEN", "").strip()
    if not esperado:
        return
    recebido = (x_metricas_token or token or "").strip()
    if not recebido or not hmac.compare_digest(recebido, esperado):
        raise HTTPException(status_code=401, detail="Token de métricas inválido.")


@router.get("/metricas")
def metricas(
    x_metricas_token: str | None = Header(default=None),
    token: str | None = Query(default=None),
) -> dict[str, Any]:
    """Uso, latência, tokens e custo estimado (sem dados pessoais)."""
    _autorizar_metricas(x_metricas_token, token)
    return obter_registro().resumo()


@router.get("/metricas/prometheus", response_class=PlainTextResponse)
def metricas_prometheus(
    x_metricas_token: str | None = Header(default=None),
    token: str | None = Query(default=None),
) -> str:
    _autorizar_metricas(x_metricas_token, token)
    return obter_registro().prometheus()


app.include_router(router)
app.include_router(router, prefix="/api", include_in_schema=False)


def montar_frontend(aplicacao: FastAPI, pasta: Path | None) -> None:
    """Serve o build do React e devolve index.html para as rotas do SPA."""
    if pasta is None:
        return
    if (pasta / "assets").is_dir():
        aplicacao.mount("/assets", StaticFiles(directory=pasta / "assets"), name="assets")

    @aplicacao.get("/{caminho:path}", include_in_schema=False)
    def spa(caminho: str) -> FileResponse:
        if caminho.startswith("api/"):
            raise HTTPException(status_code=404, detail="Rota da API não encontrada.")
        arquivo = (pasta / caminho).resolve()
        if caminho and arquivo.is_file() and arquivo.is_relative_to(pasta.resolve()):
            return FileResponse(arquivo)
        return FileResponse(pasta / "index.html")


montar_frontend(app, _pasta_frontend())


def run() -> None:
    import uvicorn

    uvicorn.run(
        "calma_ai.api:app",
        host=os.getenv("CALMA_HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", os.getenv("CALMA_PORT", "8000"))),
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
