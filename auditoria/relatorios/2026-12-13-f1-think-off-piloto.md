# Latência — fase f1-think-off-piloto (cpu_gpu)

- Gerado em: 2026-12-13 10:18:18
- Modelo: qwen3:4b
- Host: http://localhost:11434
- Repetições por pergunta: 1
- Banco: C:\Users\tiago\AppData\Local\Temp\nexusgeo_auditoria_f9df096p\nexusgeoia.db (temporário, guarda DB_INTOCADO)

## p50/p95 por pergunta

| Pergunta | p50 total | p95 total | p50 1º token | Carregou modelo | Erros |
| --- | --- | --- | --- | --- | --- |
| p01 | 8976.4 ms | 8976.4 ms | 4275.9 ms | 0 | 0 |

## Agregado

- Execuções: 1
- p50 total: 8976.4 ms
- p95 total: 8976.4 ms
- p50 do primeiro token: 4275.9 ms
- Carregamentos do modelo: 0
- Erros: 0

## Limitações desta medição

- Tokens de prompt ainda não são medidos: a telemetria por fonte entra na F1.
- O perfil de hardware é declarado no argumento --perfil; não é detectado.
- Carregamento do modelo é inferido por /api/ps antes/depois da pergunta.
