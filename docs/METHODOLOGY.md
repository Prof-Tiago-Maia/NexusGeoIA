# Technical and Epistemic Methodology — NexusGeo IA v1.0.1

**English** | [Português (PT-BR)](METODOLOGIA.md)

Technical specification of the architectural premises, retrieval algorithms, epistemic verification, geodetic resolution, and multimodal extraction implemented in **NexusGeo IA v1.0.1**.

> [!IMPORTANT]
> NexusGeo IA enforces a strict separation between **deterministic retrieval** (official connectors, WFS 2.0, spatial parser, tabular extraction, and code-level calculations) and **linguistic synthesis** (local SLM via Ollama). Geometric computations, borehole interval thicknesses, record counts, and governance verdicts are computed deterministically in Python and never delegated to free-form LLM generation.

---

## 1. Epistemic Flow and Decoupled Pipeline (`core/pipeline.py`)

The query pipeline runs independently of the UI state (`st.session_state`), orchestrating 11 registered sources in `FONTES` via parallel execution with a global deadline and per-source telemetry (`_telemetria_fontes`).

```mermaid
flowchart LR
    Q["Query / Spatial Target"] --> R["Routing & Filters (smart_router / source_router)"]
    R --> P["Parallel Fetch: 11 Sources + WFS 2.0 + Hybrid RRF RAG"]
    P --> C["Evidence Catalog <= 8,000 tokens (evidence_catalog)"]
    C --> S["Local Synthesis think=False (Ollama qwen3:4b / v2-q4)"]
    S --> V1["[E-...] Contract + OBSERVED / DERIVED / INFERRED States"]
    V1 --> V2["Deterministic Content Verifier (content_verifier)"]
    V2 --> V3["Local NLI Entailment Verifier (nli_verifier)"]
    V3 --> G["Final Verdict: PASS | HOLD | FAIL"]
```

---

## 2. Local-First SQLite WAL Persistence

- **Transactional storage (`services/db_service.py`, `services/history_db.py`):** single database at `data/nexusgeoia.db` (schema `v2` with backward-compatible `v1 -> v2` migration), configured with `PRAGMA journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=30000` (30 s), and `secure_delete=ON` on deletions.
- **Path resolution:** strict precedence `NEXUSGEO_DB_PATH` > `ASSISTENTE_DATA_DIR` > `config.DATA_DIR` (`%LOCALAPPDATA%\NexusGeoIA` for installed builds; extracted folder for portable builds when writable).
- **Asynchronous compaction:** physical `VACUUM` is decoupled from the synchronous UI path via `compactar_banco()`, controlled by `NEXUSGEO_COMPACTAR_AUTO` (default `0`).
- **Integrity guard (`DB_INTOCADO=True`):** test suites and `finetuning/` routines verify the SHA-256 hash of the main database and `-wal`/`-shm` sidecars before and after execution, operating strictly on isolated temporary databases.

---

## 3. Evidence Catalog, Citation Contract, and Governance (`core/governance.py`)

### 3.1 Deterministic Catalog (`core/evidence_catalog.py`)
Every record returned by public APIs or local document chunks is assigned a stable identifier (`[E-...]`) within a hard budget of **8,000 tokens**, allocated via round-robin across active sources (`LIMITE_CARACTERES_TRECHO_CONTEXTO = 800` characters per item).

### 3.2 Epistemic States
Every structured claim in an answer is classified into one of three states:
- **`OBSERVED`**: factual claim directly anchored to one or more valid `[E-...]` markers present in the turn's evidence catalog. An `OBSERVED` claim lacking a valid `evidence_id` is automatically downgraded to `INFERRED` and forces the verdict to `HOLD`.
- **`DERIVED`**: quantity or spatial relation deterministically computed by code from observed records (e.g., `To - From` thickness, CIM sheet centroid/bounds, layer counts, radius clipping).
- **`INFERRED`**: interpretive synthesis or hypothesis formulated by the model without direct factual anchoring; invalid evidence links are stripped.

### 3.3 Dual Post-Synthesis Verification Layer (Phase F4)
1. **Deterministic Content Verifier (`core/content_verifier.py`):** audits `OBSERVED` claims against all `[E-...]` identifiers cited in the sentence, checking numbers with units, map scales, CIM sheet codes, tenement/station codes, and toponyms. Normalizes Portuguese thousand separators (`1.250 m` ≡ `1250 m`) to prevent false positives. Any numerical or code mismatch downgrades the verdict to `HOLD` with reason `divergencia_factual`.
2. **Semantic Entailment Verifier — NLI (`core/nli_verifier.py`):** evaluates qualitative `OBSERVED` claims against the cited evidence text using the local LLM (`SIM`, `NAO`, `INCERTO`), bounded by `NEXUSGEO_NLI_MAX` and `NEXUSGEO_NLI_TIMEOUT_S`, with `(model, claim, evidence)` caching. Explicit contradictions (`NAO`) force `HOLD` with reason `contradicao_semantica`; transient infrastructure unavailability yields `INDISPONIVEL` without introducing spurious holds.

### 3.4 Verdict Precedence and Fail-Closed Policy
Precedence is strictly monotonic: `FAIL` > `HOLD` > `PASS`. Responses truncated above `NEXUSGEO_GOVERNANCA_MAX_CARACTERES` (`12000`), evidence sets exceeding `NEXUSGEO_GOVERNANCA_MAX_EVIDENCIAS` (`120`), triage timeouts (`NEXUSGEO_GOVERNANCA_TIMEOUT_S = 45`), or malformed contracts resolve to `HOLD` (`governanca_parcial` or `governanca_indisponivel`), never `PASS`.

---

## 4. Hybrid Document Retrieval (RRF), Adaptive OCR, and Visual Reading

### 4.1 Parsing and Adaptive OCR (`services/document_parser.py`)
- Validates `%PDF-` binary headers within the first `1,024` bytes and enforces a configurable storage quota (`NEXUSGEO_DOCS_COTA_BYTES`, default `500 MiB`).
- Supports large-format geological plates (A0/A1, up to `5,000 pt` and `70 MP` ceiling) with dynamic DPI scaling between `120` and `200 DPI` for offline CPU OCR via **RapidOCR**.

### 4.2 Bilingual Hybrid Search via Reciprocal Rank Fusion (`services/rag_service.py`)
1. **Bilingual PT-BR/EN query expansion:** low-latency keyword extraction (`think=False`, `temperature=0`) with deterministic fallback via `services/glossario_bilingue.py`, enabling cross-lingual retrieval across Portuguese and English corpora.
2. **Three-signal RRF fusion:** combines normalized lexical TF ranking, technical bigram matching, and dense vector similarity via local embeddings (`NEXUSGEO_EMBEDDINGS_MODELO`, default `bge-m3`):
   $$\text{RRF}(d) = \sum_{s \in \{\text{lex}, \text{bi}, \text{emb}\}} \frac{1}{k + \text{rank}_s(d)}$$
3. **Index caching:** persisted by content SHA-256 hash and cached in memory via a thread-safe LRU cache (`MAXIMO_CACHE_INDICE = 3` under `threading.Lock`).

### 4.3 Visual Figure and Table Reading (`services/vision_service.py`)
- Performs on-demand page-level multimodal extraction using `qwen3-vl:4b` via Ollama (`num_predict=3000`, disableable via `NEXUSGEO_VISAO=0`), caching outputs in `data/cache_visao/` keyed by file SHA-256 + model name.
- Automatic page triage accepts large images, relevant vector drawings, and shape clusters while ignoring plain text, thin lines, and decorative noise; the limit remains up to 3 visual pages per document.
- Cross-checks visual transcription against OCR text: pages with lexical overlap `< 0.5`, low structural confidence, or misaligned table columns are flagged with the mandatory `revisar` (review) badge and explicit diagnostic reasons.

---

## 5. Geodesy, Official WFS 2.0 Cartography, and Area Dossier

### 5.1 Spatial Normalization and CIM Articulation (`adapters/spatial_cim.py`)
- Coordinates are normalized to **WGS 84 / SIRGAS 2000** (`EPSG:4326`, compatible at regional and semi-detail scales), accepting decimal degrees, DMS (`GMS`) with automatic axis-swap detection, and International Map of the World (IMW/CIM) sheet codes from `1:1,000,000` down to `1:25,000`.
- Supports offline spatial data packages per CIM sheet stored in local SQLite.

### 5.2 Official SGB Lithostratigraphy via WFS 2.0 (`services/mapa_geologico_service.py`)
- Queries the Geological Survey of Brazil (SGB/CPRM) GeoServer (`geoservicos.sgb.gov.br/geoserver/ows`) over **OGC WFS 2.0**, accessing layers `geosgb:litoestratigrafia_1m`, `_250k`, `_100k`, `_50k`, `_25k`, and `geosgb:ocorrencias_recursos_minerais`.
- Validates CRS metadata, selects map scales matching the target extent, and maintains a versioned local cache.

### 5.3 10-Step Area Dossier (`core/dossie_service.py`)
- Executes a fixed 10-step deterministic plan for a `(coordinate, radius)` target or CIM sheet code (bounded by a `1:250,000` sheet ceiling), querying WFS lithostratigraphy, GeoSGB mineral occurrences, ANM/SIGMINE tenements, ANA stations, SIAGAS wells, RIGeo literature, and local RAG documents.
- Produces 6 standardized sections — including a code-generated **Gaps** section distinguishing queried empty sources (`0 records`) from `nao_executado` steps lacking prerequisite inputs (e.g., unidentified municipality) — and exports sanitized `.md`, `.geojson`, and `.jsonl` artifacts.

---

## 6. From–To Borehole Logging and Export Sanitization

- **Borehole interval validation (`services/sondagem.py`):** deterministic PT-BR/EN parser with automatic `cm -> m` normalization, exact thickness calculation, inverted interval detection (`From >= To`), and per-hole overlap/gap detection with a reproducible SHA-256 signature.
- **Formula injection prevention (`services/exportacao_segura.py`):** every tabular and vector export (Excel PT-BR CSV, QGIS CSV, XLSX, and GeoJSON) neutralizes executable prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`, `\n`) while preserving valid negative coordinates and numeric measurements.

---

## 7. Local Engine and Reproducible Behavioral Evaluation (`finetuning/`)

> [!WARNING]
> The metrics below measure **behavioral adherence** (workflow routing, From–To extraction, and governance JSON schema conformance) on a controlled synthetic benchmark (`split=teste`, 50 cases / 25 bilingual pairs, `seed=42`), **not** field-level geological factual accuracy.

- **Inference configuration (`services/llm_service.py`):** synthesis runs with `think=False`, `OLLAMA_NUM_CTX = 32000` (`4096` for short auxiliary tasks), and `OLLAMA_NUM_PREDICT = 4096`.
- **Default-model policy (`config.py`, `setup_llm.py`, since 2026-12-18):** an explicit `modelo_padrao` in `config_local.json` is preserved. Without an explicit choice, installed-model priority (`qwen3:4b` first) wins over the last `modelo_ollama`; when registering a model, setup writes `qwen3:4b` if the field is absent and does not promote the fine-tuned model to default.
- **Audited F1 results (2026-12-12, corrected Jinja template):**
  - `qwen3:4b` (base, **system default model until v3**): **56.00%** overall accuracy (28/50; governance 4/14, borehole 12/18, workflow 12/18) and **96.00%** schema conformance.
  - `nexusgeo-qwen3-4b-v2-q4` (QLoRA `r=8`, `alpha=16`, 4-bit NF4, GGUF `Q4_K_M`, selectable): **52.00%** overall accuracy (26/50; governance 4/14, borehole 8/18, workflow 14/18) and **98.00%** JSON schema conformance.
  - `nexusgeo-qwen3-4b-v2-f16`: **52.00%** (26/50), confirming that the gap relative to the base model stems from `cm -> m` unit-conversion behavior rather than `Q4_K_M` quantization.
  - The earlier `62.00%` figure (recorded on `2026-11-25` under the pre-fix chat template) is not reproducible under standardized decoding, and the `+4 p.p.` claim has been formally withdrawn.

---

## 8. Generation Optimizations, Optional Reranker, and External Benchmark

### 8.1 Cache, Output Budget, and Prompt (Stage 5)

- **Synthesis cache (`services/generation_optim.py`, `services/llm_service.py`):** in-memory LRU/TTL cache (default 64 entries / 1800 s; `NEXUSGEO_CACHE_SINTESE=0` disables it), keyed by SHA-256 of model, messages, options, and prompt; errors and empty responses are not cached; disabled automatically under pytest. On a cache hit, `ao_token` receives the text to preserve streaming.
- **Adaptive output budget:** `orcamento_saida` uses `NEXUSGEO_NUM_PREDICT_CURTO` (default 1536) only for short factual answers without evidence; broad, long, or evidence-backed questions keep 4096. `NEXUSGEO_ORCAMENTO_ADAPTATIVO=0` disables it.
- **Compact prompt (`core/prompt_manager.py`):** present sources with no records produce a single summary line instead of long blocks; sources with records keep their specific instructions (9,466 → 7,432 characters in the all-empty scenario).
- **Optional triage model:** `NEXUSGEO_MODELO_TRIAGEM` allows a smaller model for intent classification only, keeping the selected model for synthesis.
- **Known limitation:** summarizing/pre-processing context before the LLM was not adopted in this version because of evidence-fidelity risk.

### 8.2 Optional ONNX Reranker (HF-2)

- `services/reranker_service.py` is an optional second stage after RRF (`fusao_rrf`), off by default (`NEXUSGEO_RERANKER=0`), with a locally cached model, mandatory SHA-256, RRF fallback, and no network access during queries.
- Quantized GeoReranker (MIT) export measured on CPU: 569,849,996 bytes; top-20 on short texts with 377 ms p95; top-10 on long passages with average latency of 4.3 s (GeoRAG-QA) and 2.3 s (internal), above the 800 ms target.
- Quality gate (50 GeoRAG-QA + 12 internal PT/EN cases, RRF baseline with `bge-m3`): internal nDCG@10 gain `+0.0473` and Recall@5 `+0.0416`; GeoRAG-QA `+0.0197` and `+0.0100`, with no regression. Quality passed, cost failed on long passages; the flag remains off by default.

### 8.3 Offline GeoRAG-QA Benchmark (HF-1)

- `auditoria/benchmarks/georag_qa.py` keeps the harness outside the runtime, with the CC-BY-NC-4.0 dataset only in an ignored directory, a deterministic split (281 dev / 657 test), and reports under `auditoria/relatorios/`.
- Track A (20 test items with `qwen3:4b`) achieved valid citations 1.0 and average lexical F1 0.1519; HOLD/NLI were not evaluated because predictions lack a governance contract. Track B remains pending a real distractor corpus; the reranker evaluation used passages from the dataset itself as an explicit approximation.
