# Guide & Tutorial — NexusGeo IA v1.0.1

[Português (PT-BR)](MANUAL_USUARIO.md) | **English**

Welcome to **NexusGeo IA v1.0.1**. This guide is written for someone opening the tool for the first time: first you run a query; then you learn to read the governance badges, use the other pages, and export a technical report. Instead of starting with theory, follow the **six basic steps** and come back to the reference sections whenever you need them.

> **Goal:** leave the home screen and obtain your first auditable answer in a few minutes.
> **Estimated time:** 3 to 5 minutes for the six basic steps.
> **Golden rule:** an answer without a verified governance badge is not a conclusion — it is a draft for review.

## Colour legend: the fields on screen

The colours below are a **legend for this guide**. They do not change how the application works: they help you locate each kind of field.

| Colour | Field | Examples on screen |
| --- | --- | --- |
| :blue-background[**BLUE · Navigation**] | The four pages at the top. | `Query` · `Dossier` · `Map` · `Data` |
| :green-background[**GREEN · Engine**] | Ollama status, settings and help. | `Ollama · qwen3:4b` · `Settings` · `Guide` |
| :orange-background[**ORANGE · Sources**] | Source shortcuts, adjustments and the local library. | `Mineral` · `Hydro` · `Papers` · `Full` · `Adjust · N sources` · `Library` |
| :violet-background[**VIOLET · Analysis**] | What the answer should prioritise. | `Analysis mode` · `Workflow` |
| :yellow-background[**YELLOW · Input**] | Where you type or choose a target. | `Type your question...` · `Latitude` · `Longitude` · `IMW/CIM sheet` |
| :gray-background[**GRAY · Output**] | Reading and checking the answer. | `Active sources` · `Epistemic governance` · `Traceability & Governance` |

> **Red** appears only as an alert: for example, `Ollama offline`, `HOLD` or `FAIL`. It is not an input field.

## Your six-step route

1. **Step 1 — Check the Ollama engine.**
2. **Step 2 — Choose the sources** (and, if you wish, upload your documents to the `Library`).
3. **Step 3 — Set the `Analysis mode` and the `Workflow`.**
4. **Step 4 — Ask your question.**
5. **Step 5 — Read the answer and its governance.**
6. **Step 6 — Generate the technical report.**

### Query screen map

![Query home screen with the main fields numbered and colour-coded](images/en/01_workstation_home_guia.png)

**In the annotated image:** :blue[**1**] navigation · :green[**2**] engine, language, `Settings` and `Guide` · :orange[**3**] presets and `Adjust` · :violet[**4**] `Analysis mode` and `Workflow` · :yellow[**5**] question box · :gray[**6**] `Traceability & Governance`.

---

## Step 1 — Check the Ollama engine

Look at the **bottom-left corner of the sidebar**. The indicator shows the status of Ollama:

- :green[**green dot + Ollama · qwen3:4b**] → the local engine is responding and the active model is `qwen3:4b`.
- :red[**red dot + Ollama offline**] → the engine did not answer. Open Ollama and confirm that it is running; if the problem persists, use the installer's **Manage Local Model** shortcut or run `setup_llm.py` in a development environment.

The :green-background[**Settings**] button opens the **Engine & System Prompt** modal:

![Engine & System Prompt modal in v1.0.1 in English](images/en/03_modal_motor_prompt.png)

1. **Ollama Model** — selector of installed models. The official default is `qwen3:4b`.
2. **RIGeo article limit** — from `3` to `10` results; controls the depth of the bibliographic search.
3. **SGB Community** — filters the RIGeo collection by geoscientific community.
4. **Refine search terms with Ollama** — when enabled, expands synonyms before querying the sources.
5. **Edit system prompt** — edit the text for the current session, **Save as default** or **Restore original**. Use `View active prompt` to inspect the text currently in force.
6. **Shut down server / Exit** — stops the local server and unloads the model from Ollama to release memory.

Still in the sidebar, the two flag buttons switch the interface between **PT-BR** and **EN**. The :green-background[**Guide**] button opens this text in a modal window with embedded images — it works offline.

> **Tip:** if you have not changed anything, leave the `Ollama Model` at `qwen3:4b` and the system prompt at its default. The prompt path is visible at the bottom of the modal (`ASSISTENTE_DATA_DIR`).

---

## Step 2 — Choose the sources

In the footer of the **Query** page, the first line contains the orange shortcuts (:orange-background[**Mineral**], :orange-background[**Hydro**], :orange-background[**Papers**] and :orange-background[**Full**]), the :orange-background[**Adjust · N sources**] button and the source count. The number in `N sources` is the total of active sources.

| Shortcut | What it enables |
| --- | --- |
| :orange-background[**Mineral**] | Local base, SGB/RIGeo, GeoSGB occurrences, ANM/SIGMINE and Macrostrat. |
| :orange-background[**Hydro**] | Local base, SGB/RIGeo, ANA/HidroWeb and SIAGAS/RIMAS. |
| :orange-background[**Papers**] | Local base, SGB/RIGeo, OpenAlex and web search. |
| :orange-background[**Full**] | Every available public and international source, plus the local base. |

Use :orange-background[**Adjust · N sources**] to **turn each source on or off**. The popover groups connectors into Geology, Mineral, Water and Literature. When `International surveys` is ticked, a field for choosing regions also appears.

### Use your own documents

In the :orange-background[**Library**] block of the sidebar, you upload `.pdf`, `.md` or `.txt` files to the local base. Scanned pages and A0/A1 map plates run through automatic OCR. After uploading, keep the :orange-background[**Local base**] source enabled so the question can retrieve those excerpts.

- **A few documents with a regional focus?** Try `Mineral` or `Hydro`.
- **Want maximum breadth?** Use `Full` — the answer tends to be longer.
- **Only your files and no external source?** Turn everything off in `Adjust` and leave only `Local base`: the app then operates in `LOCAL_ONLY` mode.

---

## Step 3 — Choose the analysis mode and workflow

On the second footer line, the two violet selector fields tell the app **how** the answer should be built:

- :violet-background[**Analysis mode**] — the geoscientific profile. The initial option is **General Geosciences (Default)**. The others are: Regional Geology & Geological Mapping, Mineral Exploration & Geochemistry, Hydrogeology & Water Resources, Geotechnics & Engineering Geology, Remote Sensing & Geophysics, Environmental Licensing & Risk and Custom. Changing the profile changes the prompt priorities, not the governance rules.
- :violet-background[**Workflow**] — the purpose of the task: **Direct Query**, **Area Screening / Mineral Viability**, **Hydrogeology** or **Drilling & Lithology**. Choose `Drilling & Lithology`, for example, when the question involves boreholes and From–To intervals.

Both selectors sit **above the question box** and apply to the next submission. If you change your mind, adjust them before sending; the question text does not change.

---

## Step 4 — Ask your question

The :yellow-background[**Type your question...**] box is on the third footer line. Write in Portuguese or English and press **Enter** (or click the arrow). The application answers in the selected language.

A good question states **where**, **what** and **why**:

- **where:** municipality, state, coordinate or IMW/CIM sheet (e.g. `SA.20-Z-D-III`);
- **what:** lithology, aquifer, mineral occurrence, mining tenement or borehole interval;
- **why:** summarise, compare, list sources or generate a report.

If you prefer, click **Use this question** on one of the four example cards. The **Generate dossier** card takes you straight to the **Dossier** page.

> **While the answer is generated:** follow the progress on screen and use **Cancel** if you need to stop. The work runs in the background, so the interface remains responsive.

---

## Step 5 — Read the answer and its governance

![Query page showing evidence-anchored synthesis and Traceability & Governance drawer in English](images/en/04_consulta_governanca.png)

Above the text appear **coloured badges** and an **objective reason**. They are the most important part of the answer:

- :green[**PASS**] — the contract was met: the `OBSERVED` claims have a valid `[E-...]` marker and there was no factual or semantic divergence.
- :orange[**HOLD**] — the answer needs human review. Read the reason (for example, ungrounded claim, factual divergence or NLI contradiction) before using the conclusion.
- :red[**FAIL**] — a blocking violation or execution failure occurred; do not use the answer as a report.

In the :gray-background[**Traceability & Governance**] column you find the epistemic state proportions, the ranked list of `[E-...]` evidence items and the :gray-background[**Export Governance (.json)**] button. Click a `[E-...]` marker to see the excerpt and source supporting it. The `Classification criteria` button explains the states.

### The three epistemic states

| Badge | What it means |
| --- | --- |
| :green[**OBSERVED**] | Fact anchored to a valid `[E-...]` marker and cleared by numerical/code verification and semantic entailment (NLI). |
| :blue[**DERIVED**] | Value calculated by code from observed records: `To - From` thickness, CIM centroid, radius counts. |
| :orange[**INFERRED**] | Model interpretation or hypothesis without a direct factual link to evidence. |

> **Do not skip this step.** A `HOLD` badge is not a screen error: it is a warning to check the source or rephrase the question with more context, area or commodity.

---

## Step 6 — Generate the technical report

After any answer on the **Query** page, expand :gray-background[**Export Technical Report**]. You can download:

- **Word (.docx)** — institutional report with header, analysis, ABNT NBR 6023 references and a traceability hash;
- **Markdown (.md)** — the same structure in lightweight text.

The analytical profile used for the answer is preserved in the report. The export is generated on demand and does not query the answer again.

---

## Guide by page

### Dossier — one target, ten steps

![Area Dossier page and sidebar Document Base in English](images/en/02_sidebar_fontes_docs.png)

1. Open :blue-background[**Dossier**] at the top.
2. Choose the input type: :yellow-background[**Coordinate**] or :yellow-background[**IMW/CIM sheet**].
3. For a coordinate, fill in :yellow-background[**Latitude**], :yellow-background[**Longitude**] and :yellow-background[**Radius (km)**]. The :yellow-background[**Municipality (optional)**] and :yellow-background[**State**] refine complementary filters. For an IMW/CIM sheet, enter its code (e.g. `SA.20-Z-D-III`).
4. Click **Generate dossier** and follow the **Plan · 10 steps** panel.
5. Read the **6 sections** and check the gaps: a step without an input appears as `nao_executado` with its reason, never as zero records.
6. Download the package as **Markdown (.md)**, **GeoJSON (.geojson)** and **JSONL (.jsonl)**.

The operational ceiling is one `1:250,000` sheet. To scan the ten steps — from geodetic/CIM resolution to synthesis and the gap inventory — look at the numbered list to the right of the form.

### Map — from text to GIS

![Map page displaying IMW/CIM sheet polygon, per-source markers, and GIS exports in English](images/en/05_mapa_espacial.png)

- **Accepted formats:** decimal degrees (`-3.1190, -60.0217`), DMS (`03°07'08"S 60°01'18"W`) and IMW/CIM codes from `1:1,000,000` down to `1:25,000` (`SA.20`, `SA.20-Z-D`, `SA.20-Z-D-III`).
- **CIM package:** the page calculates the sheet hierarchy, centroid and bounds and lets you store or query offline spatial packages in local SQLite.
- **Export:** filter layers on the map, inspect the tabular preview and download **CSV (QGIS)**, **XLSX** or **GeoJSON (QGIS)**. Every file is sanitised against formulas.

### Data — tables, figures and boreholes

![Data page with Tables & Export, multimodal Visual Reading, and From-To Borehole logging in English](images/en/06_dados_sondagem_export.png)

The **Data** page has two sub-tabs: **Tables** and **Drilling**.

1. In **Tables**, open `Extraction & Data Exploration` to inspect tables extracted from PDFs, Markdown and answers. Filter by text or numeric range and download as **CSV (QGIS)**, **Excel CSV (PT-BR)** or **XLSX**.
2. Open `Figures and tables (visual reading)` to run, on demand, the `qwen3-vl:4b` model on pages with complex figures or tables. Page triage is automatic; results are cached and cross-checked against OCR. When confidence is low, lexical overlap is below `0.5` or columns are misaligned, the item receives the :orange[**review**] badge.
3. In **Drilling**, paste a CSV/TSV grid of **From–To** intervals (metres or centimetres) and click **Analyze grid**. The validator converts `cm -> m`, calculates thicknesses and separates **Valid intervals**, **Invalid rows**, **Overlaps** and **Gaps** per borehole. Download as **Sanitised CSV** or **Sanitised XLSX**.

---

## The fields, one by one

| Field | Where it is | What it does |
| --- | --- | --- |
| :blue-background[**Query**] | Top | Multi-source technical chat, the starting point. |
| :blue-background[**Dossier**] | Top | Deterministic 10-step compilation of one target. |
| :blue-background[**Map**] | Top | Spatial features, CIM sheets and GIS export. |
| :blue-background[**Data**] | Top | Tables, visual reading and borehole validation. |
| :orange-background[**Extraction & Data Exploration**] | Data > Tables | Insert and explore session-extracted tables. |
| :orange-background[**Library**] | Sidebar | Upload `.pdf`, `.md` or `.txt` to the local base. |
| :orange-background[**Adjust · N sources**] | Footer | Turn each connector on/off and choose international regions. |
| :violet-background[**Analysis mode**] | Footer | Geoscientific profile guiding the system prompt. |
| :violet-background[**Workflow**] | Footer | Task purpose: direct, screening, hydro, drilling. |
| :yellow-background[**Type your question...**] | Footer | Question entry box. |
| :yellow-background[**Persistence**] | Settings | Shows the data path and its source, for example `source: ASSISTENTE_DATA_DIR`. |
| :gray-background[**Active sources**] | Top card | How many sources are currently enabled. |
| :gray-background[**CIM targets / sheets**] | Top card | How many spatial targets were detected in the session. |
| :gray-background[**Epistemic governance**] | Top card | Proportion of `OBSERVED` and `INFERRED` in the last answer. |
| :gray-background[**Traceability & Governance**] | Right column | `[E-...]` evidence, proportions and governance export. |
| :gray-background[**Export Technical Report**] | Below the answer | Generates the report as `.docx` or `.md`. |
| :orange-background[**review**] | Visual reading | Warning badge from visual extraction; check it against OCR. |

---

## Pocket guide: common problems

| Symptom | What to do |
| --- | --- |
| `Ollama offline` in the footer | Open Ollama and confirm it is running. Use the installer's **Manage Local Model** shortcut or `setup_llm.py` if the model is not registered. |
| Answer marked :orange[**HOLD**] | Read the objective reason, click the `[E-...]` markers and check the sources. Rephrase with more area, commodity or context and try again. |
| My PDFs are not in the answer | Upload them in the `Library` and check that **Local base (PDF/MD/TXT)** is enabled in `Adjust`. |
| The answer is too long | Switch the `Workflow` to **Direct Query** and choose a more focused preset (`Mineral` or `Hydro`). |
| Item marked :orange[**review**] | Visual reading diverges from OCR or has low confidence: open the original PDF page and check the table or figure. |
| I want to work offline | In `Adjust`, turn off external sources and leave only `Local base`. The mode becomes `LOCAL_ONLY`. |
| The map is empty | The query has not produced coordinates or an IMW/CIM sheet yet. Use the **Dossier** or enter a coordinate in the question. |
| The model still uses memory | Use **Shut down server / Exit** in Settings. Ollama unloads the model with `keep_alive=0`. |

---

## Privacy, history and shutdown

- **Your data stays on your machine.** Sessions, evidence and CIM packages live in `data/nexusgeoia.db` (SQLite WAL). Private documents are not sent to external providers; public connectors run only when they are enabled.
- **History:** the `Conversation History` block in the sidebar stores sessions in SQLite. You can reopen a conversation, rename a title or use **Delete All History** (with confirmation). **New conversation** clears the current screen but keeps the indexed collection.
- **Clean shutdown:** using **Shut down server / Exit**, `encerrar.bat` or closing the launcher unloads the loaded Ollama model (`keep_alive=0`) to free VRAM/RAM. The `ollama.exe` service may remain active for other uses.

## Next step

Ask a short question with the `Mineral` preset, the **General Geosciences (Default)** mode and the **Direct Query** workflow. Then open the `Dossier` tab and try the same target with a coordinate and radius. For technical detail, see the [Technical Methodology](METHODOLOGY.md) and the [Scientific References](REFERENCES.md). To start again by another route, this guide is always on the `Guide` button in the sidebar.
