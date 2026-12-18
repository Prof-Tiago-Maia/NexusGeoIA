# Guia de Contribuição / Contributing Guide — NexusGeo IA

## Português (PT-BR)

Contribuições técnicas (correções de bugs, novos conectores geocientíficos públicos, melhorias de performance e documentação) são bem-vindas neste projeto independente sob licença **MIT**.

### 1. Ambiente de Desenvolvimento

- **Python suportado:** `3.13` ou `3.14` (Windows x64).
- **Configuração local:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
```

### 2. Regras Arquiteturais e Invariantes Obrigatórias

1. **Separação de camadas:** orquestração e governança em `core/`, conectores externos, RAG, visão e persistência em `services/`, normalização geodésica/CIM em `adapters/`, apresentação Streamlit exclusiva em `ui/` e `app_pages/`, e textos visíveis em `utils/i18n.py`.
2. **Paridade bilíngue (`PT-BR` e `EN`):** toda nova chave de interface deve existir simultaneamente nos blocos `"pt"` e `"en"` de `utils/i18n.py`. Alterações em `README.md`, `docs/MANUAL_USUARIO.md`, `docs/METODOLOGIA.md`, `docs/REFERENCIAS.md` ou `PROTOCOLO_PESQUISA.md` exigem atualização simétrica do respectivo arquivo em inglês.
3. **Guarda do banco de dados (`DB_INTOCADO=True`):** testes e benchmarks nunca devem abrir ou modificar `data/nexusgeoia.db`. Utilize sempre diretórios temporários via `NEXUSGEO_DB_PATH` e `ASSISTENTE_DATA_DIR`.
4. **Sanitização de exportações:** qualquer geração de CSV, XLSX ou GeoJSON a partir de dados externos, documentos ou LLM deve passar por `services/exportacao_segura.py`.
5. **Zero credenciais versionadas:** nunca inclua tokens, chaves de API, dados pessoais ou caminhos absolutos locais no código ou nos testes.

### 3. Checklist Antes de Abrir um Pull Request

Execute todos os comandos abaixo na raiz do repositório e confirme saída limpa:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe packaging\auditoria_estatica.py
.\.venv\Scripts\python.exe packaging\verificar_documentacao.py
.\.venv\Scripts\python.exe -m pytest -q
```

---

## English

Technical contributions (bug fixes, public geoscientific connectors, performance improvements, and documentation updates) are welcome under the **MIT** license.

### 1. Development Environment

- **Supported Python:** `3.13` or `3.14` (Windows x64).
- **Local setup:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
```

### 2. Architectural Rules and Mandatory Invariants

1. **Layer separation:** keep orchestration and epistemic verification in `core/`, data/LLM/RAG/SQLite services in `services/`, spatial CIM adapters in `adapters/`, Streamlit UI in `ui/` and `app_pages/`, and all UI strings in `utils/i18n.py`.
2. **Strict PT-BR / EN parity:** update both `"pt"` and `"en"` dictionaries in `utils/i18n.py` and keep paired documentation files synchronized (`README*`, `docs/*`, `PROTOCOLO_PESQUISA*`).
3. **Database integrity (`DB_INTOCADO=True`):** tests must isolate persistence using temporary `NEXUSGEO_DB_PATH` paths and never touch `data/nexusgeoia.db`.
4. **Export sanitization:** route all CSV, XLSX, and GeoJSON exports through `services/exportacao_segura.py`.
5. **Zero committed credentials:** never include tokens, API keys, personal data, or local absolute paths in code or tests.

### 3. Pull Request Checklist

Run all commands below from the repository root and confirm a clean exit:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe packaging\auditoria_estatica.py
.\.venv\Scripts\python.exe packaging\verificar_documentacao.py
.\.venv\Scripts\python.exe -m pytest -q
```
