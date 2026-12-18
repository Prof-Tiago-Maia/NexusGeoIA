# NexusGeo IA — v1.0.1

**Local-first desktop workstation for public geoscientific data integration, hybrid document RAG, and auditable synthesis with local language models.**

[Português (PT-BR)](README.md) | **English** · [Manual do Usuário (PT-BR)](docs/MANUAL_USUARIO.md) | [User Guide (EN)](docs/USER_GUIDE.md)

![Version](https://img.shields.io/badge/version-v1.0.1-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Python](https://img.shields.io/badge/Python-3.13%20%7C%203.14-3776AB?logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white) ![SQLite](https://img.shields.io/badge/storage-SQLite_WAL-003B57?logo=sqlite&logoColor=white) ![Ollama](https://img.shields.io/badge/local_AI-Ollama-000000) [![Hugging Face GGUF](https://img.shields.io/badge/Hugging_Face-nexusgeo--qwen3--4b--v2--GGUF-FFD21E?logo=huggingface&logoColor=000)](https://huggingface.co/tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF)

![NexusGeo IA — GIS Dark Mode Workstation (EN)](docs/images/en/01_workstation_home.png)

**NexusGeo IA v1.0.1** addresses the fragmentation across government geological catalogs, scientific literature, and private technical archives (reports, explanatory notes, borehole logs, and map plates) under a **local-first** architecture. Built for geologists, hydrogeologists, mining engineers, and researchers, the platform performs deterministic retrieval across Brazilian databases (SGB/RIGeo, GeoSGB, WFS 2.0 lithostratigraphy, SIAGAS/RIMAS, INDE/GEOSSIT, ANM/SIGMINE, ANA/HidroWeb) and international sources (Macrostrat, OpenAlex, and 10 national geological survey services), indexes local documents via three-signal RRF hybrid search (`bge-m3` + CPU OCR + `qwen3-vl:4b` local vision), compiles 10-step spatial area dossiers, and audits every output under deterministic epistemic governance (`OBSERVED` / `DERIVED` / `INFERRED` and `PASS` / `HOLD` / `FAIL` verdicts), backed by SQLite WAL persistence with zero private document transmission to external clouds.

---

## Architecture and Data Flow

The platform strictly separates **deterministic primary-data retrieval** (`core/pipeline.py`, `services/`, `adapters/`) from **local interpretive synthesis** (`Ollama`), subjecting all generated claims to dual post-synthesis verification prior to display or report export.

```mermaid
flowchart TD
    UI["Multipage Streamlit UI (Query | Dossier | Map | Data)"] --> RT["Deterministic Routing & Filters (smart_router / source_router)"]
    RT --> PL["Parallel Pipeline with Global Deadline (core/pipeline.py)"]

    PL --> PUB["11 Public Connectors + SGB WFS 2.0 Lithostratigraphy"]
    PL --> RAG["Hybrid RRF RAG (Lexical + Bigrams + BGE-M3 + RapidOCR)"]
    PL --> VIS["On-Demand Multimodal Vision (qwen3-vl:4b + OCR Cross-Check)"]
    PL --> CIM["IMW/CIM Sheet Articulation 1:1M to 1:25k & From-To Boreholes"]

    PUB --> CAT["Deterministic Evidence Catalog [E-...] <= 8,000 tokens"]
    RAG --> CAT
    VIS --> CAT
    CIM --> CAT

    CAT --> LLM["Local Ollama Synthesis think=False (qwen3:4b default | v2-q4 selectable)"]
    LLM --> GOV["Epistemic Governance (OBSERVED / DERIVED / INFERRED)"]
    GOV --> VF["Deterministic Content Verifier + Local NLI Verifier"]
    VF --> DB["Transactional SQLite WAL Storage (data/nexusgeoia.db)"]
    VF --> EXP["Sanitized Exports (.docx | .md | .csv | .xlsx | .geojson | .jsonl)"]
```

### Operational Capabilities by Page (`st.navigation`)

- **Query (`/`)**: multi-source technical chat anchored to `[E-...]` evidence markers, 8 analytical profiles, 4 workflows, right-hand *Traceability & Governance* drawer, and `.docx` (ABNT NBR 6023 bibliography) / `.md` technical report generation.
- **Dossier (`/dossie`)**: **10-step** deterministic spatial compilation for a coordinate + radius or IMW/CIM sheet code (`1:250,000` ceiling), integrating WFS 2.0 lithostratigraphy, GeoSGB, ANM, ANA, SIAGAS, RIGeo, and local RAG documents, with code-generated gap disclosure and `.md`, `.geojson`, and `.jsonl` exports.
- **Map (`/mapa`)**: high-contrast dark `pydeck` cartography rendering CIM sheet polygons, lithostratigraphic units, and per-source markers, plus offline SQLite spatial packages and sanitized QGIS/Excel downloads.
- **Data (`/dados`)**: local RAG upload and indexing (`.pdf`, `.md`, `.txt`), statistical table extraction and filtering, on-demand visual extraction of scanned figures and tables via `qwen3-vl:4b` (with mandatory `revisar` review badges), and **From–To** borehole interval validation (`cm -> m` conversion, thickness, overlaps, and gaps).

---

## Data Sources, Models, and Scientific Foundation

| Domain / Role | Source, Library, or Model | Technical Scope and Primary Reference |
| --- | --- | --- |
| **Geoscientific Literature (BR)** | [SGB / RIGeo](https://rigeo.sgb.gov.br/) | Technical reports, geological maps, explanatory notes, and theses (Geological Survey of Brazil). |
| **Official Cartography & Minerals (BR)** | [GeoSGB & SGB WFS 2.0](https://geoservicos.sgb.gov.br/geoserver/ows) | Official `geosgb:litoestratigrafia_1m` to `_25k` and `ocorrencias_recursos_minerais` vector layers (OGC WFS 2.0 / ISO 19142). |
| **Mining Regulation (BR)** | [ANM / SIGMINE](https://geo.anm.gov.br/) | Active mining tenements, regulatory phases, commodities, holders, and areas in hectares (National Mining Agency). |
| **Groundwater & Surface Water (BR)** | [SIAGAS/RIMAS](https://siagasweb.sgb.gov.br/) · [ANA/HidroWeb](https://www.snirh.gov.br/hidroweb/) | Tubular wells and aquifers (SGB) plus national stream-gauge/rainfall station inventory with local caching (SNIRH/ANA). |
| **Geoheritage (BR)** | [INDE / GEOSSIT](https://www.sgb.gov.br/geossit/) | National registry of Brazilian geosites and geodiversity sites (SGB/INDE). |
| **Global Stratigraphy** | [Macrostrat](https://macrostrat.org/) | Global lithostratigraphic units, ages, and depositional environments (Peters et al., 2018). |
| **Scientific Bibliometrics** | [OpenAlex](https://openalex.org/) | Open global catalog of peer-reviewed scholarly works, authorship, and DOIs (Priem et al., 2022). |
| **International Geological Surveys** | 10 public survey providers | OneGeology, USGS ScienceBase, NRCan/GSC, EGDI, Geoscience Australia/GSQ, GSJ/AIST, GeoNet NZ, CGS/DE Africa, NGD (SGS), and GSI/Bhukosh. |
| **Local Synthesis & NLI Verification** | `Qwen/Qwen3-4B` · [nexusgeo-qwen3-4b-v2-GGUF](https://huggingface.co/tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF) | `qwen3:4b` (system default until v3) and selectable QLoRA GGUF `Q4_K_M` SLM (Qwen Team, 2025; Dettmers et al., 2023). |
| **Hybrid RAG, OCR & Vision** | `BAAI/bge-m3` · `RapidOCR` · `qwen3-vl:4b` | Three-signal RRF fusion (Cormack et al., 2009; Chen et al., 2024), adaptive CPU OCR up to A0/A1 plates, and on-demand local VLM. |
| **Geodesy & Bibliographic Standards** | `WGS 84` (`EPSG:4326`) / `SIRGAS 2000` · `ABNT NBR 6023` | Systematic IMW/CIM sheet articulation (`1:1,000,000` to `1:25,000`) and formal report citation formatting. |

> [!IMPORTANT]
> **Automatic domestic suppression outside Brazil:** when a query supplies coordinates outside Brazilian territory without mentioning Brazil or domestic agencies, the orchestrator automatically suppresses Brazil-only connectors and routes retrieval to Macrostrat, International Geological Surveys, OpenAlex, and local RAG.

### Local Engine Behavioral Evaluation Status (`finetuning/`)

> [!WARNING]
> The `finetuning/` benchmark evaluates **behavioral adherence** (workflow/intent routing, From–To extraction, and governance JSON schema conformance) on a deterministic synthetic test split (`split=teste`, 50 cases / 25 PT-BR/EN pairs, `seed=42`, corrected Jinja template, `think=false`), and **does not** measure field-level geological factual accuracy.

| Evaluated System (F1 — `2026-12-12`) | Overall Accuracy | JSON Schema | Governance (14) | Borehole (18) | Workflow (18) | Role in `v1.0.1` |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| **`qwen3:4b` (base)** | **56.00%** (28/50) | 96.00% | 4/14 | **12/18** | 12/18 | **System default until v3** |
| `nexusgeo-qwen3-4b-v2-q4` (`Q4_K_M`) | 52.00% (26/50) | **98.00%** | 4/14 | 8/18 | **14/18** | Installed and selectable in modal |
| `nexusgeo-qwen3-4b-v2-f16` | 52.00% (26/50) | 92.00% | 4/14 | 10/18 | 12/18 | Experimental control (no quantization loss) |
| Deterministic Oracle (`core/` + `services/`) | 100.00% (50/50) | 100.00% | 14/14 | 18/18 | 18/18 | Ground truth computed by production modules |

The earlier `62.00%` figure (recorded on `2026-11-25` under the pre-fix chat template) is not reproducible under standardized decoding; the `+4 p.p.` claim has been formally withdrawn, and all historical/audited reports remain preserved under `finetuning/relatorios/`.

---

## Installation and Execution (Quickstart)

### Hardware Requirements and Operating Modes

| Component | Minimum Operational (CPU / Laptop) | Recommended (Dedicated GPU + Vision) | Offline vs. Online Behavior |
| --- | --- | --- | --- |
| **Operating System** | Windows 10 / 11 x64 | Windows 11 x64 | **Online:** queries all 11 public connectors + local RAG + SQLite cache. |
| **System RAM** | 16 GB | 32 GB | **Offline (`LOCAL_ONLY`):** runs 100% air-gapped using local Ollama, RAG (`bge-m3` + RapidOCR), vision (`qwen3-vl:4b`), From–To borehole tools, and pre-cached SQLite CIM packages. |
| **GPU / VRAM** | AVX2 CPU (no discrete GPU required) | NVIDIA GPU >= 6 GB VRAM | |
| **Disk Space** | 8 GB free (app + 4B Q4 model) | 16 GB free (+ `bge-m3` and `qwen3-vl:4b`) | |

### Profile 1 — End User (Portable Windows Package or Installer)

1. Install [Ollama for Windows](https://ollama.com/download/windows).
2. Download `NexusGeoIA_v1.0.1_Portatil.zip` (or `NexusGeoIA_v1.0.1_Setup.exe`) from [GitHub Releases](https://github.com/Prof-Tiago-Maia/NexusGeoIA/releases).
3. Extract the `.zip` to a short path (e.g., `C:\NexusGeoIA\`, keeping `_internal\` next to `NexusGeoIA.exe`) and run:

```bat
iniciar.bat
```

On first launch, the setup assistant automatically provisions the local model in Ollama and opens the workstation. Installed builds store user data under `%LOCALAPPDATA%\NexusGeoIA`; portable builds use the extracted directory (`ASSISTENTE_DATA_DIR`).

### Profile 2 — Researcher / Developer (Source Code, Python 3.13 / 3.14)

```powershell
git clone https://github.com/Prof-Tiago-Maia/NexusGeoIA.git
cd NexusGeoIA

python -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Provision local model in Ollama (optional: pull bge-m3 and qwen3-vl:4b)
.\.venv\Scripts\python.exe setup_llm.py
ollama pull bge-m3
ollama pull qwen3-vl:4b

# Launch workstation at http://localhost:8501
.\.venv\Scripts\python.exe -m streamlit run app.py
```

> **Default model (2026-12-18):** `qwen3:4b` is the default until v3. `setup_llm.py` registers the fine-tuned `nexusgeo-qwen3-4b-v2-q4` as an installed, selectable option but does not promote it: it preserves the existing `modelo_padrao` in `config_local.json` and writes `qwen3:4b` when the field is absent. With no explicit `modelo_padrao`, installed-model priority (`qwen3:4b` first) wins over the last registered `modelo_ollama`.

### Quality Verification and Reproducible Packaging

```powershell
# Full offline test suite (1043 selected tests; 1047 collected, 4 e2e deselected; no network, no Ollama, DB_INTOCADO=True guard)
.\.venv\Scripts\python.exe -m pytest -q

# Static lint and AST import/compilation audit
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe packaging\auditoria_estatica.py
.\.venv\Scripts\python.exe packaging\verificar_documentacao.py

# Portable Windows build (--onedir + mandatory headless --self-test smoke check)
powershell -ExecutionPolicy Bypass -File .\packaging\build_portatil.ps1
```

---

## Repository Structure

```text
NexusGeoIA/
├── app.py                        # Streamlit entry point, top navigation, and global state
├── app_pages/                    # st.navigation pages (consulta, dossie, mapa, dados)
├── config.py                     # Single source of truth for version (v1.0.1), paths, and Ollama limits
├── launcher_desktop.py           # Desktop --onedir bootloader and headless self-diagnosis (--self-test)
├── setup_llm.py                  # Automated Ollama local model provisioning and fallback
├── core/                         # Orchestration, routing, area dossier, and epistemic governance
│   ├── assistant.py              # Query orchestrator, context assembly, and geographic suppression
│   ├── pipeline.py               # Central FONTES registry (11 connectors) and decoupled parallel worker
│   ├── dossie_service.py         # Deterministic 10-step area dossier (.md/.geojson/.jsonl)
│   ├── evidence_catalog.py       # Deterministic [E-...] catalog capped at 8,000 tokens
│   ├── governance.py             # OBSERVED / DERIVED / INFERRED contract and PASS/HOLD/FAIL verdicts
│   ├── content_verifier.py       # Deterministic factual verifier (numbers, units, CIM, codes)
│   ├── nli_verifier.py           # Local semantic entailment verifier (contradicao_semantica)
│   └── analytical_profiles.py    # 8 domain-specific geoscientific analytical profiles
├── services/                     # External connectors, hybrid RAG, vision, geodesy, and SQLite WAL
│   ├── external_api_service.py   # RIGeo, GeoSGB, ANM, ANA, SIAGAS, GEOSSIT, Macrostrat, OpenAlex & 10 SGs
│   ├── mapa_geologico_service.py # Official SGB OGC WFS 2.0 lithostratigraphy connector (1:1M to 1:25k)
│   ├── rag_service.py            # Bilingual three-signal RRF hybrid search (lexical + bigrams + bge-m3)
│   ├── reranker_service.py       # Optional ONNX reranker (post-v1.0.1 / main; off by default)
│   ├── generation_optim.py       # Synthesis cache, adaptive output budget and triage (post-v1.0.1 / main)
│   ├── document_parser.py        # PDF/MD/TXT parsing and adaptive RapidOCR up to A0/A1 map plates
│   ├── vision_service.py         # On-demand visual figure/table extraction (qwen3-vl:4b)
│   ├── sondagem.py               # Deterministic From–To borehole parser and interval validator
│   ├── exportacao_segura.py      # Formula-injection sanitization across CSV, XLSX, and GeoJSON
│   ├── report_generator.py       # Institutional technical report generator (.docx ABNT NBR 6023 & .md)
│   ├── db_service.py             # SQLite WAL connection, schema, lineage, and CIM spatial cache
│   └── history_db.py             # Transactional session history (v1 -> v2 migration)
├── adapters/
│   └── spatial_cim.py            # WGS 84 / SIRGAS 2000 normalization and IMW/CIM sheet hierarchy
├── ui/                           # Dedicated Streamlit presentation layer (GIS Dark Mode D4)
│   ├── pages/                    # Multipage shell (shell.py) and Area Dossier view (dossie.py)
│   ├── visao_documentos.py       # Multimodal visual reading panel and revisar review badges
│   ├── sidebar.py                # Session history, offline Base64 Guide & Tutorial modal, and Engine
│   └── governanca.py             # Epistemic badge rendering and audit JSON export
├── utils/
│   └── i18n.py                   # Full PT-BR / EN internationalization
├── finetuning/                   # Behavioral dataset v2, QLoRA scripts, Modelfiles, and F1 reports
├── packaging/                    # PyInstaller (--onedir), Inno Setup, static audit, and smoke tests
├── auditoria/                    # Hugging Face decisions, offline benchmarks, and audit reports
├── docs/                         # Illustrated user guides, technical methodology, and bibliography
└── tests/                        # Offline suite with 1043 selected tests and SHA-256 DB guard (DB_INTOCADO=True)
```

### Runtime and Audit Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3:4b` | Default synthesis model until v3 (`nexusgeo-qwen3-4b-v2-q4` selectable). |
| `OLLAMA_NUM_CTX` / `OLLAMA_NUM_PREDICT` | `32000` / `4096` | Context window and max generated tokens for primary synthesis (`think=False`). |
| `NEXUSGEO_EMBEDDINGS_MODELO` | `bge-m3` | Local embedding model used for the dense signal in RRF hybrid RAG. |
| `NEXUSGEO_VISAO` / `NEXUSGEO_VISAO_MODELO` | `1` / `qwen3-vl:4b` | Enables (`1`) or disables (`0`) on-demand visual table and figure reading. |
| `NEXUSGEO_NLI` / `NEXUSGEO_NLI_MAX` | `1` / *(per-turn cap)* | Enables local semantic entailment verification over `OBSERVED` claims. |
| `NEXUSGEO_GOVERNANCA_ATIVA` | `1` | Controls automatic epistemic triage (`NEXUSGEO_GOVERNANCA_TIMEOUT_S=45`). |
| `NEXUSGEO_GOVERNANCA_MAX_EVIDENCIAS` | `120` | Maximum evidence items evaluated in triage (`NEXUSGEO_GOVERNANCA_MAX_CARACTERES=12000`). |
| `NEXUSGEO_DOCS_COTA_BYTES` | `524288000` | Total storage quota for the local document base (`500 MiB`). |
| `NEXUSGEO_COMPACTAR_AUTO` | `0` | Triggers asynchronous SQLite `VACUUM` after session deletion when set to `1`. |
| `NEXUSGEO_CACHE_SINTESE` / `NEXUSGEO_CACHE_SINTESE_TTL_S` / `NEXUSGEO_CACHE_SINTESE_MAX` | `1` / `1800` / `64` | *(post-v1.0.1 / `main`)* In-memory synthesis cache (LRU/TTL); `0` disables it. |
| `NEXUSGEO_ORCAMENTO_ADAPTATIVO` / `NEXUSGEO_NUM_PREDICT_CURTO` | `1` / `1536` | *(post-v1.0.1 / `main`)* Lowers `num_predict` for short factual answers without evidence; syntheses keep `4096`. |
| `NEXUSGEO_MODELO_TRIAGEM` | *(empty)* | *(post-v1.0.1 / `main`)* Optional model for intent classification only (e.g., a smaller model); empty uses the query model. |
| `NEXUSGEO_RERANKER` / `NEXUSGEO_RERANKER_MODELO` / `NEXUSGEO_RERANKER_TOKENIZADOR` / `NEXUSGEO_RERANKER_SHA256` | `0` / *(local cache)* / *(alongside)* / *(required if active)* | *(post-v1.0.1 / `main`)* Optional ONNX reranker (GeoReranker) for the RRF top-N; outside the bundle, mandatory hash, and RRF fallback. Quality gate passed, but latency on long passages exceeds the target; flag remains off by default. |
| `NEXUSGEO_RERANKER_TOP_N` | `20` | *(post-v1.0.1 / `main`)* Number of candidates reranked when the reranker is active. |

---

## Academic Citation

Structured citation metadata is provided in [CITATION.cff](CITATION.cff) (enabling GitHub's native *Cite this repository* button):

```bibtex
@software{maia_nexusgeo_ia_2026,
  author  = {Arruda Maia, Tiago Felipe},
  title   = {NexusGeo IA: Local-First Geoscientific Data and Local AI Platform with Epistemic Governance},
  version = {1.0.1},
  year    = {2026},
  url     = {https://github.com/Prof-Tiago-Maia/NexusGeoIA},
  license = {MIT},
  note    = {Independent personal project}
}
```

### Complete Documentation Index

- **Illustrated User Guides:** [Manual do Usuário (PT-BR)](docs/MANUAL_USUARIO.md) · [User Guide (EN)](docs/USER_GUIDE.md)
- **Technical and Epistemic Methodology:** [Metodologia Técnica (PT-BR)](docs/METODOLOGIA.md) · [Technical Methodology (EN)](docs/METHODOLOGY.md)
- **Research & Bias Mitigation Protocol:** [Protocolo de Pesquisa (PT-BR)](PROTOCOLO_PESQUISA.md) · [Research Protocol (EN)](PROTOCOLO_PESQUISA.en.md)
- **Bibliography and Data Sources:** [Referências Científicas (PT-BR)](docs/REFERENCIAS.md) · [Scientific References (EN)](docs/REFERENCES.md)
- **Behavioral Evaluation & GGUF Weights:** [Fine-Tuning Package](finetuning/README.md) · [Hugging Face Model Card](finetuning/huggingface/README.md)
- **History, Releases, and Community Governance:** [Changelog](CHANGELOG.md) · [v1.0.0 Release Notes](docs/RELEASE_v1.0.0.md) · [Citation (CITATION.cff)](CITATION.cff) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Code of Conduct](CODE_OF_CONDUCT.md)
- **Decisions and Benchmarks (2026-12-15):** [Hugging Face Decisions](auditoria/DECISOES_HUGGINGFACE.md) · [GeoRAG-QA Track A](auditoria/relatorios/georag_trilha_a_2026-12-15.md) · [GeoReranker Gate](auditoria/relatorios/reranker_gate_2026-12-15.md) · [GeoReranker Spike](auditoria/relatorios/reranker_spike_2026-12-15.md) · [Generation Optimization](auditoria/relatorios/geracao_otimizacao_2026-12-15.md)

---

## License and Credits

- **Source code:** distributed under the **MIT** license ([LICENSE](LICENSE)) — `Copyright (c) 2026 Tiago Felipe Arruda Maia`.
- **Fine-tuned model weights (`nexusgeo-qwen3-4b-v2-GGUF`):** released under **Apache-2.0**, compliant with the upstream `Qwen/Qwen3-4B` license.
- **Institutional affiliation:** **independent personal project** developed by Tiago Felipe Arruda Maia with no institutional affiliation or endorsement from the public agencies whose open APIs are queried (SGB/CPRM, ANM, ANA, INDE, USGS, and partner geological surveys). Generated syntheses provide auditable technical support and do not replace field mapping, peer review, or licensed professional sign-off.
