# Otimização de geração (Etapa 5 / §8) — 2026-12-15

**Escopo:** reduzir latência e prefill da síntese sem alterar o modelo padrão, o contrato de citações ou o bundle.

## O que foi implementado

1. **Cache de síntese em memória** (`services/generation_optim.py` + `services/llm_service.py`): chave SHA-256 de modelo, mensagens, opções e prompt; LRU/TTL em memória (padrão 64 entradas / 1800 s), sem gravar em disco; desligado automaticamente sob pytest e controlável por `NEXUSGEO_CACHE_SINTESE=0`. Respostas de erro ou vazias não entram no cache; em cache hit o `ao_token` recebe o texto para preservar o streaming.
2. **Orçamento adaptativo de saída:** respostas factuais curtas sem evidências usam `NEXUSGEO_NUM_PREDICT_CURTO` (padrão **1536**); perguntas amplas, longas ou com evidências mantêm **4096** para não repetir o truncamento observado com 2048. Controlável por `NEXUSGEO_ORCAMENTO_ADAPTATIVO=0`.
3. **Prompt mais enxuto:** `core/prompt_manager.py` substitui as instruções longas de cada fonte sem registros por uma única linha-resumo (“Fontes consultadas sem registros utilizáveis: ...”); fontes com registros mantêm as instruções específicas.
4. **Modelo de triagem opcional:** `NEXUSGEO_MODELO_TRIAGEM` permite usar um modelo menor apenas na classificação de intenção, mantendo o modelo escolhido na síntese; sem a variável, comportamento anterior.

## Medições (15/12/2026)

| Item | Antes | Depois / medido |
| --- | ---: | ---: |
| Prompt com todas as fontes presentes e vazias | 9.466 caracteres | **7.432 caracteres** (−21,5%; ~1.858 tokens aprox.) |
| Prompt com fontes reais (SGB + documento) | — | 8.039 caracteres (~2.010 tokens aprox.) |
| `num_predict` factual curta sem dados | 4096 | **1536** |
| `num_predict` com dados / pergunta ampla | 4096 | **4096** (preservado) |
| Chamada fria (Ollama `qwen3:4b`, pergunta curta) | — | **18.263,81 ms** (inclui aquecimento do modelo) |
| Cache hit (mesma pergunta/modelo/prompt) | — | **0,08 ms** (−100% no tempo de geração; nenhuma chamada ao Ollama) |

> A latência fria inclui o carregamento inicial do modelo no Ollama e não representa o p50 do aplicativo. A otimização de cache elimina a chamada em repetições idênticas dentro da TTL; o ganho de modelo/triagem com `qwen3:1.7b` não foi medido porque o modelo não está instalado.

## Testes e auditoria

- `tests/test_otimizacao_geracao.py`: 14 testes offline (cache, erros, TTL/ambiente, orçamento, compactação de prompt, modelo de triagem).
- Suíte completa: **1035 passed, 2 skipped, 4 deselected, 1691 subtests passed** em 42,34 s, com `DB_INTOCADO=True`.
- Relatórios JSON: `auditoria/relatorios/geracao_otimizacao_2026-12-15.json`.

## O que ficou para depois

- Pré-processar/resumir trechos antes do LLM (candidato 4): exige avaliação de fidelidade e pode alterar evidências; não foi alterado nesta rodada.
- Medir `qwen3:1.7b` como modelo de triagem: suporte por ambiente pronto (`NEXUSGEO_MODELO_TRIAGEM`), mas o modelo não está instalado e o benchmark não foi executado.
- Orçamento menor para sínteses com poucas evidências: mantido 4096 por segurança contra truncamento (regressão medida anteriormente com 2048).
