"""Métricas de uso, latência, tokens e custo do Calma.AI.

Dois tipos de evento são registrados:

- **Requisição HTTP** (middleware da API): rota, método, status e latência.
  Ficam em memória desde o início do processo.
- **Turno do tutor** (orquestrador): origem da resposta, latência ponta a
  ponta e do LLM, tokens e custo estimado. Cada turno é gravado como uma linha
  em ``<CALMA_METRICAS_DIR>/turnos.jsonl`` e recarregado no início do processo,
  de modo que as métricas sobrevivem a reinícios e podem ser auditadas.

Privacidade: o identificador do estudante nunca é gravado; guarda-se apenas um
hash curto com sal (``CALMA_METRICAS_SALT``), suficiente para contar
estudantes únicos.

Custo: o preço por milhão de tokens vem de ``CALMA_PRECO_ENTRADA_USD_POR_1M`` e
``CALMA_PRECO_SAIDA_USD_POR_1M`` (consulte a tabela de preços do provedor para
o modelo configurado em ``CALMA_GROQ_MODEL``). Sem preços configurados, os
tokens continuam sendo contados e o custo aparece como ``null``. O preço usado
fica gravado em cada turno, então o custo histórico não muda se o preço mudar.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import threading
import time
from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

LOGGER = logging.getLogger(__name__)
ROOT_DIR = Path(__file__).resolve().parents[2]
PASTA_PADRAO = ROOT_DIR / "data" / "metricas"
ARQUIVO_TURNOS = "turnos.jsonl"
MAX_TURNOS_EM_MEMORIA = 10_000
MAX_AMOSTRAS_LATENCIA = 2_000
DIAS_SERIE_DIARIA = 14
INICIO_PROCESSO = time.time()


@dataclass(frozen=True)
class UsoLLM:
    """Tokens consumidos pela equipe em um turno (somados entre os agentes)."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_prompt_tokens: int = 0
    total_tokens: int = 0
    requisicoes: int = 0

    @classmethod
    def de_resultado(cls, resultado: Any) -> "UsoLLM | None":
        """Lê ``CrewOutput.token_usage``; devolve ``None`` se não houver dados."""
        uso = getattr(resultado, "token_usage", None)
        if uso is None:
            return None

        def campo(nome: str) -> int:
            valor = getattr(uso, nome, None)
            if valor is None and isinstance(uso, dict):
                valor = uso.get(nome)
            try:
                return max(int(valor or 0), 0)
            except (TypeError, ValueError):
                return 0

        prompt = campo("prompt_tokens")
        completion = campo("completion_tokens")
        total = campo("total_tokens") or prompt + completion
        return cls(
            prompt_tokens=prompt,
            completion_tokens=completion,
            cached_prompt_tokens=campo("cached_prompt_tokens"),
            total_tokens=total,
            requisicoes=campo("successful_requests"),
        )


def _preco(nome: str) -> float | None:
    bruto = os.getenv(nome, "").strip().replace(",", ".")
    if not bruto:
        return None
    try:
        valor = float(bruto)
    except ValueError:
        LOGGER.warning("%s inválido: %r", nome, bruto)
        return None
    return valor if valor >= 0 and math.isfinite(valor) else None


def precos_configurados() -> tuple[float | None, float | None]:
    return (
        _preco("CALMA_PRECO_ENTRADA_USD_POR_1M"),
        _preco("CALMA_PRECO_SAIDA_USD_POR_1M"),
    )


def calcular_custo_usd(
    uso: UsoLLM | None,
    preco_entrada: float | None,
    preco_saida: float | None,
) -> float | None:
    if uso is None or preco_entrada is None or preco_saida is None:
        return None
    custo = (uso.prompt_tokens * preco_entrada + uso.completion_tokens * preco_saida) / 1_000_000
    return round(custo, 8)


def pseudonimo(student_id: str) -> str:
    sal = os.getenv("CALMA_METRICAS_SALT", "calma-ai")
    return hashlib.sha256(f"{sal}:{student_id}".encode("utf-8")).hexdigest()[:12]


def percentil(valores: Iterable[float], p: float) -> float | None:
    """Percentil pelo método do ranque mais próximo (sem interpolação)."""
    ordenados = sorted(valores)
    if not ordenados:
        return None
    indice = max(math.ceil(p / 100 * len(ordenados)) - 1, 0)
    return round(ordenados[indice], 2)


def _estatisticas_latencia(valores: list[float]) -> dict[str, float | None]:
    return {
        "media_ms": round(sum(valores) / len(valores), 2) if valores else None,
        "p50_ms": percentil(valores, 50),
        "p95_ms": percentil(valores, 95),
        "p99_ms": percentil(valores, 99),
        "max_ms": round(max(valores), 2) if valores else None,
    }


def _agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class RegistroMetricas:
    """Registro de métricas seguro para várias threads."""

    def __init__(self, pasta: Path | None):
        self.pasta = pasta
        self._lock = threading.Lock()
        self._turnos: deque[dict[str, Any]] = deque(maxlen=MAX_TURNOS_EM_MEMORIA)
        self._requisicoes: Counter[tuple[str, str]] = Counter()
        self._status: Counter[tuple[str, str, int]] = Counter()
        self._latencias_http: dict[tuple[str, str], deque[float]] = defaultdict(
            lambda: deque(maxlen=MAX_AMOSTRAS_LATENCIA)
        )
        self._carregar()

    # ------------------------------------------------------------ persistência
    @property
    def arquivo_turnos(self) -> Path | None:
        return self.pasta / ARQUIVO_TURNOS if self.pasta else None

    def _carregar(self) -> None:
        arquivo = self.arquivo_turnos
        if arquivo is None or not arquivo.exists():
            return
        with arquivo.open(encoding="utf-8") as linhas:
            for numero, linha in enumerate(linhas, start=1):
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    self._turnos.append(json.loads(linha))
                except json.JSONDecodeError:
                    LOGGER.warning("Linha %s inválida em %s; ignorada.", numero, arquivo)

    def _persistir(self, turno: dict[str, Any]) -> None:
        arquivo = self.arquivo_turnos
        if arquivo is None:
            return
        try:
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            with arquivo.open("a", encoding="utf-8") as saida:
                saida.write(json.dumps(turno, ensure_ascii=False) + "\n")
        except OSError:
            LOGGER.exception("Não foi possível gravar a métrica do turno.")

    # -------------------------------------------------------------- registros
    def registrar_requisicao(self, metodo: str, rota: str, status: int, duracao_ms: float) -> None:
        chave = (metodo, rota)
        with self._lock:
            self._requisicoes[chave] += 1
            self._status[(metodo, rota, int(status))] += 1
            self._latencias_http[chave].append(float(duracao_ms))

    def registrar_turno(
        self,
        *,
        student_id: str,
        origem: str,
        duracao_ms: float,
        regra_reflexa: str | None = None,
        duracao_llm_ms: float | None = None,
        uso: UsoLLM | None = None,
        modelo: str | None = None,
        materia: str | None = None,
        canal: str = "local",
    ) -> dict[str, Any]:
        preco_entrada, preco_saida = precos_configurados() if uso else (None, None)
        turno = {
            "timestamp": _agora_iso(),
            "estudante": pseudonimo(student_id),
            "origem": origem,
            "regra_reflexa": regra_reflexa,
            "materia": materia,
            "canal": canal,
            "duracao_ms": round(float(duracao_ms), 2),
            "duracao_llm_ms": None if duracao_llm_ms is None else round(float(duracao_llm_ms), 2),
            "modelo": modelo if uso else None,
            "uso": asdict(uso) if uso else None,
            "preco_entrada_usd_por_1m": preco_entrada,
            "preco_saida_usd_por_1m": preco_saida,
            "custo_usd": calcular_custo_usd(uso, preco_entrada, preco_saida),
        }
        with self._lock:
            self._turnos.append(turno)
            self._persistir(turno)
        return turno

    # ----------------------------------------------------------------- resumo
    def resumo(self) -> dict[str, Any]:
        with self._lock:
            turnos = list(self._turnos)
            requisicoes = dict(self._requisicoes)
            status = dict(self._status)
            latencias = {chave: list(valores) for chave, valores in self._latencias_http.items()}

        com_llm = [t for t in turnos if t.get("uso")]
        tokens = Counter()
        for turno in com_llm:
            tokens.update({k: v for k, v in turno["uso"].items() if isinstance(v, int)})
        custos = [t["custo_usd"] for t in com_llm if t.get("custo_usd") is not None]
        por_dia = Counter(t["timestamp"][:10] for t in turnos if t.get("timestamp"))
        dias = sorted(por_dia)[-DIAS_SERIE_DIARIA:]
        falhas = sum(1 for t in turnos if t.get("origem") == "falha")
        preco_entrada, preco_saida = precos_configurados()

        rotas = []
        for (metodo, rota), total in sorted(requisicoes.items(), key=lambda item: -item[1]):
            erros = sum(
                quantidade
                for (m, r, codigo), quantidade in status.items()
                if m == metodo and r == rota and codigo >= 500
            )
            rotas.append(
                {
                    "metodo": metodo,
                    "rota": rota,
                    "requisicoes": total,
                    "erros_5xx": erros,
                    **_estatisticas_latencia(latencias.get((metodo, rota), [])),
                }
            )

        return {
            "gerado_em": _agora_iso(),
            "processo_ativo_desde": datetime.fromtimestamp(INICIO_PROCESSO, timezone.utc).isoformat(
                timespec="seconds"
            ),
            "uso": {
                "turnos": len(turnos),
                "estudantes_unicos": len({t.get("estudante") for t in turnos}),
                "por_origem": dict(Counter(t.get("origem") for t in turnos)),
                "por_materia": dict(
                    Counter(t.get("materia") or "não informada" for t in turnos)
                ),
                "por_regra_reflexa": dict(
                    Counter(t["regra_reflexa"] for t in turnos if t.get("regra_reflexa"))
                ),
                "por_dia": [{"dia": dia, "turnos": por_dia[dia]} for dia in dias],
                "taxa_falha": round(falhas / len(turnos), 4) if turnos else 0.0,
            },
            "latencia": {
                "turno": _estatisticas_latencia([t["duracao_ms"] for t in turnos]),
                "llm": _estatisticas_latencia(
                    [t["duracao_llm_ms"] for t in turnos if t.get("duracao_llm_ms") is not None]
                ),
            },
            "tokens": {
                "turnos_com_llm": len(com_llm),
                "prompt": tokens["prompt_tokens"],
                "completion": tokens["completion_tokens"],
                "cached_prompt": tokens["cached_prompt_tokens"],
                "total": tokens["total_tokens"],
                "requisicoes_llm": tokens["requisicoes"],
                "media_por_turno_llm": round(tokens["total_tokens"] / len(com_llm), 1)
                if com_llm
                else None,
            },
            "custo": {
                "moeda": "USD",
                "precos_configurados": preco_entrada is not None and preco_saida is not None,
                "preco_entrada_por_1m": preco_entrada,
                "preco_saida_por_1m": preco_saida,
                "total": round(sum(custos), 6) if custos else None,
                "medio_por_turno_llm": round(sum(custos) / len(custos), 8) if custos else None,
                "turnos_sem_preco": len(com_llm) - len(custos),
            },
            "http": {
                "requisicoes": sum(requisicoes.values()),
                "rotas": rotas,
            },
        }

    def prometheus(self) -> str:
        """Exporta o resumo no formato de texto do Prometheus."""
        resumo = self.resumo()
        linhas = [
            "# HELP calma_turnos_total Turnos atendidos, por origem.",
            "# TYPE calma_turnos_total counter",
        ]
        for origem, total in sorted(resumo["uso"]["por_origem"].items(), key=lambda i: str(i[0])):
            linhas.append(f'calma_turnos_total{{origem="{origem}"}} {total}')
        linhas += [
            "# HELP calma_estudantes_unicos Estudantes distintos (pseudonimizados).",
            "# TYPE calma_estudantes_unicos gauge",
            f"calma_estudantes_unicos {resumo['uso']['estudantes_unicos']}",
            "# HELP calma_tokens_total Tokens consumidos pelo LLM.",
            "# TYPE calma_tokens_total counter",
        ]
        for tipo in ("prompt", "completion", "cached_prompt"):
            linhas.append(f'calma_tokens_total{{tipo="{tipo}"}} {resumo["tokens"][tipo]}')
        linhas += [
            "# HELP calma_custo_usd_total Custo estimado do LLM em USD.",
            "# TYPE calma_custo_usd_total counter",
            f"calma_custo_usd_total {resumo['custo']['total'] or 0}",
            "# HELP calma_latencia_turno_ms Latência ponta a ponta do turno.",
            "# TYPE calma_latencia_turno_ms gauge",
        ]
        for chave in ("p50_ms", "p95_ms", "p99_ms"):
            valor = resumo["latencia"]["turno"][chave]
            if valor is not None:
                linhas.append(f'calma_latencia_turno_ms{{quantil="{chave[:-3]}"}} {valor}')
        linhas += [
            "# HELP calma_http_requisicoes_total Requisições HTTP por rota.",
            "# TYPE calma_http_requisicoes_total counter",
        ]
        for rota in resumo["http"]["rotas"]:
            linhas.append(
                f'calma_http_requisicoes_total{{metodo="{rota["metodo"]}",rota="{rota["rota"]}"}} '
                f'{rota["requisicoes"]}'
            )
        linhas += [
            "# HELP calma_http_latencia_p95_ms Latência p95 por rota.",
            "# TYPE calma_http_latencia_p95_ms gauge",
        ]
        for rota in resumo["http"]["rotas"]:
            if rota["p95_ms"] is not None:
                linhas.append(
                    f'calma_http_latencia_p95_ms{{metodo="{rota["metodo"]}",rota="{rota["rota"]}"}} '
                    f'{rota["p95_ms"]}'
                )
        return "\n".join(linhas) + "\n"


_REGISTROS: dict[str, RegistroMetricas] = {}
_REGISTROS_LOCK = threading.Lock()


def pasta_metricas() -> Path | None:
    """Pasta das métricas; ``CALMA_METRICAS_DIR=""`` (vazio) desliga a gravação."""
    bruto = os.getenv("CALMA_METRICAS_DIR")
    if bruto is None:
        return PASTA_PADRAO
    bruto = bruto.strip()
    return Path(bruto).expanduser() if bruto else None


def obter_registro() -> RegistroMetricas:
    pasta = pasta_metricas()
    chave = str(pasta) if pasta else ""
    with _REGISTROS_LOCK:
        registro = _REGISTROS.get(chave)
        if registro is None:
            registro = RegistroMetricas(pasta)
            _REGISTROS[chave] = registro
        return registro


def modelo_configurado() -> str:
    from calma_ai.crew import DEFAULT_GROQ_MODEL

    return os.getenv("CALMA_GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
