from pathlib import Path
import csv
import re

PASTA = Path("data/processed/apostilas_extraidas")
SAIDA = Path("data/processed/indice_apostilas.csv")


def separar_paginas(texto):
    partes = re.split(r"PÁGINA PDF (\d+)", texto)
    paginas = {}

    for i in range(1, len(partes), 2):
        numero = int(partes[i])
        paginas[numero] = partes[i + 1]

    return paginas


def extrair_indice(arquivo):
    texto = arquivo.read_text(encoding="utf-8")
    paginas = separar_paginas(texto)

    unidades = []
    unidade_atual = None

    for numero_pagina, conteudo in paginas.items():
        linhas = conteudo.splitlines()
        linhas_unidas = []
        i = 0

        while i < len(linhas):
            linha = linhas[i].strip()

            # junta titulos de unidades quebrados em duas linhas
            if (
                re.match(r"^Unidade\s+\d+\s*[−–—‒-]", linha, re.IGNORECASE)
                and not re.search(r"\.{2,}\s*\d+\s*$", linha)
                and i + 1 < len(linhas)
                and re.search(r"\.{2,}\s*\d+\s*$", linhas[i + 1].strip())
            ):
                linha += " " + linhas[i + 1].strip()
                i += 1

            linhas_unidas.append(linha)
            i += 1

        for linha in linhas_unidas:
            unidade = re.match(
                r"^Unidade\s+(\d+)\s*[−–—‒-]\s*(.+?)\s*\.{2,}\s*(\d+)\s*$",
                linha,
                re.IGNORECASE,
            )

            tema = re.match(
                r"^Tema\s+(\d+)\s*[−–—‒-]\s*(.+?)\s*\.{2,}\s*(\d+)\s*$",
                linha,
                re.IGNORECASE,
            )

            if unidade:
                unidade_atual = {
                    "numero": int(unidade.group(1)),
                    "titulo": unidade.group(2).strip(),
                }

            elif tema and unidade_atual:
                inicio = int(tema.group(3))

                unidades.append({
                    "unidade_numero": unidade_atual["numero"],
                    "unidade": unidade_atual["titulo"],
                    "tema_numero": int(tema.group(1)),
                    "tema": tema.group(2).strip(),
                    "inicio_pdf": inicio,
                })

    etapa = arquivo.parts[-3]
    materia = arquivo.parts[-2]
    volume_match = re.search(r"vol\s+(\d+)", arquivo.name, re.IGNORECASE)
    volume = int(volume_match.group(1)) if volume_match else ""

    resultados = []

    for i, item in enumerate(unidades):
        inicio = item["inicio_pdf"]

        if i + 1 < len(unidades):
            fim = unidades[i + 1]["inicio_pdf"] - 1
        else:
            fim = max(paginas) if paginas else ""

        resultados.append({
            "etapa": etapa,
            "materia": materia,
            "volume": volume,
            "unidade_numero": item["unidade_numero"],
            "unidade": item["unidade"],
            "tema_numero": item["tema_numero"],
            "tema": item["tema"],
            "inicio_pdf": inicio,
            "fim_pdf": fim,
            "validacao": "conferir",
            "arquivo": arquivo.name,
        })

    return resultados

def main():
    arquivos = sorted(PASTA.rglob("*.txt"))
    todos = []

    for arquivo in arquivos:
        resultados = extrair_indice(arquivo)
        todos.extend(resultados)
        print(f"{arquivo}: {len(resultados)} temas encontrados")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)

    if todos:
        with SAIDA.open("w", newline="", encoding="utf-8-sig") as f:
            escritor = csv.DictWriter(f, fieldnames=todos[0].keys())
            escritor.writeheader()
            escritor.writerows(todos)

    print(f"\nApostilas processadas: {len(arquivos)}")
    print(f"Temas encontrados: {len(todos)}")
    print(f"Índice gerado: {SAIDA}")


if __name__ == "__main__":
    main()
