# Referências Científicas, Normativas e Fontes de Dados — NexusGeo IA v1.0.1

[English](REFERENCES.md) | **Português (PT-BR)**

Bibliografia técnica, bases governamentais, serviços geológicos internacionais, normas cartográficas e modelos computacionais integrados ao **NexusGeo IA v1.0.1**.

---

## 1. Bases Geocientíficas e Regulatórias Nacionais (Brasil)

1. **SGB / CPRM — RIGeo (Repositório Institucional de Geociências).** Serviço Geológico do Brasil. Acervo digital de relatórios técnicos, cartas geológicas, notas explicativas e produção científica. Disponível em: https://rigeo.sgb.gov.br/.
2. **SGB / CPRM — GeoSGB & GeoServer Institucional (OGC WFS 2.0).** Serviço Geológico do Brasil. Camadas vetoriais oficiais de litoestratigrafia (`litoestratigrafia_1m` a `_25k`) e ocorrências de recursos minerais (`ocorrencias_recursos_minerais`). Endpoint: https://geoservicos.sgb.gov.br/geoserver/ows.
3. **SGB / CPRM — SIAGAS & RIMAS.** Sistema de Informações de Águas Subterrâneas e Rede Integrada de Monitoramento das Águas Subterrâneas. Disponível em: https://siagasweb.sgb.gov.br/.
4. **SGB / CPRM & INDE — GEOSSIT.** Sistema de Cadastro e Quantificação de Geossítios e Sítios da Geodiversidade do Brasil, integrado à Infraestrutura Nacional de Dados Espaciais (INDE). Disponível em: https://www.sgb.gov.br/geossit/.
5. **ANM — SIGMINE (Sistema de Informações Geográficas da Mineração).** Agência Nacional de Mineração. Dados abertos de processos minerários, requerimentos, alvarás de pesquisa e concessões de lavra. Disponível em: https://geo.anm.gov.br/.
6. **ANA — SNIRH & HidroWeb.** Agência Nacional de Águas e Saneamento Básico. Inventário nacional de estações fluviométricas e pluviométricas e séries históricas hidrológicas. Disponível em: https://www.snirh.gov.br/hidroweb/.

---

## 2. Bases Geocientíficas e Bibliográficas Internacionais

7. **Macrostrat.** PETERS, S. E.; HUSSON, J. M.; CZAPLWSKI, J. *Macrostrat: a platform for geological data integration and deep-time research*. Geochemistry, Geophysics, Geosystems, v. 19, n. 4, p. 1393–1409, 2018. University of Wisconsin–Madison. Disponível em: https://macrostrat.org/.
8. **OpenAlex.** PRIEM, J.; PIWOWAR, H.; ORR, R. *OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts*. arXiv:2205.01833, 2022. Disponível em: https://openalex.org/.
9. **OneGeology.** Consortium of Geological Surveys. Global geological map data portal and OGC services. Disponível em: https://portal.onegeology.org/.
10. **USGS — ScienceBase & National Geologic Map Database.** United States Geological Survey. Catálogo público de conjuntos de dados geocientíficos. Disponível em: https://www.sciencebase.gov/.
11. **NRCan / GSC — Geological Survey of Canada (GEOSCAN & Open Maps).** Natural Resources Canada. Disponível em: https://geoscan.nrcan.gc.ca/.
12. **EGDI — European Geological Data Infrastructure.** EuroGeoSurveys. Infraestrutura pan-europeia de dados geológicos. Disponível em: https://www.europe-geology.eu/.
13. **Geoscience Australia & Geological Survey of Queensland (GA / GSQ).** Catálogos geocientíficos abertos da Austrália. Disponível em: https://www.ga.gov.au/.
14. **GSJ / AIST — Geological Survey of Japan.** Seamless Digital Geological Map of Japan & Geoinformation Service. Disponível em: https://gbank.gsj.jp/.
15. **GeoNet / GNS Science (Nova Zelândia).** Geological hazard and earth science data platform. Disponível em: https://www.geonet.org.nz/.
16. **Council for Geoscience (CGS) & Digital Earth Africa.** Serviços geocientíficos e observação continental africana. Disponível em: https://www.geoscience.org.za/ e https://www.digitalearthafrica.org/.
17. **NGD — National Geosciences Database (Arábia Saudita / SGS).** Saudi Geological Survey Open Data. Disponível em: https://ngd.sgs.gov.sa/.
18. **GSI — Bhukosh (Geological Survey of India).** Portal espacial geocientífico nacional da Índia. Disponível em: https://bhukosh.gsi.gov.in/.

---

## 3. Modelos de Linguagem, Visão, Embeddings e Recuperação da Informação

19. **Qwen3 Technical Report.** Qwen Team (Alibaba Cloud). *Qwen3: Think Deeper, Act Faster*. Modelo base `Qwen/Qwen3-4B` (Apache-2.0), 2025. Disponível em: https://huggingface.co/Qwen/Qwen3-4B.
20. **NexusGeo Qwen3-4B v2 (QLoRA GGUF).** MAIA, T. F. A. *tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF* (`Q4_K_M`, Apache-2.0), 2026. Disponível em: https://huggingface.co/tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF.
21. **Qwen3-VL / Qwen-VL Series.** Qwen Team. Modelo multimodal local `qwen3-vl:4b` utilizado na extração visual sob demanda de tabelas e figuras via Ollama.
22. **BGE-M3.** CHEN, J. et al. *BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation*. arXiv:2402.03216, 2024. (`BAAI/bge-m3`).
23. **QLoRA.** DETTMERS, T.; PAGNONI, A.; HOLTZMAN, A.; ZETTLEMOYER, L. *QLoRA: Efficient Finetuning of Quantized LLMs*. Advances in Neural Information Processing Systems (NeurIPS), v. 36, 2023. arXiv:2305.14314.
24. **Reciprocal Rank Fusion (RRF).** CORMACK, G. V.; CLARKE, C. L. A.; BUETTCHER, S. *Reciprocal rank fusion outperforms condorcet and individual rank learning methods*. In: Proceedings of the 32nd International ACM SIGIR Conference, p. 758–759, 2009.
25. **RapidOCR.** RapidAI. Motor de reconhecimento óptico de caracteres em CPU baseado em ONNX Runtime / PaddleOCR. Disponível em: https://github.com/RapidAI/RapidOCR.
26. **Mitigação de Viés e Avaliação por LLMs:**
    - PANICKSSERY, A.; BOWMAN, S. R.; FENG, S. *LLM Evaluators Recognize and Favor Their Own Generations*. arXiv:2404.13076, 2024.
    - ZHENG, L. et al. *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. Advances in Neural Information Processing Systems (NeurIPS), 2023. arXiv:2306.05685.

---

## 4. Normas Geodésicas, Cartográficas e Documentais

27. **IBGE — SIRGAS 2000 & Articulação CIM.** Instituto Brasileiro de Geografia e Estatística. Sistema de Referência Geocêntrico para as Américas (`SIRGAS 2000`) e articulação sistemática de folhas da Carta Internacional do Mundo ao Milionésimo (`1:1.000.000` a `1:25.000`).
28. **EPSG Geodetic Parameter Dataset — EPSG:4326 (WGS 84).** International Association of Oil & Gas Producers (IOGP). Sistema geodésico global adotado na serialização GeoJSON e CSV espacial.
29. **OGC Web Feature Service (WFS) 2.0 Interface Standard (ISO 19142).** Open Geospatial Consortium. Padrão de consulta vetorial utilizado no conector litoestratigráfico.
30. **ABNT NBR 6023:2018.** Associação Brasileira de Normas Técnicas. *Informação e documentação — Referências — Elaboração*. Padrão aplicado à geração de referências nos pareceres `.docx` e `.md`.
