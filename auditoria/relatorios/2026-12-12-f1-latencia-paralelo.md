# Latência — fase f1-paralelo (cpu_gpu)

- Gerado em: 2026-12-12 16:00:06
- Modelo: nexusgeo-qwen3-4b-v2-q4
- Host: http://localhost:11434
- Repetições por pergunta: 1
- Banco: C:\Users\tiago\AppData\Local\Temp\nexusgeo_auditoria_vwqi4v8r\nexusgeoia.db (temporário, guarda DB_INTOCADO)

## p50/p95 por pergunta

| Pergunta | p50 total | p95 total | p50 1º token | Carregou modelo | Erros |
| --- | --- | --- | --- | --- | --- |
| p01 | 10987.9 ms | 10987.9 ms | 9850.6 ms | 1 | 0 |
| p02 | 17514.9 ms | 17514.9 ms | 16734.0 ms | 0 | 0 |
| p03 | 17797.0 ms | 17797.0 ms | 11609.3 ms | 0 | 0 |
| p04 | 8014.4 ms | 8014.4 ms | 6249.6 ms | 0 | 0 |
| p05 | 2864.8 ms | 2864.8 ms | 2307.1 ms | 0 | 0 |
| p06 | 12647.0 ms | 12647.0 ms | 9253.2 ms | 0 | 0 |
| p07 | 14441.9 ms | 14441.9 ms | 9953.0 ms | 0 | 0 |
| p08 | 18694.5 ms | 18694.5 ms | 9853.5 ms | 0 | 0 |
| p09 | 63248.9 ms | 63248.9 ms | 54392.3 ms | 0 | 0 |
| p10 | 3205.2 ms | 3205.2 ms | 2914.6 ms | 0 | 0 |

## Agregado

- Execuções: 10
- p50 total: 12647.0 ms
- p95 total: 63248.9 ms
- p50 do primeiro token: 9850.6 ms
- Carregamentos do modelo: 1
- Erros: 0

## Limitações desta medição

- Tokens de prompt ainda não são medidos: a telemetria por fonte entra na F1.
- O perfil de hardware é declarado no argumento --perfil; não é detectado.
- Carregamento do modelo é inferido por /api/ps antes/depois da pergunta.
