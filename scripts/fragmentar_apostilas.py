from pathlib import Path
import json
import re

from sentence_transformers import SentenceTransformer

ENTRADA = Path("data/processed/base_temas.jsonl")
SAIDA = Path("data/processed/base_fragmentos.jsonl")

MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

LIMITE_TOKENS = 120
SOBREPOSICAO = 15


def carregar_paginas(texto):
    partes = re.split(r"\[Página PDF (\d+)\]", texto)
    paginas = []

    for i in range(1, len(partes), 2):
        numero = int(partes[i])
        conteudo = partes[i + 1].strip()

        if conteudo:
            paginas.append((numero, conteudo))

    return paginas


def main():
    modelo = SentenceTransformer(MODELO)
    tokenizer = modelo.tokenizer

    fragmentos = []

    with ENTRADA.open(encoding="utf-8") as arquivo:
        temas = [json.loads(linha) for linha in arquivo if linha.strip()]

    for tema in temas:
        prefixo = (
            f"Etapa: {tema['etapa_eja']}. "
            f"Matéria: {tema['materia']}. "
            f"Volume: {tema['volume']}. "
            f"Unidade: {tema['unidade']}. "
            f"Tema: {tema['tema']}.\n"
        )

        tokens_prefixo = len(
            tokenizer.encode(prefixo, add_special_tokens=True)
        )

        tamanho_bloco = LIMITE_TOKENS - tokens_prefixo

        if tamanho_bloco <= SOBREPOSICAO:
            raise ValueError(
                f"Metadados muito longos no tema {tema['id']}"
            )

        paginas = carregar_paginas(tema["texto"])

        for numero_pagina, texto_pagina in paginas:
            tokens = tokenizer.encode(
                texto_pagina,
                add_special_tokens=False
            )

            inicio = 0
            numero_fragmento = 1

            while inicio < len(tokens):
                fim = min(inicio + tamanho_bloco, len(tokens))

                trecho_tokens = tokens[inicio:fim]
                trecho = tokenizer.decode(
                    trecho_tokens,
                    skip_special_tokens=True
                ).strip()

                if trecho:
                    texto_embedding = prefixo + trecho

                    total_tokens = len(
                        tokenizer.encode(
                            texto_embedding,
                            add_special_tokens=True
                        )
                    )

                    if total_tokens > 128:
                        raise ValueError(
                            f"Fragmento excedeu 128 tokens: "
                            f"{tema['id']}, página {numero_pagina}"
                        )

                    registro = {
                        "id_fragmento": (
                            f"{tema['id']}_P{numero_pagina:03d}_"
                            f"C{numero_fragmento:03d}"
                        ),
                        "tema_id_completo": tema["id"],
                        "etapa_eja": tema["etapa_eja"],
                        "materia": tema["materia"],
                        "volume": tema["volume"],
                        "unidade_id": tema["unidade_id"],
                        "unidade": tema["unidade"],
                        "tema_id": tema["tema_id"],
                        "tema": tema["tema"],
                        "pagina_inicio": numero_pagina,
                        "pagina_fim": numero_pagina,
                        "arquivo_pdf": tema["arquivo_pdf"],
                        "texto": trecho,
                        "texto_embedding": texto_embedding,
                        "tokens": total_tokens,
                    }

                    fragmentos.append(registro)
                    numero_fragmento += 1

                if fim >= len(tokens):
                    break

                inicio = fim - SOBREPOSICAO

    SAIDA.parent.mkdir(parents=True, exist_ok=True)

    with SAIDA.open("w", encoding="utf-8") as arquivo:
        for fragmento in fragmentos:
            arquivo.write(
                json.dumps(fragmento, ensure_ascii=False) + "\n"
            )

    print(f"Temas processados: {len(temas)}")
    print(f"Fragmentos gerados: {len(fragmentos)}")
    print(f"Arquivo: {SAIDA}")
    print(f"Tamanho: {SAIDA.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
