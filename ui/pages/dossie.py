"""Página Dossiê de Área (MVP D4 herdado pela F6)."""

from __future__ import annotations

import streamlit as st

from core.dossie_service import (
    PLANO_DOSSIE_PASSOS,
    RAIO_PADRAO_KM,
    TETO_AREA_KM2,
    calcular_area_circulo_km2,
    executar_dossie_area,
    validar_teto_area,
)
from ui.tema import html_cartao_unidade_ponto
from utils.i18n import t


def renderizar_pagina_dossie(idioma=None):
    """Renderiza a página Dossiê de Área com plano fixo de 10 passos."""

    st.subheader(t("f6_dossie_titulo", idioma))
    st.caption(t("f6_dossie_subtitulo", idioma))

    modo = st.segmented_control(
        "Entrada",
        options=["Coordenada", "Folha CIM"],
        default="Coordenada",
        key="f6_dossie_modo",
        label_visibility="collapsed",
    ) or "Coordenada"

    col_esq, col_dir = st.columns([1.2, 1.0], gap="large")

    with col_esq:
        lat_val = None
        lon_val = None
        folha_val = None

        if modo == "Coordenada":
            c1, c2, c3 = st.columns([1.0, 1.0, 0.8])
            lat_txt = c1.text_input("Latitude", value="-3.1190", key="f6_dossie_lat")
            lon_txt = c2.text_input("Longitude", value="-60.0217", key="f6_dossie_lon")
            raio_km = c3.number_input(
                "Raio (km)",
                min_value=1.0,
                max_value=80.0,
                value=float(RAIO_PADRAO_KM),
                step=1.0,
                key="f6_dossie_raio",
            )
            try:
                lat_val = float(lat_txt.replace(",", "."))
                lon_val = float(lon_txt.replace(",", "."))
            except ValueError:
                lat_val = None
                lon_val = None
        else:
            c1, c2 = st.columns([1.4, 0.8])
            folha_val = c1.text_input("Folha CIM", value="SA.20-Z-D-III", key="f6_dossie_cim")
            raio_km = c2.number_input(
                "Raio (km)",
                min_value=1.0,
                max_value=80.0,
                value=float(RAIO_PADRAO_KM),
                step=1.0,
                key="f6_dossie_raio_cim",
            )

        area_km2 = calcular_area_circulo_km2(raio_km)
        ok_teto, msg_teto = validar_teto_area(area_km2)
        if not ok_teto:
            st.error(msg_teto)
        else:
            st.caption(f"Plano fixo · ≈ {area_km2:,.1f} km² · dentro do teto ({int(TETO_AREA_KM2):,} km²)")

        gerar = st.button(
            t("f6_gerar_dossie", idioma),
            type="primary",
            disabled=not ok_teto,
            key="f6_dossie_gerar_btn",
            icon=":material/play_arrow:",
        )

    with col_dir:
        st.markdown("**Plano · 10 passos**")
        for idx, passo in enumerate(PLANO_DOSSIE_PASSOS, start=1):
            st.caption(f"{idx}. `{passo}`")

    if gerar:
        with st.status("Executando plano fixo do dossiê...", expanded=True, state="running") as status_box:
            resultado = executar_dossie_area(
                lat=lat_val,
                lon=lon_val,
                folha_cim=folha_val,
                raio_km=raio_km,
            )
            for p in resultado.get("passos") or ():
                st.write(f"`{p['passo']}` — **{p['estado']}** ({p['duracao_s']} s)")
            if resultado.get("ok"):
                status_box.update(label="Dossiê concluído", state="complete", expanded=False)
            else:
                status_box.update(label="Falha ao gerar dossiê", state="error", expanded=True)
        st.session_state["f6_dossie_ultimo"] = resultado

    dossie = st.session_state.get("f6_dossie_ultimo")
    if not isinstance(dossie, dict):
        return

    if not dossie.get("ok"):
        st.error(dossie.get("erro") or "Falha ao gerar dossiê.")
        return

    # Indicadores em grade responsiva (st.container(horizontal=True))
    with st.container(horizontal=True):
        st.metric("Área (km²)", f"{dossie['area_km2']:.1f}", border=True)
        st.metric("Folha CIM", dossie.get("folha_cim") or "—", border=True)
        st.metric("Passos executados", f"{len(dossie.get('passos') or [])}/10", border=True)
        lacunas_n = sum(
            1 for p in dossie.get("passos") or ()
            if p.get("estado") in ("vazio", "falha", "prazo", "timeout")
        )
        st.metric("Lacunas", f"{lacunas_n} fonte(s)", border=True)

    mapa_html = html_cartao_unidade_ponto(dossie.get("mapa_oficial"), idioma=idioma)
    if mapa_html:
        st.markdown(mapa_html, unsafe_allow_html=True)

    st.markdown(dossie["markdown"])

    c_dl1, c_dl2, c_dl3 = st.columns(3)
    c_dl1.download_button(
        "Baixar .md",
        data=dossie["markdown"].encode("utf-8"),
        file_name=f"dossie_{dossie.get('folha_cim') or 'area'}.md",
        mime="text/markdown",
        key="f6_dossie_dl_md",
        width="stretch",
    )
    c_dl2.download_button(
        "Baixar .geojson",
        data=dossie["geojson"].encode("utf-8"),
        file_name=f"dossie_{dossie.get('folha_cim') or 'area'}.geojson",
        mime="application/geo+json",
        key="f6_dossie_dl_geojson",
        width="stretch",
    )
    c_dl3.download_button(
        "Baixar registro.jsonl",
        data=dossie["jsonl"].encode("utf-8"),
        file_name=f"dossie_{dossie.get('folha_cim') or 'area'}_auditoria.jsonl",
        mime="application/x-ndjson",
        key="f6_dossie_dl_jsonl",
        width="stretch",
    )
