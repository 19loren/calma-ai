"""Adaptador de localização de recursos educacionais (Geoapify / OpenStreetMap).

É a camada usada por ``localizacao_tool.BuscarRecursosEducacionaisTool``.
Devolve sempre um JSON com o formato::

    {"status": "ok", "fonte": "...", "regiao": "...",
     "resultados": {"biblioteca": {"rotulo": "...", "locais": [...]}}}

Regras de honestidade:
- o Geoapify não informa gratuidade nem se o local está aberto agora; por isso
  ``aberto_agora`` é sempre ``None`` (a tool mostra "Não verificado");
- sem ``GEOAPIFY_API_KEY`` o adaptador levanta ``LocalizacaoIndisponivel`` e a
  tool avisa que não conseguiu consultar, em vez de inventar locais.
"""

from __future__ import annotations

import json
import os
from typing import Any

import httpx

GEOCODE_URL = "https://api.geoapify.com/v1/geocode/search"
PLACES_URL = "https://api.geoapify.com/v2/places"
FONTE = "Geoapify (dados do OpenStreetMap)"
RAIO_METROS = 10_000
TIMEOUT_SEGUNDOS = 10.0

# Categoria do Calma.AI -> (rótulo, categorias Geoapify, filtro de nome)
CATEGORIAS: dict[str, tuple[str, str, str | None]] = {
    "biblioteca": ("Bibliotecas públicas", "education.library", None),
    "curso_gratuito": (
        "Escolas e instituições de ensino (gratuidade não verificada)",
        "education.school,education.college,education.language_school",
        None,
    ),
    "sesc": (
        "Unidades do Sesc",
        "entertainment,leisure,sport,building,education,activity",
        "sesc",
    ),
}


class LocalizacaoIndisponivel(RuntimeError):
    """A consulta de localização não está configurada ou falhou."""


def _endereco(propriedades: dict[str, Any]) -> str:
    return (
        propriedades.get("formatted")
        or ", ".join(
            str(propriedades[campo])
            for campo in ("address_line1", "address_line2")
            if propriedades.get(campo)
        )
        or "Não informado"
    )


class BuscarLocaisEducacaoTool:
    """Consulta o Geoapify e normaliza o resultado por categoria."""

    def __init__(self, api_key: str | None = None, client: httpx.Client | None = None):
        self.api_key = (api_key if api_key is not None else os.getenv("GEOAPIFY_API_KEY", "")).strip()
        self._client = client

    def _get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        params = {**params, "apiKey": self.api_key}
        if self._client is not None:
            resposta = self._client.get(url, params=params)
        else:
            resposta = httpx.get(url, params=params, timeout=TIMEOUT_SEGUNDOS)
        resposta.raise_for_status()
        return resposta.json()

    def _geocodificar(self, regiao: str) -> tuple[float, float]:
        dados = self._get(
            GEOCODE_URL,
            {"text": regiao, "lang": "pt", "limit": 1, "filter": "countrycode:br", "format": "json"},
        )
        resultados = dados.get("results") or []
        if not resultados:
            raise LookupError(f"Região não encontrada: {regiao}")
        return float(resultados[0]["lon"]), float(resultados[0]["lat"])

    def _buscar_categoria(
        self, lon: float, lat: float, categoria: str, limite: int
    ) -> list[dict[str, Any]]:
        _, categorias_geoapify, filtro_nome = CATEGORIAS[categoria]
        params: dict[str, Any] = {
            "categories": categorias_geoapify,
            "filter": f"circle:{lon},{lat},{RAIO_METROS}",
            "bias": f"proximity:{lon},{lat}",
            "lang": "pt",
            "limit": limite,
        }
        if filtro_nome:
            params["name"] = filtro_nome
        dados = self._get(PLACES_URL, params)
        locais = []
        for feature in dados.get("features") or []:
            propriedades = feature.get("properties") or {}
            nome = (propriedades.get("name") or "").strip()
            if not nome:
                continue
            if filtro_nome and filtro_nome not in nome.lower():
                continue
            locais.append(
                {"nome": nome, "endereco": _endereco(propriedades), "aberto_agora": None}
            )
        return locais[:limite]

    def buscar(
        self, regiao: str, categorias: list[str], max_por_categoria: int = 5
    ) -> dict[str, Any]:
        """Geocodifica a região e busca cada categoria por perto.

        Levanta ``LocalizacaoIndisponivel`` sem chave e ``ValueError`` para
        categoria desconhecida; erros de rede do Geoapify sobem como
        ``httpx.HTTPError``.
        """
        if not self.api_key:
            raise LocalizacaoIndisponivel("GEOAPIFY_API_KEY não configurada.")
        desconhecidas = [c for c in categorias if c not in CATEGORIAS]
        if desconhecidas:
            raise ValueError(f"Categorias desconhecidas: {desconhecidas}")
        try:
            lon, lat = self._geocodificar(regiao)
        except LookupError:
            return {"status": "regiao_nao_encontrada", "fonte": FONTE, "regiao": regiao}

        resultados = {
            categoria: {
                "rotulo": CATEGORIAS[categoria][0],
                "locais": self._buscar_categoria(lon, lat, categoria, max_por_categoria),
            }
            for categoria in categorias
        }
        return {"status": "ok", "fonte": FONTE, "regiao": regiao, "resultados": resultados}

    def _run(self, regiao: str, categorias: list[str], max_por_categoria: int = 5) -> str:
        return json.dumps(self.buscar(regiao, categorias, max_por_categoria), ensure_ascii=False)


def localizacao_configurada() -> bool:
    """Indica se há chave do Geoapify para a busca de locais."""
    return bool(os.getenv("GEOAPIFY_API_KEY", "").strip())
