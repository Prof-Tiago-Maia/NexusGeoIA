# Metodologia Técnica e Epistêmica — NexusGeo IA v1.0.0

[English](METHODOLOGY.md) | **Português (PT-BR)**

## 1. Arquitetura Local-First e Persistência
O NexusGeo IA opera com persistência local em **SQLite WAL** (`data/nexusgeoia.db`), com `foreign_keys=ON`, `busy_timeout=30000` e `PRAGMA secure_delete=ON` nas operações de exclusão. A compactação física (`VACUUM`) é desacoplada do caminho síncrono da interface e controlada por `NEXUSGEO_COMPACTAR_AUTO` (padrão `0`).

## 2. Contrato Epistêmico e Governança (`core/governance.py`)
Toda resposta passa por validação epistêmica:
- **`OBSERVED`**: exige `evidence_id` válido presente no catálogo da consulta (`core/evidence_catalog.py`). Sem vínculo válido, a afirmação é rebaixada para `INFERRED` e o veredito passa para `HOLD`.
- **`INFERRED`**: representa interpretação técnica sem evidência direta; vínculos inválidos são removidos.
- **Vereditos**: `FAIL` (precedência máxima), `HOLD` (retenção para revisão, incluindo `governanca_indisponivel` e `governanca_parcial` quando há truncamento) e `PASS`.
- **Triagem automática em segunda chamada**: controlada por `NEXUSGEO_GOVERNANCA_ATIVA` (padrão `1`), `NEXUSGEO_GOVERNANCA_TIMEOUT_S` (padrão `45`, mínimo `5`), `NEXUSGEO_GOVERNANCA_MAX_EVIDENCIAS` (padrão `120`) e `NEXUSGEO_GOVERNANCA_MAX_CARACTERES` (padrão `12000`).

## 3. Processamento Documental, OCR e RAG
- **OCR adaptativo (`services/document_parser.py`)**: suporta pranchas até `5000 pt` (A0/A1) com teto de `70 MP` e cálculo dinâmico de DPI entre `120` e `200 DPI`.
- **Índice RAG (`services/rag_service.py`)**: cache LRU em memória (`MAXIMO_CACHE_INDICE = 3`) indexado por `(caminho, mtime_ns, tamanho)` protegido por `threading.Lock`.

## 4. Resolução Espacial e Sondagem De–Até
- **Coordenadas e Folhas CIM (`adapters/spatial_cim.py`)**: normalização em graus decimais/GMS (WGS 84 / SIRGAS 2000) e hierarquia de folhas da Carta Internacional do Mundo ao Milionésimo.
- **Sondagem De–Até (`services/sondagem.py`)**: validação de intervalos, detecção de sobreposições/lacunas e exportação sanitizada contra formula injection (`services/exportacao_segura.py`).
