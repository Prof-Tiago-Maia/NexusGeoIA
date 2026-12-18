"""Fonte Inter embutida na interface (SIL OFL 1.1).

O arquivo viaja em assets/fonts/Inter-latin.woff2 (variável, subset latino)
e é injetado como data URI: a interface não depende de rede, de CDN nem de
server.enableStaticServing e funciona igual no pacote portátil. Sem o
arquivo, a função devolve string vazia e o app cai na pilha de fontes do
sistema — nunca quebra.
"""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

from config import diretorio_do_projeto

NOME_ARQUIVO = "Inter-latin.woff2"
DIRETORIO_RELATIVO = Path("assets") / "fonts"
ASSINATURA_WOFF2 = b"wOF2"

# A variável cobre 100..900; 400 e 600 são os pesos usados pela interface.
PESOS = "100 900"


def caminho_da_fonte():
    """Caminho absoluto do arquivo da fonte (exista ele ou não)."""

    return Path(diretorio_do_projeto()) / DIRETORIO_RELATIVO / NOME_ARQUIVO


@lru_cache(maxsize=1)
def css_fonte_inter():
    """Bloco de estilo com o @font-face da Inter, ou string vazia."""

    caminho = caminho_da_fonte()

    try:
        dados = caminho.read_bytes()
    except OSError:
        return ""

    if not dados.startswith(ASSINATURA_WOFF2):
        return ""

    codificado = base64.b64encode(dados).decode("ascii")

    return (
        "<style>"
        "@font-face{font-family:'Inter';font-style:normal;"
        "font-weight:" + PESOS + ";font-display:swap;"
        "src:url(data:font/woff2;base64," + codificado + ") format('woff2');"
        "}"
        "html,body,[data-testid='stAppViewContainer'],[data-testid='stSidebar']{"
        "font-family:'Inter','Segoe UI',system-ui,sans-serif;}"
        "</style>"
    )
