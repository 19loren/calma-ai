import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient, models

load_dotenv(dotenv_path=Path.cwd() / ".env")

ENTRADA = Path("data/processed/base_fragmentos.jsonl")
COLECAO = "eja_apostilas"
MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

TAMANHO_LOTE = 64


def gerar_id_estavel(id_fragmento):
    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"calma-ai:eja_apostilas:{id_fragmento}"
        )
    )


def main():
    url = os.getenv("QDRANT_URL")
    chave = os.getenv("QDRANT_API_KEY")

    if not url or not chave:
        raise ValueError("QDRANT_URL ou QDRANT_API_KEY não configurados.")

    if not ENTRADA.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {ENTRADA}")

    client = QdrantClient(url=url, api_key=chave)

    colecoes = {
        c.name: c
        for c in client.get_collections().collections
    }

    if COLECAO not in colecoes:
        raise ValueError(f"Coleção {COLECAO} não existe.")

    config = client.get_collection(COLECAO)
    dimensao = config.config.params.vectors.size

    if dimensao != 384:
        raise ValueError(
            f"Dimensão incompatível: esperada 384, encontrada {dimensao}"
        )

    modelo = SentenceTransformer(MODELO)

    lote = []
    total_processado = 0

    quantidade_atual = client.count(
        collection_name=COLECAO,
        exact=True
    ).count

    print(f"Pontos existentes antes: {quantidade_atual}")
    print("Iniciando")

    def enviar_lote(fragmentos):
        textos = [item["texto_embedding"] for item in fragmentos]

        vetores = modelo.encode(
            textos,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )

        pontos = []

        for item, vetor in zip(fragmentos, vetores):
            payload = {
                chave: valor
                for chave, valor in item.items()
                if chave not in {"texto_embedding", "tokens"}
            }

            payload["tipo_conteudo"] = "tema_apostila"

            pontos.append(
                models.PointStruct(
                    id=gerar_id_estavel(item["id_fragmento"]),
                    vector=vetor.tolist(),
                    payload=payload,
                )
            )

        client.upsert(
            collection_name=COLECAO,
            points=pontos,
            wait=True,
        )

    with ENTRADA.open(encoding="utf-8") as arquivo:
        for linha in arquivo:
            if not linha.strip():
                continue

            item = json.loads(linha)
            lote.append(item)

            if len(lote) >= TAMANHO_LOTE:
                enviar_lote(lote)
                total_processado += len(lote)
                print(f"Processados: {total_processado}")
                lote = []

    if lote:
        enviar_lote(lote)
        total_processado += len(lote)

    total_final = client.count(
        collection_name=COLECAO,
        exact=True
    ).count

    print("\nConcluído!")
    print(f"Fragmentos processados: {total_processado}")
    print(f"Pontos na coleção: {total_final}")
    print(f"Novos pontos nesta execução: {total_final - quantidade_atual}")


if __name__ == "__main__":
    main()
