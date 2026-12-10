import json
import logging

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from calma_ai.knowledge.conteudos import buscar_topico, carregar_conteudos
from calma_ai.knowledge.faqs import FAQSearch, search_faqs
from calma_ai.knowledge.apostilas import buscar_fragmentos_apostilas

LOGGER = logging.getLogger(__name__)


class ConsultarConteudoInput(BaseModel):
    consulta: str = Field(
        description="Nome do tópico ou dúvida do estudante."
    )
    etapa_eja: str = Field(
        description="Etapa informada pelo estudante. Use exatamente EF ou EM."
    )
    materia: str = Field(
        description="Matéria informada pelo estudante. Use exatamente matematica ou portugues."
    )


class ConsultarConteudoTool(BaseTool):
    name: str = "consultar_conteudo_eja"
    description: str = (
        "Consulta três fontes pedagógicas separadas: conteúdos locais, FAQs e "
        "fragmentos das apostilas reais da EJA. Sempre informe a etapa e a matéria "
        "recebidas no contexto, sem tentar deduzi-las. Use as referências das "
        "apostilas para sustentar informações didáticas e preserve suas páginas."
    )
    args_schema: type[BaseModel] = ConsultarConteudoInput

    @staticmethod
    def _faq_payload(result: FAQSearch) -> dict[str, object]:
        return {
            "status_faq": "ambigua" if result.ambiguous else "correspondencia",
            "referencias_faq": [
                {
                    "id": match.faq.id,
                    "pergunta": match.faq.question,
                    "resposta": match.faq.answer,
                    "tema": match.faq.topic,
                    "documento": match.faq.document,
                    "fonte": match.faq.source,
                    "pdf": match.faq.pdf,
                    "paginas": match.faq.pages,
                    "origem": match.faq.origin,
                    "similaridade": round(match.score, 4),
                }
                for match in result.matches
            ],
        }

    def _run(
        self,
        consulta: str,
        etapa_eja: str,
        materia: str,
    ) -> str:
        encontrado = buscar_topico(consulta)

        try:
            faqs = search_faqs(consulta)
        except FileNotFoundError as erro:
            LOGGER.warning("Base FAQ indisponível: %s", erro)
            faqs = None

        try:
            fragmentos = buscar_fragmentos_apostilas(
                consulta,
                etapa_eja=etapa_eja,
                materia=materia,
            )
            status_apostilas = (
                "correspondencia" if fragmentos else "sem_correspondencia"
            )
        except Exception:
            LOGGER.exception("Falha ao consultar as apostilas da EJA.")
            fragmentos = []
            status_apostilas = "erro"

        if encontrado is None:
            resultado: dict[str, object] = {"topico": "outro"}
        else:
            chave, dados = encontrado
            dados_sem_chaves = {
                key: value
                for key, value in dados.items()
                if key != "palavras_chave"
            }
            resultado = {"topico": chave, **dados_sem_chaves}

        if faqs is None:
            resultado["status_faq"] = "indisponivel"
        elif faqs.matches:
            resultado.update(self._faq_payload(faqs))
        else:
            resultado["status_faq"] = "sem_correspondencia"

        resultado["status_apostilas"] = status_apostilas
        resultado["referencias_apostilas"] = fragmentos

        resultado["etapa_eja_consultada"] = etapa_eja
        resultado["materia_consultada"] = materia

        if encontrado is None:
            resultado["topicos_disponiveis"] = carregar_conteudos()

        return json.dumps(resultado, ensure_ascii=False, indent=2)
