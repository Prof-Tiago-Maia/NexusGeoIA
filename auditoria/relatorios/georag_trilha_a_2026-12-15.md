# Relatório de linha de base — GeoRAG-QA (benchmark offline)

- **Gerado em:** 2026-12-15T15:43:08Z
- **Fonte:** https://huggingface.co/datasets/GeoGPT-Research-Project/GeoRAG-QA
- **Licença:** CC-BY-NC-4.0
- **Atribuição:** GeoGPT-Research-Project/GeoRAG-QA — Copyright (c) 2025 Zhejiang Lab — CC-BY-NC-4.0
- **Escopo:** benchmark offline; não faz parte do runtime nem do bundle
- **SHA-256 da entrada:** `145b02f7caf6bbf5b23605b1cf84bb6e843260483a2b3640eb0d46f88654d8fd`
- **Total de itens:** 938

## Split determinístico

- **Semente:** 42
- **Fração dev:** 0.3
- **dev:** 281 itens
- **teste:** 657 itens
- **Algoritmo:** sha256(semente:id) ordenado; primeiros round(total*fracao_dev) em dev

## Trilhas

### trilha_a_grounding

- **Status:** executado
- **Descrição:** avalia citações [E-...] válidas, F1 lexical contra referência, veredito/HOLD e contradição semântica quando presentes
- **Motivo:** —

### trilha_b_recuperacao

- **Status:** nao_executado
- **Descrição:** Recall@5, Recall@10, MRR@10 e nDCG@10 exigem corpus real
- **Motivo:** contexts do GeoRAG-QA não formam corpus de recuperação com distratores; construir corpus real antes de medir Recall@k/MRR@k/nDCG@k

## Métricas da Trilha A

- **total_itens:** 938
- **total_avaliados:** 20
- **sem_predicao:** 918
- **taxa_citacoes_validas:** 1.0
- **taxa_respostas_com_citacao_valida:** 1.0
- **f1_lexico_referencia_medio:** 0.1519
- **taxa_revisao_humana:** None
- **contradicoes_semanticas:** 0
- **distribuicao_veredito:** {}

## Observações metodológicas

- A Trilha B não foi executada porque o GeoRAG-QA fornece `contexts` e referência, mas não um corpus completo com distratores; usar apenas os contextos como corpus seria um teste circular.
- O dataset é CC-BY-NC-4.0: uso somente em pesquisa/avaliação não comercial; não versionar nem incluir no bundle.
- As métricas de predição exigem um arquivo de predições JSONL com `id`, `resposta` e, opcionalmente, `veredito` e `contradicao_semantica`.
