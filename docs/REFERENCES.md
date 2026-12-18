# Scientific, Regulatory, and Data Source References — NexusGeo IA v1.0.1

**English** | [Português (PT-BR)](REFERENCIAS.md)

Technical bibliography, government databases, international geological survey services, cartographic standards, and computational models integrated into **NexusGeo IA v1.0.1**.

---

## 1. Brazilian National Geoscientific and Regulatory Databases

1. **SGB / CPRM — RIGeo (Institutional Geoscience Repository).** Geological Survey of Brazil. Digital archive of technical reports, geological maps, explanatory notes, and scientific publications. Available at: https://rigeo.sgb.gov.br/.
2. **SGB / CPRM — GeoSGB & Institutional GeoServer (OGC WFS 2.0).** Geological Survey of Brazil. Official vector layers for lithostratigraphy (`litoestratigrafia_1m` to `_25k`) and mineral resource occurrences (`ocorrencias_recursos_minerais`). Endpoint: https://geoservicos.sgb.gov.br/geoserver/ows.
3. **SGB / CPRM — SIAGAS & RIMAS.** Groundwater Information System and Integrated Groundwater Monitoring Network. Available at: https://siagasweb.sgb.gov.br/.
4. **SGB / CPRM & INDE — GEOSSIT.** Brazilian Registry and Quantification System of Geosites and Geodiversity Sites, integrated with the National Spatial Data Infrastructure (INDE). Available at: https://www.sgb.gov.br/geossit/.
5. **ANM — SIGMINE (Mining Geographic Information System).** National Mining Agency of Brazil. Open regulatory dataset of mining tenements, exploration permits, and mining concessions. Available at: https://geo.anm.gov.br/.
6. **ANA — SNIRH & HidroWeb.** National Water and Basic Sanitation Agency of Brazil. National inventory of stream-gauge and rainfall stations and hydrological time series. Available at: https://www.snirh.gov.br/hidroweb/.

---

## 2. International Geoscientific and Bibliographic Databases

7. **Macrostrat.** PETERS, S. E.; HUSSON, J. M.; CZAPLWSKI, J. *Macrostrat: a platform for geological data integration and deep-time research*. Geochemistry, Geophysics, Geosystems, v. 19, n. 4, p. 1393–1409, 2018. University of Wisconsin–Madison. Available at: https://macrostrat.org/.
8. **OpenAlex.** PRIEM, J.; PIWOWAR, H.; ORR, R. *OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts*. arXiv:2205.01833, 2022. Available at: https://openalex.org/.
9. **OneGeology.** Consortium of Geological Surveys. Global geological map data portal and OGC services. Available at: https://portal.onegeology.org/.
10. **USGS — ScienceBase & National Geologic Map Database.** United States Geological Survey. Public catalog of geoscientific datasets. Available at: https://www.sciencebase.gov/.
11. **NRCan / GSC — Geological Survey of Canada (GEOSCAN & Open Maps).** Natural Resources Canada. Available at: https://geoscan.nrcan.gc.ca/.
12. **EGDI — European Geological Data Infrastructure.** EuroGeoSurveys. Pan-European geological data infrastructure. Available at: https://www.europe-geology.eu/.
13. **Geoscience Australia & Geological Survey of Queensland (GA / GSQ).** Open geoscientific catalogs of Australia. Available at: https://www.ga.gov.au/.
14. **GSJ / AIST — Geological Survey of Japan.** Seamless Digital Geological Map of Japan & Geoinformation Service. Available at: https://gbank.gsj.jp/.
15. **GeoNet / GNS Science (New Zealand).** Geological hazard and earth science data platform. Available at: https://www.geonet.org.nz/.
16. **Council for Geoscience (CGS) & Digital Earth Africa.** South African geoscientific services and continental Earth observation platform. Available at: https://www.geoscience.org.za/ and https://www.digitalearthafrica.org/.
17. **NGD — National Geosciences Database (Saudi Arabia / SGS).** Saudi Geological Survey Open Data. Available at: https://ngd.sgs.gov.sa/.
18. **GSI — Bhukosh (Geological Survey of India).** National spatial geoscientific portal of India. Available at: https://bhukosh.gsi.gov.in/.

---

## 3. Language, Vision, Embedding, and Information Retrieval Models

19. **Qwen3 Technical Report.** Qwen Team (Alibaba Cloud). *Qwen3: Think Deeper, Act Faster*. Base model `Qwen/Qwen3-4B` (Apache-2.0), 2025. Available at: https://huggingface.co/Qwen/Qwen3-4B.
20. **NexusGeo Qwen3-4B v2 (QLoRA GGUF).** MAIA, T. F. A. *tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF* (`Q4_K_M`, Apache-2.0), 2026. Available at: https://huggingface.co/tiagotmaia/nexusgeo-qwen3-4b-v2-GGUF.
21. **Qwen3-VL / Qwen-VL Series.** Qwen Team. Local multimodal model `qwen3-vl:4b` used for on-demand visual extraction of figures and tables via Ollama.
22. **BGE-M3.** CHEN, J. et al. *BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation*. arXiv:2402.03216, 2024. (`BAAI/bge-m3`).
23. **QLoRA.** DETTMERS, T.; PAGNONI, A.; HOLTZMAN, A.; ZETTLEMOYER, L. *QLoRA: Efficient Finetuning of Quantized LLMs*. Advances in Neural Information Processing Systems (NeurIPS), v. 36, 2023. arXiv:2305.14314.
24. **Reciprocal Rank Fusion (RRF).** CORMACK, G. V.; CLARKE, C. L. A.; BUETTCHER, S. *Reciprocal rank fusion outperforms condorcet and individual rank learning methods*. In: Proceedings of the 32nd International ACM SIGIR Conference, p. 758–759, 2009.
25. **RapidOCR.** RapidAI. CPU optical character recognition engine built on ONNX Runtime / PaddleOCR. Available at: https://github.com/RapidAI/RapidOCR.
26. **LLM Bias Mitigation and Cross-Family Evaluation:**
    - PANICKSSERY, A.; BOWMAN, S. R.; FENG, S. *LLM Evaluators Recognize and Favor Their Own Generations*. arXiv:2404.13076, 2024.
    - ZHENG, L. et al. *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. Advances in Neural Information Processing Systems (NeurIPS), 2023. arXiv:2306.05685.

---

## 4. Geodetic, Cartographic, and Bibliographic Standards

27. **IBGE — SIRGAS 2000 & IMW/CIM Sheet Articulation.** Brazilian Institute of Geography and Statistics. Geocentric Reference System for the Americas (`SIRGAS 2000`) and systematic International Map of the World sheet breakdown (`1:1,000,000` to `1:25,000`).
28. **EPSG Geodetic Parameter Dataset — EPSG:4326 (WGS 84).** International Association of Oil & Gas Producers (IOGP). Global geodetic reference system used for GeoJSON and spatial CSV serialization.
29. **OGC Web Feature Service (WFS) 2.0 Interface Standard (ISO 19142).** Open Geospatial Consortium. Vector query standard used by the lithostratigraphic connector.
30. **ABNT NBR 6023:2018.** Brazilian Association of Technical Standards. *Information and documentation — References — Preparation*. Bibliographic standard applied to `.docx` and `.md` technical reports.
