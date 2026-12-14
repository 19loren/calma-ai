# Arquitetura técnica do RAG e dos agentes

Este documento descreve como o CalmaAI utiliza modelos de embeddings, recuperação de conhecimento (RAG) e agentes de linguagem para apoiar a aprendizagem de estudantes da Educação de Jovens e Adultos (EJA).

A arquitetura combina três fontes de conhecimento pedagógico, mecanismos distintos de recuperação e uma equipe de três agentes responsáveis pelo diagnóstico, orientação e revisão das respostas.

É importante distinguir dois tipos de modelos utilizados no sistema:

- **Modelo de embeddings:** transforma textos em vetores numéricos para permitir a comparação semântica entre consultas e materiais.
- **LLM (Large Language Model):** interpreta o contexto, realiza o raciocínio pedagógico e gera as mensagens apresentadas ao estudante.

O encoder de embeddings não gera respostas e não é treinado neste projeto. A geração textual é responsabilidade do LLM utilizado pelos agentes.

## Resumo da arquitetura

O fluxo de atendimento combina uma etapa inicial determinística, recuperação de conhecimento e geração de respostas por agentes de linguagem.

De forma simplificada:

1. O estudante envia uma mensagem.
2. O mecanismo reflexivo analisa a mensagem por meio de regras determinísticas.
3. Se a situação puder ser tratada diretamente, o sistema apresenta uma resposta reflexiva sem acionar a equipe de LLMs.
4. Quando necessário, a equipe CrewAI é acionada.
5. O diagnosticador investiga a dificuldade e consulta as fontes de conhecimento.
6. O tutor utiliza o diagnóstico e as referências recuperadas para elaborar uma orientação socrática.
7. O revisor avalia a resposta e verifica se ela respeita os critérios pedagógicos.
8. Guardrails determinísticos validam a saída antes de sua apresentação ao estudante.

A recuperação de conhecimento acontece por meio da ferramenta `consultar_conteudo_eja`, que combina três fontes pedagógicas:

- Conteúdos curriculares locais.
- FAQs consolidadas.
- Fragmentos das apostilas reais da EJA.

Essas fontes possuem mecanismos de recuperação diferentes, mas seus resultados podem ser disponibilizados aos agentes como contexto para a elaboração das respostas.

## Componentes principais

| Componente | Responsabilidade |
|---|---|
| `data/faq/FAQ_CONSOLIDADO.md` | Base versionada de FAQs, com perguntas, respostas e metadados de origem. |
| `data/faq/lotes/` | Diretório padrão de arquivos complementares da base FAQ. |
| `src/calma_ai/knowledge/conteudos.json` | Conteúdos curriculares locais e respectivas palavras-chave. |
| `src/calma_ai/knowledge/conteudos.py` | Carrega os conteúdos locais e realiza a busca por correspondência textual. |
| `src/calma_ai/knowledge/faqs.py` | Faz o parsing das FAQs, gera embeddings e realiza a recuperação semântica. |
| `src/calma_ai/knowledge/apostilas.py` | Recupera fragmentos das apostilas armazenados no Qdrant. |
| `src/calma_ai/tools/conteudo.py` | Integra as três fontes de conhecimento em uma única ferramenta para os agentes. |
| `src/calma_ai/config/agents.yaml` | Define os papéis, objetivos e limites de iteração dos agentes. |
| `src/calma_ai/config/tasks.yaml` | Define as instruções e os critérios das tarefas de diagnóstico, orientação e revisão. |
| `src/calma_ai/crew.py` | Configura os agentes, suas ferramentas, o LLM e a sequência de execução. |
| `src/calma_ai/reflexo.py` | Implementa o mecanismo reflexivo baseado em regras determinísticas. |
| `src/calma_ai/orquestrador.py` | Coordena o atendimento, o encaminhamento reflexivo, a execução da equipe e o registro dos turnos. |
| `src/calma_ai/models.py` | Define os modelos estruturados utilizados nos resultados do diagnóstico e da revisão. |
| `scripts/avaliar_faqs.py` | Avalia a recuperação semântica das FAQs e calibra os critérios de aceitação. |
| `data/datasets/faq_qa/` | Conjunto de dados utilizado na avaliação da recuperação de FAQs. |

## Fontes de conhecimento

A ferramenta `consultar_conteudo_eja` reúne três fontes pedagógicas. Embora sejam consultadas pela mesma ferramenta, cada uma possui uma estratégia própria de recuperação.

### 1. Conteúdos curriculares locais

Os conteúdos curriculares estão organizados em `src/calma_ai/knowledge/conteudos.json`.

A busca é realizada pela função `buscar_topico`, implementada em `conteudos.py`.

O funcionamento é baseado em correspondência textual:

1. A consulta é normalizada, removendo diferenças de acentuação e convertendo o texto para minúsculas.
2. O sistema compara a consulta com os tópicos cadastrados.
3. Também verifica a presença de palavras-chave associadas a cada tópico.
4. Retorna o tópico com maior correspondência ou informa que não encontrou um resultado.

Essa busca não utiliza embeddings nem uma coleção vetorial. É uma recuperação local baseada em palavras-chave.

### 2. FAQs consolidadas

As FAQs são utilizadas para recuperar perguntas, respostas e referências de materiais pedagógicos relacionados à dúvida do estudante.

A base padrão está em:

`data/faq/FAQ_CONSOLIDADO.md`

O sistema também permite carregar arquivos complementares em um diretório de lotes, cujo padrão é `data/faq/lotes/`.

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

Não há divisão da FAQ em chunks nem aplicação de overlap. O registro completo é utilizado na representação vetorial.

O texto utilizado para gerar o embedding é composto por:

```text
Pergunta: <pergunta>
Resposta: <resposta>
Tema: <tema>
Material: <nome do documento>
```

Os metadados de fonte, PDF, páginas e origem são preservados para identificação e rastreabilidade, mas não fazem parte do texto utilizado para calcular o embedding.

#### Configuração dos arquivos FAQ

O caminho da base principal pode ser alterado pela variável `CALMA_FAQ_PATH`.

O comportamento da configuração é o seguinte:

- Sem `CALMA_FAQ_PATH`, o sistema utiliza o arquivo padrão `data/faq/FAQ_CONSOLIDADO.md` e procura arquivos Markdown complementares no diretório de lotes.
- O diretório de lotes pode ser alterado pela variável `CALMA_LOTES_DIR`.
- Quando `CALMA_FAQ_PATH` está definida, a implementação utiliza somente o arquivo indicado, sem acrescentar automaticamente os arquivos do diretório de lotes.

Essa configuração permite utilizar uma base consolidada isolada ou combinar o arquivo padrão com os lotes complementares.

#### Recuperação das FAQs pelo Qdrant

Quando `QDRANT_URL` e `QDRANT_API_KEY` estão configurados, a busca de FAQs utiliza o Qdrant, por meio da coleção padrão:

`eja_conhecimento`

O nome da coleção pode ser alterado por `QDRANT_COLLECTION`.

O sistema gera o embedding da consulta e utiliza a busca vetorial do Qdrant para recuperar as FAQs mais próximas semanticamente.

Se o Qdrant não estiver configurado ou ocorrer uma falha durante a consulta, a implementação utiliza uma recuperação local como alternativa.

Nesse modo local:

1. A base FAQ é carregada e validada.
2. O encoder gera um embedding para cada FAQ.
3. Os embeddings são mantidos em cache durante a execução.
4. A consulta também é convertida em embedding.
5. O sistema calcula a similaridade entre a consulta e as FAQs.
6. Os resultados são ordenados e filtrados pelos critérios configurados.

O índice local é calculado em memória. Não se trata de uma segunda coleção persistida no Qdrant.

### 3. Apostilas reais da EJA

Além das FAQs, o CalmaAI utiliza fragmentos de apostilas reais da Educação de Jovens e Adultos.

A recuperação é implementada em:

`src/calma_ai/knowledge/apostilas.py`

Os fragmentos estão armazenados na coleção padrão:

`eja_apostilas`

O nome da coleção pode ser alterado por `CALMA_APOSTILAS_COLLECTION`.

A consulta é convertida em embedding utilizando o mesmo modelo de embeddings empregado na recuperação das FAQs.

Antes da busca vetorial, são aplicados dois filtros obrigatórios:

- Etapa da EJA: `EF` ou `EM`.
- Matéria: `matematica` ou `portugues`.

Esses filtros restringem a recuperação aos materiais correspondentes à etapa e à disciplina informadas no contexto do estudante.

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

Dessa forma, o sistema não recupera apenas um conteúdo textual: também preserva informações que permitem identificar de qual material e página veio a referência.

O limiar mínimo de similaridade pode ser configurado por `CALMA_APOSTILAS_MIN_SIMILARITY`. Seu padrão é `0`, o que significa que não há um limiar positivo adicional configurado por essa variável.

Diferentemente da recuperação de FAQs, a busca das apostilas depende da conexão com o Qdrant. Se a conexão ou a consulta falhar, a ferramenta registra o erro e informa que a recuperação das apostilas não foi concluída. Não há fallback local implementado para essa fonte.

## Modelo de embeddings e representação vetorial

O modelo padrão utilizado para gerar embeddings é:

[`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)

Trata-se de um modelo multilíngue pré-treinado, utilizado para representar semanticamente textos em diferentes idiomas, incluindo o português.

O modelo não foi treinado ou ajustado pela equipe neste projeto. Seus pesos são utilizados para realizar inferência e gerar representações vetoriais.

A configuração pode ser substituída pela variável:

`CALMA_EMBEDDING_MODEL`

O artefato padrão utilizado neste projeto possui um encoder Transformer baseado em BERT, com 12 camadas, 12 cabeças de atenção e dimensão oculta de 384. O pipeline Sentence Transformers também utiliza um módulo de pooling por média dos tokens.

Essas características descrevem o modelo padrão. A substituição por outro encoder pode alterar suas propriedades e dimensões.

### Como o encoder transforma texto em vetor

A geração de embeddings ocorre, de forma simplificada, nas seguintes etapas:

1. **Tokenização:** o texto é dividido em tokens ou subpalavras, com a inclusão dos tokens especiais exigidos pelo modelo.
2. **Representação contextual:** os tokens passam pelas camadas Transformer, que utilizam mecanismos de autoatenção para considerar as relações entre as palavras da sequência.
3. **Pooling:** o módulo do Sentence Transformers calcula a média das representações dos tokens válidos, produzindo um único vetor para o texto.
4. **Normalização:** o vetor é normalizado para comprimento unitário, facilitando a comparação entre diferentes representações.

O mecanismo de autoatenção pode ser representado, de forma simplificada, pela equação:

```text
Attention(Q, K, V) = softmax(Q Kᵀ / √dₖ) V
```

Nessa expressão:

- `Q` representa as consultas.
- `K` representa as chaves.
- `V` representa os valores.
- `dₖ` representa a dimensão das chaves.

A autoatenção permite que a representação de cada token considere os demais tokens da sequência.

O resultado final é um embedding denso: um vetor numérico que representa o texto em um espaço vetorial aprendido durante o pré-treinamento do modelo.

As dimensões desse vetor não possuem interpretação direta individual. A representação não é uma probabilidade de relevância nem uma avaliação da veracidade do conteúdo.

### Representação das consultas e dos documentos

O mesmo encoder é utilizado para representar as consultas e os documentos.

Na recuperação das FAQs, o sistema codifica:

- A pergunta original do estudante, durante a consulta.
- O texto composto por pergunta, resposta, tema e nome do material, durante a representação da FAQ.

Na recuperação das apostilas, o texto da consulta também é codificado pelo mesmo modelo antes de ser enviado ao Qdrant.

Portanto, não existe um encoder separado para cada tipo de consulta. As duas recuperações semânticas reutilizam a mesma configuração de embeddings, mas consultam coleções distintas e possuem critérios próprios.

### Similaridade de cosseno

Após a geração dos embeddings, o sistema compara os vetores para identificar quais materiais estão semanticamente mais próximos da consulta.

Como os vetores são normalizados, a similaridade de cosseno pode ser calculada por meio do produto escalar:

```text
similaridade(consulta, documento) =
embedding_consulta · embedding_documento
```

Na recuperação local das FAQs, o código utiliza uma operação matricial para calcular as pontuações:

```text
scores = query_embeddings @ faq_embeddings.T
```

As FAQs são então ordenadas conforme a pontuação obtida.

Uma pontuação maior indica maior proximidade vetorial, mas não representa uma probabilidade de acerto. Por exemplo, uma similaridade de `0.8` não significa que exista 80% de chance de a referência estar correta.

A similaridade é um critério de recuperação, não uma comprovação da qualidade ou da veracidade do conteúdo.

## Critérios de recuperação das FAQs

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

### Identificação de ambiguidade

O sistema verifica se os dois primeiros resultados possuem pontuações muito próximas.

Considerando as pontuações `s₁` e `s₂`, a regra utilizada é:

```text
ambígua = (s₁ - s₂) <= s₁ × margem_de_ambiguidade
```

Quando a margem padrão é `0.0`, somente resultados empatados na pontuação são sinalizados como ambíguos.

Uma margem positiva permite identificar resultados próximos, mesmo quando suas pontuações não são exatamente iguais.

A sinalização de ambiguidade não apaga as referências recuperadas. Ela permite que a ferramenta e os agentes considerem a necessidade de solicitar mais contexto ao estudante, em vez de escolher um material por suposição.

### Diferença entre limiar operacional e calibração experimental

O código atual define `0.42` como limiar padrão para a recuperação de FAQs.

O valor `0.625`, mencionado em registros anteriores de avaliação, corresponde a um resultado experimental de calibração realizado com um conjunto de validação. Ele não é o valor padrão definido atualmente na implementação.

Essa distinção é importante porque o resultado de uma calibração não altera automaticamente as variáveis de ambiente nem o comportamento operacional do sistema.

## Índice vetorial e ciclo de vida

A recuperação de FAQs possui dois caminhos:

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

O índice local é reconstruído quando são identificadas alterações relevantes na base, como caminho, data de modificação, tamanho dos arquivos ou nome do modelo.

Os pesos do encoder são carregados pelo Sentence Transformers e mantidos no cache local do Hugging Face.

As variáveis `HF_HOME`, `HF_HUB_CACHE` e `CALMA_EMBEDDING_MODEL` permitem controlar aspectos do cache e da configuração do modelo.

A recuperação das apostilas utiliza uma coleção separada no Qdrant e não compartilha o índice local de fallback das FAQs.

## Integração das fontes com os agentes

A ferramenta `consultar_conteudo_eja`, implementada em `src/calma_ai/tools/conteudo.py`, reúne os resultados das três fontes de conhecimento.

Ela recebe os seguintes parâmetros:

- `consulta`: dúvida ou tópico que deve ser pesquisado.
- `etapa_eja`: etapa informada no contexto, `EF` ou `EM`.
- `materia`: matéria informada, `matematica` ou `portugues`.

A ferramenta executa:

1. `buscar_topico`, para procurar correspondências na base curricular local.
2. `search_faqs`, para recuperar FAQs semanticamente relacionadas.
3. `buscar_fragmentos_apostilas`, para recuperar trechos das apostilas com os filtros de etapa e matéria.

Os resultados são reunidos em uma estrutura que contém o tópico identificado, as referências FAQ, os fragmentos das apostilas e os respectivos estados de recuperação.

Cada fonte possui seu próprio tratamento de indisponibilidade:

- Se a busca FAQ não encontrar correspondências, o status indica ausência de resultados.
- Se a base FAQ não estiver disponível, a ferramenta registra essa condição.
- Se a recuperação das apostilas falhar, a ferramenta registra o erro e informa o status correspondente.
- Se o tópico curricular não for identificado, a ferramenta pode disponibilizar a relação de tópicos existentes.

A ferramenta não transforma automaticamente uma fonte em outra. Por exemplo, uma falha no Qdrant das apostilas não significa que a busca FAQ tenha sido utilizada como substituta.

### Ciclo RAG

O funcionamento pode ser compreendido por meio das três etapas clássicas:

- **Retrieval:** recuperação de conteúdos relevantes nas fontes disponíveis.
- **Augmentation:** disponibilização dos conteúdos e metadados recuperados como contexto para os agentes.
- **Generation:** elaboração da resposta pelo LLM, utilizando as instruções pedagógicas e o contexto recebido.

O RAG não consiste em inserir toda a base de conhecimento no prompt. A ferramenta recupera referências relacionadas à consulta, e os agentes recebem os resultados para orientar a geração.

As instruções de grounding ajudam a reduzir respostas sem sustentação nas fontes, mas não garantem, isoladamente, a correção factual de toda resposta produzida.

## Agentes e orquestração

O CalmaAI utiliza três agentes de linguagem, organizados em sequência pelo CrewAI por meio de `Process.sequential`.

O LLM é configurado em `src/calma_ai/crew.py`, utilizando a API da Groq.

A URL base utilizada é:

`https://api.groq.com/openai/v1`

O modelo padrão é:

`qwen/qwen3.8-27b`

A configuração pode ser alterada pela variável `CALMA_GROQ_MODEL`. A chave de acesso é fornecida por `GROQ_API_KEY`.

O modelo de embeddings e o LLM possuem responsabilidades diferentes: o primeiro realiza a representação vetorial dos textos; o segundo executa o raciocínio e a geração das respostas.

### 1. Diagnosticador pedagógico

O diagnosticador é responsável por interpretar a mensagem do estudante e identificar a dificuldade principal.

Antes de decidir a próxima ação pedagógica, ele pode utilizar ferramentas para:

- Consultar o histórico e o perfil do estudante.
- Consultar as três fontes de conhecimento por meio de `consultar_conteudo_eja`.
- Verificar cálculos utilizando a calculadora.
- Obter estimativas de sinais emocionais.

O agente produz um diagnóstico estruturado, contendo informações como tópico, dificuldade identificada, raciocínio do estudante, resposta esperada, justificativa e próxima ação pedagógica.

As ações possíveis incluem:

- `fazer_pergunta`: quando ainda não há tentativa suficiente.
- `dar_dica`: quando há erro, bloqueio ou dificuldade recorrente.
- `validar_e_avancar`: quando o raciocínio está correto, mas ainda incompleto.
- `propor_exercicio`: quando o estudante demonstrou domínio e pode praticar novamente.

O diagnosticador trabalha nos bastidores e não conversa diretamente com o estudante.

### 2. Tutor socrático

O tutor recebe o diagnóstico como contexto e transforma a decisão pedagógica em uma orientação clara e acolhedora.

Seu papel é conduzir o estudante ao próximo passo do raciocínio, sem entregar diretamente a resposta final.

Ele utiliza o método socrático, trabalhando uma ideia por vez e fazendo perguntas que incentivem a construção do conhecimento.

O tutor também pode consultar novamente a ferramenta `consultar_conteudo_eja`, por exemplo, para localizar exercícios relacionados ao tópico estudado.

As instruções da tarefa orientam que as respostas sejam breves, em português brasileiro, respeitosas e adequadas ao contexto de estudantes adultos da EJA.

### 3. Revisor pedagógico

O revisor é responsável por avaliar a mensagem produzida pelo tutor antes de sua apresentação ao estudante.

Ele verifica aspectos como:

- Clareza e coerência.
- Respeito e adequação pedagógica.
- Consistência com o enunciado e o diagnóstico.
- Ausência de revelação da resposta final.
- Presença de uma pergunta orientadora.

O revisor recebe o diagnóstico e a orientação produzida pelo tutor como contexto. Se identificar problemas, pode reescrever a mensagem para atender aos critérios definidos.

O resultado é estruturado por meio do modelo `RespostaRevisada`.

## Mecanismo reflexivo e fluxo de atendimento

Antes da execução da equipe CrewAI, o sistema utiliza o mecanismo reflexivo implementado em `src/calma_ai/reflexo.py`.

Essa etapa é determinística e baseada em regras explícitas de decisão. Não é um quarto agente de linguagem e não utiliza o LLM para decidir o encaminhamento inicial.

O mecanismo analisa a mensagem e pode responder diretamente em situações que não exigem a execução completa da equipe, como determinados casos de saudação, acolhimento, esclarecimento e encaminhamento.

Quando identifica a necessidade de uma intervenção pedagógica mais elaborada, encaminha a mensagem ao orquestrador, que executa a equipe CrewAI.

Assim, nem toda mensagem enviada pelo estudante passa pelos três agentes.

O fluxo pode ser representado da seguinte forma:

```mermaid
flowchart TD
    A[Mensagem do estudante] --> B[Mecanismo reflexivo]
    B -->|Tratamento direto| C[Resposta reflexiva]
    B -->|Necessita tutoria| D[Orquestrador]
    D --> E[Diagnosticador]
    E --> F[Consultar conteúdo EJA]
    F --> G[Conteúdos locais]
    F --> H[FAQs: Qdrant ou fallback local]
    F --> I[Apostilas: Qdrant]
    G --> E
    H --> E
    I --> E
    E --> J[Diagnóstico pedagógico]
    J --> K[Tutor socrático]
    K -->|Consulta opcional| F
    K --> L[Revisor pedagógico]
    J -.->|Contexto do diagnóstico| L
    L --> M[Guardrails determinísticos]
    M -->|Resposta válida| N[Resposta ao estudante]
    M -->|Falha na validação| O[Resposta segura]
```

A sequência principal é diagnosticador, tutor e revisor. A ligação pontilhada representa que o revisor também recebe o diagnóstico como contexto, sem indicar uma execução paralela ou uma etapa adicional.

## Guardrails e validação das respostas

Além da revisão realizada pelo agente revisor, o sistema possui validações determinísticas implementadas em `src/calma_ai/crew.py`.

Essas validações funcionam como uma camada adicional de segurança pedagógica.

A função `validar_mensagem_final` verifica:

- Se a saída possui o formato estruturado esperado.
- Se a mensagem final não está vazia.
- Se a resposta esperada foi revelada explicitamente.
- Se existe uma conta já resolvida na mensagem.
- Se a resposta contém uma pergunta orientadora.
- Se o tamanho da mensagem respeita o limite definido.

Quando a validação falha, o CrewAI pode solicitar novas tentativas de revisão, respeitando o limite configurado de até duas revisões adicionais.

Após a execução da equipe, o orquestrador também verifica os tipos das saídas e aplica novamente a validação determinística antes de disponibilizar a resposta.

Se houver falha na execução ou se o formato esperado não for respeitado, o sistema retorna uma mensagem segura, em vez de apresentar diretamente uma saída bruta do modelo.

Esses guardrails não fazem parte do encoder de embeddings e não são classificadores treinados. São regras programadas para verificar critérios específicos da resposta.

## Avaliação e calibração da recuperação de FAQs

O projeto possui um processo de avaliação implementado em:

`scripts/avaliar_faqs.py`

Esse script utiliza conjuntos de dados separados em `train`, `val` e `test`, localizados em `data/datasets/faq_qa/`.

O objetivo é avaliar a capacidade do mecanismo de recuperação de identificar a FAQ esperada para determinada consulta.

A avaliação não treina nem ajusta os pesos do modelo de embeddings.

### Funcionamento da avaliação

O processo:

1. Carrega e valida a base de FAQs.
2. Lê as consultas e seus identificadores esperados.
3. Gera embeddings para as consultas.
4. Recupera as FAQs mais próximas.
5. Testa diferentes limiares de similaridade e margens de ambiguidade.
6. Seleciona os parâmetros com melhor resultado no conjunto de validação.
7. Avalia os parâmetros selecionados nos conjuntos de treino, validação e teste.

A calibração utiliza o conjunto `val` para escolher os parâmetros. O conjunto `test` é reservado para a avaliação final.

### Métricas utilizadas

O script calcula:

- **Precisão (Precision):** proporção de recuperações aceitas que correspondem à FAQ esperada.
- **Recall:** proporção dos alvos recuperáveis que foram identificados corretamente.
- **F1-score:** média harmônica entre precisão e recall.

Também contabiliza verdadeiros positivos, falsos positivos, falsos negativos e identificadores de FAQs que não estão presentes na base.

A avaliação considera a recuperação do primeiro resultado (`P@1`, `R@1` e `F1@1`).

É importante observar que essas métricas avaliam exclusivamente o mecanismo de recuperação das FAQs. Elas não medem diretamente:

- A qualidade pedagógica das respostas geradas.
- A correção factual de toda resposta do LLM.
- A qualidade da recuperação das apostilas.
- A experiência do estudante.
- A latência ou o custo das chamadas aos modelos.

Portanto, um bom resultado na avaliação de recuperação não significa, por si só, que o tutor sempre produzirá respostas corretas ou pedagogicamente adequadas.

O resultado de uma calibração é experimental e depende da versão da base, do modelo e do conjunto de avaliação utilizados.

Para executar novamente a avaliação:

```bash
uv run python scripts/avaliar_faqs.py
```

O script também permite informar outros caminhos por meio dos argumentos `--dataset-dir` e `--faq-path`.

## Limitações e cuidados na interpretação do RAG

A recuperação semântica melhora a identificação de materiais relacionados à dúvida, mas possui limitações.

Entre elas:

- Uma similaridade alta não garante que o conteúdo recuperado responda corretamente à pergunta.
- Uma FAQ pode não conter a informação necessária para determinada consulta.
- Consultas muito curtas ou ambíguas podem dificultar a recuperação.
- A qualidade dos resultados depende da cobertura e da organização das fontes.
- A recuperação das apostilas depende da disponibilidade do Qdrant.
- As instruções de grounding reduzem o risco de respostas sem sustentação, mas não eliminam completamente a possibilidade de erro do LLM.

Também é importante destacar o que o RAG não realiza atualmente:

- Não treina nem faz fine-tuning do modelo de embeddings.
- Não gera diretamente a resposta ao estudante.
- Não utiliza o conjunto `faq_qa` como base de conhecimento pedagógico.
- Não realiza chunking ou overlap das FAQs.
- Não utiliza um segundo modelo de reranking para reorganizar os resultados.
- Não garante a correção factual das respostas apenas pela pontuação de similaridade.

O objetivo da arquitetura é fornecer referências pedagógicas relevantes para apoiar o raciocínio dos agentes, mantendo a geração da resposta separada da recuperação do conhecimento.

## Arquivos relacionados

- [`src/calma_ai/knowledge/faqs.py`](../src/calma_ai/knowledge/faqs.py): parsing, embeddings e recuperação semântica das FAQs.
- [`src/calma_ai/knowledge/apostilas.py`](../src/calma_ai/knowledge/apostilas.py): recuperação dos fragmentos das apostilas no Qdrant.
- [`src/calma_ai/knowledge/conteudos.py`](../src/calma_ai/knowledge/conteudos.py): busca por tópicos e palavras-chave na base curricular local.
- [`src/calma_ai/tools/conteudo.py`](../src/calma_ai/tools/conteudo.py): integração das três fontes de conhecimento.
- [`src/calma_ai/config/agents.yaml`](../src/calma_ai/config/agents.yaml): definição dos agentes.
- [`src/calma_ai/config/tasks.yaml`](../src/calma_ai/config/tasks.yaml): instruções das tarefas pedagógicas.
- [`src/calma_ai/crew.py`](../src/calma_ai/crew.py): configuração da equipe CrewAI e dos guardrails.
- [`src/calma_ai/reflexo.py`](../src/calma_ai/reflexo.py): mecanismo reflexivo determinístico.
- [`src/calma_ai/orquestrador.py`](../src/calma_ai/orquestrador.py): coordenação dos turnos de atendimento.
- [`data/faq/FAQ_CONSOLIDADO.md`](../data/faq/FAQ_CONSOLIDADO.md): base consolidada de FAQs.
- [`data/datasets/faq_qa/`](../data/datasets/faq_qa/): conjunto de avaliação da recuperação.
- [`scripts/avaliar_faqs.py`](../scripts/avaliar_faqs.py): script de avaliação e calibração.
