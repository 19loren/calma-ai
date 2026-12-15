# Documentação da API REST — Calma.AI

Guia de integração para o **frontend** consumir a API REST do Calma.AI.

- **Base URL (desenvolvimento local):** `http://127.0.0.1:8000` (ou `http://localhost:8000`)
- **Documentação interativa (Swagger / OpenAPI):** `http://127.0.0.1:8000/docs`
- **Prefixo `/api`:** todas as rotas abaixo também respondem sob `/api` (ex.: `/api/chat`).
  É o prefixo usado pelo frontend, tanto no Vite (proxy) quanto em produção, onde a
  mesma porta serve a interface em `/` e a API em `/api`. As métricas agregam
  `/chat` e `/api/chat` como o mesmo endpoint.
- **CORS configurado:** `http://localhost:5173` e `http://127.0.0.1:5173` (Vite), liberando todos os métodos e headers.

---

## Como subir a API localmente

Pré-requisito: `.env` na raiz do projeto com `GROQ_API_KEY` (necessária quando a dúvida vai para a equipe de agentes LLM; saudações, mensagens vazias e crises são tratadas pelo agente reflexivo sem LLM).

### Modo padrão (processo único — recomendado para desenvolver o frontend)

```powershell
uv run api
```

Isso sobe a API pública na porta `8000`.

### Modo distribuído (microsserviços dos agentes — transparente para o frontend)

O frontend **sempre** conversa apenas com a porta `8000`. Caso o backend seja executado com os agentes separados:

```powershell
# No .env: CALMA_INTERNAL_TOKEN=<segredo> e CALMA_USAR_AGENTES_HTTP=1
uv run uvicorn calma_ai.api.agentes:diagnosticador_app --port 8101
uv run uvicorn calma_ai.api.agentes:tutor_app --port 8102
uv run uvicorn calma_ai.api.agentes:revisor_app --port 8103
uv run api
```

---

## Endpoints Públicos

### 1. `GET /health`
Verifica se a API está no ar e qual modo de agentes está ativo.

- **Query params opcionais:**
  - `verificar_agentes` (`boolean`, padrão `false`) — força o ping nos microsserviços `8101/8102/8103`.
- **Resposta `200 OK`:**
  ```json
  {
    "status": "ok",
    "versao": "3f2c1a…",
    "groq_configurado": true,
    "modo_tutor": "completo",
    "modo_agentes": "local",
    "localizacao_configurada": false
  }
  ```
  `localizacao_configurada` diz se há `GEOAPIFY_API_KEY`; a interface só mostra o
  botão **Onde estudar** quando é `true`.
  `versao` é o commit da imagem implantada (`CALMA_VERSAO`; `dev` fora do Docker).
  `modo_tutor` é `"basico"` quando o servidor não tem `GROQ_API_KEY`: o tutor então
  responde com o agente reflexivo e perguntas-guia, sem IA generativa (origem `basico`).
  Quando `modo_agentes` é `"http"` (ou `verificar_agentes=true`), também retorna:
  ```json
  "agentes": {
    "diagnosticador": "ok",
    "tutor": "ok",
    "revisor": "ok"
  }
  ```
  *(Cada agente pode ter status `"ok"`, `"erro"` ou `"fora_do_ar"`.)*

---

### 2. `POST /chat` *(rota principal de tutoria)*
Envia a mensagem do estudante e retorna a resposta socrática do tutor (ou resposta reflexa imediata). Nunca expõe campos internos como `resposta_esperada`, `justificativa` ou `emocao`.

- **Body (`application/json`):**
  ```json
  {
    "student_id": "maria_01",
    "mensagem": "Trabalho em loja e preciso calcular 15% de desconto numa camisa de 100 reais",
    "subject": "porcentagem",
    "everyday_context": "trabalho em loja"
  }
  ```
  - `student_id` (`string`, obrigatório, 1–64 chars, não pode conter apenas espaços)
  - `mensagem` (`string`, obrigatório, até 2000 chars; string vazia é aceita e tratada pela regra `R2`)
  - `subject` (`string | null`, opcional, até 200 chars)
  - `everyday_context` (`string | null`, opcional, até 300 chars)

- **Resposta `200 OK`:**
  ```json
  {
    "student_id": "maria_01",
    "resposta": "Boa tentativa! E se a camisa custasse 200 reais, como ficaria?",
    "origem": "equipe",
    "regra_reflexa": "R6",
    "alerta": false,
    "topico": "porcentagem",
    "proxima_acao": "validar_e_avancar",
    "sinal_pedagogico": "confusao",
    "revisor_ajustou": false
  }
  ```
  - `origem`: `"reflexo" | "equipe" | "falha"`
  - `regra_reflexa`: `"R1"` (crise), `"R2"` (vazia), `"R3"` (saudação), `"R4"` (desânimo), `"R5"` (pede resposta pronta), `"R6"` (dúvida), `"R7"` (sem dúvida identificada)
  - `alerta`: **`true` na regra `R1` (crise)** — o frontend deve abrir o modal/card de apoio com CVV (`188`) e SAMU (`192`).
  - `proxima_acao`: `"fazer_pergunta" | "dar_dica" | "validar_e_avancar" | "propor_exercicio" | null`
  - `sinal_pedagogico`: `"confusao" | "frustracao" | "ansiedade" | "desanimo" | "curiosidade" | "engajamento_positivo" | "neutro" | null`
- **Erros:** `422 Unprocessable Entity` se `student_id` estiver ausente/vazio/só espaços ou algum campo ultrapassar o limite.

---

### 3. `POST /api/v1/turnos` *(contrato alternativo v1)*
Executa o mesmo fluxo de tutoria do `/chat`, usando o contrato `TurnoRequest` / `TurnoResponse`.

- **Body (`application/json`):**
  ```json
  {
    "student_id": "maria_01",
    "message": "Como calculo 15% de 100?",
    "subject": "conteúdo curricular",
    "everyday_context": "contas domésticas, salário, horas extras ou rotina de trabalho"
  }
  ```
  *(Somente `student_id` e `message` são obrigatórios; `subject` e `everyday_context` possuem os defaults acima.)*
- **Resposta `200 OK`:**
  ```json
  {
    "origem": "equipe",
    "mensagem": "Boa tentativa! Como você pensou para chegar nisso?",
    "regra_reflexa": "R6",
    "acao": "validar_e_avancar",
    "topico": "porcentagem",
    "sinal_pedagogico": "confusao",
    "abrir_apoio": false,
    "revisor_ajustou": false
  }
  ```
  *(Aqui o indicador de crise `R1` vem no campo `abrir_apoio`.)*

---

### 4. `GET /historico/{student_id}`
Retorna o perfil e o histórico de interações do estudante (até os últimos 50 turnos).

- **Path param:** `student_id` (1–64 chars, não vazio/só espaços; caso contrário `422`).
- **Resposta `200 OK`:**
  ```json
  {
    "estudante_id": "maria_01",
    "conceitos_dominados": [],
    "dificuldades": {},
    "historico": [
      {
        "data": "2026-12-04T02:00:00",
        "origem": "equipe",
        "topico": "porcentagem",
        "pergunta": "Como calculo 15% de 100?",
        "raciocinio_correto": true,
        "acao": "validar_e_avancar",
        "emocao": null,
        "sinal_pedagogico": "confusao",
        "resposta_tutor": "Boa tentativa! ..."
      }
    ],
    "aulas_concluidas": [],
    "aula_atual_por_materia": {},
    "notas_exercicios": {}
  }
  ```
  - Em turnos de crise (`R1`), `pergunta` é salva mascarada como `"[mensagem não armazenada: sinal de crise]"`.

---

### 5. `GET /trilhas/{materia}`
Lista as aulas da matéria em ordem sequencial com o status de progressão do estudante e **sem o gabarito** (`correta_index`, `resposta_correta` e `gabarito` são removidos automaticamente).

- **Path param:** `materia` (ex.: `matematica`)
- **Query param obrigatório:** `student_id` (1–64 chars, não vazio/só espaços; caso contrário `422`)
- **Exemplo:** `GET /trilhas/matematica?student_id=maria_01`
- **Resposta `200 OK`:** lista de aulas, cada uma contendo:
  - `aula_id`, `materia`, `modulo_ordem`, `modulo_titulo`, `aula_ordem`, `titulo`, `explicacao_base`, `nota_minima_aprovacao`
  - `status`: `"concluida" | "disponivel" | "bloqueada"`
  - `exercicios`: lista com `exercicio_id`, `enunciado`, `alternativas` (`string[]`) e `dica`

---

### 6. `POST /trilhas/{aula_id}/submeter`
Corrige as respostas objetivas da aula, registra a nota e libera a próxima aula se atingir a `nota_minima_aprovacao` (padrão `0.7`).

- **Path param:** `aula_id` (ex.: `MAT-M01-A01`)
- **Body (`application/json`):**
  ```json
  {
    "student_id": "maria_01",
    "respostas": [1, 2]
  }
  ```
  - `respostas`: lista de índices inteiros (`>= 0`) na mesma ordem dos exercícios da aula.
- **Resposta `200 OK`:**
  ```json
  {
    "aula_id": "MAT-M01-A01",
    "aprovado": true,
    "acertos": 2,
    "total": 2,
    "aproveitamento": 1.0,
    "proxima_aula_id": "MAT-M01-A02",
    "detalhes": [
      {
        "exercicio_id": "MAT-M01-A01-EX01",
        "acertou": true,
        "resposta_enviada": 1,
        "correta_index": 1,
        "dica": ""
      }
    ]
  }
  ```
- **Erros:**
  - `403 Forbidden`: aula ainda está `"bloqueada"` para o estudante.
  - `404 Not Found`: `aula_id` não encontrado.
  - `422 Unprocessable Entity`: `student_id` inválido, quantidade de respostas diferente da quantidade de exercícios, ou índice negativo.

---

### 7. `GET /metricas`
Uso, latência, tokens e custo estimado. Não contém texto das mensagens nem
identificadores reais (o estudante é um hash com sal). Se `CALMA_METRICAS_TOKEN`
estiver definido, envie o header `X-Metricas-Token` (ou `?token=`); sem ele → `401`.

- **Resposta `200 OK` (resumida):**
  ```json
  {
    "uso": {"turnos": 42, "estudantes_unicos": 9, "taxa_falha": 0.02,
            "por_origem": {"equipe": 30, "reflexo": 11, "falha": 1},
            "por_materia": {"matematica": 40, "portugues": 2},
            "por_dia": [{"dia": "2026-12-11", "turnos": 42}]},
    "latencia": {"turno": {"media_ms": 5120.4, "p50_ms": 4800.0, "p95_ms": 9100.0, "p99_ms": 11000.0, "max_ms": 12000.0},
                 "llm":   {"media_ms": 5050.2, "p50_ms": 4700.0, "p95_ms": 9000.0, "p99_ms": 10900.0, "max_ms": 11900.0}},
    "tokens": {"turnos_com_llm": 31, "prompt": 61000, "completion": 9300, "cached_prompt": 0,
               "total": 70300, "requisicoes_llm": 93, "media_por_turno_llm": 2267.7},
    "custo": {"moeda": "USD", "precos_configurados": true, "total": 0.0123, "medio_por_turno_llm": 0.000397},
    "http": {"requisicoes": 310, "rotas": [{"metodo": "POST", "rota": "/chat", "requisicoes": 42,
              "erros_5xx": 0, "p50_ms": 4810.0, "p95_ms": 9120.0}]}
  }
  ```
  Turnos ficam em `data/metricas/turnos.jsonl` e sobrevivem a reinícios; as
  métricas HTTP contam desde o início do processo. Detalhes em
  [`docs/metricas.md`](metricas.md).

### 8. `GET /metricas/prometheus`
As mesmas métricas no formato de texto do Prometheus (`calma_turnos_total`,
`calma_tokens_total`, `calma_custo_usd_total`, `calma_latencia_turno_ms`,
`calma_http_requisicoes_total`, `calma_http_latencia_p95_ms`). Mesmo token do item 7.

---

### 9. `GET /locais`
Bibliotecas, escolas e unidades do Sesc perto de uma cidade ou bairro. Chama o
Geoapify (dados do OpenStreetMap) direto, sem agentes nem LLM: funciona no modo
básico, só com `GEOAPIFY_API_KEY`. A chave fica no servidor e nunca volta na resposta.

- **Query params:**
  - `regiao` (`string`, obrigatório, 2 a 120 caracteres) — ex.: `Campinas, SP`.
  - `categoria` (`todas` | `biblioteca` | `curso_gratuito` | `sesc`, padrão `todas`).
  - `limite` (`int`, 1 a 10, padrão 5) — locais por categoria, num raio de 10 km.
- **Resposta `200 OK`:**
  ```json
  {
    "regiao": "Campinas, SP",
    "fonte": "Geoapify (dados do OpenStreetMap)",
    "aviso": "Endereços do OpenStreetMap. Confirme horário de funcionamento e se é gratuito antes de ir: essas informações não vêm na busca.",
    "categorias": [
      {
        "categoria": "biblioteca",
        "rotulo": "Bibliotecas públicas",
        "locais": [
          {
            "nome": "Biblioteca Municipal",
            "endereco": "Rua A, 10, Campinas",
            "mapa_url": "https://www.google.com/maps/search/?api=1&query=Biblioteca+Municipal%2C+Rua+A%2C+10%2C+Campinas"
          }
        ]
      }
    ]
  }
  ```
- **Erros:** `503` sem `GEOAPIFY_API_KEY`; `404` quando a região não é encontrada;
  `502` quando o Geoapify não responde; `422` para parâmetros inválidos. O `detail`
  já vem em português, pronto para mostrar ao estudante.

---

## Observações importantes para a equipe (Frontend + Gamificação)

1. **Não chamar os microsserviços diretamente:** as portas `8101` (`/diagnosticar`), `8102` (`/orientar`) e `8103` (`/revisar`) são **internas**, exigem o header `X-Internal-Token` e manipulam `resposta_esperada`. O frontend deve chamar **apenas** a porta `8000`.
2. **Privacidade:** `student_id` deve ser um código pseudônimo (nunca nome real ou CPF).
3. **Contrato do `/chat` vs `/api/v1/turnos`:** ambos funcionam simultaneamente. O frontend pode escolher um dos dois (recomenda-se `/chat` pela compatibilidade direta com `alerta`, ou `/api/v1/turnos` caso queira usar `abrir_apoio`).
4. **Atenção ao integrar com a gamificação (`progresso.py`):** a API depende de `registrar_interacao(..., resposta_tutor=...)` e `registrar_turno_reflexo(...)` em `src/calma_ai/tools/progresso.py` — ao unir as alterações de gamificação nesse arquivo, essas assinaturas devem ser preservadas.
