# Spike técnico — GeoReranker ONNX (HF-2)

**Data:** 2026-12-15  
**Escopo:** medição técnica em CPU do modelo quantizado; não é avaliação de ganho de qualidade e não altera o padrão do RAG (flag `NEXUSGEO_RERANKER=0`).

## Modelo exportado

- **Repositório:** GeoGPT-Research-Project/GeoReranker (licença MIT; base BAAI/bge-m3, MIT).
- **Revisão HF verificada:** `9708e25bbe211f587994b573ad95a86aafb76a57`.
- **Arquivo quantizado standalone:** `model.onnx` — 569.849.996 bytes (~543,5 MiB), SHA-256 `02524b93515c3e5473dda5ef3d206b2e49b187dca8e4487e36cb0ca4f9975082`.
- **Tokenizador:** `tokenizer.json` — 17.098.085 bytes (~16,3 MiB).
- **Ambiente de exportação:** venv temporário em `build/spike_reranker/venv` (Python 3.12, torch 2.15.0+cpu, transformers 5.27.1, tokenizers 0.23.3, sentencepiece 0.2.3, onnx 1.23.2, onnxruntime 1.32.0). Nada foi adicionado ao `requirements.txt` nem ao bundle.
- **Fonte dos pesos:** cache local `build/spike_reranker/hf_cache` (ignorado pelo git).

## Medição de custo (CPU, 20 candidatos, 5 repetições após 2 de aquecimento)

| Métrica | Valor | Meta proposta (§12) | Situação |
| --- | ---: | ---: | --- |
| Tamanho do modelo quantizado | 543,5 MiB | ≤ 1 GiB | Atende |
| Latência p50 (top-20) | 358,98 ms | — | Registrado |
| Latência p95 (top-20) | 377,05 ms | ≤ 800 ms adicionais | Atende |
| Memória RSS incremental | 950,6 MiB | ≤ 1 GiB | Atende (limite próximo) |
| Latência p50 (4 candidatos, medição inicial) | 67,87 ms | — | Registrado |

**Leitura:** o custo técnico é compatível com os limites propostos em máquina de desenvolvimento; o pico de memória fica próximo do teto de 1 GiB, então a ativação deve continuar opcional e desligada por padrão. **O portão de qualidade (ganho em nDCG@10/Recall@5 em GeoRAG-QA e em conjunto interno PT-BR/EN, sem regressão) não foi executado** — depende de predições autorizadas e de um corpus/avaliação interna; até lá a adoção não está aprovada.

## Como reproduzir

```powershell
$env:HF_HOME = (Join-Path (Get-Location) 'build\spike_reranker\hf_cache')
build\spike_reranker\venv\Scripts\python.exe auditoria\benchmarks\exportar_georeranker_onnx.py --saida build\spike_reranker\georeranker_onnx --quantizar
$env:PYTHONPATH = (Get-Location).Path
build\spike_reranker\venv\Scripts\python.exe auditoria\benchmarks\spike_reranker.py `
  --modelo build\spike_reranker\georeranker_onnx_standalone\model.onnx `
  --tokenizador build\spike_reranker\georeranker_onnx_standalone\tokenizer.json `
  --sha256 02524b93515c3e5473dda5ef3d206b2e49b187dca8e4487e36cb0ca4f9975082 `
  --repeticoes 5 --warmup 2 --top-n 20
```

## Ativação futura (quando o portão de qualidade for aprovado)

- `NEXUSGEO_RERANKER=1` (padrão `0`), `NEXUSGEO_RERANKER_MODELO` apontando para o `model.onnx`, `NEXUSGEO_RERANKER_TOKENIZADOR` para o `tokenizer.json` e `NEXUSGEO_RERANKER_SHA256` obrigatório.
- Falha, hash divergente, tokenizador ausente ou timeout mantêm a ordem original do RRF e registram o motivo em `reranker`.
- O modelo não vai para `dist/`, `.zip` ou instalador; fica em `data/cache_modelos/georeranker_onnx/` no ambiente do usuário.
- A dependência de tokenizador (`tokenizers`) precisa de aprovação e validação de wheel Windows/Python 3.13/3.14 antes de qualquer ativação no runtime.
