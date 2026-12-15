"""Relatório das métricas do Calma.AI em Markdown, a partir de ``turnos.jsonl``.

Uso:
    uv run python -m scripts.metricas.relatorio
    uv run python -m scripts.metricas.relatorio --pasta data/metricas --saida reports/metricas.md

Lê o mesmo arquivo que a API usa e calcula os números com o mesmo código
(``RegistroMetricas.resumo``), então o relatório bate com o painel 📊 e com
``GET /api/metricas``. As métricas HTTP não entram: elas vivem só na memória
do processo da API.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from calma_ai.metricas import ARQUIVO_TURNOS, RegistroMetricas

PASTA_PADRAO = Path("data/metricas")

ROTULOS_ORIGEM = {
    "reflexo": "Agente reflexo (sem LLM)",
    "equipe": "Equipe de agentes (LLM)",
    "basico": "Modo básico (sem chave da Groq)",
    "falha": "Falha",
}


def _ms(valor: float | None) -> str:
    if valor is None:
        return "—"
    return f"{valor / 1000:.2f} s" if valor >= 1000 else f"{valor:.0f} ms"


def _usd(valor: float | None) -> str:
    return "—" if valor is None else f"US$ {valor:.6f}"


def _inteiro(valor: int | float | None) -> str:
    return "—" if valor is None else f"{valor:,}".replace(",", ".")


def gerar_markdown(resumo: dict[str, Any], origem: Path) -> str:
    uso, latencia = resumo["uso"], resumo["latencia"]
    tokens, custo = resumo["tokens"], resumo["custo"]
    dias = uso["por_dia"]
    periodo = f"{dias[0]['dia']} a {dias[-1]['dia']}" if dias else "sem turnos"

    linhas = [
        "# Relatório de métricas do Calma.AI",
        "",
        f"Gerado em {resumo['gerado_em']} a partir de `{origem}`. Período: {periodo}.",
        "",
        "## Uso",
        "",
        "| Métrica | Valor |",
        "| --- | --- |",
        f"| Turnos atendidos | {_inteiro(uso['turnos'])} |",
        f"| Estudantes únicos | {_inteiro(uso['estudantes_unicos'])} |",
        f"| Taxa de falha | {uso['taxa_falha']:.1%} |",
        "",
        "| Origem da resposta | Turnos |",
        "| --- | --- |",
    ]
    for origem_turno, total in sorted(uso["por_origem"].items(), key=lambda item: -item[1]):
        linhas.append(f"| {ROTULOS_ORIGEM.get(origem_turno, origem_turno)} | {_inteiro(total)} |")

    linhas += [
        "",
        "## Latência (no servidor)",
        "",
        "| Etapa | Média | p50 | p95 | p99 | Máx. |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for nome, chave in (("Turno completo", "turno"), ("Só o LLM", "llm")):
        est = latencia[chave]
        linhas.append(
            f"| {nome} | {_ms(est['media_ms'])} | {_ms(est['p50_ms'])} | {_ms(est['p95_ms'])} "
            f"| {_ms(est['p99_ms'])} | {_ms(est['max_ms'])} |"
        )

    linhas += [
        "",
        "## Tokens e custo",
        "",
        "| Métrica | Valor |",
        "| --- | --- |",
        f"| Turnos que chamaram o LLM | {_inteiro(tokens['turnos_com_llm'])} |",
        f"| Chamadas ao LLM | {_inteiro(tokens['requisicoes_llm'])} |",
        f"| Tokens de entrada | {_inteiro(tokens['prompt'])} |",
        f"| Tokens de saída | {_inteiro(tokens['completion'])} |",
        f"| Tokens totais | {_inteiro(tokens['total'])} |",
        f"| Tokens por turno com LLM | {_inteiro(tokens['media_por_turno_llm'])} |",
        f"| Custo total | {_usd(custo['total'])} |",
        f"| Custo médio por turno com LLM | {_usd(custo['medio_por_turno_llm'])} |",
    ]
    if custo["turnos_sem_preco"]:
        linhas += [
            "",
            f"{custo['turnos_sem_preco']} turno(s) com LLM sem preço configurado: "
            "defina `CALMA_PRECO_ENTRADA_USD_POR_1M` e `CALMA_PRECO_SAIDA_USD_POR_1M` no `.env`.",
        ]

    if dias:
        linhas += ["", "## Turnos por dia", "", "| Dia | Turnos |", "| --- | --- |"]
        linhas += [f"| {d['dia']} | {_inteiro(d['turnos'])} |" for d in dias]

    return "\n".join(linhas) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pasta", type=Path, default=PASTA_PADRAO, help="pasta do turnos.jsonl")
    parser.add_argument("--saida", type=Path, help="grava o Markdown neste arquivo")
    args = parser.parse_args(argv)

    arquivo = args.pasta / ARQUIVO_TURNOS
    if not arquivo.exists():
        print(
            f"Não há {arquivo}. Converse com o tutor pela interface ou pela API para gerar turnos.",
            file=sys.stderr,
        )
        return 1

    markdown = gerar_markdown(RegistroMetricas(args.pasta).resumo(), arquivo)
    if args.saida:
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(markdown, encoding="utf-8")
        print(f"Relatório gravado em {args.saida}")
    else:
        print(markdown, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
