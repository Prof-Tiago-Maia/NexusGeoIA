# User Guide — NexusGeo IA (v1.0.0)

**🌐 Language / Idioma:** [🇧🇷 Português (BR)](MANUAL_USUARIO.md) · [🇬🇧 English](USER_GUIDE.md)

Welcome to the official user guide for **NexusGeo IA v1.0.0**, an integrated geoscientific data and Local-First Artificial Intelligence workstation. This manual explains what each tool does, when to use it, and how to operate it step by step with real screenshots of the interface.

---

## Table of Contents

1. [Overview & Local-First Architecture](#1-overview--local-first-architecture)
2. [Language Control, Analysis Modes & Engine (`@st.dialog`)](#2-language-control-analysis-modes--engine-stdialog)
3. [Geological Data Sources & Presets (`st.pills`)](#3-geological-data-sources--presets-stpills)
4. [Local Document Base, OCR & RAG](#4-local-document-base-ocr--rag)
5. [Spatial Queries, DMS Coordinates & CIM Map](#5-spatial-queries-dms-coordinates--cim-map)
6. [Epistemic Governance & Traceability](#6-epistemic-governance--traceability)
7. [Table Extraction & Technical Report Generation](#7-table-extraction--technical-report-generation)
8. [Conversation History & Offline Mode (`LOCAL_ONLY`)](#8-conversation-history--offline-mode-local_only)

---

## 1. Overview & Local-First Architecture

**NexusGeo IA v1.0.0** is built on a **Local-First** architecture: language inference, document parsing (RAG/OCR), epistemic validation, and session persistence all run locally on your machine without sending confidential files to third-party cloud APIs.

- **Local AI Engine:** defaults to `qwen3:4b` (until v3; the custom `nexusgeo-qwen3-4b-v2-q4` model, QLoRA fine-tuned and quantized to GGUF `Q4_K_M`, ~2.5 GB, remains selectable) served locally through **Ollama**.
- **SQLite WAL Persistence:** conversations, evidence lineage (`evidence_id`), spatial cache, and offline CIM sheet packages are stored in `data/nexusgeoia.db` using transactional WAL mode (`journal_mode=WAL`, `foreign_keys=ON`).
- **Workstation GIS Dark Mode:** the workspace adapts dynamically between the clean initial view and the active workstation layout featuring 3 horizontal metric cards (*Active sources*, *CIM targets / sheets*, and *Epistemic governance*), four task tabs (*Query*, *Dossier*, *Map*, and *Data*), and the right-hand *Traceability & Governance* panel. The footer groups *Presets*, *Adjust* (sources + international regions), *Analysis mode*, *Workflow*, and the question input.

![NexusGeo IA Workstation overview in English](images/en/01_workstation_home.png)

### Starting a query from the home screen
1. Check the sidebar for the Ollama status and conversation title; active sources live in the footer under *Presets* / *Adjust*.
2. Choose the **Analysis mode** and **Workflow** in the footer, on the same line as the question input.
3. Type your question in the bottom input or use one of the home-screen example cards; the **Generate dossier** card opens the *Dossier* tab.
4. Click **New conversation** at the top of the sidebar to start a fresh session without deleting saved history.

---

## 2. Language Control, Analysis Modes & Engine (`@st.dialog`)

### Instant PT-BR / EN Switching
At the very top of the sidebar, the SVG flags **PT-BR** and **EN** switch the entire UI, table headers, drilling filters, and the assistant's technical response language immediately while preserving messages and the active tab.

### Analysis Modes (Analytical Profiles)
Right below the Ollama status line, the **Analysis mode** selector tunes the technical focus of the `System Prompt` without weakening governance rules:
- **General Geosciences (Default):** balanced technical synthesis with bibliographic rigor and full source citations.
- **Regional Geology & Geological Mapping:** emphasizes lithostratigraphic units, tectonic domains, and CIM sheets.
- **Mineral Exploration & Geochemistry:** focuses on metallogeny, anomalies, GeoSGB occurrences, and ANM/SIGMINE tenements.
- **Hydrogeology & Water Resources:** prioritizes aquifers, SIAGAS/RIMAS wells, and ANA hydrological stations.
- **Geotechnics & Engineering Geology:** highlights rock masses, weathering profiles, and borehole logs.
- **Remote Sensing & Geophysics:** guides interpretation of lineaments, spectral signatures, and geophysical surveys.
- **Environmental Licensing & Risk:** evaluates environmental liabilities, protected areas, geosites, and constraints.
- **Custom:** uses the exact text edited manually in the System Prompt editor.

### Engine & System Prompt Modal (`@st.dialog`)
At the bottom of the sidebar, clicking **Engine & System Prompt** opens a dedicated modal dialog for local engine configuration:

![Engine & System Prompt modal in English](images/en/03_modal_motor_prompt.png)

1. **Ollama model:** lists models installed locally in Ollama (current default: `qwen3:4b` until v3; `nexusgeo-qwen3-4b-v2-q4` remains selectable).
2. **RIGeo article limit:** slider from **3 to 10** records retrieved per query from the SGB repository.
3. **SGB community:** filters RIGeo searches by thematic community or searches *All communities*.
4. **Refine search terms with Ollama:** when enabled, uses the local SLM to expand technical search terms prior to querying RIGeo.
5. **Edit system prompt:** reveals the prompt editor backed by `prompts/system_base.txt`. Changes apply immediately to subsequent queries; click **Save as default** to persist to disk or **Restore original** to revert.
6. **Technical footer:** displays the resolved persistence directory (`ASSISTENTE_DATA_DIR`) and a clean local server shutdown button.

---

## 3. Geological Data Sources & Presets (`st.pills`)

The sidebar groups all external connectors into four macro-domains inside **Data Sources**, alongside the **Local Document Base (PDF/MD/TXT)**. Only explicitly enabled sources are queried—nothing is silently enabled or skipped without your consent.

![Sidebar showing Conversation History, Data Sources, and Document Base in English](images/en/02_sidebar_fontes_docs.png)

### Quick Presets (`st.pills`)
At the top of *Data Sources*, pill buttons activate entire domain bundles in one click:
- **Mineral Pack:** enables Local Base, SGB/RIGeo, GeoSGB, and ANM/SIGMINE.
- **Hydro Pack:** enables Local Base, SIAGAS/RIMAS, and ANA/HidroWeb.
- **Literature:** enables Local Base, SGB/RIGeo, and OpenAlex.
- **All Sources:** enables the Local Base and every external connector simultaneously.

### Connector Catalog
| Macro-Domain | Connector | Coverage and when to use |
| --- | --- | --- |
| **Geology & Geophysics** | **SGB / RIGeo** | Institutional Geoscience Repository of the Geological Survey of Brazil (reports, maps, and theses). |
| **Geology & Geophysics** | **INDE / GEOSSIT** | Brazilian Geosites and Geodiversity registry (category, scientific/touristic relevance, coordinates). |
| **Geology & Geophysics** | **Macrostrat** | Global lithostratigraphic units, geological ages, and depositional environments (resolved via query or document coordinates). |
| **Geology & Geophysics** | **International Geological Surveys** | Unified group of 10 open geological surveys (**OneGeology**, **USGS ScienceBase**, **NRCan**, **EGDI**, **GA/GSQ**, **GSJ**, **GeoNet**, **CGS / Digital Earth Africa**, **NGD**, and **GSI/Bhukosh**) with a dedicated regional filter. |
| **Mineral Resources & ANM** | **SGB / Mineral Occurrences (GeoSGB)** | Mineral occurrences registered by SGB via WFS (commodity, status, municipality/state, CIM sheet, coordinates). |
| **Mineral Resources & ANM** | **ANM / Mining Processes (SIGMINE)** | Regulatory mining tenement registry (process ID, year, phase, holder, commodity, area in hectares). Regulatory counterpart to GeoSGB. |
| **Hydrogeology & Water** | **ANA / HidroWeb** | Public inventory of fluviometric and pluviometric stations (SNIRH/ANA), with local cache fallback. |
| **Hydrogeology & Water** | **SIAGAS / RIMAS** | Water wells registered by SGB (depth, static/dynamic water levels, discharge, aquifer, coordinates). |
| **Literature & Support** | **OpenAlex** | International peer-reviewed scientific articles and bibliographic metadata (title, authors, year, DOI). |
| **Literature & Support** | **Search the Web** | Optional open web search (DuckDuckGo), with an option to restrict to technical and institutional domains. |

### Automatic Suppression of Brazilian Connectors in International Queries
When a query provides **coordinates explicitly outside Brazil** and does not reference Brazil or Brazilian agencies (SGB, RIGeo, ANM, SIGMINE, SIAGAS, ANA, GeoSGB, GEOSSIT), the orchestrator (`core/assistant.py`) automatically suppresses exclusively Brazilian connectors to avoid empty calls and keep focus on international sources (*Macrostrat*, *International Geological Surveys*, and *OpenAlex*).

---

## 4. Local Document Base, OCR & RAG

The **Document Base** section in the sidebar lets you index private technical documents for hybrid Retrieval-Augmented Generation (RAG):

1. **File upload:** select one or more `.txt`, `.md`, or `.pdf` files (up to 100 MB each) and save/index them.
2. **Markdown conversion & local OCR:** native PDFs are parsed with `PyMuPDF`/`pypdf`; scanned image pages without a text layer are processed automatically on CPU via **RapidOCR**, 100% offline.
3. **Empty-text protection:** if a scanned PDF yields no legible text even after OCR, the UI displays an explicit warning rather than silently indexing an empty document.
4. **Preview & download (`.md`):** expand **Preview & download (.md)** to inspect the extracted Markdown and download a clean `.md` copy.
5. **Clear Document Base:** the deletion popover asks for explicit confirmation before removing local files and caches.

---

## 5. Spatial Queries, DMS Coordinates & CIM Map

NexusGeo IA includes a built-in cartographic engine (`adapters/spatial_cim.py` and `services/spatial_parser.py`) integrated with both chat answers and the dedicated **Spatial Map** tab.

![Spatial Map tab displaying CIM sheet polygon and plotted features in English](images/en/05_mapa_espacial.png)

### Supported Input Formats
- **Decimal degrees:** e.g. `-3.1190, -60.0217` (with automatic detection of swapped lat/lon axes when applicable).
- **DMS (Degrees, Minutes, Seconds):** e.g. `03°07'08"S 60°01'18"W`.
- **CIM Map Sheet Codes (International Map of the World 1:1,000,000 hierarchy):** e.g. `SA.20`, `SA.20-Z-D`, `SA.20-Z-D-III` down to `1:25,000` scale.

### Using the Spatial Map Tab
1. The top workspace map automatically consolidates all coordinates and CIM sheets extracted across the session.
2. Expand **CIM tools and offline package** to:
   - Switch between **Coordinates** and **CIM sheet** mode, then click **Resolve location** to compute the full cartographic hierarchy (`1:1,000,000` to `1:25,000`) with centroid and bounding limits.
   - Download and query the **offline package by CIM sheet**, stored in local SQLite for disconnected operation.
3. In **Interactive map by source**, filter visible layers (e.g., *Folhas CIM (SGB)*, *Local document points*, *GeoSGB*, *SIAGAS*). The map renders CIM bounding polygons (`PolygonLayer`) and feature points (`ScatterplotLayer`) over a high-contrast dark basemap.
4. Below the map, inspect the **Tabular preview before download** and export sanitized files in **CSV (QGIS)**, **XLSX**, or **GeoJSON (QGIS)**.

---

## 6. Epistemic Governance & Traceability

Every response produced by NexusGeo IA is validated by the epistemic governance layer (`core/governance.py`) to prevent unsupported claims and separate observed evidence from model interpretation.

![Technical Synthesis tab and Traceability & Governance panel in English](images/en/04_consulta_governanca.png)

### Epistemic Badges & Verdicts
| Badge / Verdict | Operational Meaning |
| --- | --- |
| **`OBSERVED`** | Statement anchored to a valid, traceable `evidence_id` from retrieved databases or local documents. |
| **`INFERRED`** | Interpretive synthesis or hypothesis generated by the model without a direct `evidence_id` link. |
| **`PASS`** | The response satisfied the structured epistemic contract and every `OBSERVED` claim has valid evidence. |
| **`HOLD`** | Human review required: triggered when an `OBSERVED` claim lacked valid evidence (automatically downgraded to `INFERRED`) or when the model produced free-form / incomplete JSON output. |
| **`FAIL`** | Critical contract violation or blocking execution failure. |

### Traceability & Governance Panel
On the right-hand column of the workstation, you can monitor in real time:
1. **Structured query summary:** detected CIM sheets, extracted coordinates, and cited lithologies/targets (or the ranked `evidence_id` table when structured citations are present).
2. **Governance & Engine:** live mode badge (*Online mode*, *Offline mode*, or *Offline mode (Local RAG)*), active model, *Classification criteria* expander, and `OBSERVED` × `INFERRED` percentage breakdown.
3. **Export Governance (.json):** downloads `governanca_rastreabilidade.json` containing the model, operation mode, epistemic ratios, ranked evidence, and full governance summaries for external audit.

---

## 7. Table Extraction & Technical Report Generation

NexusGeo IA converts tables found in PDFs/Markdown, external API responses, and drilling logs into clean artifacts ready for GIS, Excel, and institutional reports.

![Data & Export, Drilling & Lithology, and Export Technical Report in English](images/en/06_dados_sondagem_export.png)

### Data & Export Tab
1. Expand **Data Extraction & Exploration** to inspect every table extracted from indexed documents or session responses.
2. Toggle between **Typed data (numeric)** (for range filtering and statistics) and **Original data (raw)**.
3. Apply **Text search by column**, **Filter by numeric range**, and open **Quick Statistical Summary** (count, mean, std, quartiles, nulls, unique counts).
4. **Choosing the right CSV/Excel export:**
   - **Download CSV (QGIS):** `UTF-8` with BOM, comma delimiter (`,`), and dot decimal (`.`). Designed for direct import into QGIS as a Delimited Text Layer without regional locale adjustments.
   - **Download CSV:** `UTF-8` with BOM, semicolon delimiter (`;`), and comma decimal (`,`), tailored for double-click opening in PT-BR/European Excel locales.
   - **Download Excel:** generates a styled `.xlsx` workbook via `openpyxl` with source metadata.

> **Formula-Injection Protection (`services/exportacao_segura.py`):** all CSV, XLSX, and GeoJSON exports automatically neutralize cells starting with `=`, `+`, `-`, `@`, tab, CR, or LF (while preserving valid negative numbers).

### Drilling & Lithology Tab
1. Paste delimited (CSV/TSV) **From–To** interval logs (or use the built-in sample) and click **Analyze grid**.
2. The drilling engine (`services/sondagem.py`) normalizes `m`/`cm` units, computes thickness, and flags **Valid intervals**, **Invalid rows**, **Overlaps**, and **Gaps** per hole.
3. Filter by **Hole**, **Lithology**, **Status**, and **Text search**, then export via **Download sanitized CSV** or **Download sanitized XLSX**.

### Technical Report Generation (`.docx` & `.md`)
Below each answer in *Technical Synthesis*, expand **Export Technical Report** to download:
- **Download Technical Report (.docx):** complete Word document featuring institutional header, scope, technical analysis, spatial synthesis, and **ABNT NBR 6023** references.
- **Download Report (.md):** clean Markdown version ready for version control or publication.

---

## 8. Conversation History & Offline Mode (`LOCAL_ONLY`)

### SQLite Session Management
- **Conversation History** (the first expander in the sidebar) lists all sessions persisted in `data/nexusgeoia.db`, along with workflow tags and detected CIM sheets.
- **Inline renaming:** click the pencil icon (`Edit`) next to any saved session to rename it directly in the sidebar and click **Save** (or **Cancel**).
- **Single or bulk deletion:** use the trash icon for cascade deletion of a single session, or **Delete All History** with confirmation to wipe all saved chats.

### 100% Offline Operation (`LOCAL_ONLY`)
To work in the field, on air-gapped networks, or with strictly confidential records:
1. Open **Data Sources** in the sidebar and turn off all external connectors, keeping only **Local Document Base (PDF/MD/TXT)** enabled.
2. The sidebar status switches to **Offline (Local RAG)** and the router operates in `LOCAL_ONLY` mode using solely your local documents and local Ollama model.
3. When offline even with external toggles active, spatial lookups continue using any **Offline Cache by CIM Sheet** previously stored in SQLite.
