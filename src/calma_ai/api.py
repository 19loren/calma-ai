"""API do Calma.AI: a ponte entre a interface e o orquestrador."""

import logging
import os
from contextlib import asynccontextmanager


from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from calma_ai.orquestrador import RespostaTurno, responder_estudante
from calma_ai.tools.progresso import carregar_perfil
from calma_ai.tools.progresso import carregar_perfil, listar_trilha_materia, submeter_exercicios_aula

load_dotenv()  # lê o .env (chave da Groq, MongoDB, Qdrant)
LOGGER = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Roda uma vez quando a API liga: carrega o modelo de emoções."""
    if os.getenv("CALMA_AQUECER_MODELOS", "1") == "1":
        try:
            from calma_ai.tools.emocao import aquecer_modelo

            aquecer_modelo()
        except Exception as erro:
            LOGGER.warning("Não foi possível pré-carregar o modelo de emoções: %s", erro)
    yield


app = FastAPI(title="Calma.AI API", lifespan=lifespan)

# Deixa a interface do Vite (porta 5173) conversar com a API (porta 8000).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class MensagemEstudante(BaseModel):
    """O que a interface manda para a API."""

    student_id: str = Field(min_length=1, max_length=64, examples=["maria_01"])
    mensagem: str = Field(
        max_length=2000,
        examples=["Trabalho em loja e preciso calcular 15% de desconto numa camisa de 100 reais"],
    )


@app.get("/health")
def health():
    return {
        "status": "ok",
        "groq_configurado": bool(os.getenv("GROQ_API_KEY", "").strip()),
    }


@app.post("/chat", response_model=RespostaTurno)
def chat(entrada: MensagemEstudante) -> RespostaTurno:
    """Entrega a mensagem ao orquestrador e devolve a resposta do tutor."""
    resultado = responder_estudante(entrada.student_id.strip(), entrada.mensagem)
    return resultado.publico  # só a parte pública, nunca a resposta esperada

CAMPOS_GABARITO = {"correta_index", "resposta_correta", "gabarito"}


class RespostasAula(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    respostas: list[int]  # a alternativa escolhida em cada exercício, na ordem


def _sem_gabarito(valor):
    """Copia a estrutura inteira, pulando os campos de gabarito."""
    if isinstance(valor, dict):
        return {k: _sem_gabarito(v) for k, v in valor.items() if k not in CAMPOS_GABARITO}
    if isinstance(valor, list):
        return [_sem_gabarito(item) for item in valor]
    return valor


@app.get("/trilhas/{materia}")
def trilha(materia: str, student_id: str):
    """Aulas da matéria em ordem, com status concluída/disponível/bloqueada."""
    return _sem_gabarito(listar_trilha_materia(materia, student_id))


@app.post("/trilhas/{aula_id}/submeter")
def submeter(aula_id: str, entrada: RespostasAula):
    """Corrige os exercícios, registra a nota e libera a próxima aula."""
    try:
        return submeter_exercicios_aula(entrada.student_id, aula_id, entrada.respostas)
    except PermissionError as erro:
        raise HTTPException(status_code=403, detail=str(erro)) from erro
    except ValueError as erro:
        status = 404 if "não encontrada" in str(erro) else 422
        raise HTTPException(status_code=status, detail=str(erro)) from erro

def run():
    """Liga a API com o comando uv run api."""
import uvicorn
uvicorn.run("calma_ai.api:app", host="127.0.0.1", port=8000)