# NexusGeo IA — v1.0.1

**Estação de trabalho desktop local-first para integração de bases geocientíficas públicas, RAG documental híbrido e síntese auditável com modelos locais.**

**Português (PT-BR)** | [English](README.en.md) · [Manual do Usuário (PT-BR)](docs/MANUAL_USUARIO.md) | [User Guide (EN)](docs/USER_GUIDE.md)

![Versão](https://img.shields.io/badge/vers%C3%A3o-v1.0.1-blue) ![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green) ![Python](https://img.shields.io/badge/Python-3.13%20%7C%203.14-3776AB?logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/interface-Streamlit-FF4B4B?logo=streamlit&logoColor=white) ![SQLite](https://img.shields.io/badge/persist%C3%AAncia-SQLite_WAL-003B57?logo=sqlite&logoColor=white) ![Ollama](https://img.shields.io/badge/IA_local-Ollama-000000) [![Hugging Face GGUF](https://img.shields.io/badge/Hugging_Face-nexusgeo--qwen3--4b--v2--GGUF-FFD21E?logo=huggingface&logoColor=000)](https://huggingface.co/tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF)

![NexusGeo IA — Estação de Trabalho GIS Dark Mode (PT-BR)](docs/images/pt-br/01_workstation_home.png)

O **NexusGeo IA v1.0.1** resolve a fragmentação entre catálogos geocientíficos governamentais, literatura científica e acervos técnicos privados (relatórios, notas explicativas, boletins de sondagem e pranchas cartográficas) sob arquitetura **local-first**. Voltado a geólogos, hidrogeólogos, engenheiros de minas e pesquisadores, o sistema executa coleta determinística em bases nacionais (SGB/RIGeo, GeoSGB, WFS 2.0 litoestratigráfico, SIAGAS/RIMAS, INDE/GEOSSIT, ANM/SIGMINE, ANA/HidroWeb) e internacionais (Macrostrat, OpenAlex e 10 serviços geológicos nacionais), indexa documentos locais via busca híbrida RRF (`bge-m3` + OCR CPU + visão local `qwen3-vl:4b`), compila dossiês espaciais em 10 etapas e audita cada resposta por governança epistêmica determinística (`OBSERVED` / `DERIVED` / `INFERRED` e vereditos `PASS` / `HOLD` / `FAIL`), com persistência SQLite WAL e zero envio de documentos privados a provedores externos.

---

## Arquitetura e Fluxo de Dados

A plataforma separa estritamente a **recuperação determinística de dados primários** (`core/pipeline.py`, `services/`, `adapters/`) da **síntese interpretativa local** (`Ollama`), submetendo toda saída a dupla verificação pós-síntese antes de exibir ou exportar pareceres.

```mermaid
flowchart TD
    UI["Interface Streamlit Multipágina (Consulta | Dossiê | Mapa | Dados)"] --> RT["Roteamento e Filtros Determinísticos (smart_router / source_router)"]
    RT --> PL["Pipeline Paralelo com Prazo Global (core/pipeline.py)"]

    PL --> PUB["11 Conectores Públicos + WFS 2.0 Litoestratigráfico SGB"]
    PL --> RAG["RAG Híbrido RRF (Lexical + Bigramas + BGE-M3 + RapidOCR)"]
    PL --> VIS["Visão Multimodal Sob Demanda (qwen3-vl:4b + Auditoria OCR)"]
    PL --> CIM["Articulação Espacial CIM 1:1M a 1:25k e Sondagem De-Até"]

    PUB --> CAT["Catálogo Determinístico de Evidências [E-...] <= 8.000 tokens"]
    RAG --> CAT
    VIS --> CAT
    CIM --> CAT

    CAT --> LLM["Síntese Local Ollama think=False (qwen3:4b padrão | v2-q4 selecionável)"]
    LLM --> GOV["Governança Epistêmica (OBSERVED / DERIVED / INFERRED)"]
    GOV --> VF["Verificador Factual Determinístico + Verificador NLI Local"]
    VF --> DB["Persistência Transacional SQLite WAL (data/nexusgeoia.db)"]
    VF --> EXP["Exportação Sanitizada (.docx | .md | .csv | .xlsx | .geojson | .jsonl)"]
```

### Capacidades Operacionais por Página (`st.navigation`)

- **Consulta (`/`)**: chat técnico multi-fonte com catálogo de evidências `[E-...]`, 8 perfis analíticos, 4 fluxos de trabalho, painel lateral *Rastreabilidade & Governança* e emissão de pareceres `.docx` (referências ABNT NBR 6023) e `.md`.
- **Dossiê (`/dossie`)**: compilação determinística em **10 etapas** por coordenada + raio ou código de folha CIM (teto `1:250.000`), cruzando litoestratigrafia WFS 2.0, GeoSGB, ANM, ANA, SIAGAS, RIGeo e documentos locais, com seção de lacunas gerada por código e exportação `.md`, `.geojson` e `.jsonl`.
- **Mapa (`/mapa`)**: visualização `pydeck` em tema escuro com polígonos de folhas CIM e unidades litoestratigráficas, marcadores por camada/fonte, pacote espacial offline em SQLite e download vetorial/tabular sanitizado para QGIS e Excel.
- **Dados (`/dados`)**: upload e indexação RAG local (`.pdf`, `.md`, `.txt`), extração e filtragem estatística de tabelas, leitura visual de figuras e tabelas escaneadas com `qwen3-vl:4b` (com selo de auditoria `revisar`) e validação de intervalos de sondagem **De–Até** (conversão `cm -> m`, espessura, sobreposições e lacunas).

---

## Fontes de Dados, Modelos e Fundamentação Científica

| Domínio / Papel | Fonte, Biblioteca ou Modelo | Escopo Técnico e Referência Primária |
| --- | --- | --- |
| **Literatura Geocientífica (BR)** | [SGB / RIGeo](https://rigeo.sgb.gov.br/) | Relatórios técnicos, cartas geológicas, notas explicativas e teses (Serviço Geológico do Brasil). |
| **Cartografia e Recursos Minerais (BR)** | [GeoSGB & WFS 2.0 SGB](https://geoservicos.sgb.gov.br/geoserver/ows) | Camadas oficiais `geosgb:litoestratigrafia_1m` a `_25k` e `ocorrencias_recursos_minerais` (OGC WFS 2.0 / ISO 19142). |
| **Regulação Minerária (BR)** | [ANM / SIGMINE](https://geo.anm.gov.br/) | Processos minerários ativos, fases, substâncias, titulares e áreas em hectares (Agência Nacional de Mineração). |
| **Águas Subterrâneas e Superficiais (BR)** | [SIAGAS/RIMAS](https://siagasweb.sgb.gov.br/) · [ANA/HidroWeb](https://www.snirh.gov.br/hidroweb/) | Poços tubulares e aquíferos (SGB) e inventário hidrometeorológico nacional com cache local (SNIRH/ANA). |
| **Geoconservação (BR)** | [INDE / GEOSSIT](https://www.sgb.gov.br/geossit/) | Cadastro nacional de geossítios e sítios da geodiversidade (SGB/INDE). |
| **Estratigrafia Global** | [Macrostrat](https://macrostrat.org/) | Unidades litoestratigráficas e idades geocronológicas globais (Peters et al., 2018). |
| **Bibliometria Científica** | [OpenAlex](https://openalex.org/) | Catálogo aberto global de artigos revisados por pares, autoria e DOIs (Priem et al., 2022). |
| **Serviços Geológicos Internacionais** | 10 provedores públicos | OneGeology, USGS ScienceBase, NRCan/GSC, EGDI, Geoscience Australia/GSQ, GSJ/AIST, GeoNet NZ, CGS/DE Africa, NGD (SGS) e GSI/Bhukosh. |
| **Síntese e Verificação NLI Local** | `Qwen/Qwen3-4B` · [nexusgeo-qwen3-4b-v2-GGUF](https://huggingface.co/tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF) | `qwen3:4b` (padrão até a v3) e SLM QLoRA GGUF `Q4_K_M` selecionável (Qwen Team, 2025; Dettmers et al., 2023). |
| **RAG Híbrido, OCR e Visão** | `BAAI/bge-m3` · `RapidOCR` · `qwen3-vl:4b` | Fusão RRF de 3 sinais (Cormack et al., 2009; Chen et al., 2024), OCR adaptativo até A0/A1 em CPU e VLM local sob demanda. |
| **Geodésia e Normas Técnicas** | `WGS 84` (`EPSG:4326`) / `SIRGAS 2000` · `ABNT NBR 6023` | Articulação sistemática de folhas CIM/IBGE (`1:1.000.000` a `1:25.000`) e padronização bibliográfica de pareceres. |

> [!IMPORTANT]
> **Supressão automática fora do Brasil:** quando a consulta informa coordenadas fora do território brasileiro sem mencionar o Brasil ou órgãos nacionais, o orquestrador suprime automaticamente os conectores exclusivamente domésticos e direciona a coleta para Macrostrat, Serviços Geológicos Internacionais, OpenAlex e RAG local.

### Status de Avaliação Comportamental do Motor Local (`finetuning/`)

> [!WARNING]
> O benchmark em `finetuning/` avalia **aderência comportamental** (roteamento de workflow/intenção, extração De–Até e conformidade de esquema JSON de governança) em conjunto sintético determinístico (`split=teste`, 50 casos / 25 pares PT-BR/EN, `seed=42`, template Jinja corrigido e `think=false`), e **não** mede acurácia geológica factual em campo.

| Sistema Avaliado (F1 — `2026-12-12`) | Acurácia Global | Esquema JSON | Governança (14) | Sondagem (18) | Workflow (18) | Papel na `v1.0.1` |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| **`qwen3:4b` (base)** | **56,00%** (28/50) | 96,00% | 4/14 | **12/18** | 12/18 | **Padrão do sistema até a v3** |
| `nexusgeo-qwen3-4b-v2-q4` (`Q4_K_M`) | 52,00% (26/50) | **98,00%** | 4/14 | 8/18 | **14/18** | Instalado e selecionável no modal |
| `nexusgeo-qwen3-4b-v2-f16` | 52,00% (26/50) | 92,00% | 4/14 | 10/18 | 12/18 | Controle experimental (sem efeito de quantização) |
| Oráculo determinístico (`core/` + `services/`) | 100,00% (50/50) | 100,00% | 14/14 | 18/18 | 18/18 | Gabarito calculado pelos módulos reais |

O valor histórico de `62,00%` (registrado em `2026-11-25` com template de chat anterior) não se reproduz sob decodificação padronizada; a alegação de `+4 p.p.` foi formalmente retirada e todos os relatórios permanecem auditáveis em `finetuning/relatorios/`.

---

## Instalação e Execução (Quickstart)

### Requisitos de Hardware e Modos de Operação

| Componente | Mínimo Operacional (CPU / Notebook) | Recomendado (GPU Dedicada + Visão) | Comportamento Offline vs. Online |
| --- | --- | --- | --- |
| **Sistema Operacional** | Windows 10 / 11 x64 | Windows 11 x64 | **Online:** consulta as 11 fontes públicas + RAG local + cache SQLite. |
| **Memória RAM** | 16 GB | 32 GB | **Offline (`LOCAL_ONLY`):** opera 100% sem rede usando Ollama local, RAG (`bge-m3` + RapidOCR), visão (`qwen3-vl:4b`), sondagem De–Até e pacotes CIM previamente salvos no SQLite. |
| **GPU / VRAM** | CPU AVX2 (sem GPU dedicada) | GPU NVIDIA >= 6 GB VRAM | |
| **Espaço em Disco** | 8 GB livres (app + modelo 4B Q4) | 16 GB livres (+ `bge-m3` e `qwen3-vl:4b`) | |

### Perfil 1 — Usuário Final (Pacote Portátil ou Instalador Windows)

1. Instale o [Ollama para Windows](https://ollama.com/download/windows).
2. Baixe `NexusGeoIA_v1.0.1_Portatil.zip` (ou `NexusGeoIA_v1.0.1_Setup.exe`) nos [GitHub Releases](https://github.com/Prof-Tiago-Maia/NexusGeoIA/releases).
3. Extraia o `.zip` em caminho curto (ex.: `C:\NexusGeoIA\`, preservando a pasta `_internal\` ao lado de `NexusGeoIA.exe`) e execute:

```bat
iniciar.bat
```

Na primeira abertura, o assistente provisiona automaticamente o motor local no Ollama e inicia a interface local. No instalador, os dados de usuário ficam em `%LOCALAPPDATA%\NexusGeoIA`; no pacote portátil, na própria pasta extraída (`ASSISTENTE_DATA_DIR`).

### Perfil 2 — Pesquisador / Desenvolvedor (Código-Fonte, Python 3.13 / 3.14)

```powershell
git clone https://github.com/Prof-Tiago-Maia/NexusGeoIA.git
cd NexusGeoIA

python -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Provisiona o modelo local no Ollama (opcional: pull de bge-m3 e qwen3-vl:4b)
.\.venv\Scripts\python.exe setup_llm.py
ollama pull bge-m3
ollama pull qwen3-vl:4b

# Inicia a estação de trabalho em http://localhost:8501
.\.venv\Scripts\python.exe -m streamlit run app.py
```

> **Modelo padrão (2026-12-18):** `qwen3:4b` é o padrão até a v3. O `setup_llm.py` registra o fine-tuned `nexusgeo-qwen3-4b-v2-q4` como opção instalada e selecionável, mas não o promove: preserva o `modelo_padrao` já gravado em `config_local.json` e, quando o campo não existe, grava `qwen3:4b`. Sem `modelo_padrao` explícito, a prioridade dos modelos instalados (`qwen3:4b` primeiro) vence o último `modelo_ollama` registrado.

### Verificação de Qualidade e Empacotamento Reproduzível

```powershell
# Suíte completa offline (1047 testes selecionados; 1051 coletados, 4 e2e desselecionados; sem rede, sem Ollama, guarda DB_INTOCADO=True)
.\.venv\Scripts\python.exe -m pytest -q

# Lint estático e auditoria de imports/compilação
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe packaging\auditoria_estatica.py
.\.venv\Scripts\python.exe packaging\verificar_documentacao.py

# Build portátil Windows (--onedir + smoke test headless obrigatório --self-test)
powershell -ExecutionPolicy Bypass -File .\packaging\build_portatil.ps1
```

---

## Estrutura do Repositório

```text
NexusGeoIA/
├── app.py                        # Entrada Streamlit, navegação superior e estado global
├── app_pages/                    # Páginas registradas em st.navigation (consulta, dossie, mapa, dados)
├── config.py                     # Fonte única de versão (v1.0.1), diretórios e parâmetros Ollama
├── launcher_desktop.py           # Bootloader desktop --onedir e autodiagnóstico headless (--self-test)
├── setup_llm.py                  # Provisionamento e fallback do modelo local no Ollama
├── core/                         # Orquestração, roteamento, dossiê e governança epistêmica
│   ├── assistant.py              # Orquestrador de consulta, contexto e supressão geográfica
│   ├── pipeline.py               # Registro FONTES (11 conectores) e execução paralela desacoplada
│   ├── dossie_service.py         # Dossiê de área determinístico em 10 etapas (.md/.geojson/.jsonl)
│   ├── evidence_catalog.py       # Catálogo determinístico [E-...] limitado a 8.000 tokens
│   ├── governance.py             # Contrato OBSERVED / DERIVED / INFERRED e vereditos PASS/HOLD/FAIL
│   ├── content_verifier.py       # Verificador factual determinístico (números, unidades, CIM, códigos)
│   ├── nli_verifier.py           # Verificador local de implicação semântica (contradicao_semantica)
│   └── analytical_profiles.py    # 8 perfis analíticos geocientíficos
├── services/                     # Conectores externos, RAG híbrido, visão, geodésia e SQLite WAL
│   ├── external_api_service.py   # RIGeo, GeoSGB, ANM, ANA, SIAGAS, GEOSSIT, Macrostrat, OpenAlex e 10 SGs
│   ├── mapa_geologico_service.py # Conector OGC WFS 2.0 litoestratigráfico do SGB (1:1M a 1:25k)
│   ├── rag_service.py            # Busca híbrida bilíngue RRF (lexical + bigramas + bge-m3)
│   ├── reranker_service.py       # Reranker ONNX opcional (pós-v1.0.1 / main; desligado por padrão)
│   ├── generation_optim.py       # Cache de síntese, orçamento adaptativo e triagem (pós-v1.0.1 / main)
│   ├── document_parser.py        # Extração PDF/MD/TXT e RapidOCR adaptativo até pranchas A0/A1
│   ├── vision_service.py         # Extração visual sob demanda de figuras e tabelas (qwen3-vl:4b)
│   ├── sondagem.py               # Parser e validador determinístico de furos De–Até
│   ├── exportacao_segura.py      # Sanitização contra formula injection em CSV, XLSX e GeoJSON
│   ├── report_generator.py       # Emissão de pareceres técnicos (.docx ABNT NBR 6023 e .md)
│   ├── db_service.py             # Conexão SQLite WAL, schema, linhagem e cache espacial CIM
│   └── history_db.py             # Histórico transacional de sessões (migração v1 -> v2)
├── adapters/
│   └── spatial_cim.py            # Normalização WGS 84 / SIRGAS 2000 e hierarquia de folhas CIM
├── ui/                           # Camada exclusiva de apresentação Streamlit (GIS Dark Mode D4)
│   ├── pages/                    # Shell multipágina (shell.py) e interface do Dossiê (dossie.py)
│   ├── visao_documentos.py       # Painel de leitura visual multimodal e selo revisar
│   ├── sidebar.py                # Histórico, modal offline Guia & Tutorial (Base64) e Motor
│   └── governanca.py             # Renderização de selos epistêmicos e exportação JSON de auditoria
├── utils/
│   └── i18n.py                   # Internacionalização integral PT-BR / EN
├── finetuning/                   # Dataset comportamental v2, QLoRA, Modelfiles e relatórios F1
├── packaging/                    # PyInstaller (--onedir), Inno Setup, auditoria estática e smoke tests
├── auditoria/                    # Decisões Hugging Face, benchmarks offline e relatórios de auditoria
├── docs/                         # Manuais ilustrados, metodologia técnica e referências científicas
└── tests/                        # Suíte offline com 1047 testes selecionados e guarda SHA-256 (DB_INTOCADO=True)
```

### Variáveis de Ambiente de Operação e Auditoria

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `OLLAMA_MODEL` | `qwen3:4b` | Modelo padrão de síntese até a v3 (`nexusgeo-qwen3-4b-v2-q4` selecionável). |
| `OLLAMA_NUM_CTX` / `OLLAMA_NUM_PREDICT` | `32000` / `4096` | Janela de contexto e teto de tokens na síntese principal (`think=False`). |
| `NEXUSGEO_EMBEDDINGS_MODELO` | `bge-m3` | Modelo local de embeddings utilizado no terceiro sinal do RAG híbrido RRF. |
| `NEXUSGEO_VISAO` / `NEXUSGEO_VISAO_MODELO` | `1` / `qwen3-vl:4b` | Habilita (`1`) ou desliga (`0`) a leitura visual sob demanda de tabelas e figuras. |
| `NEXUSGEO_NLI` / `NEXUSGEO_NLI_MAX` | `1` / *(limite por turno)* | Habilita o verificador local de implicação semântica sobre afirmações `OBSERVED`. |
| `NEXUSGEO_GOVERNANCA_ATIVA` | `1` | Controla a triagem epistêmica automática (`NEXUSGEO_GOVERNANCA_TIMEOUT_S=45`). |
| `NEXUSGEO_GOVERNANCA_MAX_EVIDENCIAS` | `120` | Limite de evidências avaliadas na triagem (`NEXUSGEO_GOVERNANCA_MAX_CARACTERES=12000`). |
| `NEXUSGEO_DOCS_COTA_BYTES` | `524288000` | Cota total de armazenamento da base documental local (`500 MiB`). |
| `NEXUSGEO_COMPACTAR_AUTO` | `0` | Executa `VACUUM` assíncrono no SQLite após exclusão de sessões quando `1`. |
| `NEXUSGEO_CACHE_SINTESE` / `NEXUSGEO_CACHE_SINTESE_TTL_S` / `NEXUSGEO_CACHE_SINTESE_MAX` | `1` / `1800` / `64` | *(pós-v1.0.1 / `main`)* Cache em memória da síntese (LRU/TTL); `0` desliga. |
| `NEXUSGEO_ORCAMENTO_ADAPTATIVO` / `NEXUSGEO_NUM_PREDICT_CURTO` | `1` / `1536` | *(pós-v1.0.1 / `main`)* Reduz `num_predict` em respostas factuais curtas sem evidências; sínteses mantêm `4096`. |
| `NEXUSGEO_MODELO_TRIAGEM` | *(vazio)* | *(pós-v1.0.1 / `main`)* Modelo opcional apenas para classificação de intenção (ex.: modelo menor); vazio usa o modelo da consulta. |
| `NEXUSGEO_RERANKER` / `NEXUSGEO_RERANKER_MODELO` / `NEXUSGEO_RERANKER_TOKENIZADOR` / `NEXUSGEO_RERANKER_SHA256` | `0` / *(cache local)* / *(ao lado)* / *(obrigatório se ativo)* | *(pós-v1.0.1 / `main`)* Reranker ONNX opcional (GeoReranker) no top-N do RRF; fora do bundle, hash obrigatório e fallback ao RRF. Qualidade aprovada no portão, mas latência em passagens longas acima da meta; flag continua desligada por padrão. |
| `NEXUSGEO_RERANKER_TOP_N` | `20` | *(pós-v1.0.1 / `main`)* Quantidade de candidatos reordenados quando o reranker está ativo. |

---

## Como Citar

Metadados estruturados disponíveis em [CITATION.cff](CITATION.cff) (compatível com o botão *Cite this repository* do GitHub):

```bibtex
@software{maia_nexusgeo_ia_2026,
  author  = {Arruda Maia, Tiago Felipe},
  title   = {NexusGeo IA: Plataforma Local-First de Dados Geocientíficos e IA Local com Governança Epistêmica},
  version = {1.0.1},
  year    = {2026},
  url     = {https://github.com/Prof-Tiago-Maia/NexusGeoIA},
  license = {MIT},
  note    = {Projeto pessoal independente}
}
```

### Índice Completo de Documentação

- **Guias Operacionais Ilustrados:** [Manual do Usuário (PT-BR)](docs/MANUAL_USUARIO.md) · [User Guide (EN)](docs/USER_GUIDE.md)
- **Fundamentação Metodológica e Epistêmica:** [Metodologia Técnica (PT-BR)](docs/METODOLOGIA.md) · [Technical Methodology (EN)](docs/METHODOLOGY.md)
- **Protocolo de Pesquisa e Mitigação de Viés:** [Protocolo de Pesquisa (PT-BR)](PROTOCOLO_PESQUISA.md) · [Research Protocol (EN)](PROTOCOLO_PESQUISA.en.md)
- **Bibliografia e Fontes Integradas:** [Referências Científicas (PT-BR)](docs/REFERENCIAS.md) · [Scientific References (EN)](docs/REFERENCES.md)
- **Avaliação Comportamental e Pesos GGUF:** [Pacote de Fine-Tuning](finetuning/README.md) · [Model Card Hugging Face](finetuning/huggingface/README.md)
- **Histórico, Releases e Governança:** [Changelog](CHANGELOG.md) · [Notas Históricas v1.0.0](docs/RELEASE_v1.0.0.md) · [Citação (CITATION.cff)](CITATION.cff) · [Contribuição](CONTRIBUTING.md) · [Segurança](SECURITY.md) · [Código de Conduta](CODE_OF_CONDUCT.md)
- **Decisões e Benchmarks (2026-12-15):** [Decisões Hugging Face](auditoria/DECISOES_HUGGINGFACE.md) · [Trilha A GeoRAG-QA](auditoria/relatorios/georag_trilha_a_2026-12-15.md) · [Portão do GeoReranker](auditoria/relatorios/reranker_gate_2026-12-15.md) · [Spike do GeoReranker](auditoria/relatorios/reranker_spike_2026-12-15.md) · [Otimização de geração](auditoria/relatorios/geracao_otimizacao_2026-12-15.md)

---

## Licença e Créditos

- **Código-fonte:** distribuído sob a licença **MIT** ([LICENSE](LICENSE)) — `Copyright (c) 2026 Tiago Felipe Arruda Maia`.
- **Pesos do modelo fine-tuned (`nexusgeo-qwen3-4b-v2-GGUF`):** publicados sob **Apache-2.0**, em conformidade com o modelo base `Qwen/Qwen3-4B`.
- **Vínculo institucional:** **projeto pessoal e independente**, desenvolvido por Tiago Felipe Arruda Maia sem vínculo ou endosso institucional dos órgãos públicos cujas APIs abertas são consultadas (SGB/CPRM, ANM, ANA, INDE, USGS e demais serviços geológicos). As sínteses geradas constituem apoio técnico auditável e não substituem levantamento de campo, revisão por pares ou responsabilidade técnica profissional.
