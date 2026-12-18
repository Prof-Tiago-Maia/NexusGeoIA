# Metodologia Técnica e Epistêmica — NexusGeo IA v1.0.1

[English](METHODOLOGY.md) | **Português (PT-BR)**

Documento técnico das premissas arquiteturais, algoritmos de recuperação, verificação epistêmica, resolução geodésica e extração multimodal implementados no **NexusGeo IA v1.0.1**.

> [!IMPORTANT]
> O NexusGeo IA adota separação estrita entre **recuperação determinística** (conectores oficiais, WFS 2.0, parser espacial, tabelas e cálculos em código) e **síntese linguística** (SLM local via Ollama). Cálculos geométricos, espessuras de sondagem, contagens e vereditos de governança são computados deterministicamente em Python, nunca delegados à geração livre do modelo.

---

## 1. Fluxo Epistêmico e Pipeline Desacoplado (`core/pipeline.py`)

O pipeline de consulta opera fora do estado da interface (`st.session_state`), coordenando 11 fontes registradas em `FONTES` por execução paralela com prazo global e telemetria individual (`_telemetria_fontes`).

```mermaid
flowchart LR
    Q["Consulta / Alvo Espacial"] --> R["Roteamento e Filtros (smart_router / source_router)"]
    R --> P["Coleta Paralela 11 Fontes + WFS 2.0 + RAG Híbrido RRF"]
    P --> C["Catálogo de Evidências <= 8.000 tokens (evidence_catalog)"]
    C --> S["Síntese Local think=False (Ollama qwen3:4b / v2-q4)"]
    S --> V1["Contrato [E-...] + Estados OBSERVED / DERIVED / INFERRED"]
    V1 --> V2["Verificador Factual Determinístico (content_verifier)"]
    V2 --> V3["Verificador de Implicação NLI Local (nli_verifier)"]
    V3 --> G["Veredito Final: PASS | HOLD | FAIL"]
```

---

## 2. Persistência Local-First em SQLite WAL

- **Armazenamento transacional (`services/db_service.py`, `services/history_db.py`):** banco único em `data/nexusgeoia.db` (schema `v2` com migração retrocompatível `v1 -> v2`), operando com `PRAGMA journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=30000` (30 s) e `secure_delete=ON` em exclusões.
- **Resolução de caminho:** precedência estrita `NEXUSGEO_DB_PATH` > `ASSISTENTE_DATA_DIR` > `config.DATA_DIR` (`%LOCALAPPDATA%\NexusGeoIA` no instalador; pasta extraída no pacote portátil quando gravável).
- **Compactação assíncrona:** `VACUUM` físico desacoplado do caminho síncrono da interface via `compactar_banco()`, controlado por `NEXUSGEO_COMPACTAR_AUTO` (padrão `0`).
- **Guarda de integridade (`DB_INTOCADO=True`):** suítes de teste e rotinas de `finetuning/` verificam o hash SHA-256 do banco principal e dos sidecars `-wal`/`-shm` antes e depois da execução, operando exclusivamente sobre bancos temporários isolados.

---

## 3. Catálogo de Evidências, Contrato de Citação e Governança (`core/governance.py`)

### 3.1 Catálogo Determinístico (`core/evidence_catalog.py`)
Cada registro retornado por APIs públicas ou trechos locais recebe um identificador estável (`[E-...]`) dentro de um orçamento máximo de **8.000 tokens**, distribuído por rodízio equitativo entre as fontes ativas (`LIMITE_CARACTERES_TRECHO_CONTEXTO = 800` caracteres por item).

### 3.2 Estados Epistêmicos
Toda afirmação estruturada da resposta recebe um de três estados:
- **`OBSERVED`**: dado factual ancorado diretamente em um ou mais marcadores `[E-...]` presentes no catálogo da consulta. Afirmação `OBSERVED` sem `evidence_id` válido é automaticamente rebaixada para `INFERRED` e força o veredito para `HOLD`.
- **`DERIVED`**: grandeza ou relação calculada deterministicamente pelo código sobre registros observados (ex.: espessura `Até - De`, centroide/limites de folha CIM, contagens por camada, recorte por raio).
- **`INFERRED`**: hipótese ou síntese interpretativa formulada pelo modelo sem vínculo factual direto; vínculos inválidos são removidos.

### 3.3 Dupla Camada de Verificação Pós-Síntese (Fase F4)
1. **Verificador Factual Determinístico (`core/content_verifier.py`):** audita afirmações `OBSERVED` contra todos os `[E-...]` citados na sentença, validando números com unidades, escalas cartográficas, códigos de folha CIM, números de processos/estações e topônimos. Normaliza separadores de milhar em português (`1.250 m` ≡ `1250 m`) para evitar falsos positivos. Qualquer discrepância numérica ou codificada rebaixa o veredito para `HOLD` com motivo `divergencia_factual`.
2. **Verificador de Implicação Semântica — NLI (`core/nli_verifier.py`):** avalia afirmações qualitativas `OBSERVED` frente ao texto da evidência no modelo local (`SIM`, `NAO`, `INCERTO`), limitado por `NEXUSGEO_NLI_MAX` e `NEXUSGEO_NLI_TIMEOUT_S`, com cache por `(modelo, afirmação, evidência)`. Contradições explícitas (`NAO`) forçam `HOLD` com motivo `contradicao_semantica`; indisponibilidade transitória retorna `INDISPONIVEL` sem introduzir bloqueio espúrio.

### 3.4 Precedência de Vereditos e Fail-Closed
A precedência é estritamente monotônica: `FAIL` > `HOLD` > `PASS`. Respostas truncadas acima de `NEXUSGEO_GOVERNANCA_MAX_CARACTERES` (`12000`), excesso de itens acima de `NEXUSGEO_GOVERNANCA_MAX_EVIDENCIAS` (`120`), timeout (`NEXUSGEO_GOVERNANCA_TIMEOUT_S = 45`) ou saída sem contrato válido resultam em `HOLD` (`governanca_parcial` ou `governanca_indisponivel`), nunca em `PASS`.

---

## 4. Recuperação Documental Híbrida (RRF), OCR Adaptativo e Leitura Visual

### 4.1 Parsing e OCR Adaptativo (`services/document_parser.py`)
- Validação de cabeçalho binário `%PDF-` nos primeiros `1.024` bytes e cota total configurável (`NEXUSGEO_DOCS_COTA_BYTES`, padrão `500 MiB`).
- Suporte a pranchas cartográficas de grande formato (A0/A1, até `5.000 pt` e teto de `70 MP`) com ajuste dinâmico de resolução entre `120` e `200 DPI` para OCR offline em CPU via **RapidOCR**.

### 4.2 Busca Híbrida Bilíngue por Reciprocal Rank Fusion (`services/rag_service.py`)
1. **Expansão bilíngue PT-BR/EN:** extração rápida (`think=False`, `temperature=0`) ou fallback determinístico via `services/glossario_bilingue.py`, permitindo recuperar documentos em inglês a partir de consultas em português e vice-versa.
2. **Fusão RRF de três sinais:** combina ranking lexical (TF normalizado), correspondência de bigramas técnicos e similaridade vetorial densa via embeddings locais (`NEXUSGEO_EMBEDDINGS_MODELO`, padrão `bge-m3`):
   $$\text{RRF}(d) = \sum_{s \in \{\text{lex}, \text{bi}, \text{emb}\}} \frac{1}{k + \text{rank}_s(d)}$$
3. **Cache de índice:** persistido por hash SHA-256 do conteúdo e mantido em memória por cache LRU thread-safe (`MAXIMO_CACHE_INDICE = 3` sob `threading.Lock`).

### 4.3 Leitura Visual de Figuras e Tabelas (`services/vision_service.py`)
- Executa análise multimodal sob demanda por página com `qwen3-vl:4b` via Ollama (`num_predict=3000`, desligável por `NEXUSGEO_VISAO=0`), persistindo resultados em `data/cache_visao/` indexados pelo SHA-256 do arquivo e nome do modelo.
- A triagem automática de páginas aceita imagens grandes, desenhos vetoriais relevantes e agrupamentos de formas, ignorando texto puro, linhas finas e ruído decorativo; o limite continua em até 3 páginas visuais por documento.
- Realiza auditoria cruzada entre a transcrição visual e o texto do OCR: páginas com sobreposição lexical `overlap < 0,5`, baixa confiança estrutural ou colunas desalinhadas recebem o selo obrigatório `revisar` com lista explícita de motivos.

---

## 5. Geodésia, Cartografia Oficial WFS 2.0 e Dossiê de Área

### 5.1 Normalização Espacial e Articulação CIM (`adapters/spatial_cim.py`)
- Coordenadas normalizadas em **WGS 84 / SIRGAS 2000** (`EPSG:4326`, compatíveis em escala regional/semi-detalhe), aceitando graus decimais, GMS (`DMS`) com detecção de inversão de eixos e códigos da Carta Internacional do Mundo ao Milionésimo (CIM/IBGE) de `1:1.000.000` até `1:25.000`.
- Suporte a pacotes espaciais offline por folha CIM armazenados no SQLite local.

### 5.2 Litoestratigrafia Oficial SGB via WFS 2.0 (`services/mapa_geologico_service.py`)
- Consulta direta ao GeoServer institucional do Serviço Geológico do Brasil (`geoservicos.sgb.gov.br/geoserver/ows`) via protocolo **OGC WFS 2.0**, utilizando as camadas `geosgb:litoestratigrafia_1m`, `_250k`, `_100k`, `_50k`, `_25k` e `geosgb:ocorrencias_recursos_minerais`.
- Valida sistema de referência (CRS), aplica seleção automática de escala compatível com a extensão da área e mantém cache local versionado.

### 5.3 Dossiê de Área em 10 Passos (`core/dossie_service.py`)
- Executa um plano determinístico de 10 etapas para um par `(coordenada, raio)` ou código de folha CIM (respeitando o teto operacional de uma folha `1:250.000`), consultando litoestratigrafia WFS, ocorrências GeoSGB, processos ANM/SIGMINE, estações ANA, poços SIAGAS, acervo RIGeo e documentos RAG locais.
- Compõe 6 seções padronizadas — incluindo seção de **Lacunas** gerada integralmente por código, que diferencia fontes consultadas sem retorno (`0 registros`) de etapas `nao_executado` por ausência de insumo prévio (ex.: município não identificável) — e exporta artefatos auditáveis em `.md`, `.geojson` e `.jsonl`.

---

## 6. Sondagem De–Até e Sanitização de Exportações

- **Validação de furos (`services/sondagem.py`):** parser determinístico PT-BR/EN com conversão automática `cm -> m`, cálculo exato de espessura, detecção de intervalos invertidos (`De >= Até`), sobreposições e lacunas estratigráficas por furo, gerando assinatura SHA-256 reprodutível.
- **Prevenção contra Formula Injection (`services/exportacao_segura.py`):** toda exportação tabular e vetorial (CSV padrão Excel PT-BR, CSV padrão QGIS, XLSX e GeoJSON) neutraliza prefixos executáveis (`=`, `+`, `-`, `@`, `\t`, `\r`, `\n`), preservando coordenadas e grandezas numéricas negativas válidas.

---

## 7. Motor Local e Avaliação Comportamental Reproduzível (`finetuning/`)

> [!WARNING]
> As métricas abaixo medem **aderência comportamental** (roteamento de workflow, extração De–Até e esquema JSON de governança) em conjunto sintético controlado (`split=teste`, 50 casos / 25 pares bilíngues, `seed=42`), e **não** acurácia factual geológica em campo.

- **Configuração de inferência (`services/llm_service.py`):** síntese executada com `think=False`, `OLLAMA_NUM_CTX = 32000` (`4096` em tarefas auxiliares curtas) e `OLLAMA_NUM_PREDICT = 4096`.
- **Política do modelo padrão (`config.py`, `setup_llm.py`, desde 2026-12-18):** o `modelo_padrao` explícito em `config_local.json` é preservado. Sem escolha explícita, a prioridade dos modelos instalados (`qwen3:4b` primeiro) vence o último `modelo_ollama`; ao registrar um modelo, o setup grava `qwen3:4b` se o campo não existir e não promove o fine-tuned a padrão.
- **Resultados auditados (Fase F1, 2026-12-12, template Jinja corrigido):**
  - `qwen3:4b` (base, **modelo padrão do sistema até a v3**): **56,00%** de acurácia global (28/50; governança 4/14, sondagem 12/18, workflow 12/18) e **96,00%** de conformidade de esquema.
  - `nexusgeo-qwen3-4b-v2-q4` (QLoRA `r=8`, `alpha=16`, NF4 4-bit, GGUF `Q4_K_M`, selecionável): **52,00%** de acurácia global (26/50; governança 4/14, sondagem 8/18, workflow 14/18) e **98,00%** de conformidade de esquema JSON.
  - `nexusgeo-qwen3-4b-v2-f16`: **52,00%** (26/50), demonstrando que a diferença frente à base decorre do ajuste comportamental em conversão `cm -> m`, e não da quantização `Q4_K_M`.
  - O resultado histórico anterior de `62,00%` (obtido com template pré-correção em `2026-11-25`) não se reproduz sob decodificação padronizada e teve a alegação de `+4 p.p.` formalmente retirada.

---

## 8. Otimizações de Geração, Reranker Opcional e Benchmark Externo

### 8.1 Cache, orçamento e prompt (Etapa 5)

- **Cache de síntese (`services/generation_optim.py`, `services/llm_service.py`):** cache LRU/TTL em memória (padrão 64 entradas / 1800 s; `NEXUSGEO_CACHE_SINTESE=0` desliga), com chave SHA-256 de modelo, mensagens, opções e prompt; erros e respostas vazias não entram; desligado automaticamente sob pytest. Em cache hit, o `ao_token` recebe o texto para preservar o streaming.
- **Orçamento adaptativo de saída:** `orcamento_saida` usa `NEXUSGEO_NUM_PREDICT_CURTO` (padrão 1536) somente em respostas factuais curtas sem evidências; perguntas amplas, longas ou com evidências mantêm 4096. `NEXUSGEO_ORCAMENTO_ADAPTATIVO=0` desliga.
- **Prompt compacto (`core/prompt_manager.py`):** fontes presentes sem registros geram uma única linha-resumo em vez de blocos longos; fontes com registros preservam as instruções específicas (9.466 → 7.432 caracteres no cenário de fontes vazias).
- **Triagem opcional:** `NEXUSGEO_MODELO_TRIAGEM` permite usar um modelo menor apenas na classificação de intenção, mantendo o modelo escolhido na síntese.
- **Limite conhecido:** resumir/pré-processar contexto antes do LLM não foi adotado nesta versão por risco à fidelidade das evidências.

### 8.2 Reranker ONNX opcional (HF-2)

- `services/reranker_service.py` é uma segunda etapa opcional após o RRF (`fusao_rrf`), desligada por padrão (`NEXUSGEO_RERANKER=0`), com modelo em cache local, SHA-256 obrigatório, fallback ao RRF e nenhum acesso à rede na consulta.
- Exportação quantizada do GeoReranker (MIT) medida em CPU: 569.849.996 bytes; top-20 em textos curtos com p95 de 377 ms; top-10 em passagens longas com latência média de 4,3 s (GeoRAG-QA) e 2,3 s (interno), acima da meta de 800 ms.
- Portão de qualidade (50 casos GeoRAG-QA + 12 internos PT/EN, baseline RRF com `bge-m3`): ganho interno de nDCG@10 `+0,0473` e Recall@5 `+0,0416`; GeoRAG-QA `+0,0197` e `+0,0100`, sem regressão. Qualidade aprovada, custo reprovado em passagens longas; a flag permanece desligada por padrão.

### 8.3 Benchmark offline GeoRAG-QA (HF-1)

- `auditoria/benchmarks/georag_qa.py` mantém o harness fora do runtime, com dataset CC-BY-NC-4.0 apenas em diretório ignorado, split determinístico (281 dev / 657 teste) e relatórios em `auditoria/relatorios/`.
- A Trilha A (20 itens do teste com `qwen3:4b`) obteve citações válidas 1,0 e F1 lexical médio 0,1519; HOLD/NLI não foram avaliados por ausência de contrato de governança nas predições. A Trilha B permanece pendente de corpus real com distratores; a avaliação do reranker usou passagens do próprio dataset como aproximação explícita.
