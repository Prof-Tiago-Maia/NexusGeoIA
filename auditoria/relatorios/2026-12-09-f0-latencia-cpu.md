# Latência — fase f0 (cpu)

- Gerado em: 2026-12-09 21:15:37
- Modelo: nexusgeo-qwen3-4b-v2-q4
- Host: http://localhost:11434
- Repetições por pergunta: 3
- Banco: C:\Users\tiago\AppData\Local\Temp\nexusgeo_auditoria_1_p0crpw\nexusgeoia.db (temporário, guarda DB_INTOCADO)

## p50/p95 por pergunta

| Pergunta | p50 total | p95 total | p50 1º token | Carregou modelo | Erros |
| --- | --- | --- | --- | --- | --- |
| p01 | 72798.7 ms | 73805.4 ms | 34486.2 ms | 1 | 0 |
| p02 | 115817.9 ms | 176230.4 ms | 75662.5 ms | 0 | 0 |
| p03 | 188841.9 ms | 216012.6 ms | 72141.3 ms | 0 | 0 |
| p04 | 65040.8 ms | 72716.5 ms | 47323.6 ms | 0 | 0 |
| p05 | 43839.9 ms | 43843.1 ms | 30955.7 ms | 0 | 0 |
| p06 | 124995.0 ms | 147446.1 ms | 71753.5 ms | 0 | 0 |
| p07 | 273828.6 ms | 315813.4 ms | 117614.3 ms | 0 | 0 |
| p08 | 313220.2 ms | 360931.3 ms | 152928.9 ms | 0 | 0 |
| p09 | 239256.3 ms | 332243.5 ms | 96591.4 ms | 0 | 0 |
| p10 | 32497.6 ms | 41897.6 ms | 26883.0 ms | 0 | 0 |

## Agregado

- Execuções: 30
- p50 total: 119320.6 ms
- p95 total: 332243.5 ms
- p50 do primeiro token: 69745.6 ms
- Carregamentos do modelo: 1
- Erros: 0

## Limitações desta medição

- Tokens de prompt ainda não são medidos: a telemetria por fonte entra na F1.
- O perfil de hardware é declarado no argumento --perfil; não é detectado.
- Carregamento do modelo é inferido por /api/ps antes/depois da pergunta.
