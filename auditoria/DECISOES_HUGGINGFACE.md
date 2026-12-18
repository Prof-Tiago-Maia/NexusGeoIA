# Decisões sobre ativos externos — Hugging Face (HF-0)

**Data da verificação:** 2026-12-15  
**Escopo:** registro de licenças, proveniência e decisão para ativos externos
avaliados para o NexusGeo IA. Nenhum ativo listado aqui é importado pelo
runtime ou incluído no bundle do aplicativo. Ver análise completa na §12 do
[plano de ação detalhado (arquivo histórico)](PLANO_ACAO_DETALHADO_2026-12-15.md).

## Regras de higiene

- Dados externos baixados ficam em `auditoria/benchmarks/dados_externos/`
  (ignorado pelo git) ou fora do repositório; nunca em `dist/`, no `.zip`
  portátil, no instalador ou em `data/` de produção.
- Toda aquisição deve registrar URL, revisão/commit, licença, tamanho e
  SHA-256 do arquivo. O SHA-256 de arquivos LFS é o `oid` do Hugging Face e
  deve ser conferido após o download.
- Uso não comercial (CC-BY-NC-4.0) exige restrição explícita a
  pesquisa/avaliação e atribuição; não usar em produto comercial.
- Novas dependências de runtime (PyTorch, transformers, tokenizers etc.) não
  entram sem aprovação e verificação de wheels Windows/Python 3.13/3.14.

## Matriz de decisões

| Ativo | Licença verificada | Revisão (commit) | Arquivo / tamanho / SHA-256 | Decisão |
| --- | --- | --- | --- | --- |
| [GeoGPT-Research-Project/GeoRAG-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoRAG-QA) | **CC-BY-NC-4.0** (não comercial; © 2025 Zhejiang Lab) | `8b8fd1330c607887719bbaf2850d701a1c3ade01` | `data/data-00000-of-00001.parquet` — 798.292 bytes — SHA-256 `0c789d63a07783fc5210501be018dcfb3d641a2174ad7510eedbd796372c3c51` | **Adotado somente como benchmark offline não comercial (HF-1)**. Derivado JSONL local SHA-256 `145b02f7caf6bbf5b23605b1cf84bb6e843260483a2b3640eb0d46f88654d8fd`; nunca versionar nem empacotar. |
| [GeoGPT-Research-Project/GeoGPT-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoGPT-QA) | **CC-BY-4.0** | `bf1735747becf979ec701906dd86f2cd6841f7fa` | `geogpt-qa.csv` — 42.485.419 bytes — SHA-256 `405b1a84c5488bebe0dcef80fbbc161983d8ca72e1c461302e684a02eb4bc77a` | **Candidato condicional F8 (HF-3)**; não baixado nem usado; depende dos Passos 3 e 4 da F1 e de revisão de licença/atribuição. |
| [GeoGPT-Research-Project/GeoGPT-CoT-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoGPT-CoT-QA) | **CC-BY-4.0** | `8092524317849d2157afeb3b779d388494c52bba` | `geogpt-cot-qa.csv` — 226.384.767 bytes — SHA-256 `10bde74f0033048084e6696edab9817e8fc7721f5b1c991779af53c3e02bf66c` | **Candidato condicional F8 (HF-3)**; não usar traços `think` como rótulo de contrato; depende dos Passos 3 e 4 da F1. |
| [GeoGPT-Research-Project/GeoReranker](https://huggingface.co/GeoGPT-Research-Project/GeoReranker) | **MIT** (base BGE-M3, MIT) | `9708e25bbe211f587994b573ad95a86aafb76a57` | `model.safetensors` — 2.271.071.852 bytes — SHA-256 `c561baf7c199acb0e311097a05c8b06bafdeb14e57a604a222a072a69d5b6b23` | **Piloto condicional ONNX (HF-2)**; opcional, desligado por padrão, fora do bundle; portão de ganho/latência/memória. |
| [stepfun-ai/GOT-OCR2_0](https://huggingface.co/stepfun-ai/GOT-OCR2_0) | **Apache-2.0** | `979938bf89ccdc949c0131ddd3841e24578a4742` | ~1,43 GB; 716 M parâmetros BF16; código customizado e dependências PyTorch/CUDA | **Não integrar ao runtime (HF-5)**; benchmark offline apenas se houver lacuna comprovada do OCR atual. |
| [minatosnow/swinv2-base-patch4-window8-256-mineral](https://huggingface.co/minatosnow/swinv2-base-patch4-window8-256-mineral) | **Apache-2.0** | `aef1814d6f803a865e99fe3ad622b549b1b2a748` | `pytorch_model.bin` — 348.900.081 bytes — SHA-256 `0a167c053044f51cb101bbecd3e1672ebf9f346b562bb6ae25467a38b8946f26` | **Rejeitado para produção (HF-4)**: cartão informa accuracy 0,245 e forte overfitting; só há `.bin` (pickle). |
| [DariaZielinska/mineral-classification-deit](https://huggingface.co/DariaZielinska/mineral-classification-deit) | **Não declarada** (metadados e cartão sem licença) | `a0087537c281b20405eff6d2ccb58c78132a4fc1` | `model.safetensors` — 22.128.104 bytes — SHA-256 `1619eb05d3d47446e04558d97504dfd0562b1b6fb1bc0b8423551900ee20da1d` | **Bloqueado por licença (HF-4)**; 10 classes, 80,54% de acurácia de teste; PoC somente após esclarecimento formal. |
| [Nech-C/mineralimage5K-98](https://huggingface.co/datasets/Nech-C/mineralimage5K-98) | **Não declarada** | `36f71feae7778d32dd94b956bb4976420508cc95` | Dataset de origem do DeiT (12.828 treino / 2.749 validação / 2.749 teste) | **Não usar** até licença esclarecida; qualquer uso futuro exige atribuição e validação de licença. |
| GeoGPT-Research-Project/GeoEmbedding | Apache-2.0 | — | Modelo 7B (base Mistral-7B) | **Descartar do runtime** por orçamento de RAM/CPU e empacotamento. |
| GeoGPT-Research-Project/Llama3.1-70B-GeoGPT, Qwen2.5-72B-GeoGPT, GeoGPT-R1-Preview | `other`/contrato próprio | — | 30–31 shards `safetensors` | **Descartar do runtime** por porte e restrições contratuais. |

## Decisões operacionais registradas

- **HF-0:** este registro e a higiene do `.gitignore` foram criados; nenhum dataset/modelo externo foi adicionado ao repositório rastreado ou ao bundle.
- **HF-1:** harness offline em `auditoria/benchmarks/georag_qa.py`; dados reais do GeoRAG-QA baixados apenas em `auditoria/benchmarks/dados_externos/georag_qa/` (ignorado); baseline em `auditoria/relatorios/georag_qa_baseline_2026-12-15.{json,md}`. **Trilha A executada em 20 itens do teste com `qwen3:4b`:** citações válidas 1,0, respostas com citação válida 1,0, F1 lexical médio 0,1519 (respostas longas com raciocínio meta-textual); HOLD/NLI não avaliados por ausência de contrato de governança nas predições. Relatório em `auditoria/relatorios/georag_trilha_a_2026-12-15.md`; predições no diretório ignorado. A **Trilha B permanece pendente** de corpus real; na avaliação do reranker foi usado um corpus de passagens do próprio dataset (625 passagens) explicitamente rotulado como aproximação.
- **HF-2:** módulo opcional e integração ao RAG desligada por padrão; exportação quantizada com 569.849.996 bytes (SHA-256 `02524b93515c3e5473dda5ef3d206b2e49b187dca8e4487e36cb0ca4f9975082`), p50/p95 top-20 de 358,98/377,05 ms e RSS incremental de 950,6 MiB em textos curtos. **Portão de qualidade (15/12/2026):** aprovado em qualidade — interno PT/EN nDCG@10 0,7204 → 0,7677 (+0,0473) e Recall@5 0,8056 → 0,8472 (+0,0416); GeoRAG-QA nDCG@10 +0,0197 e Recall@5 +0,0100, sem regressão e sem falhas. **Custo reprovado em passagens longas:** tempo médio de reranking 4.346 ms (GeoRAG-QA) e 2.278 ms (interno), acima da meta de 800 ms; adoção ativa condicionada a otimização e nova medição. Relatórios em `auditoria/relatorios/reranker_spike_2026-12-15.md` e `auditoria/relatorios/reranker_gate_2026-12-15.md`.
- **HF-3:** não iniciado; depende dos Passos 3 e 4 da F1.
- **HF-4:** SwinV2 rejeitado; DeiT bloqueado por licença.
- **HF-5:** GOT-OCR2_0 fora do runtime.

## Fontes

- Cartões e API do Hugging Face consultados em 2026-12-15 (metadados, licenças, tamanhos e `oid` LFS).
- [GeoRAG-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoRAG-QA), [GeoGPT-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoGPT-QA), [GeoGPT-CoT-QA](https://huggingface.co/datasets/GeoGPT-Research-Project/GeoGPT-CoT-QA), [GeoReranker](https://huggingface.co/GeoGPT-Research-Project/GeoReranker), [GOT-OCR2_0](https://huggingface.co/stepfun-ai/GOT-OCR2_0), [SwinV2](https://huggingface.co/minatosnow/swinv2-base-patch4-window8-256-mineral), [DeiT](https://huggingface.co/DariaZielinska/mineral-classification-deit), [MineralImage5K-98](https://huggingface.co/datasets/Nech-C/mineralimage5K-98).
