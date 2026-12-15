from calma_ai.metricas import RegistroMetricas, UsoLLM
from scripts.metricas import relatorio


def _registrar_turnos(pasta, monkeypatch):
    monkeypatch.setenv("CALMA_PRECO_ENTRADA_USD_POR_1M", "0.10")
    monkeypatch.setenv("CALMA_PRECO_SAIDA_USD_POR_1M", "0.40")
    registro = RegistroMetricas(pasta)
    registro.registrar_turno(student_id="ana", origem="reflexo", duracao_ms=12, regra_reflexa="R5")
    registro.registrar_turno(
        student_id="bia",
        origem="equipe",
        duracao_ms=4200,
        duracao_llm_ms=4000,
        uso=UsoLLM(prompt_tokens=1000, completion_tokens=200, total_tokens=1200, requisicoes=3),
        materia="matematica",
    )


def test_relatorio_grava_markdown_com_uso_latencia_tokens_e_custo(tmp_path, monkeypatch):
    _registrar_turnos(tmp_path, monkeypatch)
    saida = tmp_path / "relatorio.md"

    assert relatorio.main(["--pasta", str(tmp_path), "--saida", str(saida)]) == 0

    texto = saida.read_text(encoding="utf-8")
    assert "| Turnos atendidos | 2 |" in texto
    assert "| Estudantes únicos | 2 |" in texto
    assert "| Agente reflexo (sem LLM) | 1 |" in texto
    assert "| Equipe de agentes (LLM) | 1 |" in texto
    assert "| Turno completo |" in texto and "4.20 s" in texto
    assert "| Tokens totais | 1.200 |" in texto
    # (1000 × 0,10 + 200 × 0,40) / 1.000.000 = 0,00018
    assert "| Custo total | US$ 0.000180 |" in texto
    assert "sem preço configurado" not in texto


def test_relatorio_avisa_quando_nao_ha_turnos(tmp_path, capsys):
    assert relatorio.main(["--pasta", str(tmp_path)]) == 1
    assert "Converse com o tutor" in capsys.readouterr().err
