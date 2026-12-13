# Plano de ação atualizado — NexusGeo IA

**Data:** 2026-12-13  
**Base:** plano original de 12 fases (F0–F11) + MVP D0–D4 + trilha de avaliação com especialistas, acrescido das quatro revisões externas e dos resultados medidos na F1.  
**Estado:** F0 concluída; F1 com o código pronto, mas portão aberto; execução **pausada** por solicitação do usuário.

---

## 1. Resumo executivo

- A **F0** foi concluída: CI verde, tag `v1.0.1`, merge em `main` (`358b146`) e CI da `main` **success** (run 49022116646).
- A **F1** implementou o que o plano pedia em código: template de chat corrigido, contexto/orçamento centralizados, schema + reparo + abstenção, fontes em paralelo com prazo global, telemetria e política de memória.
- O benchmark foi refeito. O número publicado de **62% não se reproduz**: v2 Q4 **52%**, v2 F16 **52%**, base **56%**, oráculo **100%**. A alegação de +4 p.p. foi retirada do cartão e dos READMEs.
- O fine-tune ajuda em workflow, piora sondagem (conversão cm → m) e não muda governança. A quantização não explica o gap.
- A meta de latência de **−40% no p50** não foi atingida: 12,3 s contra 12,976 s da F0 (−5%). O gargalo é a geração/síntese, não as fontes. Reduzir o contexto para 8k também não ajudou.
- O **conjunto real/humano** ainda não existe; sem ele o portão da F1 não fecha.
- Recomendação mantida: **`qwen3:4b` como padrão do app até a v3 (F8)**; o v2 continua instalado e selecionável.
- Execução **pausada** após a auditoria da F1. Nenhuma alteração de código, dados, merge ou UI deve ocorrer até autorização explícita.

---

## 2. Status por fase

| Fase | Status | Evidência | O que falta |
| --- | --- | --- | --- |
| **F0** credibilidade e linha de base | ✅ concluída | merge `358b146`, tag `v1.0.1`, CI success 49022116646 | — |
| **F1** desempenho e números honestos | 🟡 código pronto, portão aberto | auditoria `2026-12-12-f1.md`, 4 sistemas, e2e offline | conjunto real, meta de latência, otimização de geração |
| **F2** contrato de citação | ⬜ pronta para iniciar | decisão: **B + `DERIVED`** | IDs `[E-...]`; `DERIVED` em `core/governance.py`; código classifica tudo |
| **F3** pipeline fora da interface | ⬜ não iniciada | — | `core/pipeline.py`, worker sem `st.session_state` |
| **F4** verificação de conteúdo e busca híbrida | ⬜ não iniciada | — | verificador determinístico + MiniCheck; calibração |
| **F5** mapa geológico oficial | ⬜ não iniciada | — | conectores ArcGIS, escala, CRS, cache |
| **MVP** dossiê de área (D0–D4) | ⬜ não iniciada | — | depende de F2–F5 |
| **F6** dashboard novo | ⏸ não iniciar | — | **parar e pedir as novas orientações de UI** |
| **F7** figuras e tabelas | ⬜ não iniciada | — | qwen3-vl, OCR cruzado, revisão |
| **F8** modelo v3 com RAFT | ⬜ não iniciada | — | corpus, treino corrigido, gate |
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

## 6. Sequência revisada

### Etapa 1 — fechar a F1 (agora)
1. Produzir o conjunto real/humano conforme [F1_CONJUNTO_REAL.md](F1_CONJUNTO_REAL.md).
2. Decidir a meta de latência e, se necessário, executar a otimização de geração.
3. Rodar o benchmark no conjunto real e no desafio.
4. Auditoria `gate` + relatório final.
5. Só então liberar F2.

### Etapa 2 — F2 contrato de citação
- ID único, marcador `[E-...]` por frase, código lendo marcadores.
- Decidir **A/B** do escopo do modelo:
  - **A:** modelo emite `formato`/`classificacoes`; código calcula `veredito`.
  - **B:** código calcula tudo; v3 não treina governança.
- Implementar ou remover `DERIVED` (hoje `core/governance.py` só tem OBSERVED/INFERRED).
- Migração do histórico com versão de schema.

### Etapa 3 — F3 pipeline
- `core/pipeline.py`, `FONTES` registry, triagem fora do `app.py`.
- Worker sem `st.session_state`.
- F3.1 de reserva se estourar o prazo.

### Etapa 4 — F4 verificação
- Determinístico primeiro (números, unidades, topônimos, códigos).
- MiniCheck/NLI como padrão; bge-m3 para recuperação.
- Calibração 60/teste 40; pré-registrar limiar.
- Busca híbrida com RRF; índice por SHA.

### Etapa 5 — F5, MVP e F6
- F5: mapa oficial, escala, CRS, cache; 20 pontos estratificados + negativos.
- MVP D0–D4: plano fixo como padrão; replay por plano/evidência + cache.
- **F6: parar e pedir as novas orientações de UI antes de qualquer alteração.**

### Etapa 6 — F7 e F8
- F7: qwen3-vl 2B/4B, triagem de páginas, OCR cruzado, marca “revisar”.
- F8: v3 RAFT com loss só na resposta, `max_seq` medido, split por documento/template, validação disjunta, F16 + Q4, gate contra base e fallback.

### Etapa 7 — F9–F11
- F9 petrologia determinística, F10 SIG avançado, F11 FastAPI/plataforma.
- Só depois do portão da F4, como o plano original.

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
