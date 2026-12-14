# Arquitetura técnica do RAG e dos agentes

Este documento descreve como o CalmaAI utiliza recuperação de conhecimento (RAG), modelos de embeddings e agentes de linguagem para apoiar a aprendizagem de estudantes da Educação de Jovens e Adultos (EJA).

A arquitetura combina três fontes de conhecimento pedagógico, mecanismos distintos de recuperação e uma equipe de três agentes responsáveis pelo diagnóstico, pela orientação e pela revisão das respostas.

É importante distinguir dois componentes:

- **Modelo de embeddings:** transforma textos em representações vetoriais utilizadas na recuperação semântica de informações.
- **LLM (Large Language Model):** interpreta o contexto, realiza o raciocínio pedagógico e gera as mensagens apresentadas ao estudante.

O modelo de embeddings não gera respostas. O LLM é responsável pela geração textual dos agentes. O encoder utilizado para os embeddings é pré-treinado e não é treinado pela equipe neste projeto.

## 1. Visão geral da arquitetura

O atendimento começa com uma etapa determinística, anterior à execução dos agentes de linguagem.

O fluxo geral funciona da seguinte maneira:

1. O estudante envia uma mensagem.
2. O mecanismo reflexivo analisa a mensagem por meio de regras determinísticas.
3. Se a situação puder ser tratada diretamente, o sistema apresenta uma resposta sem acionar a equipe CrewAI.
4. Quando é necessária uma intervenção pedagógica, a mensagem é encaminhada ao orquestrador.
5. O diagnosticador analisa a dificuldade e pode consultar o histórico, as ferramentas pedagógicas e as fontes de conhecimento.
6. O tutor utiliza o diagnóstico para elaborar uma orientação socrática.
7. O revisor avalia a mensagem produzida pelo tutor.
8. Guardrails determinísticos validam a saída antes de sua apresentação ao estudante.

A recuperação de conhecimento é realizada pela ferramenta `consultar_conteudo_eja`, que reúne três fontes:

- Conteúdos curriculares locais.
- FAQs consolidadas.
- Fragmentos das apostilas reais da EJA.

Cada fonte utiliza um mecanismo de recuperação próprio. A ferramenta reúne os resultados disponíveis quando é chamada pelos agentes.

## 2. Componentes principais

| Componente | Responsabilidade |
|---|---|
| `data/faq/FAQ_CONSOLIDADO.md` | Base principal versionada de FAQs. |
| `data/faq/lotes/` | Diretório padrão de arquivos Markdown complementares da base FAQ. |
| `src/calma_ai/knowledge/conteudos.json` | Cadastro local de tópicos curriculares e palavras-chave. |
| `src/calma_ai/knowledge/conteudos.py` | Carrega os tópicos locais e realiza a busca textual. |
| `src/calma_ai/knowledge/faqs.py` | Faz o parsing das FAQs, gera embeddings e realiza a recuperação semântica. |
| `src/calma_ai/knowledge/apostilas.py` | Recupera fragmentos das apostilas armazenados no Qdrant. |
| `src/calma_ai/tools/conteudo.py` | Integra as três fontes em uma ferramenta disponível aos agentes. |
| `src/calma_ai/config/agents.yaml` | Define os papéis, objetivos e limites de iteração dos agentes. |
| `src/calma_ai/config/tasks.yaml` | Define as instruções e os critérios das tarefas de diagnóstico, orientação e revisão. |
| `src/calma_ai/crew.py` | Configura os agentes, suas ferramentas, o LLM e a sequência de execução. |
| `src/calma_ai/reflexo.py` | Implementa o mecanismo reflexivo baseado em regras determinísticas. |
| `src/calma_ai/orquestrador.py` | Coordena o atendimento, o encaminhamento reflexivo, a execução da equipe e o registro dos turnos. |
| `src/calma_ai/models.py` | Define os modelos estruturados utilizados no diagnóstico e na revisão. |
| `scripts/avaliar_faqs.py` | Avalia a recuperação semântica das FAQs e calibra seus critérios de aceitação. |
| `data/datasets/faq_qa/` | Conjunto de dados utilizado na avaliação da recuperação de FAQs. |

## 3. Fontes de conhecimento

A ferramenta `consultar_conteudo_eja`, implementada em `src/calma_ai/tools/conteudo.py`, reúne três fontes pedagógicas. Embora estejam disponíveis por meio da mesma ferramenta, elas possuem estratégias de recuperação diferentes.

### 3.1. Conteúdos curriculares locais

Os conteúdos curriculares estão organizados em:

`src/calma_ai/knowledge/conteudos.json`

A busca é realizada pela função `buscar_topico`, implementada em `src/calma_ai/knowledge/conteudos.py`.

O mecanismo utiliza correspondência textual:

1. A consulta é normalizada, removendo diferenças de acentuação e convertendo o texto para minúsculas.
2. O sistema compara a consulta com os tópicos cadastrados.
3. Também verifica a presença de palavras-chave associadas a cada tópico.
4. Retorna o tópico com maior correspondência ou informa que não encontrou um resultado.

Essa busca não utiliza embeddings nem uma coleção vetorial. É uma recuperação local baseada em correspondência textual e palavras-chave.

Quando nenhum tópico é identificado, a ferramenta integrada pode disponibilizar a relação de tópicos cadastrados.

### 3.2. FAQs consolidadas

As FAQs permitem recuperar perguntas, respostas e referências de materiais pedagógicos relacionados à dúvida do estudante.

O arquivo principal padrão é:

`data/faq/FAQ_CONSOLIDADO.md`

O sistema também permite carregar arquivos Markdown complementares em um diretório de lotes, cujo padrão é:

`data/faq/lotes/`

O processamento é realizado em `src/calma_ai/knowledge/faqs.py`.

Cada FAQ é tratada como uma unidade completa, contendo:

- Identificador único.
- Pergunta.
- Resposta.
- Tema.
- Fonte.
- Nome do PDF.
- Páginas ou slides.
- Origem do material.

Não há divisão de cada FAQ em chunks nem aplicação de overlap. O registro completo é utilizado na representação vetorial.

O texto utilizado para gerar o embedding é composto por:

```text
Pergunta: <pergunta>
Resposta: <resposta>
Tema: <tema>
Material: <nome do documento>
```

Os metadados de fonte, PDF, páginas e origem são preservados para identificação e rastreabilidade. Eles não fazem parte do texto utilizado para calcular o embedding.

#### Configuração dos arquivos FAQ

O caminho da base principal pode ser alterado pela variável:

`CALMA_FAQ_PATH`

O comportamento é o seguinte:

- Quando `CALMA_FAQ_PATH` não está definida, o sistema utiliza o arquivo padrão `data/faq/FAQ_CONSOLIDADO.md` e procura arquivos Markdown complementares no diretório de lotes.
- O diretório de lotes pode ser alterado pela variável `CALMA_LOTES_DIR`.
- Quando `CALMA_FAQ_PATH` está definida, a implementação utiliza somente o arquivo indicado, sem acrescentar automaticamente os arquivos do diretório de lotes.

Essa configuração permite utilizar uma base consolidada isolada ou combinar o arquivo padrão com os lotes complementares.

#### Recuperação das FAQs pelo Qdrant

Quando `QDRANT_URL` e `QDRANT_API_KEY` estão configurados, a busca de FAQs utiliza o Qdrant, por meio da coleção padrão:

`eja_conhecimento`

O nome da coleção pode ser alterado pela variável:

`QDRANT_COLLECTION`

O sistema gera o embedding da consulta e utiliza a busca vetorial do Qdrant para recuperar as FAQs mais próximas semanticamente.

Se o Qdrant não estiver configurado ou ocorrer uma falha durante a consulta, a implementação utiliza uma recuperação local como alternativa.

Há uma particularidade importante: quando a consulta ao Qdrant é concluída normalmente, mas não retorna resultados, a implementação mantém esse resultado vazio. A ausência de correspondências, por si só, não aciona o fallback local.

Também existe uma condição específica: quando `CALMA_FAQ_PATH` está definida, a busca utiliza o arquivo indicado e não segue pelo caminho de consulta ao Qdrant.

#### Recuperação local das FAQs

No modo local:

1. A base FAQ é carregada e validada.
2. O encoder gera um embedding para cada FAQ.
3. Os embeddings são mantidos em cache durante a execução.
4. A consulta também é convertida em embedding.
5. O sistema calcula a similaridade entre a consulta e as FAQs.
6. Os resultados são ordenados e filtrados pelos critérios configurados.

O índice local é calculado em memória. Não se trata de uma segunda coleção persistida no Qdrant.

### 3.3. Apostilas reais da EJA

Além das FAQs, o CalmaAI utiliza fragmentos de apostilas reais da Educação de Jovens e Adultos.

A recuperação é implementada em:

`src/calma_ai/knowledge/apostilas.py`

Os fragmentos estão armazenados na coleção padrão:

`eja_apostilas`

O nome da coleção pode ser alterado pela variável:

`CALMA_APOSTILAS_COLLECTION`

A consulta é convertida em embedding utilizando o mesmo modelo de embeddings empregado na recuperação das FAQs.

Antes da busca vetorial, são aplicados dois filtros obrigatórios:

- Etapa da EJA: `EF` ou `EM`.
- Matéria: `matematica` ou `portugues`.

Esses filtros restringem a recuperação aos materiais correspondentes à etapa e à disciplina informadas na consulta.

A busca utiliza o Qdrant e retorna até cinco fragmentos por consulta, por padrão.

Cada resultado pode conter:

- Identificador do fragmento.
- Etapa da EJA.
- Matéria.
- Volume.
- Identificação e nome da unidade.
- Identificação e nome do tema.
- Página inicial e final.
- Nome do arquivo PDF.
- Texto do fragmento.
- Pontuação de similaridade.

Dessa forma, o sistema preserva informações que permitem identificar de qual material e página veio a referência recuperada.

O limiar mínimo de similaridade pode ser configurado por:

`CALMA_APOSTILAS_MIN_SIMILARITY`

Seu padrão é `0`, o que significa que não há um limiar positivo adicional configurado por essa variável.

Diferentemente da recuperação de FAQs, a busca das apostilas depende da conexão com o Qdrant. Se a conexão ou a consulta falhar, a ferramenta registra o erro e informa que a recuperação das apostilas não foi concluída.

Não há fallback local implementado para essa fonte.

#### Parâmetros obrigatórios da busca de apostilas

A função de recuperação exige valores válidos para etapa e matéria:

- `etapa_eja`: `EF` ou `EM`.
- `materia`: `matematica` ou `portugues`.

O orquestrador utiliza `EF` como etapa padrão quando ela não é informada. Para a matéria, utiliza o valor `não informada` quando não recebe essa informação.

Esse valor não é aceito pela busca de apostilas. Nesse caso, a recuperação dessa fonte falha e a ferramenta registra o status correspondente. Portanto, a matéria precisa estar corretamente informada para que a busca das apostilas seja realizada.

## 4. Modelo de embeddings e representação vetorial

O modelo padrão utilizado para gerar embeddings é:

[`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)

Trata-se de um modelo multilíngue pré-treinado, utilizado para representar semanticamente textos em diferentes idiomas, incluindo o português.

O modelo não foi treinado ou ajustado pela equipe neste projeto. Seus pesos são utilizados para realizar inferência e gerar representações vetoriais.

A configuração pode ser substituída pela variável:

`CALMA_EMBEDDING_MODEL`

### Como os embeddings são utilizados

O processo pode ser compreendido em quatro etapas:

1. **Tokenização:** o texto é dividido em tokens ou subpalavras.
2. **Representação contextual:** o modelo Transformer processa os tokens e considera as relações entre eles.
3. **Pooling:** o Sentence Transformers reúne as representações dos tokens em um único vetor.
4. **Normalização:** o vetor é normalizado para facilitar a comparação entre diferentes representações.

O resultado é um embedding: uma representação numérica do texto em um espaço vetorial aprendido durante o pré-treinamento do modelo.

As dimensões desse vetor não possuem interpretação direta individual. O embedding não representa uma probabilidade de relevância nem uma avaliação da veracidade do conteúdo.

### Representação das consultas e dos documentos

O mesmo encoder é utilizado para representar as consultas e os documentos.

Na recuperação das FAQs, o sistema codifica:

- A pergunta original do estudante, durante a consulta.
- O texto composto por pergunta, resposta, tema e nome do documento, durante a representação da FAQ.

Na recuperação das apostilas, o texto da consulta também é codificado pelo mesmo modelo antes de ser enviado ao Qdrant.

Portanto, as duas recuperações semânticas reutilizam a mesma configuração de embeddings, mas consultam coleções distintas e possuem critérios próprios.

### Similaridade entre os vetores

Após a geração dos embeddings, o sistema compara os vetores para identificar quais materiais estão semanticamente mais próximos da consulta.

Na recuperação local das FAQs, os embeddings são normalizados. Por isso, o produto escalar entre os vetores equivale à similaridade de cosseno.

O cálculo utilizado na implementação local é:

```text
scores = query_embeddings @ faq_embeddings.T
```

As FAQs são então ordenadas conforme a pontuação obtida.

Uma pontuação maior indica maior proximidade vetorial, mas não representa uma probabilidade de acerto. Por exemplo, uma similaridade de `0.8` não significa que exista 80% de chance de a referência estar correta.

A similaridade é um critério de recuperação, não uma comprovação da qualidade ou da veracidade do conteúdo.

## 5. Critérios de recuperação das FAQs

A função `search_faqs` realiza a busca de uma consulta, enquanto `search_many_faqs` permite processar várias consultas em lote.

Na recuperação local, o sistema:

1. Gera o embedding da consulta.
2. Compara o vetor com os embeddings das FAQs.
3. Ordena os resultados por similaridade.
4. Considera até três resultados por padrão.
5. Retorna os resultados que atendem ao limiar mínimo configurado.

Os principais parâmetros são:

| Parâmetro | Padrão atual | Efeito |
|---|---:|---|
| `CALMA_FAQ_MIN_SIMILARITY` | `0.42` | Similaridade mínima para aceitar um resultado. |
| `CALMA_FAQ_AMBIGUITY_MARGIN_RATIO` | `0.0` | Margem utilizada para identificar resultados próximos e sinalizar ambiguidade. |
| `limit` | `3` | Quantidade máxima de FAQs retornadas por consulta. |

Os parâmetros de similaridade e ambiguidade podem ser alterados por variáveis de ambiente.

O limiar é aplicado tanto na recuperação local quanto na consulta ao Qdrant, quando o valor é maior que zero.

### Identificação de ambiguidade

O sistema verifica se os dois primeiros resultados possuem pontuações muito próximas.

Considerando as pontuações `s₁` e `s₂`, a regra utilizada é:

```text
ambígua = (s₁ - s₂) <= s₁ × margem_de_ambiguidade
```

Quando a margem padrão é `0.0`, somente resultados empatados na pontuação são sinalizados como ambíguos.

Uma margem positiva permite identificar resultados próximos, mesmo quando suas pontuações não são exatamente iguais.

A sinalização de ambiguidade não apaga as referências recuperadas. Ela permite que os agentes considerem a necessidade de solicitar mais contexto ao estudante, em vez de escolher um material por suposição.

### Filtros opcionais da busca FAQ

A implementação de `search_faqs` oferece parâmetros opcionais de matéria (`materia`) e aula (`aula_id`).

Entretanto, a ferramenta integrada `consultar_conteudo_eja` chama `search_faqs(consulta)` sem fornecer esses filtros.

Portanto, não se deve afirmar que a busca integrada de FAQs filtra automaticamente os resultados por etapa, matéria ou aula.

Os filtros obrigatórios de etapa e matéria descritos anteriormente pertencem à recuperação das apostilas.

## 6. Índice vetorial e ciclo de vida

A recuperação de FAQs possui dois caminhos principais.

**Busca pelo Qdrant:**

- Utiliza a coleção `eja_conhecimento` por padrão.
- Gera o embedding da consulta.
- Envia o vetor ao Qdrant.
- Recupera os resultados e seus metadados.

**Busca local de fallback:**

- Carrega a base FAQ a partir dos arquivos Markdown.
- Gera embeddings para as FAQs.
- Armazena o índice em cache durante a execução.
- Compara a consulta com os vetores armazenados em memória.

O índice local é mantido em cache e sua assinatura considera informações dos arquivos, como caminho, data de modificação e tamanho, além do nome do modelo.

Os pesos do encoder são carregados pelo Sentence Transformers e podem ser mantidos no cache local do Hugging Face.

As variáveis `HF_HOME` e `HF_HUB_CACHE` permitem controlar aspectos do cache. A variável `CALMA_EMBEDDING_MODEL` permite alterar o modelo utilizado.

A recuperação das apostilas utiliza uma coleção separada no Qdrant e não compartilha o índice local de fallback das FAQs.

## 7. Integração das fontes com os agentes

A ferramenta `consultar_conteudo_eja`, implementada em `src/calma_ai/tools/conteudo.py`, reúne os resultados das três fontes de conhecimento.

Ela recebe os seguintes parâmetros:

- `consulta`: dúvida ou tópico que deve ser pesquisado.
- `etapa_eja`: etapa informada no contexto, `EF` ou `EM`.
- `materia`: matéria informada no contexto, `matematica` ou `portugues`.

Quando é executada, a ferramenta realiza:

1. `buscar_topico`, para procurar correspondências na base curricular local.
2. `search_faqs`, para recuperar FAQs semanticamente relacionadas.
3. `buscar_fragmentos_apostilas`, para recuperar trechos das apostilas com os filtros de etapa e matéria.

Os resultados são reunidos em uma estrutura que contém o tópico identificado, as referências FAQ, os fragmentos das apostilas e os respectivos estados de recuperação.

### Tratamento dos resultados

A ferramenta registra separadamente o estado das fontes:

- **Conteúdos locais:** se nenhum tópico for identificado, o resultado indica `outro` e pode disponibilizar os tópicos cadastrados.
- **FAQs:** pode indicar correspondência, ambiguidade, ausência de correspondência ou indisponibilidade da base.
- **Apostilas:** pode indicar correspondência, ausência de correspondência ou erro na recuperação.

Há uma particularidade no tratamento de erros: a ferramenta trata explicitamente `FileNotFoundError` na recuperação de FAQs. Outros erros nessa busca não são convertidos automaticamente para o mesmo status de indisponibilidade.

Na recuperação das apostilas, as exceções são capturadas e registradas, e o resultado indica o status de erro.

A ferramenta não transforma automaticamente uma fonte em outra. Por exemplo, uma falha no Qdrant das apostilas não significa que a busca FAQ tenha sido utilizada como substituta.

### Ciclo RAG

O funcionamento pode ser compreendido por meio das três etapas clássicas:

- **Retrieval:** recuperação de conteúdos relevantes nas fontes disponíveis.
- **Augmentation:** disponibilização dos conteúdos e metadados recuperados como contexto para os agentes.
- **Generation:** elaboração da resposta pelo LLM, utilizando as instruções pedagógicas e o contexto recebido.

O RAG não consiste em inserir toda a base de conhecimento no prompt. A ferramenta recupera referências relacionadas à consulta, e os agentes recebem os resultados para orientar a geração.

As instruções dos agentes priorizam o uso das referências recuperadas, especialmente os fragmentos das apostilas reais para sustentar o conteúdo didático.

Essas instruções ajudam a reduzir respostas sem sustentação nas fontes, mas não garantem, isoladamente, a correção factual de toda resposta produzida.

## 8. Agentes e orquestração

O CalmaAI utiliza três agentes de linguagem, organizados em sequência pelo CrewAI por meio de `Process.sequential`.

O LLM é configurado em `src/calma_ai/crew.py`, utilizando a API da Groq.

A URL base utilizada é:

`https://api.groq.com/openai/v1`

O modelo padrão é:

`qwen/qwen3.8-27b`

A configuração pode ser alterada pela variável `CALMA_GROQ_MODEL`. A chave de acesso é fornecida por `GROQ_API_KEY`.

A configuração atual do LLM utiliza:

- Temperatura: `0.2`.
- Limite de tokens de resposta: `900`.

O modelo de embeddings e o LLM possuem responsabilidades diferentes: o primeiro realiza a representação vetorial dos textos; o segundo executa o raciocínio e a geração das respostas.

### 8.1. Diagnosticador pedagógico

O diagnosticador é responsável por interpretar a mensagem do estudante e identificar a dificuldade principal.

Ele trabalha nos bastidores, sem conversar diretamente com o estudante.

Antes de decidir a próxima ação pedagógica, suas instruções determinam que utilize ferramentas para:

- Consultar o histórico e o perfil do estudante.
- Consultar a ferramenta `consultar_conteudo_eja`.
- Verificar cálculos utilizando a calculadora.
- Obter estimativas de sinais emocionais.

A consulta à ferramenta de conteúdo recebe a etapa e a matéria informadas no contexto. As instruções orientam o agente a não deduzir esses valores por conta própria.

O diagnosticador produz um diagnóstico estruturado, contendo:

- Tópico identificado.
- Conceitos dominados.
- Dificuldade principal.
- Indicação de correção do raciocínio do estudante.
- Resposta esperada, conferida pela calculadora.
- Próxima ação pedagógica.
- Justificativa.
- Estimativa de emoção e sinal pedagógico, quando disponíveis.

As ações possíveis incluem:

- `fazer_pergunta`: quando ainda não há tentativa suficiente.
- `dar_dica`: quando há erro, bloqueio ou dificuldade recorrente.
- `validar_e_avancar`: quando o raciocínio está correto, mas ainda incompleto.
- `propor_exercicio`: quando o estudante demonstrou domínio e pode praticar novamente.

As estimativas emocionais são utilizadas como apoio pedagógico, não como diagnóstico psicológico.

### 8.2. Tutor socrático

O tutor recebe o diagnóstico como contexto e transforma a decisão pedagógica em uma orientação clara e acolhedora.

Seu papel é conduzir o estudante ao próximo passo do raciocínio, sem entregar diretamente a resposta final.

Ele utiliza o método socrático, trabalhando uma ideia por vez e fazendo perguntas que incentivem a construção do conhecimento.

O tutor também possui acesso à ferramenta `consultar_conteudo_eja`. Pode utilizá-la novamente, por exemplo, para localizar exercícios relacionados ao tópico estudado.

As instruções da tarefa orientam que as respostas sejam:

- Breves e em português brasileiro.
- Respeitosas e adequadas ao contexto de estudantes adultos da EJA.
- Baseadas no enunciado, no diagnóstico e nas referências disponíveis.
- Concentradas em uma ideia por turno.
- Finalizadas com uma pergunta orientadora, ou com o exercício proposto.

O tutor adapta o acolhimento e o ritmo conforme o sinal pedagógico, sem informar ao estudante qual emoção foi estimada.

### 8.3. Revisor pedagógico

O revisor é responsável por avaliar a mensagem produzida pelo tutor antes de sua apresentação ao estudante.

Ele recebe o diagnóstico e a orientação do tutor como contexto.

Verifica aspectos como:

- Clareza e coerência.
- Respeito e adequação pedagógica.
- Consistência com o enunciado e o diagnóstico.
- Ausência de revelação da resposta final.
- Presença de uma pergunta orientadora.

Se identificar problemas, pode reescrever a mensagem para atender aos critérios definidos.

O resultado é estruturado por meio do modelo `RespostaRevisada`, definido em `src/calma_ai/models.py`.

O revisor também possui acesso à ferramenta `buscar_recursos_educacionais`, que é diferente da ferramenta de RAG.

Essa ferramenta permite buscar recursos educacionais em uma região informada, como bibliotecas, instituições de ensino e unidades do Sesc. Ela utiliza o adaptador `BuscarLocaisEducacaoTool`, implementado em `src/calma_ai/tools/locais.py`, que consulta o Geoapify com dados do OpenStreetMap.

Essa busca não é uma fonte de conteúdo curricular e não participa da recuperação vetorial das FAQs ou das apostilas.

A ferramenta não verifica a gratuidade dos locais nem garante seus horários de funcionamento. Quando essas informações não estão disponíveis, elas são apresentadas como não verificadas.

## 9. Mecanismo reflexivo e fluxo de atendimento

Antes da execução da equipe CrewAI, o sistema utiliza o mecanismo reflexivo implementado em:

`src/calma_ai/reflexo.py`

Essa etapa é determinística e baseada em regras explícitas de decisão. Não é um quarto agente de linguagem e não utiliza o LLM para decidir o encaminhamento inicial.

O mecanismo normaliza a mensagem e aplica regras em ordem de prioridade. A primeira regra correspondente determina a ação.

As sete regras são:

| Regra | Situação identificada | Comportamento |
|---|---|---|
| R1 | Sinal de crise emocional | Apresenta uma resposta de apoio diretamente, sem encaminhar à equipe CrewAI. |
| R2 | Mensagem vazia | Solicita que o estudante informe sua dúvida, sem encaminhar à equipe. |
| R3 | Apenas uma saudação | Apresenta uma saudação e pergunta o que o estudante deseja estudar, sem encaminhar à equipe. |
| R4 | Sinal de desânimo ou ansiedade | Prepara uma resposta acolhedora e uma pergunta-guia, encaminhando a mensagem à equipe. |
| R5 | Pedido de resposta pronta | Prepara uma resposta que não entrega o resultado e encaminha a mensagem à equipe. |
| R6 | Dúvida de conteúdo | Encaminha a mensagem à equipe para atendimento pedagógico. |
| R7 | Nenhuma dúvida identificada | Solicita esclarecimento, sem encaminhar à equipe. |

Nas regras R4 e R5, a resposta reflexiva e a pergunta-guia são encaminhadas como contexto para a equipe, em vez de serem apresentadas isoladamente ao estudante.

Quando a regra determina o encaminhamento, o orquestrador prepara o contexto e executa a equipe CrewAI.

Se a chave da Groq não estiver configurada, o sistema utiliza o modo básico, sem executar os LLMs.

Assim, nem toda mensagem enviada pelo estudante passa pelos três agentes.

### Fluxo resumido

```mermaid
flowchart TD
    A[Mensagem do estudante] --> B[Mecanismo reflexivo]
    B -->|Resposta direta| C[Resposta sem CrewAI]
    B -->|Encaminhamento| D[Orquestrador]
    D --> E[Diagnosticador]
    E -.->|Consulta quando necessário| F[Ferramenta consultar_conteudo_eja]
    G[Tutor socrático] 
    E --> H[Diagnóstico pedagógico]
    H --> G
    G -.->|Consulta quando necessário| F
    F --> I[Conteúdos curriculares locais]
    F --> J[FAQs: Qdrant ou fallback local]
    F --> K[Apostilas: Qdrant]
    G --> L[Revisor pedagógico]
    H -.->|Contexto do diagnóstico| L
    L --> M[Guardrails determinísticos]
    M -->|Saída válida| N[Resposta ao estudante]
    M -->|Falha na validação| O[Resposta segura]
```

A consulta às fontes de conhecimento é representada como opcional porque depende do uso da ferramenta pelos agentes. O diagrama não significa que todas as fontes são obrigatoriamente consultadas em toda interação.

A sequência principal da equipe é diagnosticador, tutor e revisor. O revisor também recebe o diagnóstico como contexto.

## 10. Guardrails e validação das respostas

Além da revisão realizada pelo agente revisor, o sistema possui validações determinísticas implementadas em:

`src/calma_ai/crew.py`

Essas validações funcionam como uma camada adicional de segurança pedagógica.

A função `validar_mensagem_final` verifica:

- Se a saída possui o formato estruturado esperado.
- Se a mensagem final não está vazia.
- Se a resposta esperada foi revelada explicitamente.
- Se existe uma conta já resolvida na mensagem.
- Se a resposta contém uma pergunta orientadora.
- Se o tamanho da mensagem respeita o limite definido.

O limite de tamanho definido na implementação é de 1.000 caracteres.

A tarefa de revisão está configurada com `guardrail_max_retries=2`, permitindo até duas novas tentativas de revisão quando o guardrail da tarefa reprova a saída.

Após a execução da equipe, o orquestrador também verifica os tipos das saídas e aplica novamente a validação determinística antes de disponibilizar a resposta.

Se houver falha na execução, se os resultados não estiverem no formato esperado ou se a validação final reprovar a mensagem, o sistema retorna uma mensagem segura em vez de apresentar diretamente uma saída inválida do modelo.

Esses guardrails não fazem parte do encoder de embeddings e não são classificadores treinados. São regras programadas para verificar critérios específicos da resposta.

## 11. Avaliação e calibração da recuperação de FAQs

O projeto possui um processo de avaliação implementado em:

`scripts/avaliar_faqs.py`

Esse script utiliza conjuntos de dados separados em `train`, `val` e `test`, localizados em:

`data/datasets/faq_qa/`

O objetivo é avaliar a capacidade do mecanismo de recuperação de identificar a FAQ esperada para determinada consulta.

A avaliação não treina nem ajusta os pesos do modelo de embeddings.

### Funcionamento da avaliação

O processo:

1. Carrega e valida a base de FAQs.
2. Lê as consultas e seus identificadores esperados.
3. Gera embeddings para as consultas.
4. Recupera as FAQs mais próximas pela busca local.
5. Testa diferentes limiares de similaridade e margens de ambiguidade.
6. Seleciona os parâmetros com melhor resultado no conjunto de validação.
7. Avalia os parâmetros selecionados nos conjuntos de treino, validação e teste.

A avaliação utiliza a recuperação local com o arquivo FAQ indicado ao script. Ela não consulta a coleção do Qdrant.

A calibração utiliza o conjunto `val` para escolher os parâmetros. O conjunto `test` é reservado para a avaliação final.

O script não atualiza automaticamente as variáveis de ambiente nem altera os parâmetros operacionais da aplicação. Os valores encontrados são apresentados como resultado da execução e precisam ser configurados separadamente caso se deseje utilizá-los no sistema.

### Métricas utilizadas

O script calcula:

- **Precisão (Precision):** proporção de recuperações aceitas que correspondem à FAQ esperada.
- **Recall:** proporção dos alvos recuperáveis que foram identificados corretamente.
- **F1-score:** média harmônica entre precisão e recall.

Também contabiliza verdadeiros positivos, falsos positivos, falsos negativos e identificadores de FAQs que não estão presentes na base.

A avaliação considera a recuperação do primeiro resultado (`P@1`, `R@1` e `F1@1`).

O conjunto de dados também contém rótulos de suporte no contexto fornecido. O script apresenta separadamente os resultados associados a esses rótulos. Eles não representam uma avaliação da qualidade pedagógica do tutor.

É importante observar que essas métricas avaliam exclusivamente o mecanismo de recuperação das FAQs. Elas não medem diretamente:

- A qualidade pedagógica das respostas geradas.
- A correção factual de toda resposta do LLM.
- A qualidade da recuperação das apostilas.
- A experiência do estudante.
- A latência ou o custo das chamadas aos modelos.

Portanto, um bom resultado na avaliação de recuperação não significa, por si só, que o tutor sempre produzirá respostas corretas ou pedagogicamente adequadas.

## 12. Limitações e considerações

A arquitetura possui mecanismos distintos de recuperação, e cada fonte apresenta suas próprias condições de funcionamento.

É importante considerar que:

- A busca curricular local depende dos tópicos e das palavras-chave cadastrados em `conteudos.json`.
- A recuperação semântica das FAQs depende dos arquivos Markdown e do encoder de embeddings.
- A busca FAQ pode utilizar o Qdrant ou a recuperação local, conforme a configuração e o resultado da consulta.
- A ausência de resultados no Qdrant não aciona automaticamente o fallback local.
- A recuperação das apostilas depende da conexão com o Qdrant e de filtros válidos de etapa e matéria.
- A busca integrada de FAQs não aplica automaticamente filtros de etapa, matéria ou aula.
- A recuperação de recursos educacionais pelo Geoapify é independente do RAG e não garante informações de gratuidade ou funcionamento.
- A similaridade vetorial indica proximidade entre representações, não probabilidade de acerto.
- O uso de RAG e guardrails reduz determinados riscos, mas não garante a correção de todas as respostas produzidas pelo LLM.
- A avaliação implementada em `avaliar_faqs.py` mede a recuperação das FAQs, não o desempenho pedagógico completo do sistema.

## 13. Arquivos relacionados

Os principais arquivos relacionados à arquitetura descrita são:

- `src/calma_ai/knowledge/conteudos.json`
- `src/calma_ai/knowledge/conteudos.py`
- `src/calma_ai/knowledge/faqs.py`
- `src/calma_ai/knowledge/apostilas.py`
- `src/calma_ai/tools/conteudo.py`
- `src/calma_ai/tools/localizacao_tool.py`
- `src/calma_ai/tools/locais.py`
- `src/calma_ai/crew.py`
- `src/calma_ai/orquestrador.py`
- `src/calma_ai/reflexo.py`
- `src/calma_ai/config/agents.yaml`
- `src/calma_ai/config/tasks.yaml`
- `src/calma_ai/models.py`
- `scripts/avaliar_faqs.py`
- `data/faq/FAQ_CONSOLIDADO.md`
- `data/faq/lotes/`
- `data/datasets/faq_qa/`
