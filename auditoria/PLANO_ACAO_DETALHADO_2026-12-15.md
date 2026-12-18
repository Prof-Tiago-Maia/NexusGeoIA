# Plano de ação detalhado — NexusGeo IA (arquivo histórico)

> **Arquivo histórico, não é o plano vigente.** Este documento preserva o conteúdo detalhado do plano até 2026-12-15 como registro de evidências. O roteiro atual, em modo solo, está em [PLANO_ACAO_ATUALIZADO_2026-12-13.md](PLANO_ACAO_ATUALIZADO_2026-12-13.md). O nome do arquivo de origem foi mantido lá para não quebrar links; este arquivo não deve ser atualizado.

**Data:** 2026-12-15 (revisado com a análise verificada dos ativos Hugging Face e a Etapa 5 de otimização de geração; histórico de 2026-12-14 preservado)  
**Base:** plano original de 12 fases (F0–F11) + MVP D0–D4 + trilha de avaliação com especialistas, acrescido das revisões externas, dos resultados medidos na F1, da especificação de interface F6, do relatório de auditoria de 2026-12-13, da atualização documental/UI de 2026-12-14 e da verificação dos repositórios Hugging Face candidatos (2026-12-15).  
**Estado:** F0 concluída; F1 congelada em `fase/f1-desempenho` (`21e219b`, **publicada** em `origin`) aguardando **Passos 3 e 4** (conjunto real + gate + `dist/`); F2–F7 implementadas, auditadas e consolidadas na release **`v1.0.1`** com documentação científica RSE bilíngue, **12 novos screenshots reais**, correções de UI (`KeyError: 'derived'` e i18n da tela inicial), **1037 testes unitários offline selecionados** (`1041 coletados`, `4 e2e` desselecionados; `DB_INTOCADO=True`), `auditoria_estatica.py` (`PASS`, 161 módulos atuais), `verificar_documentacao.py` (`OK`) e `ruff check .` sem avisos; as **Ondas 0 a 6** estão concluídas — **F4, F5, F6, F7 e o MVP Dossiê fecharam**; **Etapa 5** (`generation_optim.py`), **HF-0**, **HF-1 (offline + Trilha A)** e **HF-2 (spike + portão de qualidade)** executados em 2026-12-15.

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
- **Consolidação RSE e Auditoria Visual de 2026-12-14 (`v1.0.1`):** atualização da versão canônica para `1.0.1` (`config.py`, `installer.iss`, `utils/i18n.py`, `CITATION.cff`, `CHANGELOG.md`, `AGENTS.md`), reestruturação bilíngue completa (`README.md`/`README.en.md` com Mermaid, `docs/METODOLOGIA.md`/`METHODOLOGY.md`, `docs/REFERENCIAS.md`/`REFERENCES.md`, `PROTOCOLO_PESQUISA.md`/`PROTOCOLO_PESQUISA.en.md`, `docs/MANUAL_USUARIO.md`/`USER_GUIDE.md`), criação de `CONTRIBUTING.md`, `SECURITY.md` e `CODE_OF_CONDUCT.md`, captura de **12 novos screenshots reais** (`1366×860` PT-BR/EN) e correção imediata de 2 regressões detectadas na UI (`KeyError: 'derived'` em `ui/workstation_layout.py` e i18n da tela inicial em `app.py`).
- **Análise de ativos Hugging Face (2026-12-15):** decisão registrada na §12 após consulta aos cartões, licenças, configurações e inventários de arquivos no Hugging Face: **GeoRAG-QA** (CC-BY-NC-4.0, 938 QA) adotado somente como benchmark offline não comercial; **GeoGPT-QA/CoT-QA** (CC-BY-4.0) apenas como candidato condicional para a F8 depois dos Passos 3 e 4 da F1; **GeoReranker** (MIT, ~2,27 GB FP32) condicionado a piloto ONNX opcional com medição de ganho, latência e memória; **GOT-OCR2_0** fora do runtime; **SwinV2** rejeitado para produção (**accuracy 0,245** no cartão); **DeiT** (10 classes, 80,54%, 22 MB) bloqueado por ausência de licença declarada; **GeoEmbedding 7B** e LLMs 70B/72B descartados do runtime.
- **O que ainda falta (portões e próximas fases):** Passos **3 e 4** da F1 (conjunto real/humano, benchmark final, auditoria `gate` e rebuild `dist/` para `v1.0.1`); na F4, apenas a calibração 60/40, que acompanha o Passo 3 da F1; na F5, nada (fechada na Onda 1); na F6, nada (fechada na Onda 4); na F7, nada (fechada na Onda 6). O **Dossiê** está completo: os dez passos consultam fontes reais e degradam com motivo explícito quando falta insumo. E as fases **F8 (v3 RAFT)** e **F9–F11**. A nova trilha **HF-0…HF-5** (§12) é paralela e condicional: não antecipa nem desbloqueia F8/F9 e não altera o runtime nem o bundle nesta revisão.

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
| **Trilha Hugging Face (HF-0…HF-5)** | 🟡 HF-0/HF-1(A)/HF-2 executados | `DECISOES_HUGGINGFACE.md`, `georag_trilha_a_2026-12-15.md`, `reranker_gate_2026-12-15.md` (`NEXUSGEO_RERANKER=0`) | Trilha B do HF-1 (corpus real); otimização de latência do HF-2; HF-3/HF-4 condicionados aos portões; HF-5 sem prioridade |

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
linhas mortas de `_detalhar_consulta`/`_detalhar_recuperacao` saíram — **1037 testes selecionados**
e `ruff` limpo.

**Consolidação RSE e Auditoria Visual (2026-12-14):** versão oficial elevada para `v1.0.1` em `config.py`, `utils/i18n.py`, `packaging/installer.iss`, `CITATION.cff` e `CHANGELOG.md`; documentação científica RSE bilíngue (`PT-BR`/`EN`) completa sem links quebrados ou documentos órfãos; 12 novos screenshots reais da UI F6/F7/Dossiê (`docs/images/`); `CONTRIBUTING.md`, `SECURITY.md` e `CODE_OF_CONDUCT.md` criados; e correção imediata de `KeyError: 'derived'` em `ui/workstation_layout.py` (`coletar_evidencias`) + i18n `f6_fontes_ativas_contagem` em `app.py`, validados com **1037 testes unitários offline selecionados** (`1041 coletados`, `4 e2e` desselecionados; `DB_INTOCADO=True`), `auditoria_estatica.py` (`PASS`, 148 módulos) e `ruff check .` limpo.

**Continua em aberto (backlog declarado):** Passos 3 e 4 da F1 (conjunto real + `gate` + rebuild `dist/` para `v1.0.1`), calibração 60/40 da F4 (acompanha o Passo 3 da F1) e a migração `v1→v2` nominal; depois F8 (v3 RAFT) e F9–F11.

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
- ✅ **F7 (Onda 6):** `qwen3-vl` por página, OCR cruzado, marca `"revisar"` explicada e cache; painel no Dados. **Triagem automática de páginas sem figura concluída em 2026-12-15** (imagem/desenho relevante; ruído decorativo e texto puro são ignorados; até 3 páginas visuais).
- ⬜ **F8:** modelo v3 com RAFT (loss só na resposta, `max_seq` medido, split disjunto, F16 + Q4, gate contra base), **bloqueado até o Passo 3 e Passo 4 da F1**. Os datasets GeoGPT-QA/CoT-QA são candidatos condicionais apenas após esse portão (§12, HF-3), com filtragem, proveniência e controle de contaminação; não substituem o conjunto comportamental nem o split congelado.

### Etapa 7 — F9–F11
- ⬜ F9 petrologia determinística + grafo, F10 SIG avançado (`pydeck`, `.gpkg`/`.shp`), F11 FastAPI/plataforma (só após o portão da F4). Para classificação visual de minerais na F9, **não adotar o SwinV2 atual** (accuracy 0,245) nem o DeiT enquanto a licença não for esclarecida; ver §12, HF-4.

---

## 8. Otimização de geração (executada em 2026-12-15)

O que os dados mostram: o p50 é dominado pelo LLM, não pelas fontes. A Etapa 5 foi executada com o que era seguro e mensurável, sem alterar o modelo padrão nem o contrato de citações:

1. **Orçamento de saída adaptativo — ✅ implementado:** respostas factuais curtas sem evidências usam `NEXUSGEO_NUM_PREDICT_CURTO` (padrão `1536`); perguntas amplas, longas ou com evidências mantêm `4096` (evita o truncamento observado com 2048). Controlável por `NEXUSGEO_ORCAMENTO_ADAPTATIVO=0`.
2. **Prompt de síntese mais enxuto — ✅ implementado:** fontes presentes sem registros deixam de gerar blocos longos por fonte e viram uma única linha-resumo; fontes com registros mantêm as instruções específicas. Medido: **9.466 → 7.432 caracteres** (−21,5%; ~1.858 tokens aprox.) no cenário de todas as fontes vazias; fontes reais (SGB + documento) ficam em 8.039 caracteres.
3. **Cache de síntese — ✅ implementado:** cache LRU/TTL em memória (padrão 64 entradas / 1800 s), chave SHA-256 de modelo, mensagens, opções e prompt; nada em disco; erros/vazios não entram; em cache hit o `ao_token` recebe o texto para preservar o streaming. Controlável por `NEXUSGEO_CACHE_SINTESE=0`; desligado automaticamente sob pytest. Medição com Ollama local (`qwen3:4b`, pergunta curta): chamada fria **18.263,81 ms** (inclui aquecimento do modelo) e cache hit **0,08 ms**.
4. **Pré-processar o contexto — ⏸️ não alterado:** resumir trechos antes do LLM pode afetar fidelidade/evidências; o catálogo já tem teto de 8.000 tokens. Fica como experimento futuro com avaliação de grounding.
5. **Modelo menor de triagem — ✅ suportado, não medido:** `NEXUSGEO_MODELO_TRIAGEM` permite usar outro modelo apenas na classificação de intenção, mantendo o modelo escolhido na síntese; `qwen3:1.7b` não está instalado, então não houve benchmark.

**Evidências:** `services/generation_optim.py`, `services/llm_service.py`, `core/prompt_manager.py`, `tests/test_otimizacao_geracao.py` (14 testes), `auditoria/benchmarks/medir_geracao.py` e [geracao_otimizacao_2026-12-15.md](relatorios/geracao_otimizacao_2026-12-15.md).

---

## 9. Decisões pendentes

1. **Latência:** aceitar a meta revisada ou priorizar a otimização de geração.
2. **Conjunto real:** autorizar a cópia sanitizada do histórico (já autorizada em tese), indicar trechos públicos e o revisor geólogo.
3. **Default do app:** confirmado `qwen3:4b` até a v3 (com terceira via: manter `qwen3:4b` + concisão/orçamento de saída).
4. **F2:** escolhida a opção **B** (código classifica tudo e calcula o veredito; modelo redige) com implementação de **`DERIVED`**.
5. **F6:** apresentar as novas orientações de UI antes de qualquer implementação.
6. **Ativos Hugging Face (§12):** aprovados GeoRAG-QA como benchmark offline não comercial e piloto condicional do GeoReranker ONNX; F8 aguarda os Passos 3 e 4 da F1; SwinV2 rejeitado para produção; DeiT bloqueado por licença; GOT-OCR2_0 fora do runtime.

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
| Dados externos do Hugging Face contaminarem benchmarks ou trazerem licença incompatível | Não versionar nem empacotar datasets; registrar licença e SHA-256; separar `dev`/`teste`; revisão de licença antes de qualquer uso em F8/F9 (§12) |
| Reranker ONNX quebrar portabilidade ou latência em CPU | Opcional, desligado por padrão, download sob demanda com SHA-256, fallback ao RRF e portão de ganho/latência/memória (§12, HF-2) |
| Classificador mineral com métrica fraca virar `OBSERVED` | Só adotar modelo com licença e acurácia validadas; predição sempre `INFERRED`, com top-k, abstenção e confirmação humana (§12, HF-4) |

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

---

## 12. Ativos Hugging Face — análise verificada e recomendações de implementação (2026-12-15)

Esta seção substitui o diagnóstico preliminar do PDF de análise de repositórios
do Hugging Face por dados verificados diretamente nos cartões, configurações e
inventários de arquivos da plataforma em **2026-12-15**. Nenhuma alteração de
runtime, bundle ou dependência foi feita nesta revisão: as decisões abaixo são
recomendações de implementação com portões de aceite.

### 12.0 Status de execução (2026-12-15)

- **HF-0 — concluído:** registro em [DECISOES_HUGGINGFACE.md](DECISOES_HUGGINGFACE.md) e ajuste do `.gitignore` para permitir apenas o harness versionado, mantendo `auditoria/benchmarks/dados_externos/` e capturas locais ignorados.
- **HF-1 — concluído (offline + Trilha A):** harness em [georag_qa.py](benchmarks/georag_qa.py), baixador em [baixar_georag_qa.py](benchmarks/baixar_georag_qa.py), gerador de predições em [gerar_predicoes_georag.py](benchmarks/gerar_predicoes_georag.py), testes em `tests/test_benchmark_georag_qa.py` (15 testes) e baseline em [georag_qa_baseline_2026-12-15.md](relatorios/georag_qa_baseline_2026-12-15.md). GeoRAG-QA real: 938 itens, split 281 `dev` / 657 `teste`, SHA-256 do Parquet `0c789d63...`. **Trilha A executada** em amostra determinística de 20 itens do teste com `qwen3:4b`: `taxa_citacoes_validas=1,0`, `taxa_respostas_com_citacao_valida=1,0`, `f1_lexico_referencia_medio=0,1519` (respostas longas com raciocínio meta-textual elevaram o tamanho e reduziram o F1); HOLD/NLI não foram avaliados porque as predições não trazem contrato de governança. Relatório em [georag_trilha_a_2026-12-15.md](relatorios/georag_trilha_a_2026-12-15.md); predições ficam em `auditoria/benchmarks/dados_externos/georag_qa/` (ignorado). **Trilha B permanece pendente** de corpus com distratores real; nenhum dado externo foi versionado ou empacotado.
- **HF-2 — concluído (spike + portão de qualidade):** [reranker_service.py](../services/reranker_service.py) opcional, desligado por padrão, com verificação SHA-256, fallback ao RRF e gancho em `services/rag_service.py`; scripts [exportar_georeranker_onnx.py](benchmarks/exportar_georeranker_onnx.py), [spike_reranker.py](benchmarks/spike_reranker.py) e [avaliar_reranker.py](benchmarks/avaliar_reranker.py); testes offline em `tests/test_reranker_service.py`. Exportação real quantizada: 569.849.996 bytes (~543,5 MiB), SHA-256 `02524b93...`. **Portão de qualidade executado (top-10, 50 casos GeoRAG-QA + 12 internos PT/EN, com bge-m3):** GeoRAG-QA nDCG@10 0,9803 → 1,0000 (+0,0197), Recall@5 0,9900 → 1,0000 (+0,0100); interno PT/EN nDCG@10 0,7204 → 0,7677 (**+0,0473**), Recall@5 0,8056 → 0,8472 (**+0,0416**), sem regressão e sem falhas. **Custo em passagens longas reprovou a meta de latência:** tempo médio de reranking **4.346 ms** no GeoRAG-QA e **2.278 ms** no interno (top-10), contra o teto de 800 ms avaliado em textos curtos no spike (p95 377 ms top-20). **Decisão: qualidade aprovada, custo reprovado para passagens longas; flag permanece desligada por padrão e a adoção ativa fica condicionada a otimização/redução de candidatos e nova medição.** Relatórios: [reranker_spike_2026-12-15.md](relatorios/reranker_spike_2026-12-15.md) e [reranker_gate_2026-12-15.md](relatorios/reranker_gate_2026-12-15.md).
- **F7 — pendência fechada:** `services/vision_service.py` agora aplica triagem automática de páginas (imagem grande, desenho vetorial relevante ou agrupamento de barras; ignora texto e ruído decorativo), com testes em `tests/test_f7_visao.py`.

### 12.1 Matriz de decisão verificada

| Ativo / licença verificada | Tamanho / formato | Evidência técnica | Decisão |
| --- | --- | --- | --- |
| [GeoRAG-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoRAG-QA) — **CC-BY-NC-4.0** | Parquet ~798 KB; 938 QA | Inglês; campos `idx`, `question`, `contexts`, `original_ground_truth`; 250 factuais, 250 inferência, 188 multi-documento e 250 condicionais; construído com RAGAS a partir de artigos de acesso aberto | **Adotar somente como benchmark offline não comercial** (HF-1); não empacotar e não usar em produto comercial |
| [GeoGPT-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoGPT-QA) — **CC-BY-4.0** | CSV ~42,5 MB; 40.000 QA | Inglês; metadados bibliográficos (DOI, periódico, autores); gerado com `Qwen2.5-72B-Instruct` (observar também a licença Qwen) | **Candidato condicional para F8** (HF-3), após os Passos 3 e 4 da F1 |
| [GeoGPT-CoT-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoGPT-CoT-QA) — **CC-BY-4.0** | CSV ~226,4 MB; 39.393 itens | Inglês; campo `think` (raciocínio sintetizado); gerado com `DeepSeek-R1-Distill-Qwen-32B` e filtrado com `Qwen2.5-72B-Instruct` | **Candidato condicional para F8** (HF-3); não usar como rótulo de contrato nem antes do portão da F1 |
| [GeoReranker](https://huggingface.co/GeoGPT-Research-Project/GeoReranker) — **MIT** (base BGE-M3, MIT) | `model.safetensors` ~2,27 GB em FP32 | `XLMRobertaForSequenceClassification` (24 camadas, hidden 1024, contexto 8194); cartão declara treino em inglês e desempenho potencialmente inferior em outros idiomas | **Piloto condicional ONNX** (HF-2), opcional e fora do bundle |
| [GOT-OCR2_0](https://huggingface.co/stepfun-ai/GOT-OCR2_0) — **Apache-2.0** | ~1,43 GB; 716 M parâmetros em BF16 | `custom_code` (`trust_remote_code`), dependências de PyTorch/CUDA e código próprio | **Não integrar ao runtime** (HF-5); benchmark offline apenas se houver falha comprovada do OCR atual |
| [SwinV2 mineral](https://huggingface.co/minatosnow/swinv2-base-patch4-window8-256-mineral) — **Apache-2.0** | `pytorch_model.bin` 349 MB | ~282 classes; cartão informa **accuracy 0,245** na avaliação e forte overfitting (loss de validação ~4,4 contra treino ~0,14); só há `.bin` (pickle) | **Rejeitar para produção** (HF-4); no máximo linha de base negativa em relatório |
| [DeiT mineral](https://huggingface.co/DariaZielinska/mineral-classification-deit) — **licença não declarada** | `model.safetensors` 22 MB; 5,5 M parâmetros | 10 classes; acurácia de teste **80,54%**; treinado em subconjunto 2.820 imagens do MineralImage5K-98; cartão não declara licença e o dataset de origem também não apresentou licença na consulta | **Bloqueado por licença** (HF-4); PoC somente após esclarecimento formal |
| GeoEmbedding 7B — **Apache-2.0** | Modelo de 7B parâmetros | Base Mistral-7B; incompatível com o orçamento de RAM/CPU e com o empacotamento portátil | **Descartar do runtime** |
| LLMs GeoGPT 70B/72B e R1-Preview — **licença `other`/contrato próprio** | 30–31 shards `safetensors` | Fora do orçamento de 16 GB e com restrições contratuais | **Descartar do runtime** |

### 12.2 Correções ao diagnóstico preliminar

1. **GeoRAG-QA é não comercial:** a licença CC-BY-NC-4.0 impede uso comercial e exige cuidado com redistribuição. O dataset não pode ser versionado no repositório nem incluído no `.zip`/instalador; uso admitido apenas em pesquisa/avaliação offline.
2. **GeoRAG-QA não é um corpus de recuperação:** `contexts` traz os trechos de referência, não a biblioteca completa com distratores. A calibração de pesos do RRF exige construir um corpus real com negativos; caso contrário, o teste é circular e não mede recuperação.
3. **SwinV2 não é adotável:** a accuracy de 0,245 no cartão inviabiliza a triagem mineral. O PDF omitiu esse número.
4. **DeiT tem mais informação do que o PDF indicou:** a lista de 10 classes e a acurácia de 80,54% estão no cartão; falta a licença, que é bloqueante.
5. **GeoReranker é um cross-encoder grande e treinado em inglês:** o custo em CPU, o tokenizador adicional, o tamanho de ~2,27 GB em FP32 e o risco em PT-BR precisam de piloto medido; não é adição gratuita ao RAG.
6. **Correção de nomenclatura:** onde o PDF citou `qwen3-v1:4b`, o modelo correto é `qwen3-vl:4b`.

### 12.3 Recomendações de implementação

#### HF-0 — Registro de licenças, proveniência e higiene (imediato, sem runtime)

- Manter um registro versionado (por exemplo, `auditoria/DECISOES_HUGGINGFACE.md` ou tabela nesta seção) com URL, commit/revisão, licença, SHA-256, finalidade e decisão para cada ativo externo usado.
- Nunca versionar datasets/baixados nem incluí-los em `dist/`, no `.zip` portátil ou no instalador; confirmar que o `.gitignore` e os scripts de higiene já bloqueiam esses artefatos.
- Quando um dataset for usado em relatório, anexar atribuição e aviso de licença; para CC-BY-NC-4.0, restringir explicitamente a uso não comercial.
- **Aceite:** nenhum arquivo externo no bundle; registro de licenças aprovado; nenhuma dependência nova de runtime.

#### HF-1 — Benchmark offline GeoRAG-QA (F4, curto prazo, sem runtime)

Implementar um harness isolado em `auditoria/benchmarks/` (não importado por `app.py`, `ui/`, `core/` ou `services/`), com conversor offline de Parquet para JSONL. Não adicionar bibliotecas de leitura Parquet ao `requirements.txt`; converter com ferramenta de desenvolvimento e guardar apenas o JSONL derivado fora do controle de versão.

- **Trilha A — grounding/síntese:** usar os `contexts` como evidências numeradas no formato interno `[E-...]` e avaliar suporte das afirmações, taxa de citações válidas, contradições NLI, taxa de `HOLD` e aderência à resposta de referência.
- **Trilha B — recuperação:** executar apenas com corpus real de artigos/documentos e distratores; medir Recall@5, Recall@10, MRR@10 e nDCG@10.
- **Separação metodológica:** dividir `dev`/`teste` antes de qualquer calibração, registrar a semente/split e nunca ajustar pesos e reportar o mesmo conjunto como teste cego.
- **Aceite:** relatório reproduzível de linha de base (JSON + Markdown em `auditoria/relatorios/`), sem alteração de runtime/bundle, com licença e atribuição documentadas. Nenhum ganho pode ser alegado na Trilha B sem corpus válido.

#### HF-2 — GeoReranker ONNX opcional (F4/RAG avançado, condicional)

- **Arquitetura:** segunda etapa opcional após o RRF (`services/rag_service.py`, `fusao_rrf`), reordenando somente o top-N (sugestão: 10–20 trechos) e preservando o contrato de evidências e o cache atual.
- **Ativação:** flag desligada por padrão (por exemplo, `NEXUSGEO_RERANKER=0`); modelo armazenado em cache de dados do usuário com verificação SHA-256; nenhuma chamada de rede durante a consulta. Se o modelo faltar, falhar, estourar tempo ou vier corrompido, devolver a ordem do RRF sem erro visível e registrar o motivo.
- **Exportação:** converter/quantizar em ambiente de desenvolvimento; registrar versão do modelo, hash do arquivo, ferramenta e licenças MIT/BGE-M3. Não importar `torch`/`transformers` no runtime; validar tokenizador mínimo com wheels disponíveis para Windows/Python 3.13 e 3.14.
- **Empacotamento:** não incluir o modelo no bundle ou instalador; se o módulo novo for importado dinamicamente, atualizar o manifesto de `packaging/coleta_interna.py`/`assistente.spec` somente com o código, nunca com o peso.
- **Benchmark e portão de aceite propostos:** comparar com o RRF atual em GeoRAG-QA (inglês) e em conjunto interno representativo PT-BR/EN. Adotar somente se houver ganho de pelo menos **+0,03 absoluto em nDCG@10 ou Recall@5** em ao menos um alvo, sem regressão superior a **0,01** no outro; latência p95 adicional de **até 800 ms** e memória incremental de **até 1 GB** em notebook de referência com 16 GB de RAM; modelo quantizado com **até 1 GB em disco**. Os números são metas iniciais a pré-registrar e revisar após medir a linha de base; se o custo estourar, descartar a adoção e registrar o resultado negativo.
- **Aceite:** testes offline com scorer falso/dublê, fallback comprovado, flag default desligada, relatório de ganho e custo, bundle inalterado.

#### HF-3 — GeoGPT-QA e GeoGPT-CoT-QA apenas na F8 (condicional e tardio)

- **Pré-condição obrigatória:** Passos 3 e 4 da F1 concluídos e conjunto real/behavioral congelado. Não antecipar a F8 nem substituir os dados comportamentais.
- **Uso permitido:** dados suplementares de conhecimento geocientífico após filtragem de idioma/qualidade, deduplicação contra os benchmarks e registro de proveniência/licença CC-BY-4.0 e dos modelos geradores (Qwen).
- **Não usar** os traces `think` do CoT-QA como rótulos de governança, workflow ou sondagem; o alvo comportamental continua sendo o contrato do projeto.
- **Prevenção de contaminação:** separar por fonte e por hash antes de treinar; manter o conjunto de teste comportamental intocado; registrar todos os descartes.
- **Portão:** o modelo v3 só avança se superar o `qwen3:4b` no teste congelado sem piorar governança/sondagem; caso contrário, descartar o uso dos dados externos.

#### HF-4 — F9 classificação mineral (bloqueada até licença e validação)

- **SwinV2:** rejeitado para produção (accuracy 0,245 e overfitting); pode entrar apenas como linha de base negativa em relatório de F9.
- **DeiT:** não adotar enquanto a licença não estiver declarada de forma inequívoca; se esclarecida, limita-se a PoC de 10 classes e 22 MB, ainda sujeito a validação em imagens reais.
- **Se houver modelo candidato aprovado na F9:** exigir validação independente em amostras reais (mão/testemunho), métricas por classe/matriz de confusão, calibração de confiança, abstenção para baixa confiança, top-k com probabilidades e rótulo **sempre `INFERRED`** (nunca `OBSERVED`). Rótulos PT-BR/EN ficam em `utils/i18n.py`; exportação ONNX com teto de tamanho e verificação de hash; fallback se o modelo não estiver disponível.
- **Aceite:** licença documentada, provenance, testes offline com modelo simulado, nenhuma classificação injetada automaticamente em texto ou parecer sem revisão humana.

#### HF-5 — GOT-OCR2_0 fora do runtime

- Não incorporar PyTorch, CUDA, `trust_remote_code` nem 1,4 GB de pesos ao pacote. O OCR atual (RapidOCR + `qwen3-vl:4b`) permanece o caminho oficial.
- Só abrir benchmark offline se houver evidência quantificada de erro recorrente em tabelas/equações geoquímicas; resultado não altera o runtime por si só.

### 12.4 Ordem de execução sugerida

1. **Manter o portão atual:** Passos 3 e 4 da F1 continuam sendo a prioridade que bloqueia F8/F9.
2. **HF-0 + HF-1 (concluído em 2026-12-15 para offline + Trilha A):** decisões registradas e benchmark offline GeoRAG-QA (Trilha A) executado sem tocar no runtime; permanece pendente apenas a **Trilha B** quando houver corpus real com distratores.
3. **HF-2 (concluído em 2026-12-15 para spike + portão de qualidade):** qualidade aprovada (`+0,0473` nDCG@10 e `+0,0416` Recall@5 no conjunto interno PT/EN), mas latência em passagens longas acima da meta (`4.346 ms` / `2.278 ms`); flag permanece desligada (`0`) até eventual otimização/redução de candidatos.
4. **HF-3:** avaliar GeoGPT-QA/CoT-QA somente depois dos Passos 3 e 4 da F1.
5. **HF-4:** só iniciar com licença e validação em dados reais; não usar os modelos atuais (SwinV2/DeiT) como classificadores de produção.
6. **HF-5:** sob demanda, apenas se houver lacuna comprovada de OCR.

### 12.5 Critérios transversais de aceite (Definition of Done)

- Licença verificada e documentada antes de qualquer uso; nenhum dataset/modelo externo versionado ou incluído no bundle sem permissão de redistribuição.
- Runtime continua sem PyTorch/transformers; qualquer dependência nova precisa de wheel para Windows/Python 3.13/3.14, justificativa de tamanho no pacote e aprovação explícita.
- Fallback silencioso com motivo registrado, telemetria/proveniência e respeito ao modo local-first (nenhuma consulta a redes externas por causa de modelo opcional).
- Testes offline (sem rede/Ollama), `DB_INTOCADO=True`, `ruff check .`, `packaging\verificar_documentacao.py` e suíte relevante verdes; self-test do executável preservado.
- Textos de interface e mensagens de erro nos dois idiomas em `utils/i18n.py`; documentação bilíngue sincronizada.

### 12.6 Fontes externas verificadas em 2026-12-15

- <https://huggingface.co/datasets/GeoGPT-Research-Project/GeoRAG-QA>
- <https://huggingface.co/datasets/GeoGPT-Research-Project/GeoGPT-QA>
- <https://huggingface.co/datasets/GeoGPT-Research-Project/GeoGPT-CoT-QA>
- <https://huggingface.co/GeoGPT-Research-Project/GeoReranker>
- <https://huggingface.co/stepfun-ai/GOT-OCR2_0>
- <https://huggingface.co/minatosnow/swinv2-base-patch4-window8-256-mineral>
- <https://huggingface.co/DariaZielinska/mineral-classification-deit>
- <https://huggingface.co/datasets/Nech-C/mineralimage5K-98>
