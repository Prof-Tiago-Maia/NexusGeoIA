# Latência — fase f1-paralelo-prazo (cpu_gpu)

- Gerado em: 2026-12-12 16:09:11
- Modelo: nexusgeo-qwen3-4b-v2-q4
- Host: http://localhost:11434
- Repetições por pergunta: 1
- Banco: C:\Users\tiago\AppData\Local\Temp\nexusgeo_auditoria_32fgbrv3\nexusgeoia.db (temporário, guarda DB_INTOCADO)

## p50/p95 por pergunta

| Pergunta | p50 total | p95 total | p50 1º token | Carregou modelo | Erros |
| --- | --- | --- | --- | --- | --- |
| p01 | 5562.6 ms | 5562.6 ms | 4457.8 ms | 0 | 0 |
| p02 | 12307.8 ms | 12307.8 ms | 11515.8 ms | 0 | 0 |
| p03 | 18798.8 ms | 18798.8 ms | 11893.8 ms | 0 | 0 |
| p04 | 9016.0 ms | 9016.0 ms | 7947.4 ms | 0 | 0 |
| p05 | 3315.4 ms | 3315.4 ms | 2772.0 ms | 0 | 0 |
| p06 | 14391.1 ms | 14391.1 ms | 8584.6 ms | 0 | 0 |
| p07 | 12524.8 ms | 12524.8 ms | 8314.2 ms | 0 | 0 |
| p08 | 18494.4 ms | 18494.4 ms | 9932.8 ms | 0 | 0 |
| p09 | 42334.5 ms | 42334.5 ms | 38086.8 ms | 0 | 0 |
| p10 | 3095.0 ms | 3095.0 ms | 2627.1 ms | 0 | 0 |

## Agregado

- Execuções: 10
- p50 total: 12307.8 ms
- p95 total: 42334.5 ms
- p50 do primeiro token: 8314.2 ms
- Carregamentos do modelo: 0
- Erros: 0

## Limitações desta medição

- Tokens de prompt ainda não são medidos: a telemetria por fonte entra na F1.
- O perfil de hardware é declarado no argumento --perfil; não é detectado.
- Carregamento do modelo é inferido por /api/ps antes/depois da pergunta.
