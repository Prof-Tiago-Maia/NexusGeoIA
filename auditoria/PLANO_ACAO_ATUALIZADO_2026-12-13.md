# Plano de ação atualizado — NexusGeo IA

**Data:** 2026-12-13 (atualizado após F2–F6 na branch `fase/f2-contrato-citacao`)  
**Base:** plano original de 12 fases (F0–F11) + MVP D0–D4 + trilha de avaliação com especialistas, acrescido das revisões externas, dos resultados medidos na F1 e da nova especificação de interface F6.  
**Estado:** F0 concluída; F1 congelada em `fase/f1-desempenho` (`21e219b`) aguardando **Passos 3 e 4** (conjunto real + gate + `dist/`); F2–F6 implementadas em `fase/f2-contrato-citacao` (`b50ee5d`) com **883 testes aprovados** (`DB_INTOCADO=True`).

---

## 1. Resumo executivo

- A **F0** foi concluída: CI verde, tag `v1.0.1`, merge em `main` (`358b146`) e CI da `main` **success** (run 49022116646).
- A **F1** implementou o que o plano pedia em código: template de chat corrigido, contexto/orçamento centralizados, schema + reparo + abstenção, fontes em paralelo com prazo global, telemetria e política de memória.
- O benchmark foi refeito. O número publicado de **62% não se reproduz**: v2 Q4 **52%**, v2 F16 **52%**, base **56%**, oráculo **100%**. A alegação de +4 p.p. foi retirada do cartão e dos READMEs.
- O fine-tune ajuda em workflow, piora sondagem (conversão cm → m) e não muda governança. A quantização não explica o gap.
- A meta de latência de **−40% no p50** não foi atingida: 12,3 s contra 12,976 s da F0 (−5%). O gargalo é a geração/síntese, não as fontes. Reduzir o contexto para 8k também não ajudou.
- O **conjunto real/humano** ainda não existe; sem ele o portão da F1 não fecha.
- Recomendação mantida: **`qwen3:4b` como padrão do app até a v3 (F8)**; o v2 continua instalado e selecionável.
- **Branches separadas (caminho limpo):** `fase/f1-desempenho` permanece congelada em `21e219b` (para os Passos 3 e 4 da F1 sem contaminação), enquanto F2–F6 avançaram em `fase/f2-contrato-citacao` (`80d1e39`..`b50ee5d`).
- **F1 (ajustes finais de geração):** catálogo limitado a 8.000 tokens com rodízio por fonte (`core/evidence_catalog.py`), testes em `tests/test_evidence_catalog.py`, `OLLAMA_NUM_PREDICT_PADRAO = 4096` (após testar `2048` e observar truncamento em 5/10 perguntas), instrução de saída direta e reconciliação de toda a documentação.
- **F2–F6 implementadas em código e validadas no terminal e no navegador (`http://localhost:8502`):**
  - **F2 (`80d1e39`):** contrato determinístico por marcadores `[E-...]` (opção B), estado `DERIVED`, remoção de `<think>`/`</think>` solto (`services/llm_service.py`) e migração retrocompatível `v1 -> v2` (`services/history_db.py`).
  - **F3 (`48ca2ee`):** `core/pipeline.py` com registro `FONTES` (11 fontes) e worker assíncrono sem `streamlit`/`st.session_state`.
  - **F4 (`c5017f0`):** verificador determinístico de conteúdo (`core/content_verifier.py`) integrado ao pipeline (`divergencia_factual` → `HOLD`) e busca híbrida RRF + índice por SHA-256 (`services/rag_service.py`).
  - **F5 (`7a31cb2`):** conector oficial ArcGIS REST SGB (`services/mapa_geologico_service.py`) com validação CRS, regra de escala, cache persistente e 20 pontos estratificados + negativos.
  - **F6 + MVP Dossiê D4 (`aa3dc3b`, `b50ee5d`):** `ui/tema.py`, `.streamlit/config.toml`, `core/dossie_service.py`, `ui/pages/dossie.py`, barra lateral enxuta, 4 abas por tarefa (`Consulta · Dossiê · Mapa · Dados`), tela inicial limpa com 4 cartões + atalho Dossiê, e rodapé unificado (`Mineral`/`Hidro`/`Artigos`/`Completo` + `Ajustar` + Perfil + Fluxo + `st.chat_input`).
- **O que ainda falta (portões e próximas fases):** Passos **3 e 4** da F1 (conjunto real/humano, benchmark final, auditoria `gate` e rebuild `dist/`); na F4, MiniCheck/NLI, `bge-m3` e calibração 60/40 no conjunto real; na F5, polígonos reais (o conector já devolve a unidade no ponto) e tabelas Litologia/Datações; na F6, `st.navigation` (`app_pages/`), fonte `Inter.woff2`, modal de 1ª abertura e audit `1366×768` + `axe-core`. O **Dossiê** agora é honesto (passos não implementados aparecem como `nao_executado`), com ocorrências minerais reais no passo 3; restam os passos 4–8 (ANM, ANA, SIAGAS, documentos, RIGeo). E as fases **F7**, **F8 (v3 RAFT)** e **F9–F11**.

---

## 2. Status por fase

| Fase | Status | Evidência | O que falta |
| --- | --- | --- | --- |
| **F0** credibilidade e linha de base | ✅ concluída | merge `358b146`, tag `v1.0.1`, CI success 49022116646 | — |
| **F1** desempenho e números honestos | 🟡 código pronto (`21e219b`), portão aberto | `2026-12-12-f1.md`, catálogo 8k, `num_predict=4096` | **Passo 3** (conjunto real 150–250 pares) e **Passo 4** (benchmark final, `gate`, `dist/`) |
| **F2** contrato de citação | ✅ implementada (`80d1e39`) | `core/governance.py`, `test_f2_contrato_citacao.py`, navegador | — |
| **F3** pipeline fora da interface | ✅ implementada (`48ca2ee`) | `core/pipeline.py`, `FONTES`, `test_f3_pipeline.py`, navegador | opcional: migrar mais helpers de `app.py` |
| **F4** verificação de conteúdo e busca híbrida | 🟡 núcleo pronto e corrigido | `core/content_verifier.py` (milhar PT e múltiplos marcadores), RRF/SHA em `rag_service.py` | MiniCheck/NLI, `bge-m3`, calibração 60/40 no conjunto real |
| **F5** mapa geológico oficial | 🟢 conector operante (WFS) | `services/mapa_geologico_service.py` sobre `geoserver/ows` + fixture real; ocorrências minerais também reais | polígonos reais no mapa, tabelas Litologia/Datações |
| **MVP** dossiê de área (D0–D4) | 🟡 núcleo pronto (`aa3dc3b`) | `core/dossie_service.py`, `ui/pages/dossie.py` (10 passos, 6 seções) | ligar conectores reais nos passos 3–8 (GeoSGB, ANM, ANA, SIAGAS, RIGeo, Docs) |
| **F6** dashboard novo | 🟡 núcleo pronto e corrigido | `ui/tema.py`, sidebar enxuta, 4 abas, rodapé unificado e traduzido, atalho do Dossiê sem duplicar widgets | `st.navigation` (`app_pages/`), fonte `Inter.woff2`, modal de 1ª abertura, audit `1366×768` + `axe-core` |
| **F7** figuras e tabelas | ⬜ não iniciada | — | `qwen3-vl`, leitura profunda por documento, OCR cruzado, marca `"revisar"` |
| **F8** modelo v3 com RAFT | ⬜ não iniciada | — | depende do **Passo 3** (conjunto real congelado) e **Passo 4** (F1 fechada) |
| **F9–F11** v1.1–v1.3 | ⬜ não iniciada | — | petrologia, SIG, plataforma |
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
| **Otimização de geração** | Autorizada, mas pausada; precisa de uma frente concreta (ver §7) |
| **Auditoria `gate`** | Pergunta real com Ollama/APIs, sem regressão visual |
| **Relatório final** | IC por bootstrap, McNemar por par, por tarefa/idioma/família |

**O portão da F1 não está fechado.** O plano original previa 8,5–10 semanas para F0–F4; a F1 consumiu mais tempo por causa da correção do benchmark e da latência.

---

## 6. Sequência revisada (o que já foi feito e o que falta)

### Etapa 1 — fechar a F1 (`fase/f1-desempenho`, congelada em `21e219b`)
- ✅ **Passo 1:** repositório higienizado, padrão `qwen3:4b`, catálogo 8k e docs reconciliados (`fe0da6f`).
- ✅ **Passo 2:** `num_predict=4096` restaurado após checagem real (5/10 truncamentos com `2048`) + instrução de saída direta (`21e219b`).
- ⬜ **Passo 3 (pendente — teste cego humano):** produzir o conjunto real/humano (150–250 pares, 30–50% reais + 50–100 casos de desafio, dupla anotação com $\kappa \ge 0,6$) conforme [F1_CONJUNTO_REAL.md](F1_CONJUNTO_REAL.md) e matriz de cobertura por perfis, fontes e regiões.
- ⬜ **Passo 4 (pendente — fechamento F1):** rodar benchmark final no conjunto real e desafio, auditoria `gate` com Ollama/APIs, relatório final (bootstrap + McNemar) e rebuild dos artefatos em `dist/` (`packaging\build_installer.ps1`).

### Etapa 2 — F2 contrato de citação (`fase/f2-contrato-citacao`, `80d1e39`)
- ✅ Decisão fechada: **Opção B + `DERIVED`**.
- ✅ Marcadores `[E-...]`, classificação determinística e `DERIVED` implementados em `core/governance.py`.
- ✅ Filtro de `<think>`/`</think>` solto em `services/llm_service.py` e migração retrocompatível `v1 -> v2` em `services/history_db.py`.

### Etapa 3 — F3 pipeline (`48ca2ee`)
- ✅ `core/pipeline.py`, registro `FONTES` (11 fontes) e worker assíncrono sem `st.session_state`, integrado ao `app.py`.

### Etapa 4 — F4 verificação e busca híbrida (`c5017f0`)
- ✅ Verificador determinístico (`core/content_verifier.py`: medidas, escalas, CIM, processos) + busca híbrida `fusao_rrf` e índice SHA-256 (`services/rag_service.py`).
- ⬜ Falta: MiniCheck/NLI (fora da família Qwen), `bge-m3` para recuperação e calibração 60/40 sobre o conjunto real.

### Etapa 5 — F5, MVP Dossiê (D4) e F6 (`7a31cb2`, `aa3dc3b`, `b50ee5d`)
- ✅ **F5 núcleo:** `services/mapa_geologico_service.py` (ArcGIS SGB, CRS, escala, cache e 20 pontos estratificados + negativos). ⬜ Falta: polígonos reais no mapa e tabelas Litologia/Datações.
- ✅ **MVP Dossiê (D4) núcleo:** `core/dossie_service.py` e `ui/pages/dossie.py` (plano fixo 10 passos, teto 1:250.000, 6 seções fixas, `.md`/`.geojson`/`.jsonl`). ⬜ Falta: ligar conectores reais nos passos 3–8.
- ✅ **F6 núcleo:** `ui/tema.py`, `.streamlit/config.toml`, sidebar enxuta, 4 abas por tarefa (`Consulta · Dossiê · Mapa · Dados`), tela inicial limpa, rodapé unificado (`Presets` + `Ajustar` + Perfil + Fluxo) e gaveta `[E-...]`. ⬜ Falta: `st.navigation(position="top")` (`app_pages/`), fonte `Inter.woff2`, modal de 1ª abertura, `st.status(type="step")` e auditoria `1366×768` + `axe-core`.

### Etapa 6 — F7 e F8
- ⬜ **F7:** `qwen3-vl` 2B/4B, leitura profunda por documento, triagem de páginas, OCR cruzado e marca `"revisar"`.
- ⬜ **F8:** modelo v3 com RAFT (loss só na resposta, `max_seq` medido, split disjunto, F16 + Q4, gate contra base), **bloqueado até o Passo 3 e Passo 4 da F1**.

### Etapa 7 — F9–F11
- ⬜ F9 petrologia determinística + grafo, F10 SIG avançado (`pydeck`, `.gpkg`/`.shp`), F11 FastAPI/plataforma (só após o portão da F4).

---

## 7. Otimização de geração (autorizada, pausada)

O que os dados mostram: o p50 é dominado pelo LLM, não pelas fontes. Candidatos, em ordem de custo/benefício:

1. **Orçamento de saída por tipo de resposta** — respostas factuais curtas com `num_predict` menor; sínteses longas mantêm 4096.
2. **Encurtar o prompt de síntese** — remover seções não usadas por perfil; medir tokens de prompt.
3. **Cache de síntese** — reutilizar respostas para perguntas idênticas no mesmo turno/sessão.
4. **Pré-processar o contexto** — resumir trechos antes de enviar ao LLM; reduzir prefill.
5. **Avaliar um modelo menor para triagem** — `qwen3:1.7b`/4B só para intenção, deixando a síntese para o 4B.

Nenhuma dessas frentes foi iniciada; a decisão de qual atacar primeiro fica com você.

---

## 8. Decisões pendentes

1. **Latência:** aceitar a meta revisada ou priorizar a otimização de geração.
2. **Conjunto real:** autorizar a cópia sanitizada do histórico (já autorizada em tese), indicar trechos públicos e o revisor geólogo.
3. **Default do app:** confirmado `qwen3:4b` até a v3 (com terceira via: manter `qwen3:4b` + concisão/orçamento de saída).
4. **F2:** escolhida a opção **B** (código classifica tudo e calcula o veredito; modelo redige) com implementação de **`DERIVED`**.
5. **F6:** apresentar as novas orientações de UI antes de qualquer implementação.

---

## 9. Riscos e mitigação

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

## 10. Índice de evidências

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
- Commits principais: `06ba5d2`, `388cd01`, `d9dacf9`, `ed55a47`, `b5cd5fd`, `86b87db`, `532b6f7`, `76cea36`, `3ed3091`, `213130e`, `358b146`.
