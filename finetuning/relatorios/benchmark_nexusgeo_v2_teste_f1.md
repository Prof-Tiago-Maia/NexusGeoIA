# Benchmark comportamental — NexusGeo IA

- Preditor: ollama
- Modelo: nexusgeo-qwen3-4b-v2-f1-check
- Dataset: finetuning/datasets/nexusgeoia_behavior_v2.jsonl
- Registros avaliados: 50 de 300
- SHA-256 dos registros avaliados: 55d3b828c0647905e5b2feaa110fbb9d9c69f32f23a265db61cd7be1cf425554
- Split: teste (50 registros, 25 pares)
- SHA-256 do dataset no manifesto: 74a52f789726190f2a99eb84fa2b5afa089cfd806ab9aff6a1dd169561071ecc
- Manifesto do split: finetuning/datasets/nexusgeoia_behavior_v2.split.json
- Duração: 131689.357 ms
- DB_INTOCADO: True

## Métricas globais

| Métrica | Valor |
| --- | --- |
| Acurácia de rótulo/esquema | 52.00% |
| Esquema válido | 98.00% |
| Falha de parsing | 0.00% |
| Erro de execução | 0.00% |
| Latência média (ms) | 2633.752 |
| Latência p50 (ms) | 2602.538 |
| Latência p95 (ms) | 2813.866 |

## Diagnóstico das falhas

| Tipo | Falhas | Descrição |
| --- | ---: | --- |
| divergencia_semantica | 23 | esquema válido, semântica divergente |
| esquema | 1 | saída fora do esquema |

## Por tarefa

| Tarefa | Total | Acurácia | Esquema | Falha parsing | p95 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rotulagem de governança | 14 | 28.57% | 100.00% | 0.00% | 2636.853 |
| Extração estruturada de sondagem | 18 | 44.44% | 100.00% | 0.00% | 2840.645 |
| Roteamento de workflow / intenção | 18 | 77.78% | 94.44% | 0.00% | 2556.138 |

## Por idioma

| Idioma | Total | Acurácia | Falha parsing | p95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| en | 25 | 52.00% | 0.00% | 2782.539 |
| pt | 25 | 52.00% | 0.00% | 2815.110 |

## Falhas (amostra)

| ID | Tarefa | Motivo |
| --- | --- | --- |
| wf-pt-026 | workflow_intent | saída fora do esquema |
| wf-pt-027 | workflow_intent | esquema válido, semântica divergente |
| wf-en-027 | workflow_intent | esquema válido, semântica divergente |
| wf-en-048 | workflow_intent | esquema válido, semântica divergente |
| sd-pt-003 | sondagem_extract | esquema válido, semântica divergente |
| sd-en-003 | sondagem_extract | esquema válido, semântica divergente |
| sd-pt-016 | sondagem_extract | esquema válido, semântica divergente |
| sd-en-016 | sondagem_extract | esquema válido, semântica divergente |
| sd-pt-027 | sondagem_extract | esquema válido, semântica divergente |
| sd-en-027 | sondagem_extract | esquema válido, semântica divergente |
| sd-pt-046 | sondagem_extract | esquema válido, semântica divergente |
| sd-en-046 | sondagem_extract | esquema válido, semântica divergente |
