# Latência — fase f1-think-off (cpu_gpu)

- Gerado em: 2026-12-13 10:23:32
- Modelo: qwen3:4b
- Host: http://localhost:11434
- Repetições por pergunta: 1
- Banco: C:\Users\tiago\AppData\Local\Temp\nexusgeo_auditoria_me0dj7tz\nexusgeoia.db (temporário, guarda DB_INTOCADO)

## p50/p95 por pergunta

| Pergunta | p50 total | p95 total | p50 1º token | Carregou modelo | Erros |
| --- | --- | --- | --- | --- | --- |
| p01 | 9849.5 ms | 9849.5 ms | 4256.5 ms | 0 | 0 |
| p02 | 22360.8 ms | 22360.8 ms | 11886.5 ms | 0 | 0 |
| p03 | 41276.5 ms | 41276.5 ms | 11663.2 ms | 0 | 0 |
| p04 | 15543.3 ms | 15543.3 ms | 6887.1 ms | 0 | 0 |
| p05 | 8788.0 ms | 8788.0 ms | 2622.1 ms | 0 | 0 |
| p06 | 37361.1 ms | 37361.1 ms | 7653.6 ms | 0 | 0 |
| p07 | 41825.6 ms | 41825.6 ms | 10969.4 ms | 0 | 0 |
| p08 | 41488.6 ms | 41488.6 ms | 10274.7 ms | 0 | 0 |
| p09 | 53479.9 ms | 53479.9 ms | 22952.7 ms | 0 | 0 |
| p10 | 8326.0 ms | 8326.0 ms | 3235.7 ms | 0 | 0 |

## Agregado

- Execuções: 10
- p50 total: 22360.8 ms
- p95 total: 53479.9 ms
- p50 do primeiro token: 7653.6 ms
- Carregamentos do modelo: 0
- Erros: 0

## Limitações desta medição

- Tokens de prompt ainda não são medidos: a telemetria por fonte entra na F1.
- O perfil de hardware é declarado no argumento --perfil; não é detectado.
- Carregamento do modelo é inferido por /api/ps antes/depois da pergunta.
