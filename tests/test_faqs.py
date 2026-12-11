import json

import numpy as np
import pytest

import calma_ai.knowledge.faqs as faq_module
from calma_ai.knowledge.faqs import parse_faqs, search_faqs, search_many_faqs
from calma_ai.tools.conteudo import ConsultarConteudoTool
import calma_ai.tools.conteudo as conteudo_tool

FAQ_FIXTURE = """\
# FAQs CMSP - Base para RAG

# Documento 02: Como pensar diferentes realidades

## O que é socialização?

Socialização é o processo de aprendizagem de normas, regras e costumes que permite a convivência em sociedade. Começa nas relações familiares e continua na escola e em outros grupos.

**ID:** cmsp-02-002
**Tema:** Como pensar diferentes realidades
**Fonte:** 17.08_20H00_AUD1_ID1960_1T_EJA_EM_Como_pensar_diferentes_realidades.pptx
**PDF:** 02_como_pensar_diferentes_realidades.pdf
**Páginas do PDF / slides:** 8
**Origem:** [Google Drive](https://docs.google.com/presentation/d/1BSEZGTpQfoaSSF7UiWJUGaYuZoFcWK2x/edit?usp=drivesdk&ouid=107159505966451091098&rtpof=true&sd=true)

## O que significa desnaturalizar uma cultura?

Significa reconhecer que práticas culturais são construções humanas, em vez de tratá-las como naturais e inevitáveis. Essa compreensão favorece o respeito a hábitos de outras culturas.

**ID:** cmsp-02-003
**Tema:** Como pensar diferentes realidades
**Fonte:** 17.08_20H00_AUD1_ID1960_1T_EJA_EM_Como_pensar_diferentes_realidades.pptx
**PDF:** 02_como_pensar_diferentes_realidades.pdf
**Páginas do PDF / slides:** 8
**Origem:** [Google Drive](https://docs.google.com/presentation/d/1BSEZGTpQfoaSSF7UiWJUGaYuZoFcWK2x/edit?usp=drivesdk&ouid=107159505966451091098&rtpof=true&sd=true)

# Documento 26: Desnaturalização

## Como a socialização influencia nossos costumes?

Por meio da família, da escola e de outros grupos, aprendemos e internalizamos normas e concepções. A aula destaca que experiências e trajetórias diferentes produzem pessoas e perspectivas singulares.

**ID:** cmsp-26-005
**Tema:** Desnaturalização
**Fonte:** 01.07_20H00_AUD1_ID1058_CI_EJA_1T_Desnaturalização.pptx
**PDF:** 26_desnaturalizacao.pdf
**Páginas do PDF / slides:** 10
**Origem:** [Google Drive](https://docs.google.com/presentation/d/1nhn0qv12joYBKVHD-fOOHdRIS7tE8WAs/edit?usp=drivesdk&ouid=107159505966451091098&rtpof=true&sd=true)
"""


class FakeEmbeddingModel:
    def encode(self, texts, **_kwargs):
        vectors = []
        for text in texts:
            normalized = text.lower()
            if text.startswith("Pergunta:"):
                if "desnaturalizar" in normalized:
                    vector = [0, 1, 0, 0]
                elif "socialização influencia" in normalized:
                    vector = [0, 0, 1, 0]
                elif "socialização" in normalized:
                    vector = [1, 0, 0, 0]
                else:
                    vector = [0, 0, 0, 1]
            elif "socialização e costumes" in normalized or normalized == "socialização":
                vector = [1, 0, 1, 0]
            elif "regras" in normalized and "sociedade" in normalized:
                vector = [1, 0, 0, 0]
            elif "aprendizagem" in normalized and "normas" in normalized:
                vector = [1, 0, 0, 0]
            elif "receita de bolo" in normalized:
                vector = [0, 0, 0, 1]
            elif "regras" in normalized:
                vector = [0.8, 0.6, 0, 0]
            else:
                vector = [0, 0, 0, 0]
            vectors.append(vector)
        return np.asarray(vectors, dtype=np.float32)


@pytest.fixture(autouse=True)
def use_fake_embedding_model(monkeypatch):
    fake_model = FakeEmbeddingModel()
    monkeypatch.setattr(faq_module, "_load_model", lambda _model_name: fake_model)
    monkeypatch.delenv("CALMA_EMBEDDING_MODEL", raising=False)
    monkeypatch.delenv("CALMA_FAQ_MIN_SIMILARITY", raising=False)
    monkeypatch.delenv("CALMA_FAQ_AMBIGUITY_MARGIN_RATIO", raising=False)
    faq_module._load_index.cache_clear()
    yield
    faq_module._load_index.cache_clear()


def test_parser_preserves_question_answer_and_source_metadata():
    faqs = parse_faqs(FAQ_FIXTURE)

    assert len(faqs) == 3
    assert faqs[0].id == "cmsp-02-002"
    assert faqs[0].question == "O que é socialização?"
    assert faqs[0].answer.startswith("Socialização é o processo")
    assert faqs[0].topic == "Como pensar diferentes realidades"
    assert faqs[0].pages == "8"
    assert faqs[0].origin.startswith("Google Drive (https://docs.google.com/")


def test_parser_rejects_missing_metadata_and_duplicate_ids():
    with pytest.raises(ValueError, match="metadados ausentes"):
        parse_faqs("# Documento 01: Teste\n\n## Pergunta\n\nResposta.")

    duplicated = FAQ_FIXTURE.replace("cmsp-02-003", "cmsp-02-002")
    with pytest.raises(ValueError, match="identificadores duplicados"):
        parse_faqs(duplicated)


def test_retrieval_ranks_paraphrase_and_does_not_split_answer(tmp_path):
    corpus = tmp_path / "faqs.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")

    result = search_faqs(
        "Como aprendemos regras e costumes para viver em sociedade?",
        path=corpus,
    )

    assert result.matches[0].faq.id == "cmsp-02-002"
    assert "relações familiares" in result.matches[0].faq.answer
    assert result.matches[0].faq.topic == "Como pensar diferentes realidades"


def test_retrieval_abstains_without_shared_informative_terms(tmp_path):
    corpus = tmp_path / "faqs.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")

    assert search_faqs("o que é?", path=corpus).matches == ()
    assert search_faqs("receita de bolo", path=corpus).matches == ()


def test_retrieval_marks_nearby_subjects_as_ambiguous(tmp_path):
    corpus = tmp_path / "faqs.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")

    result = search_faqs("socialização e costumes", path=corpus)

    assert {match.faq.id for match in result.matches} == {"cmsp-02-002", "cmsp-26-005"}
    assert result.ambiguous


def test_single_term_matching_multiple_subjects_is_ambiguous(tmp_path):
    corpus = tmp_path / "faqs.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")

    result = search_faqs("socialização", path=corpus)

    assert {match.faq.id for match in result.matches} == {"cmsp-02-002", "cmsp-26-005"}
    assert result.ambiguous


def test_retrieval_applies_minimum_similarity_threshold(tmp_path):
    corpus = tmp_path / "faqs.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")

    assert search_faqs("regras sociais", path=corpus, min_similarity=0.85).matches == ()
    result = search_faqs("regras sociais", path=corpus, min_similarity=0.75)
    assert result.matches[0].faq.id == "cmsp-02-002"


def test_batch_retrieval_keeps_query_order_and_empty_queries(tmp_path):
    corpus = tmp_path / "faqs.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")

    results = search_many_faqs(
        ["Como aprendemos regras e costumes para viver em sociedade?", "", "receita de bolo"],
        path=corpus,
    )

    assert results[0].matches[0].faq.id == "cmsp-02-002"
    assert results[1].matches == ()
    assert results[2].matches == ()


def test_retrieval_rejects_invalid_similarity_threshold(tmp_path):
    corpus = tmp_path / "faqs.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")

    with pytest.raises(ValueError, match="entre 0 e 1"):
        search_faqs("socialização", path=corpus, min_similarity=1.1)


def test_conteudo_tool_returns_grounded_faq_and_ambiguity_status(
    tmp_path, monkeypatch
):
    corpus = tmp_path / "faqs.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")
    monkeypatch.setenv("CALMA_FAQ_PATH", str(corpus))
    monkeypatch.setattr(
        conteudo_tool,
        "buscar_fragmentos_apostilas",
        lambda *args, **kwargs: [],
    )

    response = json.loads(
        ConsultarConteudoTool()._run(
            "aprendizagem de normas sociais",
            etapa_eja="EM",
            materia="portugues",
        )
    )

    assert response["status_faq"] in {"correspondencia", "ambigua"}
    assert response["referencias_faq"][0]["id"] == "cmsp-02-002"
    assert response["referencias_faq"][0]["tema"] == "Como pensar diferentes realidades"
    assert response["status_apostilas"] == "sem_correspondencia"
    assert response["etapa_eja_consultada"] == "EM"
    assert response["materia_consultada"] == "portugues"


def test_conteudo_tool_reports_missing_corpus_without_breaking_curriculum(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("CALMA_FAQ_PATH", str(tmp_path / "inexistente.md"))
    monkeypatch.setattr(
        conteudo_tool,
        "buscar_fragmentos_apostilas",
        lambda *args, **kwargs: [],
    )

    response = json.loads(
        ConsultarConteudoTool()._run(
            "porcentagem",
            etapa_eja="EF",
            materia="matematica",
        )
    )

    assert response["topico"] == "porcentagem"
    assert response["status_faq"] == "indisponivel"
    assert response["status_apostilas"] == "sem_correspondencia"


LOTE_FIXTURE = """# Documento 1: Porcentagem (EJA - Matemática)

## Como calcular desconto percentual?
Multiplique o valor pela taxa dividida por 100 e subtraia do preço.

**ID:** MAT-M01-A01-Q01
**Materia:** matematica
**Aula ID:** MAT-M01-A01
**Tema:** Porcentagem e Descontos
**Fonte:** Caderno EJA
**PDF:** mat.pdf
**Páginas do PDF / slides:** 10
**Origem:** Material EJA
"""


def test_busca_local_usa_consolidado_e_lotes(tmp_path, monkeypatch):
    consolidado = tmp_path / "FAQ_CONSOLIDADO.md"
    consolidado.write_text(FAQ_FIXTURE, encoding="utf-8")
    lotes = tmp_path / "lotes" / "01_matematica"
    lotes.mkdir(parents=True)
    (lotes / "mod01.md").write_text(LOTE_FIXTURE, encoding="utf-8")
    (lotes / "README.md").write_text("Notas internas, fora do formato FAQ.", encoding="utf-8")
    monkeypatch.delenv("CALMA_FAQ_PATH", raising=False)
    monkeypatch.setattr(faq_module, "DEFAULT_FAQ_PATH", consolidado)
    monkeypatch.setenv("CALMA_LOTES_DIR", str(tmp_path / "lotes"))

    caminhos = faq_module.faq_paths()
    faqs, embeddings = faq_module._load_index(
        faq_module._corpus_signature(caminhos), "fake"
    )

    ids = {faq.id for faq in faqs}
    assert "cmsp-02-002" in ids
    assert "MAT-M01-A01-Q01" in ids
    assert len(faqs) == embeddings.shape[0] == 4


def test_calma_faq_path_restringe_a_um_arquivo(tmp_path, monkeypatch):
    corpus = tmp_path / "so_este.md"
    corpus.write_text(FAQ_FIXTURE, encoding="utf-8")
    monkeypatch.setenv("CALMA_FAQ_PATH", str(corpus))

    assert faq_module.faq_paths() == (corpus,)

def test_conteudo_tool_preserves_apostila_references(monkeypatch):
    fragmento = {
        "id_fragmento": "EF_MAT_V01_U01_T01_P017_C001",
        "etapa_eja": "EF",
        "materia": "matematica",
        "volume": 1,
        "unidade": "Os números ao nosso redor",
        "tema": "Utilização dos números",
        "pagina_inicio": 17,
        "pagina_fim": 17,
        "texto": "Texto real da apostila.",
        "similaridade": 0.87,
    }

    def buscar_simulada(consulta, *, etapa_eja, materia):
        assert etapa_eja == "EF"
        assert materia == "matematica"
        return [fragmento]

    monkeypatch.setattr(
        conteudo_tool,
        "buscar_fragmentos_apostilas",
        buscar_simulada,
    )

    resultado = json.loads(
        ConsultarConteudoTool()._run(
            "porcentagem",
            etapa_eja="EF",
            materia="matematica",
        )
    )

    assert resultado["status_apostilas"] == "correspondencia"
    assert resultado["referencias_apostilas"][0]["texto"] == "Texto real da apostila."
    assert resultado["referencias_apostilas"][0]["pagina_inicio"] == 17
    assert resultado["referencias_apostilas"][0]["volume"] == 1
