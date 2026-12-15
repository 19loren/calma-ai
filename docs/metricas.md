# Métricas do Calma.AI

Onde ver: botão **📊** no cabeçalho da interface, `GET /api/metricas` (JSON) ou
`GET /api/metricas/prometheus` (Prometheus). Implementação em
`src/calma_ai/metricas.py`; testes em `tests/test_metricas.py` e
`frontend/e2e/app.spec.js`.

## O que é registrado

| Evento | Quando | Onde fica |
|---|---|---|
| **Turno** | cada mensagem atendida pelo tutor (API ou `uv run crewai run`) | `data/metricas/turnos.jsonl`, uma linha por turno, recarregado ao reiniciar |
| **Requisição HTTP** | cada chamada a uma rota da API (arquivos da interface não contam) | memória, desde o início do processo |

Cada linha de `turnos.jsonl` contém: `timestamp` (UTC), `estudante` (hash),
`origem`, `regra_reflexa`, `materia`, `canal` (`api`, `local` = CLI, `http` =
microsserviços), `duracao_ms`, `duracao_llm_ms`, `modelo`, `uso` (tokens),
`preco_entrada_usd_por_1m`, `preco_saida_usd_por_1m` e `custo_usd`.

Nenhum texto de mensagem é gravado nas métricas.

## Definições

**Uso**
- *Turnos*: mensagens atendidas, de qualquer origem.
- *Origem*: `reflexo` (agente reflexivo respondeu sozinho, sem LLM), `equipe`
  (diagnosticador → tutor → revisor), `basico` (servidor sem `GROQ_API_KEY`:
  reflexo + pergunta-guia) e `falha` (erro do LLM, formato inválido ou guardrail).
- *Estudantes únicos*: hashes distintos. O hash é `sha256(CALMA_METRICAS_SALT + ":" + student_id)`,
  truncado em 12 caracteres. Troque o sal em produção; trocar o sal "zera" a contagem
  de únicos daí em diante.
- *Taxa de falha*: turnos `falha` ÷ turnos.

**Latência**
- *Turno*: do início do atendimento até a resposta pronta, no servidor (inclui
  reflexo, LLM, guardrail e gravação do progresso; não inclui a rede até o navegador).
- *LLM*: só o tempo da execução da equipe CrewAI (todas as chamadas ao modelo).
- *Rotas HTTP*: tempo de cada requisição medido no middleware da API.
- Percentis pelo **ranque mais próximo**, sem interpolação: p95 é o menor valor
  que cobre 95% das amostras. A latência HTTP usa as últimas 2.000 amostras por rota.

**Tokens**
- Vêm de `CrewOutput.token_usage` do CrewAI: soma de todas as chamadas da equipe
  no turno (`prompt`, `completion`, `cached_prompt`, `total`, `requisicoes_llm`).
- Turnos bloqueados pelo guardrail **contam** tokens: o modelo foi chamado.
- *Tokens por turno com LLM*: total ÷ turnos que chamaram o modelo.

**Custo**
- `custo = (prompt × preço_entrada + completion × preço_saida) ÷ 1.000.000`, em USD.
- Os preços vêm de `CALMA_PRECO_ENTRADA_USD_POR_1M` e `CALMA_PRECO_SAIDA_USD_POR_1M`
  (copie da página de preços da Groq para o modelo em `CALMA_GROQ_MODEL`).
- O preço usado é gravado em cada turno: mudar o preço não reescreve o histórico.
- Sem preços configurados, os tokens são contados e o custo fica `null`
  (`turnos_sem_preco` diz quantos).

## Reproduzir os números

`turnos.jsonl` é a fonte. O relatório em Markdown (uso, latência, tokens, custo e turnos por dia) sai com:

```bash
uv run python -m scripts.metricas.relatorio --saida reports/metricas.md
```

Para recalcular só um bloco fora da API:

```bash
uv run python -c "from calma_ai.metricas import RegistroMetricas; from pathlib import Path; import json; print(json.dumps(RegistroMetricas(Path('data/metricas')).resumo()['tokens'], indent=2))"
```

Para um relatório do projeto, copie o `turnos.jsonl` do servidor
(`docker compose cp app:/app/data/metricas/turnos.jsonl .`) e use o comando acima.

## Variáveis

| Variável | Padrão | Efeito |
|---|---|---|
| `CALMA_METRICAS_DIR` | `data/metricas` | pasta do `turnos.jsonl`; vazio desliga a gravação |
| `CALMA_METRICAS_SALT` | `calma-ai` | sal do pseudônimo do estudante |
| `CALMA_METRICAS_TOKEN` | (vazio) | se definido, protege `/metricas` |
| `CALMA_PRECO_ENTRADA_USD_POR_1M` | (vazio) | preço dos tokens de entrada |
| `CALMA_PRECO_SAIDA_USD_POR_1M` | (vazio) | preço dos tokens de saída |

Com `CALMA_METRICAS_TOKEN` definido, o painel da interface mostra o erro 401: use
o endpoint com o header `X-Metricas-Token` (o painel é pensado para ambientes de
demonstração e para a equipe).
