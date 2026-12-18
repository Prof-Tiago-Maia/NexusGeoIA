# Manual do Usuário — NexusGeo IA (v1.0.1)

**Português (PT-BR)** | [English](USER_GUIDE.md)

Manual operacional oficial do **NexusGeo IA v1.0.1**, estação de trabalho desktop *local-first* para integração de bases geocientíficas públicas, RAG documental híbrido e síntese auditável com modelos locais. Este guia descreve a operação das quatro páginas principais, dos controles unificados de fontes e motor e das ferramentas de verificação e exportação.

---

## Sumário

1. [Visão Geral e Navegação Multipágina (`Consulta · Dossiê · Mapa · Dados`)](#1-visão-geral-e-navegação-multipágina-consulta--dossiê--mapa--dados)
2. [Barra Lateral, Idioma e Modal Motor & System Prompt (`@st.dialog`)](#2-barra-lateral-idioma-e-modal-motor--system-prompt-stdialog)
3. [Dossiê de Área em 10 Etapas (`/dossie`)](#3-dossiê-de-área-em-10-etapas-dossie)
4. [Fontes de Dados, Presets do Rodapé e Base Documental Local (RAG RRF)](#4-fontes-de-dados-presets-do-rodapé-e-base-documental-local-rag-rrf)
5. [Governança Epistêmica (`OBSERVED` / `DERIVED` / `INFERRED`) e Rastreabilidade](#5-governança-epistêmica-observed--derived--inferred-e-rastreabilidade)
6. [Cartografia WFS 2.0, Coordenadas GMS e Mapa CIM (`/mapa`)](#6-cartografia-wfs-20-coordenadas-gms-e-mapa-cim-mapa)
7. [Tabelas, Leitura Visual (`qwen3-vl:4b`), Sondagem De–Até e Parecer Técnico (`/dados`)](#7-tabelas-leitura-visual-qwen3-vl4b-sondagem-deaté-e-parecer-técnico-dados)
8. [Histórico Transacional SQLite e Operação 100% Offline (`LOCAL_ONLY`)](#8-histórico-transacional-sqlite-e-operação-100-offline-local_only)

---

## 1. Visão Geral e Navegação Multipágina (`Consulta · Dossiê · Mapa · Dados`)

O **NexusGeo IA v1.0.1** executa inferência de linguagem, recuperação documental híbrida (RRF), OCR adaptativo, visão multimodal, validação epistêmica e persistência de sessões localmente na sua máquina, sem transmitir documentos privados para servidores externos.

- **Motor Local via Ollama:** utiliza por padrão `qwen3:4b` (com `think=False`, `32.000` tokens de contexto e até `4.096` tokens de saída), mantendo o modelo fine-tuned `nexusgeo-qwen3-4b-v2-q4` (`GGUF Q4_K_M`, ~2,5 GB) instalado e selecionável. Embeddings densos utilizam `bge-m3` e a extração visual utiliza `qwen3-vl:4b`.
- **Persistência SQLite WAL:** sessões, linhagem de evidências (`[E-...]`), schema de governança `v2` e pacotes espaciais por folha CIM residem em `data/nexusgeoia.db` (`journal_mode=WAL`, `foreign_keys=ON`).
- **Navegação Superior por Tarefa (`st.navigation`):** o cabeçalho organiza o trabalho em quatro páginas independentes — **Consulta**, **Dossiê**, **Mapa** e **Dados** — dentro do layout adaptativo em tema escuro (*GIS Dark Mode D4*).

![Visão geral da tela inicial da Workstation NexusGeo IA v1.0.1 em PT-BR](images/pt-br/01_workstation_home.png)

### Como iniciar uma consulta na página Consulta (`/`)
1. Verifique no rodapé da barra lateral o indicador de disponibilidade do **Ollama** e o modelo ativo.
2. No rodapé unificado da página **Consulta**, escolha um pacote rápido de fontes (*Mineral*, *Hidro*, *Artigos* ou *Completo*) ou abra **Ajustar** para selecionar conectores individuais e regiões internacionais.
3. Na mesma barra inferior, selecione o **Modo de análise** (perfil geocientífico) e o **Fluxo de trabalho**.
4. Envie a pergunta no campo inferior, clique em um dos **4 cartões de exemplo** do perfil ativo ou acione o atalho **Gerar dossiê** para abrir diretamente a página **Dossiê**.

---

## 2. Barra Lateral, Idioma e Modal Motor & System Prompt (`@st.dialog`)

### Barra lateral enxuta e alternância instantânea PT-BR / EN
A barra lateral concentra o botão **Nova conversa**, o expander **Histórico de Conversas** e o expander **Acervo**. No rodapé da barra lateral ficam:
- **Seletor `PT-BR` / `EN`:** alterna instantaneamente toda a interface, rótulos cartográficos, mensagens de validação de sondagem e idioma de síntese do LLM, preservando a sessão ativa.
- **Configurações (`Motor & System Prompt`):** abre o modal de configuração do motor Ollama e do prompt base.
- **Guia:** abre este manual ilustrado em janela modal 100% offline (com imagens embutidas em Base64) e botão para download em `.md`.

### Modos de Análise (8 Perfis Analíticos)
Selecionáveis no rodapé da página **Consulta**, ajustam o enquadramento técnico do `System Prompt` mantendo todas as travas de governança:
- **Geociências Geral (Padrão):** síntese multidisciplinar equilibrada com citação integral das fontes.
- **Geologia Regional & Mapeamento Geológico:** foco em litoestratigrafia WFS 2.0, tectônica e articulação de folhas CIM.
- **Exploração Mineral & Geoquímica:** foco em metalogenia, ocorrências GeoSGB, litogeoquímica e processos ANM/SIGMINE.
- **Hidrogeologia & Recursos Hídricos:** prioriza aquíferos, poços SIAGAS/RIMAS e estações hidrometeorológicas ANA.
- **Geotecnia & Geologia de Engenharia:** destaca maciços, perfis de alteração e furos de sondagem.
- **Sensoriamento Remoto & Geofísica:** orienta análise estrutural de lineamentos e assinaturas geofísicas/espectrais.
- **Licenciamento & Risco Ambiental:** avalia condicionantes, recursos hídricos, passivos e geossítios (GEOSSIT).
- **Personalizado:** aplica integralmente o texto customizado no editor de System Prompt.

### Modal Motor & System Prompt (`@st.dialog`)

![Modal Motor & System Prompt da v1.0.1 em PT-BR](images/pt-br/03_modal_motor_prompt.png)

1. **Modelo Ollama:** alterna entre os modelos instalados localmente (`qwen3:4b` padrão até a v3; `nexusgeo-qwen3-4b-v2-q4` selecionável). O setup registra o fine-tuned como opção instalada, mas preserva o `modelo_padrao` existente e grava `qwen3:4b` quando o campo ainda não existe em `config_local.json`.
2. **Limite de artigos do RIGeo (`3` a `10`) e Comunidade do SGB:** controla a profundidade e o recorte temático no repositório institucional do SGB.
3. **Refinar termos de busca com o Ollama:** expande sinônimos geocientíficos antes da consulta bibliográfica.
4. **Editar system prompt:** permite inspecionar, editar para a sessão atual, **Salvar como padrão** em `prompts/system_base.txt` ou **Restaurar original**.
5. **Diagnóstico e encerramento:** exibe o diretório ativo de dados (`ASSISTENTE_DATA_DIR`) e o botão de encerramento limpo do servidor local.

---

## 3. Dossiê de Área em 10 Etapas (`/dossie`)

A página **Dossiê** executa uma compilação espacial determinística e auditável para um alvo definido por **coordenada + raio (km)** ou por **código de folha CIM** (respeitando o teto operacional de uma folha `1:250.000`).

![Página Dossiê de Área e barra lateral com Base de Documentos em PT-BR](images/pt-br/02_sidebar_fontes_docs.png)

### Como operar o Dossiê de Área
1. Informe o par `latitude, longitude` (decimal ou GMS) e o raio em quilômetros — ou um código de folha CIM (ex.: `SA.20-Z-D-III`) — e opcionalmente o município/UF de referência.
2. Acione a compilação para executar os **10 passos reais** (resolução geodésica/CIM, litoestratigrafia oficial SGB via WFS 2.0, ocorrências minerais GeoSGB, processos ANM/SIGMINE, estações ANA, poços SIAGAS, busca local RAG, literatura RIGeo, síntese estruturada e inventário determinístico de lacunas).
3. **Transparência de lacunas:** o dossiê gera 6 seções padronizadas. Quando uma etapa não dispõe de insumo prévio (por exemplo, município não identificado para filtro complementar), ela é registrada como `nao_executado` com motivo explícito, sem jamais confundir etapa não executada com ausência de registros na fonte.
4. Exporte o pacote completo do alvo em **Markdown (`.md`)**, **GeoJSON (`.geojson`)** (polígonos e pontos para QGIS) e **JSONL de evidências (`.jsonl`)**.

---

## 4. Fontes de Dados, Presets do Rodapé e Base Documental Local (RAG RRF)

### Presets rápidos e seletor Ajustar (Rodapé da Consulta)
- **Mineral:** ativa Base Local, SGB/RIGeo, GeoSGB/WFS e ANM/SIGMINE.
- **Hidro:** ativa Base Local, SIAGAS/RIMAS e ANA/HidroWeb.
- **Artigos:** ativa Base Local, SGB/RIGeo e OpenAlex.
- **Completo:** habilita simultaneamente a Base Local e todos os conectores públicos.
- **Popover `Ajustar`:** permite ligar ou desligar individualmente cada conector e filtrar os **10 Serviços Geológicos Internacionais** por região.

### Catálogo de conectores integrados
| Macrodomínio | Conector | Escopo técnico |
| --- | --- | --- |
| **Geologia & Cartografia** | **SGB / RIGeo** | Relatórios técnicos, cartas geológicas, notas explicativas e teses do SGB/CPRM. |
| **Geologia & Cartografia** | **SGB / WFS 2.0 Litoestratigráfico** | Polígonos oficiais `litoestratigrafia_1m` a `_25k` via `geoservicos.sgb.gov.br/geoserver/ows`. |
| **Geologia & Cartografia** | **INDE / GEOSSIT** | Geossítios e sítios da geodiversidade brasileira. |
| **Geologia & Cartografia** | **Macrostrat** | Unidades litoestratigráficas e idades geocronológicas em escala global. |
| **Geologia & Cartografia** | **Serviços Geológicos Internacionais** | 10 serviços oficiais: OneGeology, USGS ScienceBase, NRCan, EGDI, GA/GSQ, GSJ, GeoNet, CGS/DE Africa, NGD e GSI/Bhukosh. |
| **Recursos Minerais** | **SGB / GeoSGB (Ocorrências)** | Ocorrências e recursos minerais via WFS (substância, status, folha CIM e coordenadas). |
| **Recursos Minerais** | **ANM / SIGMINE** | Processos minerários ativos (número, fase, titular, substância e área em ha). |
| **Recursos Hídricos** | **ANA / HidroWeb** | Estações fluviométricas e pluviométricas (SNIRH/ANA) com cache persistente. |
| **Recursos Hídricos** | **SIAGAS / RIMAS** | Poços tubulares, níveis estático/dinâmico, vazão e aquífero. |
| **Literatura & Apoio** | **OpenAlex** e **Busca Web** | Produção científica internacional com DOI e busca complementar restrita opcionalmente a domínios institucionais. |

### Base de Documentos Locais e Busca Híbrida RRF (`bge-m3`)
No bloco **Acervo** da barra lateral:
1. Envie arquivos `.pdf`, `.md` ou `.txt` (cota padrão de `500 MiB` via `NEXUSGEO_DOCS_COTA_BYTES`).
2. Páginas escaneadas ou pranchas A0/A1 (até `5.000 pt` / `70 MP`) passam automaticamente pelo **RapidOCR** em CPU (`120`–`200 DPI` dinâmicos).
3. A recuperação combina expansão bilíngue PT-BR/EN e fusão **Reciprocal Rank Fusion (RRF)** de três sinais: ranking lexical, bigramas técnicos e embeddings densos locais (`bge-m3`).

---

## 5. Governança Epistêmica (`OBSERVED` / `DERIVED` / `INFERRED`) e Rastreabilidade

Toda resposta passa pelo catálogo determinístico de evidências (`<= 8.000` tokens), pela validação de contrato (`core/governance.py`) e pelos dois verificadores da Fase F4 (`core/content_verifier.py` e `core/nli_verifier.py`).

![Página Consulta com síntese ancorada em evidências e painel Rastreabilidade & Governança em PT-BR](images/pt-br/04_consulta_governanca.png)

### Estados epistêmicos e vereditos
| Rótulo | Significado técnico |
| --- | --- |
| **`OBSERVED`** | Fato ancorado em marcador `[E-...]` válido do catálogo e aprovado na verificação numérica/código e de implicação NLI. |
| **`DERIVED`** | Valor calculado deterministicamente pelo código sobre registros observados (espessura `Até - De`, centroide CIM, contagens por raio). |
| **`INFERRED`** | Interpretação ou hipótese técnica formulada pelo modelo sem vínculo factual direto. |
| **`PASS`** | Contrato cumprido integralmente: todas as afirmações `OBSERVED` possuem `[E-...]` válido e zero divergência factual ou semântica. |
| **`HOLD`** | Retenção obrigatória para revisão humana (afirmação sem evidência rebaixada para `INFERRED`, `divergencia_factual`, `contradicao_semantica`, resposta truncada ou texto livre). |
| **`FAIL`** | Violação crítica bloqueante ou falha de execução. |

Na gaveta direita **Rastreabilidade & Governança**, acompanhe as proporções epistêmicas, a lista ranqueada de evidências `[E-...]` e baixe o pacote de auditoria via **Exportar Governança (`.json`)**.

---

## 6. Cartografia WFS 2.0, Coordenadas GMS e Mapa CIM (`/mapa`)

A página **Mapa** consolida todas as feições espaciais da conversa e oferece ferramentas geodésicas completas em **WGS 84 / SIRGAS 2000** (`EPSG:4326`).

![Página Mapa exibindo polígono da folha CIM, pontos por camada e exportação vetorial em PT-BR](images/pt-br/05_mapa_espacial.png)

- **Entradas aceitas:** graus decimais (`-3.1190, -60.0217` com detecção de inversão de eixos), GMS (`03°07'08"S 60°01'18"W`) e códigos CIM de `1:1.000.000` até `1:25.000` (`SA.20`, `SA.20-Z-D`, `SA.20-Z-D-III`).
- **Ferramentas CIM e pacote offline:** calcula a hierarquia completa de folhas, centroide e *bounding box*, permitindo gravar e consultar pacotes espaciais offline no SQLite local.
- **Exportação SIG sanitizada:** filtre camadas no mapa interativo `pydeck`, confira a prévia tabular e exporte em **CSV (QGIS)**, **XLSX** ou **GeoJSON (QGIS)**.

---

## 7. Tabelas, Leitura Visual (`qwen3-vl:4b`), Sondagem De–Até e Parecer Técnico (`/dados`)

A página **Dados** divide-se em duas sub-abas especializadas: **Tabelas & Exportação** e **Sondagem & Litologia**.

![Página Dados com Tabelas & Exportação, Leitura Visual multimodal e Sondagem De-Até em PT-BR](images/pt-br/06_dados_sondagem_export.png)

### Sub-aba Tabelas & Exportação e Leitura Visual (`qwen3-vl:4b`)
1. **Extração e estatística tabular:** inspecione tabelas extraídas de PDFs/Markdown e respostas da sessão, alterne entre visão tipada e bruta, filtre por texto ou faixa numérica, consulte estatísticas descritivas e baixe em **CSV (QGIS)** (`,` e `.`), **CSV Excel PT-BR** (`;` e `,`) ou **XLSX**.
2. **Leitura Visual de Figuras e Tabelas (`qwen3-vl:4b`):** acione sob demanda a leitura multimodal de páginas com tabelas complexas ou figuras geológicas. A triagem de páginas é automática: imagens grandes, desenhos vetoriais relevantes e agrupamentos de formas entram na análise; texto puro, linhas finas e ruído decorativo ficam de fora. O resultado é cacheado em `data/cache_visao/` por SHA-256 e comparado ao OCR: sempre que a sobreposição lexical for `< 0,5`, houver desalinhamento de colunas ou baixa confiança, o item recebe o selo **`revisar`** com os motivos detalhados (desativável via `NEXUSGEO_VISAO=0`).

### Sub-aba Sondagem & Litologia (`services/sondagem.py`)
1. Insira grades CSV/TSV de intervalos **De–Até** (em metros ou centímetros) e clique em **Analisar grade**.
2. O validador converte unidades (`cm -> m`), calcula espessuras exatas (`DERIVED`), identifica **Intervalos válidos**, **Linhas inválidas**, **Sobreposições** e **Lacunas** por furo e disponibiliza download em **CSV sanitizado** e **XLSX sanitizado** (protegidos contra *formula injection* por `services/exportacao_segura.py`).

### Emissão de Parecer Técnico (`.docx` e `.md`)
Abaixo de qualquer resposta na página **Consulta**, expanda **Exportar Parecer Técnico** para gerar o relatório Word institucional (`.docx`, com referências formatadas pela **ABNT NBR 6023**) ou a versão estruturada em Markdown (`.md`) com hash de rastreabilidade.

---

## 8. Histórico Transacional SQLite e Operação 100% Offline (`LOCAL_ONLY`)

- **Gestão de sessões:** no bloco **Histórico de Conversas** da barra lateral, alterne entre sessões salvas no SQLite WAL, renomeie títulos inline ou exclua conversas específicas / todo o histórico com confirmação explícita.
- **Operação 100% Offline (`LOCAL_ONLY`):** no popover **Ajustar** do rodapé da página **Consulta**, desative os conectores externos mantendo apenas **Base Documental Local** ativa. A estação passa a operar integralmente desconectada da internet usando seus documentos indexados (`bge-m3` + RapidOCR), visão local (`qwen3-vl:4b`), motor Ollama, ferramentas de sondagem e o cache espacial por folha CIM persistido no SQLite.
- **Encerramento limpo:** ao sair pelo botão **Encerrar servidor**, pelo `encerrar.bat`, pelo fechamento da última aba ou pelo fechamento do launcher, o modelo carregado no Ollama é descarregado (`keep_alive=0`) para liberar VRAM/RAM. O serviço `ollama.exe` pode permanecer ativo para outros usos, e o aplicativo não fecha o seu navegador.
