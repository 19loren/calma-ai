"""Baixa os modelos do Hugging Face usados em tempo de execução.

Usado no build da imagem Docker para que o servidor não baixe ~1 GB a cada
reinício. Usa as mesmas funções da aplicação, então o cache gerado é
exatamente o que ela procura (em HF_HOME).

    HF_HOME=/opt/hf python scripts/deploy/baixar_modelos.py
"""

from __future__ import annotations

import os

from calma_ai.knowledge.faqs import _encode, _load_model, _model_name
from calma_ai.tools.emocao import _probabilidades_brutas, carregar_analisador


def main() -> None:
    print(f"HF_HOME={os.getenv('HF_HOME')}")

    modelo = _model_name()
    print(f"Embeddings: {modelo}")
    vetores = _encode(_load_model(modelo), ["Quanto é 15% de 80 reais?"])
    print(f"  ok, dimensão {vetores.shape[-1]}")

    print("Emoções: pysentimiento/bert-pt-emotion")
    carregar_analisador()
    probabilidades = _probabilidades_brutas("Não estou entendendo nada")
    print(f"  ok, {len(probabilidades)} emoções")


if __name__ == "__main__":
    main()
