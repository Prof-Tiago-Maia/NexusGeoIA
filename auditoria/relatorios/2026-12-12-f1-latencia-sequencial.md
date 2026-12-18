# Latência — fase f1-sequencial (cpu_gpu)

- Gerado em: 2026-12-12 16:03:56
- Modelo: nexusgeo-qwen3-4b-v2-q4
- Host: http://localhost:11434
- Repetições por pergunta: 1
- Banco: C:\Users\tiago\AppData\Local\Temp\nexusgeo_auditoria_krugd8di\nexusgeoia.db (temporário, guarda DB_INTOCADO)

## p50/p95 por pergunta

| Pergunta | p50 total | p95 total | p50 1º token | Carregou modelo | Erros |
| --- | --- | --- | --- | --- | --- |
| p01 | 5418.8 ms | 5418.8 ms | 4405.7 ms | 0 | 0 |
| p02 | 11653.5 ms | 11653.5 ms | 10869.1 ms | 0 | 0 |
| p03 | 18016.1 ms | 18016.1 ms | 11635.4 ms | 0 | 0 |
| p04 | 8424.8 ms | 8424.8 ms | 6633.6 ms | 0 | 0 |
| p05 | 3470.9 ms | 3470.9 ms | 2778.6 ms | 0 | 0 |
| p06 | 18824.2 ms | 18824.2 ms | 12900.6 ms | 0 | 0 |
| p07 | 15584.6 ms | 15584.6 ms | 11400.7 ms | 0 | 0 |
| p08 | 17540.8 ms | 17540.8 ms | 8849.7 ms | 0 | 0 |
| p09 | 62263.7 ms | 62263.7 ms | 55342.2 ms | 0 | 0 |
| p10 | 3130.3 ms | 3130.3 ms | 2828.2 ms | 0 | 0 |

## Agregado

- Execuções: 10
- p50 total: 11653.5 ms
- p95 total: 62263.7 ms
- p50 do primeiro token: 8849.7 ms
- Carregamentos do modelo: 0
- Erros: 0

## Limitações desta medição

- Tokens de prompt ainda não são medidos: a telemetria por fonte entra na F1.
- O perfil de hardware é declarado no argumento --perfil; não é detectado.
- Carregamento do modelo é inferido por /api/ps antes/depois da pergunta.
