# Manual do Usuário — NexusGeo IA (v1.0.0)

**🌐 Idioma / Language:** [🇧🇷 Português (BR)](MANUAL_USUARIO.md) · [🇬🇧 English](USER_GUIDE.md)

Bem-vindo ao manual oficial do **NexusGeo IA v1.0.0**, a estação de trabalho integrada de dados geocientíficos e Inteligência Artificial Local (*Local-First*). Este guia apresenta o funcionamento de cada ferramenta da interface, quando utilizá-la e o passo a passo operacional com capturas reais da plataforma.

---

## Sumário

1. [Visão Geral & Arquitetura Local-First](#1-visão-geral--arquitetura-local-first)
2. [Controle de Idioma, Modos de Análise e Motor (`@st.dialog`)](#2-controle-de-idioma-modos-de-análise-e-motor-stdialog)
3. [Fontes de Dados Geológicas e Presets (`st.pills`)](#3-fontes-de-dados-geológicas-e-presets-stpills)
4. [Base de Documentos Locais, OCR e RAG](#4-base-de-documentos-locais-ocr-e-rag)
5. [Consultas Espaciais, Coordenadas GMS e Mapa CIM](#5-consultas-espaciais-coordenadas-gms-e-mapa-cim)
6. [Governança Epistêmica e Rastreabilidade](#6-governança-epistêmica-e-rastreabilidade)
7. [Extração de Tabelas e Geração de Parecer Técnico](#7-extração-de-tabelas-e-geração-de-parecer-técnico)
8. [Histórico de Conversas e Modo Offline (`LOCAL_ONLY`)](#8-histórico-de-conversas-e-modo-offline-local_only)

---

## 1. Visão Geral & Arquitetura Local-First

O **NexusGeo IA v1.0.0** foi projetado com arquitetura **Local-First**: toda a inferência de linguagem, o processamento documental (RAG/OCR), a validação epistêmica e a persistência de sessões acontecem localmente na sua máquina, sem envio de documentos confidenciais para nuvens externas.

- **Motor de IA Local:** utiliza o modelo especializado `nexusgeo-qwen3-4b-v2-q4` (fine-tuned via QLoRA sobre `Qwen3-4B` e quantizado em GGUF `Q4_K_M`, ~2,5 GB) servido localmente pelo **Ollama**, com fallback automático para `qwen3:4b`.
- **Persistência SQLite WAL:** conversas, linhagem de evidências (`evidence_id`), cache espacial e pacotes offline por folha CIM são armazenados em `data/nexusgeoia.db` utilizando modo transacional WAL (`journal_mode=WAL`, `foreign_keys=ON`).
- **Workstation GIS Dark Mode:** a interface adapta-se automaticamente entre o estado inicial limpo e a grade de estação de trabalho com 3 indicadores horizontais no topo (*Fontes ativas*, *Alvos / Folhas CIM* e *Governança epistêmica*), quatro abas principais (*Síntese Técnica*, *Mapa Espacial*, *Dados & Exportação* e *Sondagem & Litologia*) e o painel lateral direito *Rastreabilidade & Governança*.

![Visão geral da Workstation NexusGeo IA em PT-BR](images/pt-br/01_workstation_home.png)

### Como iniciar uma consulta na tela inicial
1. Confira no cabeçalho superior os badges de fontes ativas, perfil analítico e estado do Ollama (`Ollama online · localhost:11434`).
2. Selecione o **Fluxo de trabalho** no topo da aba *Síntese Técnica* (`Consulta Direta`, triagem de área, hidrogeologia ou sondagem).
3. Clique em um dos **chips de exemplo** do guia inicial (ex.: *Análise CIM & Mineral (Manaus)*, *Hidrogeologia SIAGAS / ANA* ou *Comparação Internacional (Macrostrat)*) ou digite sua pergunta no campo inferior.
4. Para limpar a conversa em tela e iniciar uma nova sessão sem apagar o histórico salvo, clique em **➕ Novo Chat** ao lado do campo de entrada.

---

## 2. Controle de Idioma, Modos de Análise e Motor (`@st.dialog`)

### Alternância instantânea PT-BR / EN
No topo absoluto da barra lateral, as bandeiras SVG **PT-BR** e **EN** alternam imediatamente toda a interface, os rótulos de tabelas, os filtros de sondagem e o idioma de resposta do assistente técnico, preservando as mensagens e a aba selecionada.

### Modos de Análise (Perfis Analíticos)
Logo abaixo do indicador de status do Ollama, o seletor **Modo de análise** ajusta o foco técnico do `System Prompt` sem alterar a governança:
- **Geociências Geral (Padrão):** síntese equilibrada com rigor bibliográfico e citação de todas as fontes.
- **Geologia Regional & Mapeamento Geológico:** ênfase em unidades litoestratigráficas, compartimentação tectônica e folhas CIM.
- **Exploração Mineral & Geoquímica:** foco em metalogenia, anomalias, ocorrências GeoSGB e processos ANM/SIGMINE.
- **Hidrogeologia & Recursos Hídricos:** prioriza aquíferos, poços SIAGAS/RIMAS e estações hidrológicas ANA.
- **Geotecnia & Geologia de Engenharia:** destaca maciços, perfis de intemperismo e boletins de sondagem.
- **Sensoriamento Remoto & Geofísica:** orienta interpretação de lineamentos, assinaturas espectrais e geofísicas.
- **Licenciamento & Risco Ambiental:** avalia passivos, áreas de proteção, geossítios e condicionantes.
- **Personalizado:** utiliza integralmente o texto editado manualmente no editor de System Prompt.

### Modal Motor & System Prompt (`@st.dialog`)
No rodapé da barra lateral, o botão **Motor & System Prompt** abre uma janela modal dedicada para ajustes finos do motor de IA:

![Modal Motor & System Prompt em PT-BR](images/pt-br/03_modal_motor_prompt.png)

1. **Modelo Ollama:** lista os modelos localmente instalados no Ollama (padrão oficial `nexusgeo-qwen3-4b-v2-q4`).
2. **Limite de artigos do RIGeo:** controle deslizante de **3 a 10** publicações recuperadas por consulta ao acervo SGB.
3. **Comunidade do SGB:** filtra a busca no repositório RIGeo por comunidade temática ou mantém *Todas as comunidades*.
4. **Refinar termos de busca com o Ollama:** quando ativado, usa o SLM local para expandir termos técnicos antes de consultar o RIGeo.
5. **Editar system prompt:** ativa a área de edição do prompt em `prompts/system_base.txt`. Alterações têm efeito imediato na próxima pergunta; clique em **Salvar como padrão** para gravar em disco ou **Restaurar original** para reverter.
6. **Rodapé técnico:** exibe o diretório de persistência resolvido (`ASSISTENTE_DATA_DIR`) e o botão para encerramento limpo do servidor local.

---

## 3. Fontes de Dados Geológicas e Presets (`st.pills`)

A barra lateral organiza todas as fontes externas em quatro macrodomínios dentro do bloco **Fontes de Dados**, além da **Base Documental Local (PDF/MD/TXT)**. Cada fonte ligada entra explicitamente no contexto da consulta; nada é ligado ou ignorado sem o seu consentimento.

![Barra lateral com Histórico, Fontes de Dados e Base de Documentos em PT-BR](images/pt-br/02_sidebar_fontes_docs.png)

### Pacotes rápidos (`st.pills`)
No topo do bloco *Fontes de Dados*, os botões em formato de pílula permitem ativar perfis inteiros em 1 clique:
- **Pacote Mineral:** ativa Base Local, SGB/RIGeo, GeoSGB e ANM/SIGMINE.
- **Pacote Hidro:** ativa Base Local, SIAGAS/RIMAS e ANA/HidroWeb.
- **Literatura:** ativa Base Local, SGB/RIGeo e OpenAlex.
- **Completo:** habilita simultaneamente a Base Local e todos os conectores externos.

### Catálogo completo de conectores
| Macrodomínio | Conector | O que consulta e quando usar |
| --- | --- | --- |
| **Geologia & Geofísica** | **SGB / RIGeo** | Repositório Institucional de Geociências do Serviço Geológico do Brasil (relatórios, cartas, mapas e teses). |
| **Geologia & Geofísica** | **INDE / GEOSSIT** | Cadastro de geossítios e sítios da geodiversidade do Brasil (relevância, categoria e localização). |
| **Geologia & Geofísica** | **Macrostrat** | Unidades litoestratigráficas, idades geológicas e ambientes deposicionais em escala global (via coordenadas da pergunta ou dos documentos). |
| **Geologia & Geofísica** | **Serviços Geológicos Internacionais** | Grupo unificado com 10 serviços abertos (**OneGeology**, **USGS ScienceBase**, **NRCan**, **EGDI**, **GA/GSQ**, **GSJ**, **GeoNet**, **CGS / Digital Earth Africa**, **NGD** e **GSI/Bhukosh**), com filtro regional dedicado. |
| **Recursos Minerais & ANM** | **SGB / Ocorrências Minerais (GeoSGB)** | Ocorrências minerais registradas pelo SGB via WFS (substância, status, município/UF, folha CIM e coordenadas). |
| **Recursos Minerais & ANM** | **ANM / Processos Minerários (SIGMINE)** | Cadastro regulatório de processos minerários (número, ano, fase, titular, substância e área em hectares). Par regulatório do GeoSGB. |
| **Hidrogeologia & Hídricos** | **ANA / HidroWeb** | Inventário público de estações fluviométricas e pluviométricas (SNIRH/ANA), com fallback para cache local. |
| **Hidrogeologia & Hídricos** | **SIAGAS / RIMAS** | Poços tubulares cadastrados pelo SGB (profundidade, nível estático/dinâmico, vazão, aquífero e coordenadas). |
| **Literatura & Apoio** | **OpenAlex** | Artigos científicos e metadados bibliográficos internacionais (título, autoria, ano e DOI). |
| **Literatura & Apoio** | **Pesquisar na Web** | Pesquisa complementar aberta (DuckDuckGo), com opção *Apenas domínios técnicos e institucionais*. |

### Supressão automática de conectores brasileiros em consultas internacionais
Quando a pergunta informa **coordenadas explicitamente fora do território brasileiro** e não menciona o Brasil nem órgãos nacionais (como SGB, RIGeo, ANM, SIGMINE, SIAGAS, ANA, GeoSGB ou GEOSSIT), o orquestrador (`core/assistant.py`) suprime automaticamente as chamadas aos conectores exclusivamente brasileiros, evitando buscas vazias e mantendo o foco nas bases internacionais (*Macrostrat*, *Serviços Geológicos Internacionais* e *OpenAlex*).

---

## 4. Base de Documentos Locais, OCR e RAG

O bloco **Base de Documentos** na barra lateral permite indexar acervos técnicos privados para cruzamento híbrido com as bases públicas (RAG):

1. **Upload de arquivos:** envie um ou mais arquivos `.txt`, `.md` ou `.pdf` (até 100 MB por arquivo) e clique no botão de indexação/salvamento.
2. **Conversão para Markdown e OCR local:** PDFs nativos são extraídos via `PyMuPDF`/`pypdf`; páginas escaneadas sem camada de texto passam automaticamente pelo motor **RapidOCR** em CPU, 100% offline.
3. **Blindagem de arquivos sem texto:** caso um PDF seja puramente imagem e não possua texto legível mesmo após OCR, a interface exibe um aviso explícito (`Arquivo sem texto útil`) para evitar indexação silenciosa vazia.
4. **Prévia e download (`.md`):** expanda **Prévia e download (.md)** para inspecionar o Markdown convertido antes da pergunta e baixar a versão limpa (`.md`).
5. **Limpar Base de Documentos:** o popover de exclusão exige confirmação antes de remover os arquivos locais e caches associados.

---

## 5. Consultas Espaciais, Coordenadas GMS e Mapa CIM

O NexusGeo IA possui um motor cartográfico próprio (`adapters/spatial_cim.py` e `services/spatial_parser.py`) que atua tanto nas respostas do chat quanto na aba dedicada **Mapa Espacial**.

![Aba Mapa Espacial exibindo polígono da folha CIM e pontos plotados em PT-BR](images/pt-br/05_mapa_espacial.png)

### Formatos aceitos
- **Coordenadas decimais:** ex. `-3.1190, -60.0217` (detecção automática de inversão de eixos quando aplicável).
- **Coordenadas GMS (Graus, Minutos e Segundos):** ex. `03°07'08"S 60°01'18"W`.
- **Código de Folha CIM (Carta Internacional do Mundo ao Milionésimo):** ex. `SA.20`, `SA.20-Z-D`, `SA.20-Z-D-III` até a escala `1:25.000`.

### Como operar a aba Mapa Espacial
1. Na seção superior do mapa da Workstation, todas as feições e coordenadas citadas na conversa são consolidadas automaticamente por camada/fonte.
2. Expanda **Ferramentas CIM e pacote offline** para:
   - Alternar entre entrada por **Coordenadas** (decimais ou GMS) e **Código da folha CIM**, clicando em **Resolver posição** para calcular a hierarquia completa de folhas (`1:1.000.000` até `1:25.000`) com centroide e limites geográficos.
   - Baixar e consultar o **pacote offline por folha CIM**, armazenado no SQLite local para consultas sem internet.
3. No **Mapa interativo por fonte**, filtre as camadas exibidas (ex.: *Folhas CIM (SGB)*, *Pontos de documentos locais*, *GeoSGB*, *SIAGAS*). O mapa renderiza o polígono envolvente da folha CIM (`PolygonLayer`) e os marcadores (`ScatterplotLayer`) sobre mapa base escuro de alto contraste.
4. Abaixo do mapa, confira a **Prévia tabular antes do download** e exporte diretamente em **CSV (QGIS)**, **XLSX** ou **GeoJSON (QGIS)**.

---

## 6. Governança Epistêmica e Rastreabilidade

Todas as respostas geradas pelo NexusGeo IA passam pela camada de validação epistêmica (`core/governance.py`), projetada para impedir alucinações e distinguir fatos observados de interpretações do modelo.

![Aba Síntese Técnica e painel Rastreabilidade & Governança em PT-BR](images/pt-br/04_consulta_governanca.png)

### Significado dos selos e vereditos
| Selo / Veredito | Significado operacional |
| --- | --- |
| **`OBSERVED`** | Afirmação ancorada em um `evidence_id` válido e verificável nas fontes ou documentos recuperados. |
| **`INFERRED`** | Síntese ou hipótese interpretativa produzida pelo modelo sem vínculo direto com `evidence_id`. |
| **`PASS`** | A resposta cumpriu integralmente o contrato epistêmico estruturado e todas as afirmações `OBSERVED` possuem evidência válida. |
| **`HOLD`** | Indica necessidade de revisão humana: ocorre quando alguma afirmação `OBSERVED` sem evidência foi rebaixada para `INFERRED`, ou quando o modelo respondeu em formato livre/JSON incompleto. |
| **`FAIL`** | Falha crítica do contrato ou indisponibilidade bloqueante de execução. |

### Painel Rastreabilidade & Governança
Na coluna direita da Workstation, você acompanha em tempo real:
1. **Resumo estruturado da consulta:** folhas CIM detectadas, coordenadas extraídas e litologias/alvos citados (ou o ranking de `evidence_id` por aderência quando a resposta traz citações estruturadas).
2. **Governança & Motor:** badge de modo de operação (*Modo Online*, *Modo Offline* ou *Modo Offline (RAG Local)*), modelo ativo, expander *Critérios de classificação* e proporção percentual `OBSERVED` × `INFERRED`.
3. **Exportar Governança (.json):** gera e baixa o arquivo `governanca_rastreabilidade.json` contendo o modelo, modo de operação, proporções epistêmicas, evidências ranqueadas e resumos completos de governança para auditoria externa.

---

## 7. Extração de Tabelas e Geração de Parecer Técnico

O NexusGeo IA transforma tabelas de PDFs/Markdown, respostas de conectores e planilhas de sondagem em artefatos prontos para SIG, Excel e relatórios institucionais.

![Abas Dados & Exportação, Sondagem & Litologia e Exportar Parecer Técnico em PT-BR](images/pt-br/06_dados_sondagem_export.png)

### Aba Dados & Exportação
1. Expanda **Extrair e explorar tabelas** para visualizar todas as tabelas detectadas nos documentos locais e nas respostas da sessão.
2. Alterne entre **Dados tipados (numéricos)** (para filtros e estatísticas) e **Dados originais (brutos)**.
3. Utilize a **Busca textual por coluna**, o filtro **Filtrar por faixa numérica** e o expander **Resumo Estatístico Rápido** (contagem, média, desvio padrão, quartis, nulos e únicos).
4. **Diferença entre os botões de exportação:**
   - **Baixar CSV (QGIS):** codificação `UTF-8` com BOM, separador vírgula (`,`) e separador decimal ponto (`.`). Ideal para importação direta no QGIS como camada de texto delimitado sem ajustes regionais.
   - **Baixar CSV:** codificação `UTF-8` com BOM, separador ponto e vírgula (`;`) e separador decimal vírgula (`,`), pronto para abrir com duplo clique no Microsoft Excel em Português (BR).
   - **Baixar Excel:** gera planilha `.xlsx` formatada com `openpyxl` e metadados de origem.

> **Segurança na exportação (`services/exportacao_segura.py`):** toda exportação CSV, XLSX e GeoJSON neutraliza automaticamente células iniciadas por `=`, `+`, `-`, `@`, tabulação, CR ou LF (preservando números negativos válidos), evitando injeção de fórmulas em planilhas.

### Aba Sondagem & Litologia
1. Cole dados delimitados (CSV/TSV) de intervalos **De–Até** (ou utilize o exemplo pré-carregado) e clique em **Analisar grade**.
2. O motor (`services/sondagem.py`) normaliza unidades (`m`/`cm`), calcula espessuras e contabiliza **Intervalos válidos**, **Linhas inválidas**, **Sobreposições** e **Lacunas** por furo.
3. Filtre por **Furo**, **Litologia**, **Situação** e **Busca textual**, e baixe os resultados com **Baixar CSV sanitizado** ou **Baixar XLSX sanitizado**.

### Geração de Parecer Técnico (`.docx` e `.md`)
Abaixo de cada resposta na aba *Síntese Técnica*, o expander **Exportar Parecer Técnico** permite baixar:
- **Baixar Parecer (.docx):** documento Word institucional completo (cabeçalho técnico, escopo, análise, síntese espacial e referências no padrão **ABNT NBR 6023**).
- **Baixar Relatório (.md):** versão em Markdown estruturado para versionamento ou publicação técnica.

---

## 8. Histórico de Conversas e Modo Offline (`LOCAL_ONLY`)

### Gerenciamento de sessões no SQLite
- O bloco **Histórico de Conversas** (primeiro expander da barra lateral) lista todas as sessões persistidas em `data/nexusgeoia.db`, exibindo o workflow utilizado e as folhas CIM detectadas.
- **Renomear inline:** clique no ícone de lápis (`Editar`) ao lado de qualquer conversa para editar o título diretamente na barra lateral e clique em **Salvar** (ou **Cancelar**).
- **Excluir sessão ou limpar tudo:** use o ícone de lixeira para remover uma conversa específica (exclusão em cascata no SQLite) ou o popover **Apagar Todo o Histórico** para limpeza total com confirmação.

### Operação 100% Offline (`LOCAL_ONLY`)
Para trabalhar em campo, redes isoladas ou com documentos estritamente confidenciais:
1. Abra **Fontes de Dados** na barra lateral e desligue todos os conectores externos, mantendo apenas **Base Documental Local (PDF/MD/TXT)** ligada.
2. O indicador da barra lateral passa automaticamente para **Offline (RAG local)** e o roteamento opera em modo `LOCAL_ONLY`, utilizando exclusivamente seus documentos locais e o modelo Ollama instalado.
3. Caso a rede esteja indisponível mesmo com conectores ligados, consultas espaciais continuam utilizando o **Cache Offline por Folha CIM** previamente armazenado no SQLite.
