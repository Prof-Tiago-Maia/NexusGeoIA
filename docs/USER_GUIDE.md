# User Guide — NexusGeo IA (v1.0.1)

[Português (PT-BR)](MANUAL_USUARIO.md) | **English**

Official operational guide for **NexusGeo IA v1.0.1**, a *local-first* desktop workstation for public geoscientific data integration, hybrid document RAG, and auditable synthesis powered by local models. This manual covers the four task pages, unified source and engine controls, epistemic verification tools, and sanitized GIS/report exports.

---

## Table of Contents

1. [Overview and Multipage Navigation (`Query · Dossier · Map · Data`)](#1-overview-and-multipage-navigation-query--dossier--map--data)
2. [Sidebar, Language Switcher, and Engine & System Prompt Modal (`@st.dialog`)](#2-sidebar-language-switcher-and-engine--system-prompt-modal-stdialog)
3. [10-Step Area Dossier (`/dossie`)](#3-10-step-area-dossier-dossie)
4. [Data Sources, Footer Presets, and Local Document Base (Hybrid RRF RAG)](#4-data-sources-footer-presets-and-local-document-base-hybrid-rrf-rag)
5. [Epistemic Governance (`OBSERVED` / `DERIVED` / `INFERRED`) and Traceability](#5-epistemic-governance-observed--derived--inferred-and-traceability)
6. [WFS 2.0 Cartography, DMS Coordinates, and IMW/CIM Map (`/mapa`)](#6-wfs-20-cartography-dms-coordinates-and-imwcim-map-mapa)
7. [Tables, Visual Reading (`qwen3-vl:4b`), From–To Boreholes, and Technical Reports (`/dados`)](#7-tables-visual-reading-qwen3-vl4b-fromto-boreholes-and-technical-reports-dados)
8. [Transactional SQLite History and 100% Air-Gapped Operation (`LOCAL_ONLY`)](#8-transactional-sqlite-history-and-100-air-gapped-operation-local_only)

---

## 1. Overview and Multipage Navigation (`Query · Dossier · Map · Data`)

**NexusGeo IA v1.0.1** runs language inference, hybrid document retrieval (RRF), adaptive OCR, multimodal vision, epistemic verification, and session persistence entirely on your local machine without transmitting confidential files to external cloud servers.

- **Local Ollama Engine:** defaults to `qwen3:4b` (`think=False`, `32,000`-token context window, up to `4,096` output tokens), while keeping the QLoRA fine-tuned `nexusgeo-qwen3-4b-v2-q4` (`GGUF Q4_K_M`, ~2.5 GB) registered and selectable. Dense embeddings use `bge-m3` and page-level visual extraction uses `qwen3-vl:4b`.
- **SQLite WAL Persistence:** conversations, `[E-...]` evidence lineage, governance schema `v2`, and offline IMW/CIM spatial packages are stored in `data/nexusgeoia.db` (`journal_mode=WAL`, `foreign_keys=ON`).
- **Top Task Navigation (`st.navigation`):** the top bar organizes work into four dedicated pages — **Query**, **Dossier**, **Map**, and **Data** — inside an adaptive dark GIS layout (*GIS Dark Mode D4*).

![Overview of the NexusGeo IA v1.0.1 Workstation home screen in English](images/en/01_workstation_home.png)

### Starting a query on the Query page (`/`)
1. Confirm the **Ollama** availability dot and active model tag at the bottom of the left sidebar.
2. In the unified footer bar on the **Query** page, pick a source preset (*Mineral*, *Hydro*, *Papers*, or *Full*) or open **Adjust** to toggle individual connectors and international regions.
3. On the same footer row, select the **Analysis Mode** (analytical profile) and **Workflow**.
4. Submit your question in the chat input, click one of the **4 profile starter cards**, or click the **Generate Dossier** shortcut card to jump straight to the **Dossier** page.

---

## 2. Sidebar, Language Switcher, and Engine & System Prompt Modal (`@st.dialog`)

### Streamlined sidebar and instant PT-BR / EN switching
The left sidebar houses the **New conversation** button, the **Conversation History** expander, and the **Library** expander. Its footer provides:
- **`PT-BR` / `EN` Switcher:** switches the entire UI, map layer labels, borehole validation codes, and LLM output language instantaneously while keeping the active conversation intact.
- **Settings (`Engine & System Prompt`):** opens the Ollama engine and base system prompt modal.
- **Guide:** opens this illustrated user guide in a 100% offline modal (with Base64-embedded screenshots) and a `.md` download button.

### Analysis Modes (8 Analytical Profiles)
Selected in the **Query** footer, analytical profiles steer domain framing in the `System Prompt` while keeping all epistemic governance checks enforced:
- **General Geosciences (Default):** balanced multidisciplinary synthesis citing all active sources.
- **Regional Geology & Geological Mapping:** emphasizes WFS 2.0 lithostratigraphy, tectonic domains, and IMW/CIM map sheets.
- **Mineral Exploration & Geochemistry:** focuses on metallogeny, GeoSGB mineral occurrences, lithogeochemistry, and ANM/SIGMINE tenements.
- **Hydrogeology & Water Resources:** prioritizes aquifers, SIAGAS/RIMAS tubular wells, and ANA hydrometeorological stations.
- **Geotechnics & Engineering Geology:** highlights rock mass conditions, weathering profiles, and borehole logs.
- **Remote Sensing & Geophysics:** guides structural lineament and geophysical/spectral interpretation.
- **Environmental Licensing & Risk:** evaluates environmental constraints, water resources, liabilities, and geosites (GEOSSIT).
- **Custom:** uses your manually edited System Prompt text verbatim.

### Engine & System Prompt Modal (`@st.dialog`)

![Engine & System Prompt modal in v1.0.1 in English](images/en/03_modal_motor_prompt.png)

1. **Ollama Model:** switches across locally installed Ollama models (`qwen3:4b` default until v3; `nexusgeo-qwen3-4b-v2-q4` selectable). Setup registers the fine-tuned model as an installed option but preserves an existing `modelo_padrao` and writes `qwen3:4b` when the field is absent from `config_local.json`.
2. **RIGeo Article Limit (`3` to `10`) and SGB Community:** controls retrieval depth and thematic filtering in the Brazilian Geological Survey repository.
3. **Refine search terms with Ollama:** expands geoscientific synonyms prior to bibliographic retrieval.
4. **Edit system prompt:** inspect, edit for the current session, **Save as default** to `prompts/system_base.txt`, or **Restore original**.
5. **Diagnostics & shutdown:** displays the resolved data path (`ASSISTENTE_DATA_DIR`) and provides a clean local server shutdown button.

---

## 3. 10-Step Area Dossier (`/dossie`)

The **Dossier** page executes a deterministic, auditable spatial compilation for any target defined by **coordinates + radius (km)** or by an **IMW/CIM sheet code** (bounded by a `1:250,000` sheet ceiling).

![Area Dossier page and sidebar Document Base in English](images/en/02_sidebar_fontes_docs.png)

### Operating the Area Dossier
1. Enter a `latitude, longitude` pair (decimal degrees or DMS) and search radius in kilometers — or an IMW/CIM sheet code (e.g., `SA.20-Z-D-III`) — plus an optional reference municipality/state.
2. Run the compilation to execute all **10 real steps** (geodetic/CIM resolution, official SGB WFS 2.0 lithostratigraphy, GeoSGB mineral occurrences, ANM/SIGMINE tenements, ANA stations, SIAGAS wells, local RAG search, RIGeo literature, structured synthesis, and deterministic gap inventory).
3. **Transparent gap reporting:** the dossier outputs 6 standardized sections. Whenever a step lacks a prerequisite input (e.g., municipality could not be inferred for a municipal filter), code records it as `nao_executado` with an explicit reason — never conflating an unexecuted step with a zero-record query.
4. Export the compiled area package as **Markdown (`.md`)**, **GeoJSON (`.geojson`)** (polygons and points ready for QGIS), and **Evidence JSONL (`.jsonl`)**.

---

## 4. Data Sources, Footer Presets, and Local Document Base (Hybrid RRF RAG)

### Quick presets and Adjust popover (Query Footer)
- **Mineral:** enables Local Base, SGB/RIGeo, GeoSGB/WFS, and ANM/SIGMINE.
- **Hydro:** enables Local Base, SIAGAS/RIMAS, and ANA/HidroWeb.
- **Papers:** enables Local Base, SGB/RIGeo, and OpenAlex.
- **Full:** enables Local Base alongside all public connectors simultaneously.
- **`Adjust` Popover:** toggles individual connectors on/off and filters the **10 International Geological Surveys** by geographic region.

### Integrated connector catalog
| Macro-domain | Connector | Technical scope |
| --- | --- | --- |
| **Geology & Cartography** | **SGB / RIGeo** | Technical reports, geological maps, explanatory notes, and theses from SGB/CPRM. |
| **Geology & Cartography** | **SGB / WFS 2.0 Lithostratigraphy** | Official `litoestratigrafia_1m` to `_25k` vector polygons via `geoservicos.sgb.gov.br/geoserver/ows`. |
| **Geology & Cartography** | **INDE / GEOSSIT** | Brazilian geosites and geodiversity inventory. |
| **Geology & Cartography** | **Macrostrat** | Global lithostratigraphic units, ages, and depositional settings. |
| **Geology & Cartography** | **International Geological Surveys** | 10 official services: OneGeology, USGS ScienceBase, NRCan, EGDI, GA/GSQ, GSJ, GeoNet, CGS/DE Africa, NGD, and GSI/Bhukosh. |
| **Mineral Resources** | **SGB / GeoSGB (Occurrences)** | Mineral occurrences and deposits via WFS (commodity, status, CIM sheet, coordinates). |
| **Mineral Resources** | **ANM / SIGMINE** | Active Brazilian mining tenements (number, phase, holder, commodity, area in ha). |
| **Water Resources** | **ANA / HidroWeb** | Stream-gauge and rainfall station inventory (SNIRH/ANA) with persistent local fallback cache. |
| **Water Resources** | **SIAGAS / RIMAS** | Tubular groundwater wells, static/dynamic water levels, flow rates, and aquifers. |
| **Literature & Support** | **OpenAlex** & **Web Search** | Peer-reviewed international papers with DOIs plus optional institutional-only web search. |

### Local Document Base and Hybrid RRF Search (`bge-m3`)
Inside the sidebar **Library** expander:
1. Upload `.pdf`, `.md`, or `.txt` files (default `500 MiB` quota controlled by `NEXUSGEO_DOCS_COTA_BYTES`).
2. Scanned pages and large-format A0/A1 map plates (up to `5,000 pt` / `70 MP`) automatically run through offline CPU **RapidOCR** (`120`–`200` dynamic DPI).
3. Retrieval combines bilingual PT-BR/EN query expansion with three-signal **Reciprocal Rank Fusion (RRF)**: lexical ranking, technical bigrams, and local dense embeddings (`bge-m3`).

---

## 5. Epistemic Governance (`OBSERVED` / `DERIVED` / `INFERRED`) and Traceability

Every synthesis is audited against the turn's deterministic evidence catalog (`<= 8,000` tokens), contract validator (`core/governance.py`), and dual Phase F4 verifiers (`core/content_verifier.py` and `core/nli_verifier.py`).

![Query page showing evidence-anchored synthesis and Traceability & Governance drawer in English](images/en/04_consulta_governanca.png)

### Epistemic states and verdicts
| Badge | Operational meaning |
| --- | --- |
| **`OBSERVED`** | Factual claim anchored to a valid `[E-...]` catalog marker and cleared by both deterministic numerical/code checks and local NLI entailment. |
| **`DERIVED`** | Value deterministically computed by code from observed records (`To - From` thickness, CIM centroid, radius spatial counts). |
| **`INFERRED`** | Model-formulated geological hypothesis or synthesis without direct `[E-...]` anchoring. |
| **`PASS`** | Full contract compliance: every `OBSERVED` claim cites a valid `[E-...]` marker with zero factual or semantic divergence. |
| **`HOLD`** | Mandatory human review flag (ungrounded claim downgraded to `INFERRED`, `divergencia_factual`, `contradicao_semantica`, truncated triage, or free-form prose). |
| **`FAIL`** | Blocking contract violation or critical execution failure. |

Use the right-hand **Traceability & Governance** drawer to inspect epistemic ratios, ranked `[E-...]` citations, and download the full audit trail via **Export Governance (`.json`)**.

---

## 6. WFS 2.0 Cartography, DMS Coordinates, and IMW/CIM Map (`/mapa`)

The **Map** page consolidates all spatial features extracted across the session and exposes geodetic tools in **WGS 84 / SIRGAS 2000** (`EPSG:4326`).

![Map page displaying IMW/CIM sheet polygon, per-source markers, and GIS exports in English](images/en/05_mapa_espacial.png)

- **Accepted formats:** decimal degrees (`-3.1190, -60.0217` with automatic axis-swap detection), DMS (`03°07'08"S 60°01'18"W`), and IMW/CIM sheet codes from `1:1,000,000` down to `1:25,000` (`SA.20`, `SA.20-Z-D`, `SA.20-Z-D-III`).
- **CIM tools and offline package:** resolves the full sheet hierarchy, centroid, and geographic bounds, and lets you store/query offline spatial packages per CIM sheet in local SQLite.
- **Sanitized GIS export:** toggle layers on the dark `pydeck` map, inspect the tabular preview, and export directly to **CSV (QGIS)**, **XLSX**, or **GeoJSON (QGIS)**.

---

## 7. Tables, Visual Reading (`qwen3-vl:4b`), From–To Boreholes, and Technical Reports (`/dados`)

The **Data** page is organized into two specialized sub-tabs: **Tables & Export** and **Drilling & Lithology**.

![Data page with Tables & Export, multimodal Visual Reading, and From-To Borehole logging in English](images/en/06_dados_sondagem_export.png)

### Tables & Export Sub-tab and Visual Reading (`qwen3-vl:4b`)
1. **Tabular extraction & statistics:** inspect tables extracted from local PDFs/Markdown and session answers, toggle between typed numeric and raw views, filter by column text or numeric range, review summary statistics, and download as **CSV (QGIS)** (`,` and `.`), **Excel CSV** (`;` and `,`), or **XLSX**.
2. **Visual Figure & Table Reading (`qwen3-vl:4b`):** trigger on-demand multimodal extraction on pages containing complex scanned tables or geological figures. Page triage is automatic: large images, relevant vector drawings, and shape clusters are analyzed; plain text, thin lines, and decorative noise are skipped. Results are cached by SHA-256 in `data/cache_visao/` and cross-checked against OCR text: whenever lexical overlap is `< 0.5`, columns are misaligned, or confidence is low, the item is marked with the **`revisar`** (review) badge and explicit reasons (disableable via `NEXUSGEO_VISAO=0`).

### Drilling & Lithology Sub-tab (`services/sondagem.py`)
1. Paste delimited CSV/TSV **From–To** borehole intervals (in meters or centimeters) and click **Analyze grid**.
2. The deterministic engine normalizes units (`cm -> m`), computes exact thicknesses (`DERIVED`), flags **Valid intervals**, **Invalid rows**, **Overlaps**, and **Gaps** per borehole, and exports **Sanitized CSV** and **Sanitized XLSX** files (protected against formula injection by `services/exportacao_segura.py`).

### Technical Report Generation (`.docx` and `.md`)
Below any assistant response on the **Query** page, expand **Export Technical Report** to download an institutional Word report (`.docx`, formatted with **ABNT NBR 6023** references) or a structured Markdown report (`.md`) carrying a cryptographic lineage hash.

---

## 8. Transactional SQLite History and 100% Air-Gapped Operation (`LOCAL_ONLY`)

- **Session management:** inside the sidebar **Conversation History** block, switch across SQLite WAL sessions, rename titles inline, or delete individual sessions / clear all history with explicit confirmation.
- **100% Offline Operation (`LOCAL_ONLY`):** open the **Adjust** popover in the **Query** footer and turn off external connectors while keeping **Local Document Base** enabled. The workstation operates completely air-gapped using your indexed local documents (`bge-m3` + RapidOCR), local vision (`qwen3-vl:4b`), local Ollama SLM, borehole validation tools, and pre-cached SQLite CIM spatial packages.
- **Clean shutdown:** when you exit using **Shut down server**, `encerrar.bat`, closing the last tab, or closing the launcher, the loaded Ollama model is unloaded (`keep_alive=0`) to free VRAM/RAM. The `ollama.exe` service may remain running for other uses, and the application does not close your browser.
