"""Painel de leitura visual (F7): figuras e tabelas de um documento."""

import pandas as pd
import streamlit as st

from services import vision_service
from utils.i18n import IDIOMA_PADRAO, t, tf


def _candidatos(documentos):
    """Documentos que a leitura visual aceita (PDF e imagens)."""

    return [
        caminho
        for caminho in (documentos or [])
        if str(caminho).lower().endswith(vision_service.EXTENSOES_VISAO)
    ]


def _renderizar_resultado(resultado, idioma):
    if resultado.get("erro"):
        st.warning(resultado["erro"], icon=":material/error:")

    motivos = resultado.get("motivos") or []

    if resultado.get("revisar"):
        st.warning(
            tf("f7_visao_revisar", idioma, motivos=", ".join(motivos)),
            icon=":material/rate_review:",
        )
    elif resultado.get("ok"):
        st.success(t("f7_visao_ok", idioma), icon=":material/check_circle:")

    if resultado.get("cache"):
        st.caption(
            tf("f7_visao_cache", idioma, data=resultado.get("gerado_em", "—"))
        )

    tabelas = resultado.get("tabelas") or []
    figuras = resultado.get("figuras") or []

    st.markdown(tf("f7_visao_tabelas", idioma, n=len(tabelas)))

    if not tabelas:
        st.caption(t("f7_visao_sem_tabelas", idioma))

    for indice, tabela in enumerate(tabelas, start=1):
        colunas = tabela.get("colunas") or []
        linhas = tabela.get("linhas") or []
        titulo = tabela.get("titulo") or tf(
            "f7_visao_tabela_n",
            idioma,
            n=indice,
        )
        st.caption(
            tf(
                "f7_visao_tabela_pagina",
                idioma,
                titulo=titulo,
                pagina=tabela.get("pagina") or "—",
            )
        )

        if colunas and linhas:
            largura = len(colunas)
            normalizadas = [
                (linha + [""] * largura)[:largura]
                for linha in linhas
                if isinstance(linha, list)
            ]
            st.dataframe(
                pd.DataFrame(normalizadas, columns=colunas),
                width="stretch",
                hide_index=True,
            )
        else:
            st.caption(t("f7_visao_tabela_vazia", idioma))

    if figuras:
        st.markdown(tf("f7_visao_figuras", idioma, n=len(figuras)))

        for figura in figuras:
            titulo = figura.get("titulo") or tf(
                "f7_visao_figura_n",
                idioma,
                n="",
            )
            st.markdown(
                tf(
                    "f7_visao_figura_linha",
                    idioma,
                    titulo=titulo,
                    pagina=figura.get("pagina") or "—",
                    descricao=figura.get("descricao") or "",
                )
            )


def renderizar_painel(documentos, idioma=None):
    """Expander com a leitura visual do documento escolhido."""

    idioma = idioma or st.session_state.get("idioma", IDIOMA_PADRAO)
    candidatos = _candidatos(documentos)

    painel = st.expander(
        t("f7_visao_titulo", idioma),
        icon=":material/visibility:",
        key="f7_visao_painel",
        on_change="rerun",
    )

    if not painel.open:
        return

    if not candidatos:
        st.caption(t("f7_visao_sem_documentos", idioma))
        return

    nomes = [caminho.name for caminho in candidatos]
    escolhido = st.selectbox(
        t("f7_visao_escolher", idioma),
        nomes,
        key="f7_visao_documento",
        label_visibility="collapsed",
    )
    caminho = candidatos[nomes.index(escolhido)]
    resultado = vision_service.carregar_analise(caminho)

    if resultado:
        _renderizar_resultado(resultado, idioma)

    rotulo = (
        t("f7_visao_reanalisar", idioma)
        if resultado
        else t("f7_visao_analisar", idioma)
    )

    if st.button(rotulo, key="f7_visao_botao", icon=":material/auto_awesome:"):
        with st.spinner(t("f7_visao_processando", idioma)):
            novo = vision_service.analisar_documento(
                caminho,
                forcar=True,
                idioma=idioma,
            )

        st.session_state["f7_visao_ultimo"] = novo
        st.rerun()

    ultimo = st.session_state.get("f7_visao_ultimo")

    if ultimo and ultimo.get("arquivo") == str(caminho) and not resultado:
        _renderizar_resultado(ultimo, idioma)
