# Plano de implantação — evolução incremental do RAG do NexusGeo IA

**Data:** 2026-12-18  
**Base:** `main` em `2fe3645`  
**Status:** proposta para aprovação; nenhuma alteração de runtime foi feita por este documento  
**Origem:** análise dos padrões apresentados nas imagens “7 patterns, one ladder” e “Multi-Agent RAG” (18/12/2026).

> Este é um plano novo e específico de RAG. Ele não altera o [plano de ação vigente](PLANO_ACAO_ATUALIZADO_2026-12-13.md) nem substitui os portões já registrados nos relatórios de auditoria.

## 1. Decisão e resumo executivo

Vale evoluir o RAG do NexusGeo IA, **mas de forma incremental e guiada por medição**. A “escada” de padrões serve como catálogo de ideias, não como sequência obrigatória: o NexusGeo já parte de um RAG híbrido (05) e tem pedaços dos padrões 02, 03 e 06. O topo da escada (07 — Multi-Agent RAG) **não entra neste plano**.

A ordem recomendada é:

| Fase | Entrega | Por que vale a pena | Esforço (1 pessoa) | Condição |
| --- | --- | --- | --- | --- |
| **R0** | Avaliação de recuperação com corpus próprio e distratores + linha de base | Sem isso, não é possível saber se qualquer mudança melhora de fato | P–M (2–4 dias) | Obrigatória; primeira fase |
| **R1** | Híbrido em camadas: seção, tipo de bloco, metadados e calibração do RRF | Maior retorno por baixo custo; melhora citação e ranking sem novo modelo | M (3–5 dias) | Depois de R0 |
| **R2** | Reranker com custo controlado | Só faz sentido se houver problema de ordenação demonstrável | P (2–3 dias) | Condicional ao erro de R0/R1; não ligar por padrão sem passar o portão de custo |
| **R3** | Roteador agêntico leve (plano de consulta validado) | Próxima evolução natural do roteamento atual; usa os conectores existentes | M (4–6 dias) | Depois de R0/R1 |
| **R4** | Multimodal no RAG: tabelas e figuras validadas entram na recuperação | Aproveita a visão local que já existe; bolsões de PDF geológico são visuais | M–G (5–8 dias) | Depois de R1 e com o subconjunto visual de R0 |
| **R5** | Graph RAG sobre entidades estruturadas | Pode resolver perguntas multi-hop; não há demanda medida ainda | G (5–10 dias) | **No-go por padrão**; só iniciar se o gatilho da §5.6 ocorrer |

**Fora de escopo:** multiagentes autônomos, frameworks de orquestração (LangGraph, CrewAI etc.), banco vetorial externo, Slack/Gmail/MCP, novo LLM de síntese e treinamento de modelo. A §6 registra a decisão.

Ordem de grandeza para R0–R4: **4 a 6 semanas de desenvolvimento de uma pessoa**, sem contar curadoria/revisão do conjunto de perguntas e sem R5, que é condicional. O esforço é uma estimativa de planejamento, não um compromisso de calendário.

## 2. Escopo, restrições e princípios

### 2.1 Restrições que valem para todas as fases

- **Local-first:** nenhum trecho de documento privado sai da máquina. Só as fontes externas já ligadas por toggle podem fazer chamadas de rede; um plano de consulta nunca pode habilitar sozinho uma fonte desligada.
- **Modelo oficial:** `qwen3:4b` continua sendo o único modelo de síntese. `bge-m3` continua como embedding e `qwen3-vl:4b` como visão opcional. Não entrarão novos modelos neste plano.
- **Compatibilidade:** preservar o contrato de `consultar_documentos(...)` e os campos de `dados`, evidências `[E-...]`, governança e NLI. Mudanças de comportamento entram atrás de flag de ambiente com padrão desligado; rollback é trocar a flag para `0`.
- **Portabilidade:** Windows + Python 3.14, executável PyInstaller `--onedir`. Nada de dependência pesada nova (biblioteca de grafo/vector DB); o necessário deve usar biblioteca padrão, SQLite e o que já está no bundle.
- **i18n:** qualquer texto novo visível (rótulo de evidência visual, avisos do roteador, motivo de fallback) entra em `utils/i18n.py` nos dois idiomas.
- **Simplicidade e auditabilidade:** sem laço autônomo. Cada decisão de rota produz um registro inspecionável; cada evidência aponta documento (SHA-256), página e, quando existir, seção.
- **Uma fase de cada vez:** só começa a fase seguinte quando o portão da anterior passar. Se um portão falhar, registra-se o resultado e encerra-se/adia-se a fase, sem “forçar” a adoção.

### 2.2 Fora de escopo

- Multiagentes, memória de agente, delegação entre LLM e times de agentes (ver §6).
- Integrações de mensageria ou MCP genérico (Slack, Gmail, etc.).
- Troca de `bge-m3`/`qwen3:4b` por modelos maiores, ajuste fino ou treinamento.
- Extração de um grafo geral a partir de texto por LLM.

## 3. Ponto de partida (estado atual relevante)

| Capacidade | Onde está | Situação | Consequência para o plano |
| --- | --- | --- | --- |
| Híbrido RRF (lexical + bigramas + semântico `bge-m3`), queries PT/EN, cobertura e amostragem | [services/rag_service.py](../services/rag_service.py) — `consultar_documentos` | Funciona; trechos guardam só documento, caminho, página e texto | R1 ataca a falta de seção/tipo e de metadados |
| Reranker ONNX opcional | [services/reranker_service.py](../services/reranker_service.py) | Desligado (`NEXUSGEO_RERANKER=0`), fallback seguro | R2 condicional: ganho pequeno e 2,3–4,3 s em passagens longas, contra meta de 800 ms ([portão HF-2](relatorios/reranker_gate_2026-12-15.md)) |
| OCR CPU (RapidOCR) | [services/document_parser.py](../services/document_parser.py) | Faz parte da extração normal do índice | Serve de contexto para páginas de tabela/figura |
| Leitura visual sob demanda (`qwen3-vl:4b`) | [services/vision_service.py](../services/vision_service.py), painel Dados | Funciona e tem cache por SHA-256, mas **não entra no índice nem no ranking do RAG** | R4 transforma o resultado já cacheado em evidência recuperável |
| Roteamento por intenção | [core/smart_router.py](../core/smart_router.py), [core/source_router.py](../core/source_router.py) | Classes fixas e fontes por intenção; fallback heurístico existe | R3 amplia para um plano de consulta validado, sem agente livre |
| Avaliação de recuperação | [auditoria/benchmarks/georag_qa.py](benchmarks/georag_qa.py), fixture interna de 12 casos | GeoRAG-QA só usa passagens douradas; a Trilha B (corpus com distratores) está pendente | R0 é o pré-requisito de tudo |
| Grafo de conhecimento / multiagente | — | Não existem | R5 é condicional; multiagente está fora |

**Gargalos que o plano endereça:** ausência de um conjunto de avaliação próprio com distratores; chunks sem contexto estrutural (seção/tipo); reranker com bom desempenho em qualidade, mas custo alto; roteamento apenas por classes fixas; evidência visual fora do RAG.

## 4. Desenho alvo

```text
pergunta + histórico curto
        │
        ▼
[PlanoConsulta]  (R3 — regras primeiro; 1 chamada curta ao LLM só se ambígua; fallback heurístico)
        │ fontes permitidas + filtros + orçamento (sem laço autônomo)
        ├──► conectores estruturados existentes (respeitam toggles do usuário)
        └──► RAG local
               ├── lexical + bigramas + bge-m3 → RRF           (R1)
               ├── reranker opcional e circunstancial           (R2)
               └── evidências visuais validadas                (R4)
        ▼
catálogo de evidências → síntese qwen3:4b → governança e NLI   (existente)
        ▲
        └── Graph-lite só para entidades estruturadas          (R5, condicional)
```

### 4.1 Contratos de dados propostos

**Trecho de RAG (extensão retrocompatível):** além de `documento`, `caminho`, `pagina`, `texto`, `sha256`, ganha `secao` (último caminho de títulos), `tipo` (`texto`, `tabela`, `figura`, `legenda`) e `id_trecho` estável (hash de caminho/página/posição). Campos novos são opcionais nos consumidores.

**Evidência visual (R4):** `documento`, `sha256`, `pagina`, `tipo` (`tabela` ou `figura`), `conteudo`, `confianca`, `revisar`, `modelo`, `gerado_em`. Só entra no ranking principal com `revisar=false`; o resto fica sinalizado e fora do RRF.

**Plano de consulta (R3):** `intencao`, `fontes` (subconjunto de `core.pipeline.FONTES`), `usar_documentos`, `filtros` (município, UF, substância, rio), `max_fontes`, `max_rodadas` (≤ 2), `precisa_esclarecimento`, `justificativa`, `origem` (`regra`/`llm`/`heuristica`). Validado por lista fechada antes de qualquer chamada.

**Relatório de avaliação (R0):** `git_sha`, `hash_corpus`, `hash_perguntas`, `split`, `configuracao`, `metricas_agregadas`, `por_classe`, `latencia`, `falhas`. Gera JSON e Markdown em `auditoria/relatorios/`.

## 5. Fases detalhadas

### 5.1 R0 — Medir antes de mexer (obrigatória)

**Objetivo:** criar um conjunto de avaliação de recuperação próprio, com documentos reais e distratores, e registrar a linha de base do RAG atual.

**Entregáveis**

- `auditoria/benchmarks/rag_interno.py`: harness isolado do runtime, com `--corpus`, `--perguntas`, `--split`, `--saida-json` e `--saida-md`; chama a recuperação (não a síntese) e mede Recall@5, Recall@10, nDCG@10, MRR@10 e latência p50/p95.
- `auditoria/benchmarks/fixtures/rag_interno/perguntas.jsonl` e `manifesto.json`: hashes, classes, divisão determinística `dev`/`teste`. Pode ser versionado por serem só perguntas/referências; **texto integral de documento privado não é versionado**.
- Corpus local em `auditoria/benchmarks/dados_externos/rag_local/` (já ignorado pelo `.gitignore`): 15–25 documentos públicos/técnicos não sensíveis + 10–20 distratores do mesmo domínio.
- `auditoria/relatorios/rag_linha_base_2026-12-18.{json,md}`.
- `tests/test_benchmark_rag_interno.py`.

**Composição mínima do conjunto** (60 itens; mínimo aceitável 40): 12 factuais simples, 10 de tabela/número, 10 de figura/mapa, 8 de comparação multi-documento, 10 de vocabulário/sinônimos PT–EN e 10 **sem resposta** (para medir abstenção). Cada item traz `id`, `pergunta`, `idioma`, `classe`, `resposta_esperada`, `evidencias_gabarito` (`doc_sha256`, página, seção/offset) e `documentos_esperados`.

**Tarefas**

1. Convidar um revisor de domínio para validar as respostas e as evidências-gabarito (dupla checagem em amostra de 100%).
2. Implementar o harness usando um `ASSISTENTE_DATA_DIR` temporário para isolar o corpus de avaliação do acervo real do usuário; não tocar em `data/` do usuário.
3. Dividir deterministicamente `dev` (60%, para calibrar) e `teste` (40%, selado); registrar os hashes. Nada é ajustado olhando o teste.
4. Rodar a linha de base no commit atual e em duas execuções seguidas para confirmar determinismo; registrar ambiente (Windows, Python, versões dos modelos, disponibilidade do Ollama/`bge-m3`).
5. Classificar os erros da linha de base por modo: ordenação, chunk fragmentado, tabela não interpretada, figura ausente, termo técnico fora do glossário, pergunta sem resposta respondida com trecho irrelevante.
6. Produzir um relatório curto de linha de base e a lista priorizada de falhas que justificam (ou não) cada fase seguinte.

**Portão de saída**

- [ ] Harness roda offline (Ollama local) e produz o mesmo resultado em duas execuções.
- [ ] Métricas unitárias testadas com casos sintéticos; split `dev`/`teste` disjunto e reproduzível.
- [ ] Linha de base registrada com hashes e número suficiente de itens em cada classe.
- [ ] Erro qualitativo dos 10 piores casos analisado e vinculado a uma hipótese de R1+.

**Esforço:** P–M (2–4 dias) + curadoria.  
**Risco principal:** viés de perguntas criadas pela mesma pessoa que implementa. Mitigação: revisão independente e amostra de perguntas reais dos usuários.

### 5.2 R1 — Híbrido em camadas

**Objetivo:** melhorar recall e ordenação do RAG híbrido atual, sem novo modelo, explorando estrutura do documento e calibração medida do RRF.

**Mudanças propostas**

1. **Extração estruturada, sem quebrar a atual:** nova função em `services/document_parser.py` que devolve blocos com `(texto, pagina, secao, tipo)`; títulos Markdown (`#`) definem `secao`; linhas de tabela/caption (Figura, Tabela, Quadro) definem `tipo`; `extrair_blocos_markdown` continua existindo e delega para a nova função. PDFs sem títulos caem no comportamento atual (`secao=None`).
2. **Chunks cientes da estrutura:** `_dividir_texto`/`_blocos_para_trechos` não cortam um título no meio, respeitam a mudança de seção e repetem o cabeçalho da tabela nas janelas. O contexto de seção pode ser usado no texto indexado sem alterar o texto exibido na citação.
3. **Esquema de índice:** os trechos passam a carregar `secao`, `tipo` e `id_trecho`; a chave do cache inclui a versão do índice para invalidar corretamente. Campos antigos permanecem.
4. **Calibração do RRF no `dev`:** medir peso dos sinais (lexical, bigramas, semântico, títulos) e eventuais boosts de seção. Só alterar o padrão se o ganho se mantiver no teste selado; guardar os pesos em constante documentada.
5. **Filtros e citação:** permitir filtrar por documento e tipo quando útil ao harness/uso interno; ampliar o trecho exibido com página e seção nos rótulos já existentes (via i18n).

**Testes:** extração de PDF com e sem títulos, tabela longa, página de OCR, Unicode, PDF de uma página; teste de que os campos antigos de `consultar_documentos` continuam iguais; teste de regressão de cache.

**Portão de saída (contra a linha de base de R0, no teste selado)**

- [ ] Ganho primário: **nDCG@10 ≥ +0,03 absoluto** ou **Recall@5 ≥ +0,05 absoluto**.
- [ ] Nenhuma classe regride mais de 0,01 absoluto; nenhum caso de “sem resposta” passa a ser pontuado como resposta confiável.
- [ ] Latência p95 da recuperação ≤ +20% que a linha de base.
- [ ] Ablação registrada (seção, tipo, chunking e pesos separados).

**Esforço:** M (3–5 dias).  
**Risco:** heurísticas de título/caption em PDFs convertidos podem errar; fallback é o comportamento atual e a métrica diz se vale.

### 5.3 R2 — Reranker com custo controlado (condicional)

**Gatilho para iniciar:** na análise de erros de R0/R1, **≥ 10% das perguntas respondíveis** terem a evidência correta no top-20, mas fora do top-3. Sem esse sinal, R2 não começa (não vale gastar latência).

**Mudanças propostas**

- Reduzir o custo do reranker: top-N menor (10), passagens mais curtas (ex.: ~600–800 caracteres com contexto de seção), lote único e cache de pontuação por `(hash_query, hash_trecho, hash_modelo)`; opção de limpar o cache manualmente.
- Ativação **circunstancial**: só quando o sinal de confiança do RRF estiver baixo, ou por toggle explícito nas Configurações Avançadas (com texto i18n avisando o custo). Nunca ligar por padrão silenciosamente.
- Reutilizar `services/reranker_service.py`: manter verificação de SHA-256, fallback para a ordem RRF, timeout e a flag `NEXUSGEO_RERANKER` (padrão `0`).
- Orçamento firme: **p95 incremental do reranker ≤ 800 ms** (meta já usada no portão HF-2). Se não atingir, a fase fecha como “não adotar” e a flag fica desligada.

**Portão de saída**

- [ ] Ganho de nDCG@10 ≥ +0,03 absoluto sobre R1 no teste selado.
- [ ] p95 incremental ≤ 800 ms e sem timeout/falha em 100% das consultas (fallback testado).
- [ ] A flag padrão continua `0`; ativação explícita documentada e reversível.

**Esforço:** P (2–3 dias) se o gatilho existir.  
**Risco:** o modelo é grande e treinado em inglês; permanece opcional. O custo só se paga se houver erro de ordenação real.

### 5.4 R3 — Roteador agêntico leve

**Objetivo:** transformar a classificação de intenção existente em um **plano de consulta validado**, que escolhe ferramentas entre as já existentes e respeita orçamento, sem agente autônomo nem laço.

**Desenho**

- Entrada: pergunta, histórico curto, nomes de documentos locais, toggles atuais. Uma chamada curta ao `qwen3:4b` (JSON, `think=False`) **só quando a regra heurística não decidir**; se falhar, usar `_intencao_por_heuristica` e `source_router`.
- Saída: o contrato `PlanoConsulta` da §4.1. `fontes` passa por lista fechada de chaves de `core.pipeline.FONTES`; qualquer chave desconhecida é descartada. Fontes desligadas pelo usuário nunca podem ser ligadas pelo plano.
- Orçamento: no máximo 1 replanejamento (2 rodadas) e só se a primeira não trouxer evidência; nunca repetir a mesma consulta; timeouts por fonte já existentes respeitados.
- Reaproveitar `core/smart_router.py` e `core/source_router.py`; a decisão continua registrada em `dados["roteamento"]` (agora com `origem`, `fontes`, `duracao_ms`, `motivo_fallback`).
- Nada de ferramenta arbitrária: só funções já registradas. Conteúdo de documento é dado, nunca instrução para o roteador (defesa contra prompt injection).
- Exposição na interface: mostrar a rota e o motivo em linguagem simples (i18n), sem jargão.

**Testes:** tabela de cenários (documento local, ANA exclusiva, fora do Brasil, pergunta ambígua, falha do LLM, JSON inválido, fonte inexistente, cancelamento); orçamento esgotado; garantia de que toggle desligado não faz requisição de rede.

**Portão de saída (conjunto de rotas de R0)**

- [ ] Fonte obrigatória presente em ≥ 95% dos casos; nenhuma fonte obrigatória ausente em pergunta de documento local.
- [ ] Zero chamadas a fontes desligadas e zero fontes fora da lista fechada.
- [ ] Latência adicionada p95 ≤ 2 s (uma chamada curta, com timeout).
- [ ] Fallback determinístico funciona em 100% dos erros e o resultado não piora o conjunto de R0.

**Esforço:** M (4–6 dias).  
**Risco:** rotear errado para uma fonte externa gera latência/custo e pode piorar a resposta. Mitigação: regras primeiro, lista fechada e telemetria.

### 5.5 R4 — Multimodal no RAG

**Objetivo:** fazer as tabelas e figuras já lidas por `qwen3-vl:4b` (e cacheadas) virarem evidências recuperáveis, com página e selo de revisão.

**Mudanças propostas**

1. Criar um construtor de índice visual (novo `services/rag_visual.py`, reutilizando `vision_service.analisar_documento` e `carregar_analise`) que transforma `tabelas`/`figuras` em documentos de evidência: texto descritivo, tabela serializada, página, tipo, confiança, `revisar`, modelo e hash do arquivo.
2. Indexar **somente** resultados com `revisar=false` e confiança ≥ limiar no ranking principal; os demais ficam disponíveis como evidência auxiliar (sinalizados), nunca silenciosamente como fato.
3. Incorporar como um sinal adicional no `fusao_rrf` (rank separado, `origem_trecho="visao"`), sem misturar com OCR; deduplicar por `(sha256, pagina, tipo)` e limitar a 1–2 itens visuais no contexto.
4. Flag nova `NEXUSGEO_VISAO_RAG` com padrão `0`. A indexação visual é offline e sob demanda (botão “Indexar figuras e tabelas” em Dados), usando o cache existente; a consulta não chama o VLM.
5. Exibir a origem visual na citação (página + “evidência visual”) e mensagens em i18n.

**Testes:** tabela quadrada com cabeçalho, tabela irregular, figura sem texto, página sem conteúdo visual, análise com `revisar=true`, cache ausente, mudança de modelo; isolamento por SHA-256.

**Portão de saída (subconjunto visual de R0)**

- [ ] Recall@5 do subconjunto de tabela/figura ≥ +0,05 absoluto (ou ≥ 20% relativo) sobre R1.
- [ ] Métricas do restante do conjunto não regridem.
- [ ] 100% das evidências visuais apontam para página e arquivo verificáveis; nenhuma com `revisar=true` no ranking principal.
- [ ] Latência de consulta não aumenta (a leitura já está em cache); custo de indexação medido e limitado.

**Esforço:** M–G (5–8 dias).  
**Riscos:** alucinação de tabela pelo VLM e falsa confiança; mitigar com selo, revisão e ausência de indexação de itens revisar=true. O OCR já existente continua sendo o caminho principal para texto.

### 5.6 R5 — Graph RAG (condicional; não iniciar por padrão)

**Gatilho para iniciar:** pelo menos 5 perguntas do conjunto de avaliação falharem por falta de relação multi-hop (ex.: unidade litoestratigráfica ↔ ocorrência ↔ município ↔ folha CIM) que o híbrido não alcança, com demanda de usuário confirmada. Sem isso, fica **no-go**.

**Se o gatilho ocorrer, fazer um “graph-lite”:**

- Construir o grafo **somente a partir de campos estruturados** dos conectores existentes (SGB/GeoSGB, ANM/SIGMINE, SIAGAS, ANA, CIM, camada litoestratigráfica). Nada de extrair grafo geral de PDF por LLM.
- Entidades iniciais: município, UF, unidade litoestratigráfica, litologia, idade, ocorrência, processo, poço, estação, folha CIM. Arestas com proveniência obrigatória (`fonte`, `id_registro`, `data_coleta`, `crs`).
- Armazenamento em SQLite (já usado pelo projeto), sem banco de grafo adicional; consultas de 1 salto via SQL para enriquecer a pergunta/RRF, com limite de expansão.
- Somente ativar em perguntas que citem entidades ou relações reconhecidas; caso contrário, o grafo não é consultado.
- Avaliação: acurácia nas perguntas multi-hop do gabarito, nenhuma aresta sem proveniência, custo de atualização medido.

**Esforço:** G (5–10 dias).  
**Decisão:** só inicia se o gatilho for atendido após R0–R4; caso contrário, permanece fora do roadmap.

## 6. Fora de escopo: multiagente não agora

A imagem “Multi-Agent RAG” descreve orquestrador, agentes especialistas, ferramentas e mensageria. Para o NexusGeo:

- o `qwen3:4b` local não tem folga para múltiplos agentes; o custo em latência e memória é desproporcional ao ganho;
- a depuração de erros em cascata depende de tracing distribuído e permissões por agente, que não existem neste aplicativo desktop single-user;
- o orquestrador atual (`core/pipeline.py`), os conectores e a verificação determinística/NLI já entregam a especialização por ferramenta de forma auditável. O que falta é o **roteiro validado** de R3, não autonomia;
- Slack/Gmail/MCP e afins estariam fora do local-first e aumentariam a superfície de segurança sem demanda funcional.

Se no futuro houver demanda real de tarefas longas e assíncronas, reavaliar com novo portão de qualidade/custo; isso não está previsto em R0–R5.

## 7. Métricas, orçamentos e protocolo de decisão

| Dimensão | Como medir | Referência |
| --- | --- | --- |
| Qualidade da recuperação | Recall@5, Recall@10, nDCG@10, MRR@10 por conjunto e por classe | Linha de base R0 congelada; delta mínimo +0,03 em nDCG@10 ou +0,05 em Recall@5 |
| Custo | p50/p95 da recuperação e do reranker; memória | p95 da recuperação ≤ +20%; reranker ≤ 800 ms; roteador extra ≤ 2 s |
| Confiança e abstenção | Taxa de respostas corretas nas perguntas sem resposta; ausência de evidência falsa | Nenhuma piora na linha de base |
| Segurança e privacidade | Chamadas a fontes desligadas; vazamento de texto de documento | 0 e 0 |
| Citabilidade | Evidência correta com documento/SHA, página e seção | 100% rastreável; campos existentes preservados |

**Protocolo:** todas as comparações são feitas no mesmo split, com o mesmo hash de corpus e sementes; o `teste` só é usado ao final; registrar intervalo de confiança (bootstrap) e não apenas médias. Se o ganho não se confirmar, registra-se “não adotar” e a flag fica desligada. Resultados ficam em `auditoria/relatorios/` (JSON + MD) e a mudança só entra se a suíte completa e o ruff passarem.

## 8. Arquivos previstos (mapa de impacto)

| Fase | Arquivos novos | Arquivos alterados |
| --- | --- | --- |
| R0 | `auditoria/benchmarks/rag_interno.py`, `auditoria/benchmarks/fixtures/rag_interno/*.jsonl`, `tests/test_benchmark_rag_interno.py` | — |
| R1 | — | `services/document_parser.py`, `services/rag_service.py`; testes correspondentes |
| R2 | — | `services/reranker_service.py`, `services/rag_service.py`, testes de reranker |
| R3 | `core/plano_consulta.py` (validação do contrato) | `core/smart_router.py`, `core/source_router.py`, `core/assistant.py`, `core/pipeline.py`, `utils/i18n.py`, testes |
| R4 | `services/rag_visual.py` | `services/vision_service.py`, `services/rag_service.py`, `app.py`, `ui/visao_documentos.py`, `utils/i18n.py`, `tests/test_f7_visao.py` / novos testes |
| R5 | `adapters/graph_geo.py` (nome provisório) | `services/db_service.py`, `core/pipeline.py` e/ou `core/assistant.py`, testes |

Novas variáveis de ambiente propostas: `NEXUSGEO_VISAO_RAG` (R4) e, se R2 for adotado, os já existentes `NEXUSGEO_RERANKER*` continuam sendo a única via. As flags de R1/R3 não precisam ser expostas no início se o padrão for o novo comportamento aprovado; para testes, manter um caminho de rollback via constante.

## 9. Riscos e mitigações

| Risco | Mitigação |
| --- | --- |
| Sobreajuste ao conjunto de perguntas (viés do autor) | Revisão independente; perguntas reais; split teste selado; bootstrap |
| Ganho estatístico pequeno ou nulo | Portão com delta mínimo; registrar não adoção sem constranger |
| Latência maior em PCs sem GPU | Orçamento p95; flags desligadas; cache; processamento visual somente sob demanda |
| VLM alucinar tabela/figura | `revisar=true` fica fora do ranking principal; citação com página; revisão possível |
| Quebrar contrato/dezenas de testes existentes | Campos novos opcionais; testes de retrocompatibilidade; uma fase por PR |
| Escopo crescer para um “agente livre” | Contrato fechado, lista de ferramentas, orçamento e fallback; sem laço autônomo |
| Privacidade | Local-first; nenhum documento em serviço externo; roteador nunca ativa fonte desligada |
| Long paths/empacotamento | Sem novas dependências; validar `test_packaging_offline.py` a cada fase |

## 10. Marcos e ordem de execução

1. **Semana 1 — R0:** congelar corpus e perguntas, harness, linha de base e análise de erros.
2. **Semana 2 — R1:** extração estrutural, chunking, índice, calibração do RRF e relatório de ablação.
3. **Semana 3 — portão R2 (condicional) → R3:** decidir reranker pelo custo; implementar o PlanoConsulta validado e os testes de roteamento.
4. **Semana 4 — R4:** índice visual sob demanda, fusão RRF e avaliação do subconjunto visual.
5. **Semana 5+ — R5 apenas se o gatilho ocorrer:** graph-lite com proveniência; caso contrário, encerrar o ciclo e monitorar uso real.

Cada marco termina com um relatório em `auditoria/relatorios/` (métricas antes/depois, decisão e riscos), suíte relevante, `ruff check .` e possivelmente nova flag documentada em `README.md`/`README.en.md`.

## 11. Primeiro sprint (imediato)

- [ ] Definir os 60 itens de avaliação e as classes; revisar com um revisor de domínio.
- [ ] Separar 15–25 documentos + distratores em `dados_externos/rag_local/` e registrar manifesto com SHA-256.
- [ ] Implementar `rag_interno.py` com as métricas, teste sintético e saída JSON/MD.
- [ ] Rodar a linha de base (duas vezes) e guardar os relatórios em `auditoria/relatorios/`.
- [ ] Listar as 10 piores falhas e decidir os itens exatos de R1 e se R2 tem gatilho.

## 12. Critérios gerais de “pronto” (Definition of Done)

- [ ] Código novo tem teste automatizado e não altera os campos existentes sem necessidade.
- [ ] A mudança tem flag/reversão; o comportamento antigo continua disponível.
- [ ] Relatório de avaliação antes/depois com métricas, latência e conclusão explícita.
- [ ] Textos de interface nos dois idiomas (`utils/i18n.py`).
- [ ] `pytest` relevante/full suite e `ruff check .` verdes; `tests/test_packaging_offline.py` verde se tocar empacotamento; sem segredos ou dados sensíveis versionados.
- [ ] Documentação mínima da flag em `README.md` e `README.en.md` e registro no `CHANGELOG.md` quando adotada.

## 13. Referências internas

- [services/rag_service.py](../services/rag_service.py) — fluxo híbrido, chunking, RRF, reranker e consulta.
- [services/reranker_service.py](../services/reranker_service.py) — reranker opcional e flag.
- [services/vision_service.py](../services/vision_service.py) — leitura visual e cache.
- [auditoria/benchmarks/georag_qa.py](benchmarks/georag_qa.py) — harness GeoRAG-QA existente.
- [auditoria/relatorios/reranker_gate_2026-12-15.md](relatorios/reranker_gate_2026-12-15.md) — portão de qualidade/custo do reranker.
- [auditoria/DECISOES_HUGGINGFACE.md](DECISOES_HUGGINGFACE.md) — decisões sobre GeoRAG-QA/GeoReranker.

## Apêndice A — PixelRAG: avaliação registrada (2026-12-18)

**Veredito:** referência científica para a fase R4; **não adotar como substituto do RAG textual**. Abrir, no máximo, um piloto condicional “R4.2” se R4 for aprovado e ainda restarem falhas em conteúdo visualmente complexo.

### O que é

- O PixelRAG renderiza páginas/PDFs como tiles de screenshot, indexa e recupera diretamente sobre os pixels com o `Qwen3-VL-Embedding-2B` ajustado com LoRA, e entrega os tiles a um leitor VLM — sem passar por HTML nem por extração de texto.
- Dados consultados em 2026-12-18: artigo arXiv:2606.28344; repositório `StarTrail-org/PixelRAG` sob **Apache-2.0**, com cerca de 11,5 mil estrelas; pacote `pixelrag` 0.4.0, Python >= 3.12; modelo `Qwen3-VL-Embedding-2B` com cerca de 4,0 GB. O projeto cita Linux/CUDA e macOS/MPS; Windows/CPU não é caminho oficialmente validado.
- O artigo relata até **+18,1% de acurácia** sobre baselines textuais em benchmarks de web (NQ, SimpleQA, MMSearch, LiveVQA, MoNaCo etc.) e até 3x de economia de tokens por compressão de imagem. Não há validação em acervo geocientífico nem com o `qwen3-vl:4b`.

### Onde se encaixaria

Seria uma evolução extrema do **R4 (multimodal no RAG)**: além de descrever tabelas/figuras pelo `qwen3-vl:4b` e indexá-las, o próprio recorte visual da página passaria a ser objeto de recuperação. Interessaria sobretudo para colunas estratigráficas, mapas, perfis de sondagem e tabelas densas. Não substitui o RAG textual: nomes, números, citações e termos exatos continuam melhor servidos pelo índice híbrido atual.

### Por que não adotar agora

- **Custo e infraestrutura:** exige novo modelo de embedding visual (~4 GB), `torch`, `transformers`, FAISS e renderização Chromium/Playwright; nada disso está no bundle atual.
- **Público-alvo:** o mínimo operacional é 16 GB de RAM sem GPU; embeddar e ler screenshots de um relatório inteiro em CPU é caro em tempo e memória.
- **Portabilidade:** o caminho oficial do projeto é Linux/CUDA e macOS/MPS; Windows/CPU exige validação própria.
- **Risco de substituição:** trocar o texto por pixels perderia vantagens do RAG atual para busca exata e citações; o PixelRAG deve ser complementar, nunca o único índice.
- **Evidência:** resultados em benchmarks de web, sem validação em geociências ou com o leitor local `qwen3-vl:4b`.

### Piloto condicional “R4.2” (somente após R4 aprovado)

**Gatilho:** R4 aprovado e ainda existirem falhas de recuperação concentradas em páginas visualmente complexas que o índice textual com descrições não resolve.

1. Selecionar 20–30 páginas falhas do conjunto R0 (não usar o teste selado para ajuste).
2. Renderizar com PyMuPDF (já disponível) e indexar os tiles com PixelRAG; usar `qwen3-vl:4b` como leitor candidato.
3. Comparar, no mesmo split: RAG textual × R4 × pixels. Medir qualidade e custo (RAM, latência de indexação e consulta, disco) em Windows/CPU.
4. **Adotar somente se** superar R4 de forma clara no subconjunto visual sem inviabilizar o uso em 16 GB; caso contrário, registrar o descarte e manter R4.

**Riscos:** alucinação do leitor VLM, custo de armazenamento dos tiles, ambiguidade de citação por página/tile e dependência de um novo modelo fora do contrato atual de `qwen3:4b`.

### Referências externas

- [PIXELRAG: Web Screenshots Beat Text for Retrieval-Augmented Generation (arXiv:2606.28344)](https://arxiv.org/abs/2606.28344)
- [StarTrail-org/PixelRAG — GitHub](https://github.com/StarTrail-org/PixelRAG)
- [pixelrag — PyPI](https://pypi.org/project/pixelrag/)
- [Qwen3-VL-Embedding-2B — Hugging Face](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B)

