# Latência — fase f1-ctx8k (cpu_gpu)

- Gerado em: 2026-12-12 16:23:57
- Modelo: nexusgeo-qwen3-4b-v2-q4
- Host: http://localhost:11434
- Repetições por pergunta: 1
- Banco: C:\Users\tiago\AppData\Local\Temp\nexusgeo_auditoria_1vjmp9l2\nexusgeoia.db (temporário, guarda DB_INTOCADO)

## p50/p95 por pergunta

| Pergunta | p50 total | p95 total | p50 1º token | Carregou modelo | Erros |
| --- | --- | --- | --- | --- | --- |
| p01 | 12787.0 ms | 12787.0 ms | 9537.2 ms | 0 | 0 |
| p02 | 17764.7 ms | 17764.7 ms | 16878.6 ms | 0 | 0 |
| p03 | 20782.9 ms | 20782.9 ms | 13706.1 ms | 0 | 0 |
| p04 | 10105.1 ms | 10105.1 ms | 8117.1 ms | 0 | 0 |
| p05 | 3041.9 ms | 3041.9 ms | 2276.6 ms | 0 | 0 |
| p06 | 13534.3 ms | 13534.3 ms | 9860.9 ms | 0 | 0 |
| p07 | 14046.2 ms | 14046.2 ms | 8873.0 ms | 0 | 0 |
| p08 | 21515.4 ms | 21515.4 ms | 11503.8 ms | 0 | 0 |
| p09 | 40754.3 ms | 40754.3 ms | 36844.8 ms | 0 | 0 |
| p10 | 2846.8 ms | 2846.8 ms | 2534.5 ms | 0 | 0 |

## Agregado

- Execuções: 10
- p50 total: 13534.3 ms
- p95 total: 40754.3 ms
- p50 do primeiro token: 9537.2 ms
- Carregamentos do modelo: 0
- Erros: 0

## Limitações desta medição

- Tokens de prompt ainda não são medidos: a telemetria por fonte entra na F1.
- O perfil de hardware é declarado no argumento --perfil; não é detectado.
- Carregamento do modelo é inferido por /api/ps antes/depois da pergunta.
