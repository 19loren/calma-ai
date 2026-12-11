from pathlib import Path
import os

from dotenv import load_dotenv
from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer


load_dotenv(dotenv_path=Path.cwd() / ".env")

URL_QDRANT = os.getenv("QDRANT_URL")
CHAVE_QDRANT = os.getenv("QDRANT_API_KEY")

COLECAO = "eja_apostilas"
MODELO_EMBEDDING = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

TESTES = [
    {
        "pergunta": "Como resolver uma equação?",
        "etapa": "EF",
        "materia": "matematica",
        "volume": None,
    },
    {
        "pergunta": "Como resolver uma equação do segundo grau?",
        "etapa": "EM",
        "materia": "matematica",
        "volume": None,
    },
    {
        "pergunta": "Como identificar argumentos em um texto de opinião?",
        "etapa": "EF",
        "materia": "portugues",
        "volume": None,
    },
]


def criar_filtro(teste):
    condicoes = [
        models.FieldCondition(
            key="etapa_eja",
            match=models.MatchValue(value=teste["etapa"]),
        ),
        models.FieldCondition(
            key="materia",
            match=models.MatchValue(value=teste["materia"]),
        ),
    ]

    if teste["volume"] is not None:
        condicoes.append(
            models.FieldCondition(
                key="volume",
                match=models.MatchValue(value=teste["volume"]),
            )
        )

    return models.Filter(must=condicoes)


def main():
    if not URL_QDRANT or not CHAVE_QDRANT:
        raise ValueError("Confira QDRANT_URL e QDRANT_API_KEY no .env.")

    cliente = QdrantClient(
        url=URL_QDRANT,
        api_key=CHAVE_QDRANT,
    )

    if not cliente.collection_exists(COLECAO):
        raise ValueError(f"Coleção {COLECAO} não encontrada.")

    print("Carregando modelo de embeddings...")
    modelo = SentenceTransformer(MODELO_EMBEDDING)

    for teste in TESTES:
        print("\n" + "=" * 75)
        print(f"PERGUNTA: {teste['pergunta']}")
        print(f"FILTRO: {teste['etapa']} | {teste['materia']}")
        print("=" * 75)

        vetor = modelo.encode(
            teste["pergunta"],
            normalize_embeddings=True,
        ).tolist()

        resultados = cliente.query_points(
            collection_name=COLECAO,
            query=vetor,
            query_filter=criar_filtro(teste),
            limit=5,
            with_payload=True,
        ).points

        if not resultados:
            print("Nenhum resultado encontrado com esses filtros.")
            continue

        for i, resultado in enumerate(resultados, start=1):
            dados = resultado.payload or {}

            etapa = dados.get("etapa_eja")
            materia = dados.get("materia")

            filtro_ok = (
                etapa == teste["etapa"]
                and materia == teste["materia"]
            )

            print(f"\nResultado {i}")
            print(f"Similaridade: {resultado.score:.4f}")
            print(f"Etapa: {etapa}")
            print(f"Matéria: {materia}")
            print(f"Volume: {dados.get('volume')}")
            print(f"Unidade: {dados.get('unidade')}")
            print(f"Tema: {dados.get('tema')}")
            print(f"Página: {dados.get('pagina_pdf', dados.get('pagina_inicio'))}")
            print(f"Filtro respeitado: {'SIM' if filtro_ok else 'NÃO'}")
            print(f"Trecho: {dados.get('texto', '')[:350]}")

    print("\nTestes de filtros finalizados.")


if __name__ == "__main__":
    main()
