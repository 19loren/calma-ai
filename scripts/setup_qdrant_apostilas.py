import os
from pathlib import Path

from dotenv import load_dotenv
from qdrant_client import QdrantClient, models

load_dotenv(dotenv_path=Path.cwd() / ".env")

NOME_COLECAO = "eja_apostilas"
DIMENSAO_VETOR = 384


def main():
    url = os.getenv("QDRANT_URL")
    chave = os.getenv("QDRANT_API_KEY")

    if not url or not chave:
        raise ValueError("QDRANT_URL ou QDRANT_API_KEY não configurados.")

    client = QdrantClient(url=url, api_key=chave)

    existentes = {
        colecao.name
        for colecao in client.get_collections().collections
    }

    if NOME_COLECAO in existentes:
        print(f"A coleção {NOME_COLECAO} já existe. Nenhuma alteração feita.")
        return

    client.create_collection(
        collection_name=NOME_COLECAO,
        vectors_config=models.VectorParams(
            size=DIMENSAO_VETOR,
            distance=models.Distance.COSINE,
        ),
    )

    campos = [
        "etapa_eja",
        "materia",
        "volume",
        "unidade_id",
        "tema_id",
        "tema_id_completo",
        "pagina_inicio",
        "pagina_fim",
    ]

    for campo in campos:
        client.create_payload_index(
            collection_name=NOME_COLECAO,
            field_name=campo,
            field_schema=models.PayloadSchemaType.KEYWORD
            if campo not in {"volume", "pagina_inicio", "pagina_fim"}
            else models.PayloadSchemaType.INTEGER,
        )

    print(f"Coleção criada: {NOME_COLECAO}")
    print(f"Dimensão dos vetores: {DIMENSAO_VETOR}")
    print(f"Índices criados: {len(campos)}")


if __name__ == "__main__":
    main()
