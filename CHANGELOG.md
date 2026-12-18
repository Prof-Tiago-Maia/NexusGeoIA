# Changelog

Todas as mudanças notáveis deste projeto são documentadas neste arquivo.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e o projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado] - 2026-12-15

### Added
- **Benchmark offline GeoRAG-QA (HF-1):** harness isolado em `auditoria/benchmarks/` (conversão, split determinístico, métricas de citações/F1/veredito), baseline local, gerador de predições e relatório da Trilha A com 20 itens do teste usando `qwen3:4b` (citações válidas 1,0; F1 lexical médio 0,1519; HOLD/NLI não avaliados por ausência de contrato de governança nas predições). Dataset externo CC-BY-NC-4.0 mantido em diretório ignorado.
- **Registro de decisões Hugging Face (HF-0):** `auditoria/DECISOES_HUGGINGFACE.md` com licenças, commits, tamanhos e hashes de GeoRAG-QA, GeoGPT-QA/CoT-QA, GeoReranker, GOT-OCR2_0, SwinV2, DeiT e MineralImage5K-98.
- **Reranker ONNX opcional (HF-2):** `services/reranker_service.py` com verificação SHA-256, fallback ao RRF, flag desligada por padrão e integração opcional no RAG; scripts de exportação/medição e relatórios de spike e portão de qualidade. Qualidade aprovada no conjunto interno PT/EN (nDCG@10 +0,0473; Recall@5 +0,0416), mas custo em passagens longas acima da meta (latência média 4.346 ms no GeoRAG-QA e 2.278 ms no interno); flag continua desligada.
- **Otimizações de geração (Etapa 5):** `services/generation_optim.py` com cache de síntese em memória (LRU/TTL), orçamento adaptativo de `num_predict` para respostas factuais curtas, compactação de prompt para fontes sem registros e suporte a `NEXUSGEO_MODELO_TRIAGEM`.
- **Triagem automática de páginas (F7):** `services/vision_service.py` ignora páginas só de texto e ruído decorativo, mantendo imagens grandes, desenhos vetoriais relevantes e agrupamentos de formas.
- **Verificador de documentação:** `packaging/verificar_documentacao.py` e etapa correspondente no CI para links internos, paridade PT-BR/EN, versão e higiene.
- **Documentação e governança:** tradução completa do `PROTOCOLO_PESQUISA.en.md` alinhada ao PT-BR, seção EN de `SECURITY.md` completada, `CONTRIBUTING.md` com o verificador de documentação e `docs/RELEASE_v1.0.0.md` marcado como histórico/superado.

### Changed
- Contagem de testes da documentação reconciliada com a suíte atual (1047 selecionados / 1051 coletados; 4 `e2e` desselecionados).
- READMEs PT/EN, manuais, metodologias, AGENTS e plano de ação atualizados com os módulos e resultados de 2026-12-15.

### Fixed
- **Descarga do modelo no encerramento (2026-12-18):** `llm_service.descarregar_modelos_ollama` consulta `/api/ps` e envia `keep_alive: 0` para os modelos carregados, devolvendo VRAM/RAM ao sair. A chamada foi ligada ao botão Encerrar servidor, ao `--encerrar`, ao `_limpar_servidor` (atexit/Ctrl+C/monitor de inatividade) e ao fechamento por inatividade; coberta por testes.
- **Portátil v1.0.1 (2026-12-18):** `app_pages/` passou a viajar no bundle e em `_internal` como recurso de runtime; sem ela o `st.Page` falhava no executável com `StreamlitPageNotFoundError: consulta.py`. A pasta foi incluída no `.spec`, no manifesto de dados, no build/instalador, no smoke test de artefatos e no autodiagnóstico (`RECURSOS_OBRIGATORIOS`/`verificar_recursos_runtime`), com testes de regressão.
- **Modelo padrão do setup (2026-12-18):** `setup_llm.persistir_modelo` preserva o `modelo_padrao` existente e grava `qwen3:4b` quando o campo ainda não existe; `config.modelo_padrao_do_config` aplica a prioridade dos modelos instalados antes de `modelo_ollama`. Coberto por testes de regressão e auditado pela API do agente e pelo navegador.
- Removido resíduo legado `database/` com `__pycache__`.
- Corrigidos links, versão do changelog e exemplos de `num_predict` na documentação.

## [1.0.1] - 2026-12-14

Release de consolidação científica, governança epistêmica determinística,
verificação factual/NLI, dossiê de área multi-fonte, navegação multipágina e
leitura visual local de figuras e tabelas.

### Added
- **Contrato Epistêmico Determinístico por Marcadores e Estado `DERIVED` (F2)** — citações ancoradas em marcadores `[E-...]` vinculados ao catálogo de evidências (`core/evidence_catalog.py`, teto de `8.000` tokens com rodízio por fonte), adição do estado epistêmico `DERIVED` ao lado de `OBSERVED` e `INFERRED` (`core/governance.py`) e migração retrocompatível `v1 -> v2` em `services/history_db.py`.
- **Pipeline Desacoplado da Interface (F3)** — novo módulo `core/pipeline.py` com registro `FONTES` (11 conectores) e execução assíncrona em paralelo com prazo global e telemetria por fonte (`_telemetria_fontes`), sem dependência de `streamlit` ou `st.session_state`.
- **Verificação Factual, Implicação Semântica (NLI) e Busca Híbrida RRF (F4)** — verificador determinístico de números, unidades, marcadores e topônimos (`core/content_verifier.py`, forçando `HOLD` por `divergencia_factual`), verificador de implicação semântica no LLM local (`core/nli_verifier.py`, forçando `HOLD` por `contradicao_semantica`) e índice RAG híbrido por *Reciprocal Rank Fusion* (RRF) combinando busca lexical, bigramas e embeddings `bge-m3` (`services/rag_service.py`).
- **Litoestratigrafia Oficial SGB via WFS 2.0 (F5)** — conector cartográfico `services/mapa_geologico_service.py` sobre `geoserver/ows` do SGB/CPRM com validação CRS, regras de escala, cache versionado, ocorrências minerais (`geosgb:ocorrencias_recursos_minerais`) e renderização de polígonos geológicos em `pydeck`.
- **Dossiê de Área Multi-Fonte (MVP D0–D4)** — orquestração de 10 etapas reais com recorte espacial por raio (`core/dossie_service.py`, `ui/pages/dossie.py`), integrando unidades geológicas, GeoSGB, ANM/SIGMINE, ANA, SIAGAS, RIGeo e documentos locais, com degradação explícita de lacunas e exportação em `.md`, `.geojson` e `.jsonl`.
- **Dashboard Multipágina e Rodapé Unificado (F6)** — navegação superior via `st.navigation` em `app_pages/` (`Consulta`, `Dossiê`, `Mapa` e `Dados`, orquestrada por `ui/pages/shell.py`), tipografia `Inter.woff2` embutida (`ui/fontes.py`), tema centralizado (`ui/tema.py`), modal de onboarding (`ui/onboarding.py`) e rodapé traduzido PT-BR/EN com presets, seletor de fontes, modo de análise e fluxo de trabalho.
- **Leitura Visual de Figuras e Tabelas com `qwen3-vl:4b` (F7)** — extração multimodal sob demanda por página em `services/vision_service.py` e `ui/visao_documentos.py` (página `Dados`), cache persistente por SHA-256 em `data/cache_visao/`, validação cruzada com OCR (`overlap < 0,5` marca `revisar`) e chave `NEXUSGEO_VISAO=0`.
- **Documentação Científica RSE Bilíngue e Governança de Comunidade** — atualização completa para `v1.0.1` de `README.md`, `README.en.md`, `CITATION.cff`, `PROTOCOLO_PESQUISA.md`, `PROTOCOLO_PESQUISA.en.md`, `docs/METODOLOGIA.md`, `docs/METHODOLOGY.md`, `docs/REFERENCIAS.md`, `docs/REFERENCES.md`, manuais ilustrados (`docs/MANUAL_USUARIO.md` e `docs/USER_GUIDE.md`) com capturas reais da nova interface e adição de `CONTRIBUTING.md`, `SECURITY.md` e `CODE_OF_CONDUCT.md`.
- **Acesso Rápido Offline ao Tutorial e Empacotamento de `docs/`** — botão `:material/menu_book: Guia & Tutorial` / `Guide & Tutorial` na barra lateral com imagens convertidas para Base64 offline e inclusão de `docs/` no manifesto de `packaging/assistente.spec`, `packaging/build_portatil.ps1` e `launcher_desktop.py`.

### Changed
- **Modelo Padrão Canônico Reconciliado (F1)** — após auditoria reproduzível do benchmark comportamental (`split=teste`, 50 casos, `seed=42`, template Jinja corrigido e `think=false`), `qwen3:4b` (`56,00%`) passa a ser o modelo padrão do sistema até a v3, mantendo `nexusgeo-qwen3-4b-v2-q4` (`52,00%`, `98,00%` de esquema JSON) instalado e selecionável; a alegação anterior de `62,00%` (+4 p.p.) foi retirada.
- **Síntese Direta sem Consumo Oculto de Raciocínio** — `services/llm_service.py` envia `think=False` na síntese (`OLLAMA_NUM_PREDICT_PADRAO = 4096`, `OLLAMA_NUM_CTX = 32000`) e filtra tags `<think>`/`</think>` residuais no streaming.
- **Remoção do Legado `database/` (F0)** — eliminação definitiva de `database/` e `database_service.py`, consolidando toda a persistência em `services/db_service.py` e `services/history_db.py`.

### Fixed
- **Auditoria de Governança e Fail-Closed** — timeout configurável (`NEXUSGEO_GOVERNANCA_TIMEOUT_S`, padrão `45s`), limites explícitos (`NEXUSGEO_GOVERNANCA_MAX_EVIDENCIAS`, `NEXUSGEO_GOVERNANCA_MAX_CARACTERES`) com sinalização `parcial=True` (`HOLD`) e preservação de veredito `FAIL` precedente.
- **Persistência SQLite e VACUUM Assíncrono** — remoção do `VACUUM` síncrono nas exclusões de sessão, introdução de `compactar_banco()` e `NEXUSGEO_COMPACTAR_AUTO` (padrão `0`).
- **OCR A0/A1 e Cache RAG Thread-Safe** — suporte a pranchas até `5000 pt` (`70 MP`) com DPI dinâmico (`120`–`200 DPI`) e cache LRU protegido por `threading.Lock`.
- **Acessibilidade WCAG AA e Botão de Expandir Sidebar** — contraste corrigido em `1366×768` (auditoria axe) e preservação de `[data-testid="stExpandSidebarButton"]` clicável com `[data-testid="stToolbar"]` transparente.

## [1.0.0] - 2026-11-24

Primeira release estável da plataforma. A `v1.0.0` consolida o modelo
especializado único, a persistência transacional em SQLite WAL, a governança
epistêmica explícita, a workstation GIS em tema escuro e o empacotamento
Windows autoverificável.

### Added

- **Modelo Especializado Único (`nexusgeo-qwen3-4b-v2-q4`)** — substituição do
  catálogo genérico de três modelos por um SLM fine-tuned por QLoRA sobre
  `Qwen3-4B`, quantizado em GGUF `Q4_K_M` (~2,5 GB) para roteamento
  geocientífico, extração De–Até e rotulagem de governança.
  - Provisionamento automático via `setup_llm.py`: detecção do modelo já
    registrado no Ollama, registro por `ollama create` a partir do GGUF local
    (`models/` ou cache `D:\hf_cache`) e download direto do GGUF oficial dos
    GitHub Releases quando o arquivo não existe.
  - Fallback técnico único para `qwen3:4b` em falha de rede ou de registro,
    mantendo o aplicativo operacional sem intervenção manual.
  - Benchmark comportamental determinístico (`split=teste`, 50 casos,
    `seed=42`): **62,00%** de acurácia e **100,00%** de conformidade de esquema
    JSON, contra **58,00%** de `qwen3:4b`; `p50 = 2.681 ms` e
    `p95 = 2.994 ms`, com **0,00%** de falha de parsing.

    > **Correção da F1 (2026-12-12):** com o template de chat corrigido e
    > `think=false`, o v2 Q4 fez **52,00%** e o F16 **52,00%**, contra
    > **56,00%** da base; o número de 62,00% acima não se reproduz e a
    > alegação de +4 p.p. está retirada. Ver
    > `finetuning/relatorios/benchmark_nexusgeo_v2_teste_f1.json` e o
    > histórico `benchmark_nexusgeo_v2_teste_2026-11-25.json`.
  - **Publicação oficial do GGUF no Hugging Face** — pesos `Q4_K_M` em
    [`tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF`](https://huggingface.co/tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF)
    sob licença **Apache-2.0**, instaláveis com
    `ollama run hf.co/tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF:Q4_K_M`. O
    `setup_llm.py` continua baixando dos GitHub Releases; o caminho do Hugging
    Face é a alternativa manual documentada.
- **Persistência e Concorrência (`SQLite WAL`)** — migração do armazenamento
  de histórico, sessões e metadados para SQLite em modo WAL, com
  `journal_mode=WAL`, `foreign_keys=ON` e `busy_timeout=30000`.
  - Novo `services/db_service.py` centraliza caminho do banco, schema,
    linhagem de evidências e cache espacial.
  - Novo `services/history_db.py` torna o histórico transacional e preserva
    os campos de mensagem usados pela interface e pelos pareceres.
- **Governança Epistêmica e Contexto** — `core/governance.py` valida o
  contrato de saída e impede que o modelo declare `PASS` quando há problema
  de evidência.
  - `OBSERVED` exige `evidence_id`; sem vínculo válido a afirmação é
    rebaixada para `INFERRED` e o veredito vira `HOLD`.
  - `core/context_builder.py` organiza fontes, trechos recuperados e
    rastreabilidade de evidências para prevenir alucinação em respostas
    geocientíficas.
- **Interface Workstation GIS Dark Mode** — tema escuro fixo em
  `.streamlit/config.toml` (`#0E1117` de fundo, `#161B22` em superfícies e
  `#00B4D8` como cor primária).
  - UI modularizada em `ui/` (`tab_chat`, `tab_sondagem`, `tab_spatial`,
    `sidebar`, `governanca`, `progresso_consulta`, `workstation_layout`).
  - Suporte bilíngue completo (`PT-BR` / `EN`) via `utils/i18n.py`, com
    todos os textos visíveis nos dois idiomas.
- **Extração Segura, Sondagem e Fontes Públicas** — melhorias em
  `services/sondagem.py`, `services/exportacao_segura.py`,
  `services/table_extractor.py` e `services/spatial_parser.py`.
  - Sondagem De–Até com normalização m/cm, validação de intervalos, detecção
    de sobreposição/lacuna e assinatura determinística.
  - Exportação sanitizada contra injeção de fórmulas em CSV, XLSX e GeoJSON.
  - Conectores revisados em `adapters/` e
    `services/external_api_service.py` para SGB/RIGeo, ANM/SIGMINE, USGS,
    Macrostrat, OpenAlex, ANA/HidroWeb, SIAGAS/RIMAS, INDE/GEOSSIT e serviços
    geológicos internacionais.
- **Empacotamento Windows Autoverificável (`v1.0.0`)** — manifesto dinâmico
  `packaging/coleta_interna.py` cobrindo os **37 módulos internos** no
  PyInstaller (`packaging/assistente.spec`).
  - Modo `--self-test` embutido no `launcher_desktop.py`, executado em modo
    headless e validado automaticamente pelo `packaging/smoke_exe.py` ao final
    do `build_portatil.ps1`.
  - O self-test verifica recursos de runtime, banco SQLite WAL temporário,
    modelo oficial e imports de topo de `app.py` antes de gerar o `.zip`.

### Changed

- O catálogo próprio de modelos foi eliminado: a barra lateral reflete apenas
  os modelos instalados no Ollama e abre no modelo oficial da release.
- O `setup_llm.py` passou a aplicar um fluxo único de provisionamento, sem
  escolha interativa de catálogo e sem detecção de perfil de RAM.
- A distribuição Windows passou a ser bloqueante: o build só conclui quando o
  executável compilado passa integralmente no `--self-test`.
- A distribuição oficial da `v1.0.0` passou a ser **exclusivamente** o Build
  Portátil Windows (`.zip`, `build_portatil.ps1` / `NexusGeoIA.exe` /
  `iniciar.bat` / `encerrar.bat`) e a instalação/execução via código-fonte
  (`git clone`, `venv`, `pip install -r requirements.txt`, `python
  setup_llm.py`, `streamlit run app.py`). O Build Portátil (`.zip`) é o
  **único artefato compilado** da release `v1.0.0`.
- A documentação de release, o `README.md`, o `AGENTS.md` e o protocolo de
  pesquisa foram alinhados ao estado final da `v1.0.0`.
- A documentação principal ganhou a versão inglesa sincronizada
  `README.en.md`, com seletor de idioma no topo dos dois arquivos.

### Removed

- Catálogo legado de seleção múltipla de modelos (`qwen3:14b` e
  `qwen2.5:3b`).
- Detecção de perfil de RAM no `setup_llm.py`.
- Artefatos residuais da `v0.9.0` (scripts introdutórios, caminhos de
  empacotamento antigos e referências ao modo `--onefile`).

### Fixed

- Cadeia de certificados TLS (`certifi`) no ambiente congelado.
- Encerramento de processos e portabilidade do launcher desktop.
- Ajustes de auditoria e higiene de distribuição herdados da `v0.9.0`.

## [0.9.0] - 2026-11-21

Release de consolidação que serviu de linha de base para a `v1.0.0`.

### Added

- Workstation Streamlit com interface bilíngue `PT-BR` / `EN`, perfis
  analíticos e histórico de conversas.
- Camada multi-fonte com conectores públicos para SGB/GeoSGB, ANM/SIGMINE,
  ANA/HidroWeb, USGS, Macrostrat, OpenAlex e serviços geológicos
  internacionais.
- RAG documental com OCR leve em CPU, extração de tabelas e geração de
  pareceres técnicos em `.docx` e `.md`.
- Parser espacial de coordenadas decimais, GMS e folhas CIM.
- Empacotamento Windows em `--onedir` com pacote portátil, além da suíte
  offline de empacotamento.

### Changed

- Documentação de instalação, uso e distribuição consolidada.
- Higiene do repositório e dos artefatos de build revisada.

---

[Não lançado]: https://github.com/Prof-Tiago-Maia/NexusGeoIA/compare/v1.0.0...HEAD
[1.0.1]: https://github.com/Prof-Tiago-Maia/NexusGeoIA/releases/tag/v1.0.1
[1.0.0]: https://github.com/Prof-Tiago-Maia/NexusGeoIA/releases/tag/v1.0.0
[0.9.0]: https://github.com/Prof-Tiago-Maia/NexusGeoIA/releases/tag/v0.9.0
