# Plano de ação atualizado — NexusGeo IA

**Data:** 2026-12-13 (revisado após a auditoria independente e as Ondas 0 a 6: F4, F5, F6, F7 e o MVP Dossiê)  
**Base:** plano original de 12 fases (F0–F11) + MVP D0–D4 + trilha de avaliação com especialistas, acrescido das revisões externas, dos resultados medidos na F1, da especificação de interface F6 e do relatório de auditoria de 2026-12-13.  
**Estado:** F0 concluída; F1 congelada em `fase/f1-desempenho` (`21e219b`, **publicada** em `origin`) aguardando **Passos 3 e 4** (conjunto real + gate + `dist/`); F2–F7 implementadas, auditadas e corrigidas em `fase/f2-contrato-citacao` (`4932a29`) com **991 testes aprovados** (`DB_INTOCADO=True`) e `ruff check .` sem avisos; as **Ondas 0 a 6** estão concluídas — **F4, F5, F6, F7 e o MVP Dossiê fecharam**.

---

## 1. Resumo executivo

- A **F0** foi concluída: CI verde, tag `v1.0.1`, merge em `main` (`358b146`) e CI da `main` **success** (run 49022116646).
- A **F1** implementou o que o plano pedia em código: template de chat corrigido, contexto/orçamento centralizados, schema + reparo + abstenção, fontes em paralelo com prazo global, telemetria e política de memória.
- O benchmark foi refeito. O número publicado de **62% não se reproduz**: v2 Q4 **52%**, v2 F16 **52%**, base **56%**, oráculo **100%**. A alegação de +4 p.p. foi retirada do cartão e dos READMEs.
- O fine-tune ajuda em workflow, piora sondagem (conversão cm → m) e não muda governança. A quantização não explica o gap.
- A meta de latência de **−40% no p50** não foi atingida: 12,3 s contra 12,976 s da F0 (−5%). O gargalo é a geração/síntese, não as fontes. Reduzir o contexto para 8k também não ajudou.
- O **conjunto real/humano** ainda não existe; sem ele o portão da F1 não fecha.
- Recomendação mantida: **`qwen3:4b` como padrão do app até a v3 (F8)**; o v2 continua instalado e selecionável.
- **Branches separadas (caminho limpo):** `fase/f1-desempenho` permanece congelada em `21e219b` e **já foi publicada** (`c88d7fa..21e219b`), para os Passos 3 e 4 da F1 sem contaminação; F2–F6 avançaram em `fase/f2-contrato-citacao` (`80d1e39`..`a29abc9`).
- **F1 (ajustes finais de geração):** catálogo limitado a 8.000 tokens com rodízio por fonte (`core/evidence_catalog.py`), testes em `tests/test_evidence_catalog.py`, `OLLAMA_NUM_PREDICT_PADRAO = 4096` (após testar `2048` e observar truncamento em 5/10 perguntas), instrução de saída direta e reconciliação de toda a documentação.
- **F2–F7 implementadas, auditadas e validadas no terminal e no navegador (`http://localhost:8511`):**
  - **F2 (`80d1e39`):** contrato determinístico por marcadores `[E-...]` (opção B), estado `DERIVED`, remoção de `<think>`/`</think>` solto (`services/llm_service.py`) e migração retrocompatível `v1 -> v2` (`services/history_db.py`).
  - **F3 (`48ca2ee`):** `core/pipeline.py` com registro `FONTES` (11 fontes) e worker assíncrono sem `streamlit`/`st.session_state`.
  - **F4 (`c5017f0`):** verificador determinístico de conteúdo (`core/content_verifier.py`) integrado ao pipeline (`divergencia_factual` → `HOLD`) e busca híbrida RRF + índice por SHA-256 (`services/rag_service.py`).
  - **F5 (`7a31cb2`, corrigida em `b68fbf5`):** conector oficial de litoestratigrafia do SGB por **WFS 2.0** (`geoserver/ows`), com validação CRS, regra de escala, cache persistente, fixture de resposta real e ocorrências minerais (`geosgb:ocorrencias_recursos_minerais`).
  - **F6 + MVP Dossiê D4 (`aa3dc3b`, `b50ee5d`, corrigidos em `0dcbee3`):** `ui/tema.py`, `.streamlit/config.toml`, `core/dossie_service.py`, `ui/pages/dossie.py`, barra lateral enxuta, 4 abas por tarefa (`Consulta · Dossiê · Mapa · Dados`), tela inicial limpa com 4 cartões + atalho Dossiê, e rodapé unificado (`Mineral`/`Hidro`/`Artigos`/`Completo` + `Ajustar` + Perfil + Fluxo + `st.chat_input`), agora **traduzido** e sem duplicar widgets.
  - **F7 + ajustes da Onda 6 (`183b667`):** leitura visual de figuras e tabelas com `qwen3-vl` (`services/vision_service.py`, `ui/visao_documentos.py`), selo `revisar` com motivo, cache por SHA-256; município/UF no Dossiê; `</think>` só removido no início do texto e stream filtrado antes do `ao_token`; remoção de ~400 linhas mortas (`_detalhar_consulta`/`_detalhar_recuperacao`).
- **Auditoria independente de 2026-12-13:** oito achados reproduzidos (crash do atalho, URLs 404 da F5, dossiê mockado, falso `HOLD`, faixa de status morta, i18n fixo, lint e desync de estado) e corrigidos em `b68fbf5`, `184f2e2`, `0dcbee3` e `a29abc9` — ver §6.
- **O que ainda falta (portões e próximas fases):** Passos **3 e 4** da F1 (conjunto real/humano, benchmark final, auditoria `gate` e rebuild `dist/`); na F4, apenas a calibração 60/40, que acompanha o Passo 3 da F1; na F5, nada (fechada na Onda 1); na F6, nada (fechada na Onda 4); na F7, nada (fechada na Onda 6). O **Dossiê** está completo: os dez passos consultam fontes reais e degradam com motivo explícito quando falta insumo. E as fases **F8 (v3 RAFT)** e **F9–F11**.

---

## 2. Status por fase

> **Legenda de status.** O status mede **fechamento da fase**, não esforço: **OK** — todos os itens da fase entregues e testados; **ABERTA** — há pendência declarada na última coluna, e o qualificador diz se o entregável central já funciona (`núcleo operante`) ou se ainda falta capacidade central (`núcleo parcial`); **PENDENTE** — não iniciada, sem código. A execução detalhada de cada fase fica em §7.

| Fase | Status | Evidência | O que falta |
| --- | --- | --- | --- |
| **F0** credibilidade e linha de base | ✅ | merge `358b146`, tag `v1.0.1`, CI success 49022116646 | — |
| **F1** desempenho e números honestos | 🟡 núcleo operante | `2026-12-12-f1.md`, catálogo 8k, `num_predict=4096`; commit `21e219b` (publicado) | **Passo 3** (conjunto real 150–250 pares) e **Passo 4** (benchmark final, `gate`, `dist/`) |
| **F2** contrato de citação | ✅ | `core/governance.py`, `test_f2_contrato_citacao.py`, navegador; commit `80d1e39` | — |
| **F3** pipeline fora da interface | ✅ | `core/pipeline.py`, `FONTES`, `test_f3_pipeline.py`, navegador; commit `48ca2ee` | opcional: migrar mais helpers de `app.py` |
| **F4** verificação de conteúdo e busca híbrida | ✅ | `core/content_verifier.py` (milhar PT, marcadores e topônimos), RRF com **três sinais** (lexical + bigramas + `bge-m3`) e **verificação de implicação** (`core/nli_verifier.py`: SIM/NAO/INCERTO no LLM local, cache, degradação honesta, HOLD `contradicao_semantica`); commits `184f2e2`, Ondas 0–2 | — (a calibração 60/40 acompanha o **Passo 3** da F1: depende do conjunto real) |
| **F5** mapa geológico oficial | ✅ | `services/mapa_geologico_service.py` sobre `geoserver/ows` + fixture real, ocorrências minerais, cache versionado, tabelas de litologia/idades e **polígonos no mapa do Dossiê** (`pydeck`); commits `b68fbf5`, Onda 0 e Onda 1 | — |
| **MVP** dossiê de área (D0–D4) | ✅ | `core/dossie_service.py`, `ui/pages/dossie.py`: **10 passos reais** (ocorrências, ANM, ANA, SIAGAS, RAG e RIGeo, com recorte por raio), 6 seções, lacunas por código, `.md`/`.geojson`/`.jsonl`; commits `0dcbee3` e Onda 5 | — (fontes municipais dependem de ocorrências no entorno ou de município informado) |
| **F6** dashboard novo | ✅ | `ui/tema.py`, sidebar enxuta, rodapé traduzido, atalho do Dossiê, faixa de telemetria; `Inter.woff2` embutida (`ui/fontes.py`), modal de 1ª abertura (`ui/onboarding.py`), `st.status(type="step")`, gaveta que fecha, auditoria axe em 1366×768 e **`st.navigation` com URL por página** (`app_pages/`, `ui/pages/shell.py`); commits `0dcbee3`, Ondas 0, 3 e 4 | — |
| **F7** figuras e tabelas | ✅ | `services/vision_service.py` (qwen3-vl por página, cache por SHA-256, OCR cruzado e selo `revisar`) e `ui/visao_documentos.py` no painel Dados; testes `test_f7_visao.py`; commits da Onda 6 | — |
| **F8** modelo v3 com RAFT | ⬜ | — | depende do **Passo 3** (conjunto real congelado) e **Passo 4** (F1 fechada) |
| **F9–F11** v1.1–v1.3 | ⬜ | — | petrologia, SIG, plataforma |
| **Trilha de especialistas** | 🟡 protocolo pronto | `F1_CONJUNTO_REAL.md` | dados, anotação, revisor |

---

## 3. F0 — concluída

- Correções de credibilidade, CI, Ruff, kit de auditoria e linha de base nos dois perfis.
- Remoção do legado `database/` e do `database_service.py`; `pypdf` fora do bundle.
- Contagem única de testes: **836 no Windows / 821 no Linux** (CI de 2026-12-09).
- Tag `v1.0.1` em `5c376d1`; merge em `main` `358b146`; CI da `main` verde.
- Evidência: [auditoria/2026-12-09-f0.md](2026-12-09-f0.md).

---

## 4. F1 — o que foi feito

### 4.1 Código

| Item | Status | Evidência |
| --- | --- | --- |
| **F1.1** contexto e `num_predict` centralizados | ✅ | `OLLAMA_NUM_CTX=32000`, `OLLAMA_NUM_CTX_CURTO=4096`, `OLLAMA_NUM_PREDICT=4096`; commit `388cd01` |
| **F1.2** template de chat corrigido | ✅ | `template_qwen3.jinja`; thinking desligado por padrão; gerador de Modelfile com TEMPLATE/stop/num_predict; commit `06ba5d2` |
| **F1.3** `num_predict` da síntese | ✅ | 4096; benchmark com `--ollama-num-ctx`; commit `388cd01` |
| **F1.4** fontes em paralelo + prazo global | ✅ | ANA, Web, OpenAlex, GeoSGB, ANM, Macrostrat, SIAGAS e GEOSSIT; internacional com prazo próprio; commits `b5cd5fd`, `86b87db`, `532b6f7`, `76cea36` |
| **F1.5** telemetria por fonte | ✅ | `dados["_telemetria_fontes"]` com estado e duração; commit `ed55a47` |
| **F1.6** memória | ✅ (política) | `OLLAMA_KEEP_ALIVE_AUXILIAR=5m`, `OLLAMA_MAX_LOADED_MODELS=2`, `keep_alive_do_modelo()`; commit `3ed3091` |
| **F1.7** schema/reparo/abstenção | ✅ | `ESQUEMA_GOVERNANCA`, reparo único, HOLD explícito; commit `d9dacf9` |
| **F1.8** benchmark dos quatro sistemas | 🟡 | base Q4, v2 Q4, v2 F16 e oráculo medidos; falta o conjunto real |

### 4.2 Benchmark (split de teste, 50 casos, 25 pares, seed 42)

| Sistema | Acurácia | Esquema | Parsing | p50 | p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `qwen3:4b` base | **56%** (28/50) | 96% | 0% | 2.673 ms | 3.013 ms |
| `nexusgeo-qwen3-4b-v2-q4` | 52% (26/50) | **98%** | 0% | 2.603 ms | 2.814 ms |
| `nexusgeo-qwen3-4b-v2-f16` | 52% (26/50) | 92% | 4% | 2.864 ms | 16.325 ms |
| v2 Q4 com `think=true` | 54% (27/50) | 96% | 2% | 2.612 ms | 2.824 ms |
| oráculo determinístico | 100% | 100% | 0% | 0,1 ms | 0,6 ms |
| histórico 2026-11-25 (template antigo) | **62%** (31/50) | 100% | 0% | 2.681 ms | 2.995 ms |

Por tarefa:

| Sistema | Governança (14) | Sondagem (18) | Workflow (18) |
| --- | ---: | ---: | ---: |
| base | 4 | 12 | 12 |
| v2 Q4 | 4 | 8 | 14 |
| v2 F16 | 4 | 10 | 12 |
| v2 Q4 + think | 5 | 8 | 14 |

### 4.3 O que os números mudaram no plano

1. **O 62% está retirado.** O relatório antigo foi preservado; a comparação caso a caso dá 24 acertos nos dois, 7 só no antigo e 2 só no novo (McNemar p ≈ 0,18). A diferença é de decodificação/template.
2. **A quantização não explica o gap.** Q4 e F16 empatam em 52%.
3. **O fine-tune tem ganho localizado e perda maior.** +2 em workflow, −4 em sondagem, 0 em governança.
4. **O oráculo é 100%.** O modelo ainda está longe do teto; reforça a decisão da F2 de tirar do modelo o que o código já calcula (veredito, espessura).
5. **O default do app deve ser a base até a v3.** O v2 fica selecionável.
6. **O benchmark sintético não basta.** O conjunto real/humano é obrigatório para o portão.

### 4.4 Latência (GPU, 10 perguntas, 1 repetição)

| Cenário | p50 total | p95 total |
| --- | ---: | ---: |
| F0 baseline | 12.976 ms | 37.829 ms |
| sequencial | 11.654 ms | 62.264 ms |
| paralelo | 12.647 ms | 63.249 ms |
| paralelo + prazo no internacional | **12.308 ms** | **42.335 ms** |
| idem, `OLLAMA_NUM_CTX=8192` | 13.534 ms | 40.754 ms |

O prazo global cortou o pior caso do p09 de 63,2 s para 42,3 s, mas **não** entregou os −40% de p50. O gargalo é a geração/síntese; reduzir contexto não ajudou.

### 4.5 Auditoria

- Navegador offline: `pytest tests/e2e -m "e2e and not gate"` → **3 passed**, 1 deselected; capturas em `auditoria/capturas/f1/`.
- O caso real (`gate`) exige Ollama/APIs e fica para o portão.
- Relatórios versionados em `finetuning/relatorios/benchmark_*_f1*` e `auditoria/relatorios/2026-12-12-f1-latencia-*`.
- Auditoria completa: [auditoria/2026-12-12-f1.md](2026-12-12-f1.md).

---

## 5. O que falta na F1 (portão)

| Pendência | Critério de aceite |
| --- | --- |
| **Conjunto real/humano** | 150–250 pares; 30–50% real/humano; zero PII; dupla anotação em 10–20% com kappa ≥ 0,6; manifesto com hashes e licenças |
| **Desafio de falhas reais** | 50–100 casos, nunca usados em treino |
| **Meta de latência** | Aceitar a meta revisada (p50 ≈12,3 s / p95 ≈42,3 s no GPU) **ou** concluir a otimização de geração |
| **Otimização de geração** | Autorizada, mas pausada; precisa de uma frente concreta (ver §8) |
| **Auditoria `gate`** | Pergunta real com Ollama/APIs, sem regressão visual |
| **Relatório final** | IC por bootstrap, McNemar por par, por tarefa/idioma/família |

**O portão da F1 não está fechado.** O plano original previa 8,5–10 semanas para F0–F4; a F1 consumiu mais tempo por causa da correção do benchmark e da latência.

---

## 6. Auditoria independente de 2026-12-13 (F2–F6)

Auditoria cética sobre o intervalo `c88d7fa..b50ee5d`: código, diffs, documentação,
testes e execução real (terminal e navegador). Oito achados foram reproduzidos e
corrigidos; a suíte passou de **884 para 895 testes** e o `ruff` de 5 avisos para
**zero**. Commits: `b68fbf5` (F5), `184f2e2` (F4), `0dcbee3` (F6/D4), `a29abc9` (docs).

| # | Achado (antes) | Correção aplicada | Evidência |
| --- | --- | --- | --- |
| 1 | O atalho “Gerar dossiê” derrubava o app: modal e aba criavam `f6_dossie_modo` no mesmo run (`StreamlitDuplicateElementKey`) | Modal removido; o atalho troca de aba por flag consumida antes de `st.tabs` | `TestAtalhoDoDossie` e `capturas/f6/01_home.png` |
| 2 | A F5 apontava para ArcGIS REST inexistente: `/arcgis/rest/*` respondia **HTTP 404** em todas as rotas testadas | Conector reescrito sobre **WFS 2.0** (`geoserver/ows`), camadas `geosgb:litoestratigrafia_*` e ocorrências minerais | `fixtures/sgb_litoestratigrafia_1m_manaus.json`; teste F5 com resposta real |
| 3 | O Dossiê registrava 6 passos como “vazio” sem consultar, escrevia 3 seções fixas e a seção Lacunas afirmava ausência falsa | Passos 4–8 → `nao_executado`; seções 4–5 “não avaliado”; passo 3 e seção 3 com dados reais do GeoSGB | `core/dossie_service.py`; `test_f6_ui_dossie.py` |
| 4 | O verificador rebaixava `PASS`→`HOLD` em PT-BR (`1.250 m` ≠ `1250 m`) e só checava o primeiro `[E-...]` da frase | Variantes de milhar nos dois sentidos + verificação contra todos os ids citados | `core/content_verifier.py`; 3 testes de regressão |
| 5 | A faixa de status por fonte nunca renderizava: lia `roteamento["telemetria_fontes"]`, mas o produtor gravava `dados["_telemetria_fontes"]` | `anexar_telemetria_fontes` converte dict→lista no pipeline | `core/pipeline.py`; `capturas/f6/11_consulta.png` |
| 6 | Rodapé e página do Dossiê com texto fixo em PT (violação da regra de i18n); 20 chaves `fonte_*` viraram código morto | 60+ chaves `f6_*`/`dossie_*` em PT/EN; checkbox do popover usa a chave canônica | `utils/i18n.py`; `test_idioma_apptest.py`; `capturas/f6/10_en.png` |
| 7 | 5 avisos novos de lint (3×F401, 2×B905), quebrando a linha de base zero da F0 | Imports removidos, `zip(strict=True)` e remoção do `html_cabecalho_veredito` (redundante com `renderizar_badges`) | `ruff check .` limpo |
| 8 | Presets e popover divergiam: o checkbox `f6_pop_*` ficava preso no valor da primeira renderização | `key` canônica no checkbox; preset e popover compartilham o estado | `app.py`; testes de idioma |

**Onda 0 concluída (2026-12-13):** fonte Inter embutida, modal de 1ª abertura com
persistência, `st.status(type="step")` na consulta, gaveta que fecha ao dispensar,
topônimos no verificador, SHA-256 efetivo e tabelas de litologia/idades no Dossiê.

**Onda 1 concluída (2026-12-13):** `bge-m3` como terceiro sinal do RRF (com cache de
embeddings e degradação para o lexical), geometria `MultiPolygon` do WFS renderizada no
mapa do Dossiê e legenda da busca semântica no painel de fontes.

**Onda 2 concluída (2026-12-13):** verificação de implicação (NLI) no LLM local —
SIM/NAO/INCERTO com `think=False`, cache por (modelo, afirmação, evidência), limite de
3 afirmações por resposta e rebaixamento para HOLD com `contradicao_semantica`;
qualquer falha vira INDISPONIVEL e não muda o veredito. Medido: 5/5 casos corretos,
~0,6 s por afirmação com o modelo quente.

**Onda 3 concluída (2026-12-13):** auditoria de acessibilidade com axe-core em
1366×768 nas quatro abas e na resposta do chat. Um defeito real (contraste dos
botões primários: 2,46:1 normal e 3,43:1 desabilitado) foi corrigido com fundo
#00738A (5,3:1) e teste de guarda. Sobra o `aria-required-children` do controle de
atribuição do mapbox-gl (biblioteca de terceiros; suprimi-lo violaria a licença).

**Onda 4 concluída (2026-12-13):** `st.navigation` substitui as quatro abas. As
páginas viram arquivos em `app_pages/` e executam o corpo registrado pelo shell
(`ui/pages/shell.py`), sem mover as ~160 linhas de corpo nem duplicar o estado da
sidebar; cada página tem URL própria (`/dossie`, `/mapa`, `/dados`), o `aba_navegacao`
desaparece e o rodapé de chat passa a existir só na Consulta. Descoberta: nesta
versão o `url_path` do objeto devolvido por `st.navigation` vem vazio, então a
identidade da página é o título. Três fluxos de `AppTest` foram reescritos para
`switch_page`; a suíte segue em **957 testes** e o axe continua sem violações.

**Onda 5 concluída (2026-12-13):** o Dossiê passou a executar os dez passos. Os
passos 4–8 ligam ANM (SIGMINE), ANA (HidroWeb), SIAGAS/RIMAS, o RAG do acervo e
o RIGeo, sempre recortando os registros pelo raio do dossiê (haversine) e
registrando o estado honesto de cada fonte. Quando falta insumo — sem ocorrência
que identifique município ou substância — o passo fica `nao_executado` **com o
motivo** e a seção diz por que não foi avaliada; nada é apresentado como 'sem
registros' sem consulta. Os conectores são injetáveis, então a suíte cobre os
caminhos sem rede. Medição no ponto de Manaus: 7/10 passos executados, 3 não
avaliados (sem município nas ocorrências), RIGeo com 5 estudos — **966 testes** e
`ruff` limpo.

**Onda 6 concluída (2026-12-13):** a F7 entrou com a leitura visual (tabelas e
figuras por página, `revisar` explicado, cache e OCR cruzado) e o painel em Dados.
Na mesma onda: campo de **município/UF** no Dossiê (as fontes municipais passam a
funcionar sem ocorrências), `</think>` só é removido no começo do texto (não corta
mais resposta legítima), o stream filtra as tags antes do `ao_token` e as ~400
linhas mortas de `_detalhar_consulta`/`_detalhar_recuperacao` saíram — **991 testes**
e `ruff` limpo.

**Continua em aberto (backlog declarado):** calibração 60/40 (acompanha o Passo 3
da F1) e a migração `v1→v2` nominal; depois F8 (v3 RAFT) e F9–F11.

---

## 7. Sequência revisada (o que já foi feito e o que falta)

### Etapa 1 — fechar a F1 (`fase/f1-desempenho`, congelada em `21e219b`)
- ✅ **Passo 1:** repositório higienizado, padrão `qwen3:4b`, catálogo 8k e docs reconciliados (`fe0da6f`).
- ✅ **Passo 2:** `num_predict=4096` restaurado após checagem real (5/10 truncamentos com `2048`) + instrução de saída direta (`21e219b`).
- ⬜ **Passo 3 — teste cego humano:** produzir o conjunto real/humano (150–250 pares, 30–50% reais + 50–100 casos de desafio, dupla anotação com κ ≥ 0,6) conforme [F1_CONJUNTO_REAL.md](F1_CONJUNTO_REAL.md) e matriz de cobertura por perfis, fontes e regiões.
- ⬜ **Passo 4 — fechamento F1:** rodar benchmark final no conjunto real e desafio, auditoria `gate` com Ollama/APIs, relatório final (bootstrap + McNemar) e rebuild dos artefatos em `dist/` (`packaging\build_installer.ps1`).

### Etapa 2 — F2 contrato de citação (`fase/f2-contrato-citacao`, `80d1e39`)
- ✅ Decisão fechada: **Opção B + `DERIVED`**.
- ✅ Marcadores `[E-...]`, classificação determinística e `DERIVED` implementados em `core/governance.py`.
- ✅ Filtro de `<think>`/`</think>` solto em `services/llm_service.py` e migração retrocompatível `v1 -> v2` em `services/history_db.py`.

### Etapa 3 — F3 pipeline (`48ca2ee`)
- ✅ `core/pipeline.py`, registro `FONTES` (11 fontes) e worker assíncrono sem `st.session_state`, integrado ao `app.py`.

### Etapa 4 — F4 verificação e busca híbrida (`c5017f0`, `184f2e2`)
- ✅ Verificador determinístico (`core/content_verifier.py`: medidas, escalas, CIM, processos) + busca híbrida `fusao_rrf` e índice SHA-256 (`services/rag_service.py`).
- ✅ Correção de falso positivo: milhar PT/EN normalizado e frase verificada contra todos os `[E-...]` citados.
- ✅ **Concluído nas Ondas 0–2:** topônimos no verificador, SHA-256 efetivo, `bge-m3` como terceiro sinal do RRF e NLI (`core/nli_verifier.py`). **Falta:** apenas a calibração 60/40, que depende do conjunto real da F1.

### Etapa 5 — F5, MVP Dossiê (D4) e F6 (`7a31cb2`, `aa3dc3b`, `b50ee5d`; correções `b68fbf5`, `0dcbee3`)
- ✅ **F5 operante:** `services/mapa_geologico_service.py` consulta a litoestratigrafia oficial por WFS 2.0 (CRS, escala, cache, fixture real) e as ocorrências minerais por `geosgb:ocorrencias_recursos_minerais`. **Falta:** polígonos reais no mapa e tabelas Litologia/Datações.
- ✅ **MVP Dossiê (D4) honesto:** `core/dossie_service.py` e `ui/pages/dossie.py` (plano fixo 10 passos, teto por escala 1:250.000, 6 seções, `.md`/`.geojson`/`.jsonl`), com a seção Lacunas nunca afirmando ausência sem consulta. **Concluído na Onda 5:** os dez passos consultam GeoSGB, ANM, ANA, SIAGAS, RAG e RIGeo, com recorte por raio e município opcional no formulário.
- ✅ **F6 dashboard:** `ui/tema.py`, `.streamlit/config.toml`, sidebar enxuta, rodapé unificado e traduzido (`Presets` + `Ajustar` + Perfil + Fluxo), gaveta `[E-...]` e faixa de telemetria. **Concluído nas Ondas 0 e 3–4:** `Inter.woff2` embutida, modal de 1ª abertura, `st.status(type="step")`, auditoria `1366×768` + `axe-core` e `st.navigation` com `app_pages/`.

### Etapa 6 — F7 e F8
- ✅ **F7 (Onda 6):** `qwen3-vl` por página, OCR cruzado, marca `"revisar"` explicada e cache; painel no Dados. **Falta:** triagem automática de páginas sem figura (hoje todas as páginas com imagem entram, até 3).
- ⬜ **F8:** modelo v3 com RAFT (loss só na resposta, `max_seq` medido, split disjunto, F16 + Q4, gate contra base), **bloqueado até o Passo 3 e Passo 4 da F1**.

### Etapa 7 — F9–F11
- ⬜ F9 petrologia determinística + grafo, F10 SIG avançado (`pydeck`, `.gpkg`/`.shp`), F11 FastAPI/plataforma (só após o portão da F4).

---

## 8. Otimização de geração (autorizada, pausada)

O que os dados mostram: o p50 é dominado pelo LLM, não pelas fontes. Candidatos, em ordem de custo/benefício:

1. **Orçamento de saída por tipo de resposta** — respostas factuais curtas com `num_predict` menor; sínteses longas mantêm 4096.
2. **Encurtar o prompt de síntese** — remover seções não usadas por perfil; medir tokens de prompt.
3. **Cache de síntese** — reutilizar respostas para perguntas idênticas no mesmo turno/sessão.
4. **Pré-processar o contexto** — resumir trechos antes de enviar ao LLM; reduzir prefill.
5. **Avaliar um modelo menor para triagem** — `qwen3:1.7b`/4B só para intenção, deixando a síntese para o 4B.

Nenhuma dessas frentes foi iniciada; a decisão de qual atacar primeiro fica com você.

---

## 9. Decisões pendentes

1. **Latência:** aceitar a meta revisada ou priorizar a otimização de geração.
2. **Conjunto real:** autorizar a cópia sanitizada do histórico (já autorizada em tese), indicar trechos públicos e o revisor geólogo.
3. **Default do app:** confirmado `qwen3:4b` até a v3 (com terceira via: manter `qwen3:4b` + concisão/orçamento de saída).
4. **F2:** escolhida a opção **B** (código classifica tudo e calcula o veredito; modelo redige) com implementação de **`DERIVED`**.
5. **F6:** apresentar as novas orientações de UI antes de qualquer implementação.

---

## 10. Riscos e mitigação

| Risco | Mitigação |
| --- | --- |
| Conjunto real não fica pronto | Começar pelo histórico sanitizado; congelar o teste antes de qualquer treino |
| Meta de latência inatingível | Revisar a meta com os números da F1 ou atacar geração |
| v2 continuar como default por inércia | Trocar para `qwen3:4b` até a v3 |
| F4 verificar com a mesma família | MiniCheck/NLI fora do Qwen; calibração separada |
| F6 estourar o prazo | Parar e pedir as orientações antes; cortar de baixo para cima |
| F8 repetir o truncamento do v2 | `max_seq` medido, loss só na resposta, script de truncamento |
| Escopo grande demais | F0–F4 como compromisso firme; F5–F11 replanejadas após a F4 |

---

## 11. Índice de evidências

- [auditoria/2026-12-12-f1.md](2026-12-12-f1.md) — auditoria da F1.
- [auditoria/F1_CONJUNTO_REAL.md](F1_CONJUNTO_REAL.md) — protocolo do conjunto real.
- [auditoria/2026-12-09-f0.md](2026-12-09-f0.md) — fechamento da F0.
- `finetuning/relatorios/benchmark_qwen3_4b_v2_teste_f1.json`
- `finetuning/relatorios/benchmark_nexusgeo_v2_teste_f1.json`
- `finetuning/relatorios/benchmark_nexusgeo_v2_f16_teste_f1.json`
- `finetuning/relatorios/benchmark_nexusgeo_v2_teste_f1_think.json`
- `finetuning/relatorios/benchmark_oraculo_v2_teste_f1.json`
- `finetuning/relatorios/benchmark_nexusgeo_v2_teste_2026-11-25.json` (histórico 62%)
- `auditoria/relatorios/2026-12-12-f1-latencia-*.json`
- `auditoria/capturas/f1/`
- `auditoria/capturas/f6/` — home, dossiê, seções, EN e resposta com faixa de telemetria (auditoria de 2026-12-13).
- `auditoria/PLANO_ACAO_ATUALIZADO_2026-12-13.pdf` — versão para leitura, gerada por `auditoria/render_plano_pdf.py` (Markdown → HTML → Chrome headless).
- `tests/fixtures/sgb_litoestratigrafia_1m_manaus.json` — resposta real do WFS do SGB usada no teste offline da F5.
- Commits principais: `06ba5d2`, `388cd01`, `d9dacf9`, `ed55a47`, `b5cd5fd`, `86b87db`, `532b6f7`, `76cea36`, `3ed3091`, `213130e`, `358b146`, `80d1e39`, `48ca2ee`, `c5017f0`, `7a31cb2`, `aa3dc3b`, `b50ee5d`, `b68fbf5`, `184f2e2`, `0dcbee3`, `a29abc9`.
