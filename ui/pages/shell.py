"""Navegação por páginas (F6): ponte entre o shell e app_pages/.

O corpo das páginas vive em app.py porque depende do estado que o shell
monta (modelo, limites, fontes ativas, documentos do acervo). Em vez de
duplicar esse estado em módulos, o shell registra as funções aqui e cada
arquivo de app_pages/ apenas executa a sua. Assim o Streamlit ganha URL
por aba (/consulta, /dossie, ...) sem mover o código e sem quebrar o
layout em colunas.
"""

from __future__ import annotations

import streamlit as st

from utils.i18n import IDIOMA_PADRAO, t

CHAVES_ABAS = (
    "f6_aba_consulta",
    "f6_aba_dossie",
    "f6_aba_mapa",
    "f6_aba_dados",
)

ICONES_ABAS = (
    ":material/chat:",
    ":material/description:",
    ":material/map:",
    ":material/table_chart:",
)

URLS_ABAS = ("consulta", "dossie", "mapa", "dados")

CAMINHOS_ABAS = (
    "app_pages/consulta.py",
    "app_pages/dossie.py",
    "app_pages/mapa.py",
    "app_pages/dados.py",
)

_AJUDAS = (
    "f6_aba_consulta_ajuda",
    "f6_aba_dossie_ajuda",
    "f6_aba_mapa_ajuda",
    "f6_aba_dados_ajuda",
)

_PAGINAS: dict[str, object] = {}


def titulos(idioma=None):
    """Títulos das abas no idioma pedido (navegação e teste)."""

    idioma = idioma or st.session_state.get("idioma", IDIOMA_PADRAO)

    return [t(chave, idioma=idioma) for chave in CHAVES_ABAS]


def ajuda(idioma=None):
    """Descrição curta de cada página (tooltip da navegação)."""

    idioma = idioma or st.session_state.get("idioma", IDIOMA_PADRAO)

    return [t(chave, idioma=idioma) for chave in _AJUDAS]


def paginas(idioma=None):
    """Lista de st.Page na ordem das abas, com a Consulta como padrão."""

    rotulos = titulos(idioma)
    descricoes = ajuda(idioma)

    return [
        st.Page(
            caminho,
            title=rotulo,
            icon=icone,
            url_path=url,
            default=indice == 0,
            help=descricao,
        )
        for indice, (caminho, url, icone, rotulo, descricao) in enumerate(
            zip(
                CAMINHOS_ABAS,
                URLS_ABAS,
                ICONES_ABAS,
                rotulos,
                descricoes,
                strict=True,
            )
        )
    ]


def registrar(**funcoes):
    """Guarda as funções das páginas definidas pelo shell."""

    _PAGINAS.update(funcoes)


def executar(nome):
    """Executa a página registrada para o arquivo de app_pages/."""

    funcao = _PAGINAS.get(nome)

    if funcao is None:
        raise RuntimeError(
            "Página não registrada pelo shell: "
            f"{nome}. app.py precisa chamar ui_shell.registrar()."
        )

    funcao()


def indice_da_pagina(pagina):
    """Índice da página ativa a partir do objeto devolvido por st.navigation.

    O título é a única identidade estável: nesta versão do Streamlit o
    ``url_path`` volta vazio no objeto retornado por ``st.navigation``.
    """

    titulo = getattr(pagina, "title", None)
    rotulos = titulos()

    return rotulos.index(titulo) if titulo in rotulos else 0


def url_da_pagina(pagina):
    """URL (consulta, dossie, ...) da página ativa."""

    return URLS_ABAS[indice_da_pagina(pagina)]
