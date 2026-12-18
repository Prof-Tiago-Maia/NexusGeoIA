# Portão de qualidade — GeoReranker ONNX (HF-2)

- **Gerado em:** 2026-12-15T15:39:49Z
- **Baseline:** RRF atual (com bge-m3) contra RRF + GeoReranker ONNX
- **Modelo:** build\spike_reranker\georeranker_onnx_standalone\model.onnx (SHA-256 02524b93515c3e5473dda5ef3d206b2e49b187dca8e4487e36cb0ca4f9975082)
- **Top-N reranked:** 10
- **Veredito de qualidade:** APROVADO
- **Motivos:** —
- **Adoção:** este relatório decide somente a qualidade; a adoção exige também o portão de custo (plano §12.3). Em passagens longas, o tempo médio de reranking medido foi 4.346 ms (GeoRAG-QA) e 2.278 ms (interno), acima da meta de 800 ms; a flag permanece desligada por padrão.

## georag_qa

- Casos: 50
- Passagens no corpus: 625
- Falhas do reranker: 0
- Tempo médio de reranking: 4346.44 ms

| Métrica | RRF base | RRF + reranker | Delta |
| --- | ---: | ---: | ---: |
| recall5 | 0.9900 | 1.0000 | +0.0100 |
| recall10 | 1.0000 | 1.0000 | +0.0000 |
| mrr10 | 0.9800 | 1.0000 | +0.0200 |
| ndcg10 | 0.9803 | 1.0000 | +0.0197 |

## interno_pt_en

- Casos: 12
- Passagens no corpus: 362
- Falhas do reranker: 0
- Tempo médio de reranking: 2278.48 ms

| Métrica | RRF base | RRF + reranker | Delta |
| --- | ---: | ---: | ---: |
| recall5 | 0.8056 | 0.8472 | +0.0416 |
| recall10 | 0.8472 | 0.8472 | +0.0000 |
| mrr10 | 0.7500 | 0.7917 | +0.0417 |
| ndcg10 | 0.7204 | 0.7677 | +0.0473 |

## Observações

- O corpus do GeoRAG-QA é formado pelas passagens douradas únicas do próprio dataset, com distratores de outros itens; é uma avaliação de recuperação de passagens, não de artigos completos.
- O conjunto interno PT-BR/EN usa fatias dos documentos públicos do repositório descritas na fixture auditoria/benchmarks/fixtures/busca_interna_pt_en.jsonl.
- Custo técnico do HF-2 (tamanho, p95 e memória) consta em auditoria/relatorios/reranker_spike_2026-12-15.md; o portão de qualidade só decide ganho.
