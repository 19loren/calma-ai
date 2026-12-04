from pathlib import Path
import csv
import json
import re

INDICE = Path("data/processed/indice_apostilas.csv")
PASTA_TXT = Path("data/processed/apostilas_extraidas")
PASTA_PDF = Path("data/pdf_brutos")
SAIDA = Path("data/processed/base_temas.jsonl")


def carregar_paginas(arquivo):
    texto = arquivo.read_text(encoding="utf-8")
    partes = re.split(r"=== PÁGINA PDF (\d+) ===", texto)

    paginas = {}
    for i in range(1, len(partes), 2):
        numero = int(partes[i])
        paginas[numero] = partes[i + 1].strip()

    return paginas


def main():
    registros = []

    with INDICE.open(encoding="utf-8-sig", newline="") as f:
        temas = list(csv.DictReader(f))

    for tema in temas:
        etapa = tema["etapa"]
        materia = tema["materia"]
        volume = int(tema["volume"])

        arquivo_txt = PASTA_TXT / etapa / materia / tema["arquivo"]
        arquivo_pdf = (
            PASTA_PDF / etapa / materia /
            Path(tema["arquivo"]).with_suffix(".pdf").name
        )

        if not arquivo_txt.exists():
            raise FileNotFoundError(f"TXT não encontrado: {arquivo_txt}")

        paginas = carregar_paginas(arquivo_txt)

        inicio = int(tema["inicio_pdf"])
        fim = int(tema["fim_pdf"])

        texto_tema = "\n\n".join(
            f"[Página PDF {numero}]\n{paginas[numero]}"
            for numero in range(inicio, fim + 1)
            if numero in paginas and paginas[numero]
        )

        registro = {
            "id": (
                f"{etapa}_{materia.upper()}_"
                f"V{volume:02d}_U{int(tema['unidade_numero']):02d}_"
                f"T{int(tema['tema_numero']):02d}"
            ),
            "etapa_eja": etapa,
            "materia": materia,
            "volume": volume,
            "unidade_id": f"U{int(tema['unidade_numero']):02d}",
            "unidade": tema["unidade"],
            "tema_id": f"T{int(tema['tema_numero']):02d}",
            "tema": tema["tema"],
            "pagina_inicio": inicio,
            "pagina_fim": fim,
            "arquivo_pdf": str(arquivo_pdf),
            "arquivo_txt": str(arquivo_txt),
            "texto": texto_tema,
        }

        registros.append(registro)

    SAIDA.parent.mkdir(parents=True, exist_ok=True)

    with SAIDA.open("w", encoding="utf-8") as f:
        for registro in registros:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")

    vazios = sum(not r["texto"].strip() for r in registros)

    print(f"Registros gerados: {len(registros)}")
    print(f"Registros sem texto: {vazios}")
    print(f"Arquivo gerado: {SAIDA}")
    print(f"Tamanho: {SAIDA.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
