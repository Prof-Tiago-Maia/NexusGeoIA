# Política de Segurança / Security Policy — NexusGeo IA

## Português (PT-BR)

### Versões Suportadas

| Versão | Suporte de Segurança |
| --- | --- |
| `1.0.x` (`v1.0.1`) | Suportada ativamente |
| `< 1.0.0` | Sem suporte |

### Premissas de Segurança da Arquitetura Local-First

- **Inferência e processamento locais:** síntese LLM (`Ollama`), embeddings (`bge-m3`), leitura visual (`qwen3-vl:4b`), OCR (`RapidOCR`) e armazenamento transacional (`SQLite WAL` com `PRAGMA secure_delete=ON`) rodam localmente na máquina do usuário.
- **Neutralização de Formula Injection:** `services/exportacao_segura.py` sanitiza células iniciadas por `=`, `+`, `-`, `@`, tabulação, `CR` e `LF` em todas as exportações CSV, XLSX e GeoJSON.
- **Proteção contra Path Traversal e Uploads Maliciosos:** validação de cabeçalho binário `%PDF-`, cotas de disco (`NEXUSGEO_DOCS_COTA_BYTES`), resolução estrita de caminhos dentro de `docs/` na renderização Base64 e verificação de SHA-256 no provisionamento do modelo GGUF (`setup_llm.py`).
- **Isolamento de segredos no empacotamento:** `packaging/build_portatil.ps1` bloqueia a geração do `.zip` caso detecte `.env`, `secrets.toml`, chaves privadas, bancos `.db` locais ou caches de sessão.

### Como Reportar uma Vulnerabilidade

**Não abra uma Issue pública para vulnerabilidades de segurança.**

Utilize o canal privado oficial do GitHub (**Private Vulnerability Reporting**):
- https://github.com/Prof-Tiago-Maia/NexusGeoIA/security/advisories/new

Inclua versão afetada (`APP_VERSION`), sistema operacional, passos mínimos de reprodução e impacto potencial (ex.: injeção em planilha, travessia de diretório, desserialização ou vazamento de dados locais).

---

## English

### Supported Versions

| Version | Security Support |
| --- | --- |
| `1.0.x` (`v1.0.1`) | Actively supported |
| `< 1.0.0` | Unsupported |

### Local-First Architecture Security Assumptions

- **Local inference and processing:** LLM synthesis (`Ollama`), embeddings (`bge-m3`), visual reading (`qwen3-vl:4b`), OCR (`RapidOCR`), and transactional storage (`SQLite WAL` with `PRAGMA secure_delete=ON`) run locally on the user's machine.
- **Formula Injection neutralization:** `services/exportacao_segura.py` sanitizes cells starting with `=`, `+`, `-`, `@`, tab, `CR`, and `LF` in all CSV, XLSX, and GeoJSON exports.
- **Protection against Path Traversal and Malicious Uploads:** validation of the `%PDF-` binary header, disk quotas (`NEXUSGEO_DOCS_COTA_BYTES`), strict path resolution inside `docs/` during Base64 rendering, and SHA-256 verification in GGUF model provisioning (`setup_llm.py`).
- **Secret isolation in packaging:** `packaging/build_portatil.ps1` blocks generation of the `.zip` if it detects `.env`, `secrets.toml`, private keys, local `.db` databases, or session caches.

### Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub Issues.**

Use the official private GitHub channel (**Private Vulnerability Reporting**):
- https://github.com/Prof-Tiago-Maia/NexusGeoIA/security/advisories/new

Include the affected version (`APP_VERSION`), operating system, minimal reproduction steps, and potential impact (e.g., spreadsheet injection, directory traversal, deserialization, or local data leakage).
