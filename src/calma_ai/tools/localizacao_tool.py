"""
BuscarRecursosEducacionaisTool - Calma.AI

Tool do agente Revisor para solicitações de localização. Ela é uma camada
fina sobre o adaptador real (`BuscarLocaisEducacaoTool`, em locais.py):
valida a entrada, traduz as categorias e formata o resultado como texto.

Princípios:
- Honestidade: nunca inventa locais, horários ou gratuidade. O Geoapify
  (OpenStreetMap) não informa gratuidade nem "aberto agora", então esses
  campos saem como "Não verificada" / "Não verificado" quando não há dado.
- Falhas e buscas vazias são comunicadas com clareza, sem concluir que
  não existem recursos na região.

Caminho no projeto: src/calma_ai/tools/localizacao_tool.py
"""
from __future__ import annotations

import json
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from calma_ai.tools.locais import BuscarLocaisEducacaoTool, LocalizacaoIndisponivel

CATEGORIAS_VALIDAS = {
    "todos",
    "biblioteca",
    "estudo_gratuito",
    "curso_gratuito",
    "sesc",
}


class BuscarRecursosEducacionaisInput(BaseModel):
    localizacao: str = Field(
        ...,
        description=(
            "Cidade, bairro ou outra referência geográfica "
            "fornecida pelo estudante."
        ),
    )
    categoria: str = Field(
        default="todos",
        description=(
            "Tipo de recurso: biblioteca, estudo_gratuito, "
            "curso_gratuito, sesc ou todos."
        ),
    )
    limite: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Número máximo de resultados desejados.",
    )


class BuscarRecursosEducacionaisTool(BaseTool):
    name: str = "buscar_recursos_educacionais"
    description: str = (
        "Busca bibliotecas, locais gratuitos de estudo, cursos "
        "gratuitos e unidades do Sesc em uma região informada. "
        "Use somente quando a solicitação envolver localização "
        "ou oportunidades educacionais presenciais. Não invente "
        "resultados, gratuidade, horários ou disponibilidade."
    )
    args_schema: Type[BaseModel] = BuscarRecursosEducacionaisInput

    def _run(
        self,
        localizacao: str,
        categoria: str = "todos",
        limite: int = 5,
    ) -> str:
        localizacao = localizacao.strip()
        if not localizacao:
            return (
                "Busca não realizada: informe uma cidade, "
                "bairro ou referência geográfica."
            )

        if categoria not in CATEGORIAS_VALIDAS:
            return (
                "Categoria inválida. Use: todos, biblioteca, "
                "estudo_gratuito, curso_gratuito ou sesc."
            )

        try:
            resultados = buscar_locais_no_adaptador(
                localizacao=localizacao,
                categoria=categoria,
                limite=limite,
            )
        except LocalizacaoIndisponivel:
            return (
                "A busca de locais não está configurada neste servidor. "
                "Não apresente locais como se tivessem sido encontrados; "
                "sugira ao estudante procurar a secretaria de educação da cidade."
            )
        except Exception:
            return (
                "Não foi possível consultar os recursos "
                "educacionais neste momento. Não apresente "
                "locais como se tivessem sido encontrados."
            )

        if not resultados:
            return (
                "Nenhum resultado foi encontrado para os "
                "critérios informados. Não conclua que não "
                "existem recursos na região."
            )

        return formatar_resultados(resultados)


def buscar_locais_no_adaptador(
    localizacao: str,
    categoria: str,
    limite: int,
) -> list[dict]:
    """Conecta com o adaptador real de localização do Calma.AI."""
    ferramenta_real = BuscarLocaisEducacaoTool()

    # Mapeamento para as categorias compatíveis do adaptador real
    if categoria == "todos":
        categorias_envio = ["biblioteca", "curso_gratuito", "sesc"]
    elif categoria == "estudo_gratuito":
        categorias_envio = ["biblioteca"]
    else:
        categorias_envio = [categoria]

    resultado_json_str = ferramenta_real._run(
        regiao=localizacao,
        categorias=categorias_envio,
        max_por_categoria=limite,
    )

    dados = json.loads(resultado_json_str)

    lista_resultados: list[dict] = []
    if dados.get("status") == "ok":
        for info in dados["resultados"].values():
            for local in info["locais"]:
                aberto = local.get("aberto_agora")
                lista_resultados.append(
                    {
                        "nome": local.get("nome", "Não informado"),
                        "endereco": local.get("endereco", "Não informado"),
                        "categoria": info.get("rotulo", "Não informada"),
                        "fonte": dados.get("fonte", "Não informada"),
                        # O Geoapify/OpenStreetMap não informa gratuidade:
                        # nunca afirmar sem dado confiável.
                        "gratuidade": "Não verificada",
                        "horario": (
                            "Aberto agora"
                            if aberto is True
                            else "Fechado agora"
                            if aberto is False
                            else "Não verificado"
                        ),
                    }
                )
    return lista_resultados


def formatar_resultados(resultados: list[dict]) -> str:
    linhas = []
    for item in resultados:
        linhas.append(
            f"Nome: {item.get('nome', 'Não informado')}\n"
            f"Endereço: {item.get('endereco', 'Não informado')}\n"
            f"Categoria: {item.get('categoria', 'Não informada')}\n"
            f"Fonte: {item.get('fonte', 'Não informada')}\n"
            f"Gratuidade: {item.get('gratuidade', 'Não verificada')}\n"
            f"Horário: {item.get('horario', 'Não verificado')}"
        )
    return "\n\n".join(linhas)
