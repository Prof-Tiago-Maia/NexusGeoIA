r"""Verificador estático da documentação oficial do NexusGeo IA.

Uso:
    .\.venv\Scripts\python.exe packaging\verificar_documentacao.py

Confere, sem rede e sem dependências externas:
- links e imagens internos de todos os arquivos Markdown;
- paridade estrutural (títulos e volume) dos pares PT-BR/EN;
- coerência da versão oficial com README, citação e changelog;
- ausência do diretório legado database/.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

RAIZ = Path(__file__).resolve().parent.parent

PARES_BILINGUES = [
    ("README.md", "README.en.md"),
    ("docs/MANUAL_USUARIO.md", "docs/USER_GUIDE.md"),
    ("docs/METODOLOGIA.md", "docs/METHODOLOGY.md"),
    ("docs/REFERENCIAS.md", "docs/REFERENCES.md"),
    ("PROTOCOLO_PESQUISA.md", "PROTOCOLO_PESQUISA.en.md"),
]

# Arquivos que devem declarar a versão oficial (com ou sem prefixo "v").
ARQUIVOS_COM_VERSAO = [
    "README.md",
    "README.en.md",
    "docs/MANUAL_USUARIO.md",
    "docs/USER_GUIDE.md",
    "docs/METODOLOGIA.md",
    "docs/METHODOLOGY.md",
    "CITATION.cff",
]

IGNORAR_DIRETORIOS = {
    ".venv",
    ".git",
    ".dsh",
    ".pytest_cache",
    ".ruff_cache",
    "build",
    "dist",
    "data",
    "__pycache__",
}

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
TITULO_RE = re.compile(r"^#{1,6} ", re.MULTILINE)
BLOCO_CODIGO_RE = re.compile(r"```.*?```", re.DOTALL)


def _arquivos_markdown() -> list[Path]:
    achados: list[Path] = []
    for caminho in RAIZ.rglob("*.md"):
        if any(parte in IGNORAR_DIRETORIOS for parte in caminho.relative_to(RAIZ).parts):
            continue
        achados.append(caminho)
    return sorted(achados)


def _texto_sem_blocos(caminho: Path) -> str:
    return BLOCO_CODIGO_RE.sub("", caminho.read_text(encoding="utf-8"))


def verificar_links() -> list[str]:
    erros: list[str] = []
    for caminho in _arquivos_markdown():
        texto = _texto_sem_blocos(caminho)
        for alvo_bruto in LINK_RE.findall(texto):
            alvo = alvo_bruto.strip().split()[0].strip("<>")
            if not alvo or alvo.startswith(("http://", "https://", "mailto:", "#")):
                continue
            alvo_sem_ancora = unquote(alvo.split("#", 1)[0].split("?", 1)[0])
            if not alvo_sem_ancora:
                continue
            destino = (caminho.parent / alvo_sem_ancora).resolve()
            if not destino.exists():
                erros.append(
                    f"Link interno quebrado em {caminho.relative_to(RAIZ)}: {alvo}"
                )
    return erros


def verificar_paridade() -> list[str]:
    erros: list[str] = []
    for pt_rel, en_rel in PARES_BILINGUES:
        pt = RAIZ / pt_rel
        en = RAIZ / en_rel
        if not pt.exists() or not en.exists():
            erros.append(f"Par bilíngue ausente: {pt_rel} / {en_rel}")
            continue
        texto_pt = pt.read_text(encoding="utf-8")
        texto_en = en.read_text(encoding="utf-8")
        titulos_pt = len(TITULO_RE.findall(texto_pt))
        titulos_en = len(TITULO_RE.findall(texto_en))
        if titulos_pt != titulos_en:
            erros.append(
                f"Paridade de títulos divergente em {pt_rel} ({titulos_pt}) ",
                f"e {en_rel} ({titulos_en})",
            )
        palavras_pt = len(texto_pt.split())
        palavras_en = len(texto_en.split())
        if palavras_pt and palavras_en / palavras_pt < 0.75:
            erros.append(
                f"Volume do documento EN muito menor que o PT em {pt_rel}/{en_rel}: ",
                f"{palavras_en} vs {palavras_pt} palavras",
            )
    return erros


def _versao_oficial() -> str:
    conteudo = (RAIZ / "config.py").read_text(encoding="utf-8")
    achado = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', conteudo, re.MULTILINE)
    if not achado:
        raise RuntimeError("APP_VERSION não encontrado em config.py")
    return achado.group(1)


def verificar_versao() -> list[str]:
    erros: list[str] = []
    versao = _versao_oficial()
    for rel in ARQUIVOS_COM_VERSAO:
        caminho = RAIZ / rel
        if not caminho.exists():
            erros.append(f"Arquivo de versão ausente: {rel}")
            continue
        texto = caminho.read_text(encoding="utf-8")
        if versao not in texto:
            erros.append(f"Versão {versao} ausente em {rel}")
    changelog = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"## [{versao}]" not in changelog:
        erros.append(f"Seção ## [{versao}] ausente em CHANGELOG.md")
    if f"[{versao}]:" not in changelog:
        erros.append(f"Link de referência [{versao}] ausente em CHANGELOG.md")
    return erros


def verificar_higiene() -> list[str]:
    erros: list[str] = []
    if (RAIZ / "database").exists():
        erros.append("Diretório legado database/ presente na raiz do repositório")
    return erros


def main() -> int:
    erros: list[str] = []
    erros.extend(verificar_links())
    erros.extend(verificar_paridade())
    erros.extend(verificar_versao())
    erros.extend(verificar_higiene())
    if erros:
        print(f"Documentação com {len(erros)} problema(s):")
        for erro in erros:
            print(f"- {erro}")
        return 1
    print("Documentação OK: links, paridade PT-BR/EN, versão e higiene verificados.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
