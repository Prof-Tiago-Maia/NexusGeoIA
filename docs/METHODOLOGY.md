# Technical and Epistemic Methodology — NexusGeo IA v1.0.0

**English** | [Português (PT-BR)](METODOLOGIA.md)

## 1. Local-First Architecture and Persistence
NexusGeo IA uses local **SQLite WAL** persistence (`data/nexusgeoia.db`) with `foreign_keys=ON`, `busy_timeout=30000`, and `PRAGMA secure_delete=ON` on deletion operations. Physical compaction (`VACUUM`) is decoupled from the synchronous UI path and controlled by `NEXUSGEO_COMPACTAR_AUTO` (default `0`).

## 2. Epistemic Contract and Governance (`core/governance.py`)
Every response undergoes epistemic validation:
- **`OBSERVED`**: requires a valid `evidence_id` present in the query catalog (`core/evidence_catalog.py`). Without a valid link, the claim is downgraded to `INFERRED` and the verdict becomes `HOLD`.
- **`INFERRED`**: represents technical interpretation without direct evidence; invalid links are stripped.
- **Verdicts**: `FAIL` (highest precedence), `HOLD` (held for review, including `governanca_indisponivel` and `governanca_parcial` on truncation), and `PASS`.
- **Second-pass automatic triage**: controlled by `NEXUSGEO_GOVERNANCA_ATIVA` (default `1`), `NEXUSGEO_GOVERNANCA_TIMEOUT_S` (default `45`, minimum `5`), `NEXUSGEO_GOVERNANCA_MAX_EVIDENCIAS` (default `120`), and `NEXUSGEO_GOVERNANCA_MAX_CARACTERES` (default `12000`).

## 3. Document Processing, OCR, and RAG
- **Adaptive OCR (`services/document_parser.py`)**: supports sheets up to `5000 pt` (A0/A1) with a `70 MP` ceiling and dynamic DPI scaling between `120` and `200 DPI`.
- **RAG Index (`services/rag_service.py`)**: in-memory LRU cache (`MAXIMO_CACHE_INDICE = 3`) keyed by `(path, mtime_ns, size)` protected by `threading.Lock`.

## 4. Spatial Resolution and From–To Borehole Logging
- **Coordinates and CIM Sheets (`adapters/spatial_cim.py`)**: normalization in decimal degrees/DMS (WGS 84 / SIRGAS 2000) and International Map of the World sheet hierarchy.
- **From–To Logging (`services/sondagem.py`)**: interval validation, overlap/gap detection, and sanitized export against formula injection (`services/exportacao_segura.py`).
