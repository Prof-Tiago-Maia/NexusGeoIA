"""Orientação de primeira abertura (F6).

Mostra um diálogo curto no primeiro uso e some para sempre quando o usuário
pede. A decisão é persistida em data/preferencias.json, ao lado do banco;
sem arquivo (ou com arquivo ilegível) o diálogo volta — o padrão é educado,
nunca silencioso.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import streamlit as st

from config import DATA_DIR
from utils.i18n import IDIOMA_PADRAO, t

DIRETORIO_PREFERENCIAS = Path(DATA_DIR)
NOME_ARQUIVO = "preferencias.json"
CHAVE_ARQUIVO = "orientacao_vista"
CHAVE_SESSAO = "f6_orientacao_vista"
CHAVE_CACHE = "_f6_orientacao_persistida"
PASSOS = (
    "f6_orientacao_passo_1",
    "f6_orientacao_passo_2",
    "f6_orientacao_passo_3",
)


def caminho_preferencias():
    """Caminho do JSON de preferências (pode não existir)."""

    return DIRETORIO_PREFERENCIAS / NOME_ARQUIVO


def _ler_preferencias():
    """Dicionário de preferências; vazio quando ausente ou inválido."""

    try:
        dados = json.loads(caminho_preferencias().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}

    return dados if isinstance(dados, dict) else {}


def _gravar_preferencias(dados):
    """Grava de forma atômica; falha de disco não derruba a interface."""

    caminho = caminho_preferencias()

    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = caminho.with_suffix(".tmp")
        temporario.write_text(
            json.dumps(dados, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporario.replace(caminho)
        return True
    except OSError:
        return False


def orientacao_persistida():
    """True quando o usuário já pediu para não ver o diálogo novamente."""

    if CHAVE_CACHE not in st.session_state:
        st.session_state[CHAVE_CACHE] = bool(
            _ler_preferencias().get(CHAVE_ARQUIVO)
        )

    return bool(st.session_state.get(CHAVE_CACHE))


def marcar_orientacao_vista(persistir=False):
    """Fecha o diálogo nesta sessão e, opcionalmente, para sempre."""

    st.session_state[CHAVE_SESSAO] = True

    if not persistir:
        return True

    dados = _ler_preferencias()
    dados[CHAVE_ARQUIVO] = True
    gravou = _gravar_preferencias(dados)
    st.session_state[CHAVE_CACHE] = bool(gravou)

    return gravou


def deve_mostrar_orientacao():
    """Decide se o diálogo abre neste run.

    Nunca abre em teste (PYTEST_CURRENT_TEST), para não poluir AppTest, nem
    depois de dispensado na sessão ou persistido pelo usuário.
    """

    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False

    if st.session_state.get(CHAVE_SESSAO):
        return False

    return not orientacao_persistida()


def renderizar_dialogo_orientacao(idioma=None):
    """Abre o diálogo de boas-vindas com os três passos do fluxo."""

    idioma = idioma or IDIOMA_PADRAO

    @st.dialog(t("f6_orientacao_titulo", idioma), width="large")
    def _dialogo():
        st.caption(t("f6_orientacao_subtitulo", idioma))

        for chave in PASSOS:
            st.markdown(t(chave, idioma))

        coluna_primaria, coluna_secundaria = st.columns(2)

        if coluna_primaria.button(
            t("f6_orientacao_comecar", idioma),
            key="f6_orientacao_comecar",
            type="primary",
            width="stretch",
        ):
            marcar_orientacao_vista()
            st.rerun()

        if coluna_secundaria.button(
            t("f6_orientacao_nao_mostrar", idioma),
            key="f6_orientacao_nao_mostrar",
            width="stretch",
        ):
            marcar_orientacao_vista(persistir=True)
            st.rerun()

    _dialogo()
