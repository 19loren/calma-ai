from __future__ import annotations

import argparse
from pathlib import Path

import pymupdf


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extrai texto paginado de um PDF para curadoria de conteúdo."
    )
    parser.add_argument("pdf", type=Path, help="Caminho do PDF de entrada.")
    parser.add_argument("--saida", type=Path, required=True, help="Arquivo TXT de saída.")
    args = parser.parse_args()

    if not args.pdf.exists():
        raise FileNotFoundError(f"PDF não encontrado: {args.pdf}")

    pdf = pymupdf.open(args.pdf)
    blocos: list[str] = []

    for numero, pagina in enumerate(pdf, start=1):
        texto = pagina.get_text("text").strip()

        bloco = (
            f"=== PÁGINA PDF {numero} ===\n"
            f"{texto if texto else '[SEM TEXTO EXTRAÍVEL]'}"
        )
        blocos.append(bloco)

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text("\n\n".join(blocos), encoding="utf-8")

    print(f"PDF: {args.pdf}")
    print(f"Páginas extraídas: {len(pdf)}")
    print(f"Arquivo gerado: {args.saida}")

    pdf.close()


if __name__ == "__main__":
    main()
