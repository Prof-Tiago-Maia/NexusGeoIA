"""Página Dossiê de Área (MVP D4 herdado pela F6)."""

from __future__ import annotations

import streamlit as st

from core.dossie_service import (
    ESCALA_MAPA_PADRAO,
    PLANO_DOSSIE_PASSOS,
    RAIO_MAXIMO_KM,
    RAIO_PADRAO_KM,
    TETO_AREA_KM2,
    calcular_area_circulo_km2,
    executar_dossie_area,
    validar_teto_area,
)
from ui.tema import html_cartao_unidade_ponto
from utils.i18n import IDIOMA_PADRAO, t, tf

# Valores canônicos do seletor de entrada: o rótulo exibido é traduzido, mas
# o estado guardado continua estável ao alternar o idioma.
MODO_COORDENADA = "coordenada"
MODO_CIM = "cim"


def _area_efetiva(raio_km):
    """Área do círculo e validação do teto, sem chamada de rede."""

    area = calcular_area_circulo_km2(raio_km)
    ok, mensagem = validar_teto_area(area)
    return area, ok, mensagem


def _curto(valor, limite=120):
    """Texto de uma linha, truncado para caber na tabela."""

    texto = " ".join(str(valor or "").split())

    if len(texto) > limite:
        return texto[:limite].rstrip() + "..."

    return texto


def _faixa_de_idade(unidade):
    """Intervalo de idade em Ma no formato usado pela tabela."""

    inicio = unidade.get("idade_min")
    fim = unidade.get("idade_max")

    if inicio is None and fim is None:
        return "—"

    return (
        (str(inicio) if inicio is not None else "?")
        + "–"
        + (str(fim) if fim is not None else "?")
    )



CORES_UNIDADES = (
    (0, 180, 216),
    (63, 185, 80),
    (227, 179, 65),
    (88, 166, 255),
    (163, 113, 247),
)


def camadas_do_dossie(dossie):
    """Monta as camadas do mapa do dossiê (polígonos e pontos).

    ``features`` traz as geometrias devolvidas pelo WFS, ``pontos`` o
    centro e as ocorrências; listas vazias quando não há geometria.
    """

    dossie = dossie or {}
    unidades = (dossie.get("mapa_oficial") or {}).get("unidades") or []
    ocorrencias = (dossie.get("ocorrencias") or {}).get("registros") or []
    features = []

    for indice, unidade in enumerate(unidades):
        if not isinstance(unidade, dict):
            continue

        geometria = unidade.get("geometria")

        if not isinstance(geometria, dict) or not geometria.get("coordinates"):
            continue

        cor = list(CORES_UNIDADES[indice % len(CORES_UNIDADES)])
        features.append({
            "type": "Feature",
            "geometry": geometria,
            "properties": {
                "sigla": unidade.get("sigla") or "—",
                "nome": unidade.get("nome") or "—",
                "cor": cor,
            },
        })

    pontos = []

    if dossie.get("lat") is not None and dossie.get("lon") is not None:
        pontos.append({
            "nome": "Centro do dossiê",
            "lat": dossie["lat"],
            "lon": dossie["lon"],
            "tipo": "centro",
            "cor": [230, 237, 243],
        })

    for registro in ocorrencias:
        if registro.get("lat") is None or registro.get("lon") is None:
            continue

        pontos.append({
            "nome": registro.get("toponimia")
            or registro.get("substancia")
            or "Ocorrência",
            "lat": registro["lat"],
            "lon": registro["lon"],
            "tipo": "ocorrencia",
            "cor": [248, 81, 73],
        })

    return {
        "features": features,
        "pontos": pontos,
        "centro": (dossie.get("lat"), dossie.get("lon")),
        "raio_km": float(dossie.get("raio_km") or 5.0),
    }


def _zoom_do_raio(raio_km):
    """Zoom inicial grosseiro a partir do raio do dossiê."""

    if raio_km <= 5:
        return 12

    if raio_km <= 15:
        return 11

    if raio_km <= 40:
        return 10

    return 9


def _renderizar_mapa_dossie(dossie, idioma=None):
    """Desenha polígonos das unidades e pontos do dossiê com pydeck."""

    camadas = camadas_do_dossie(dossie)

    if not camadas["features"] and not camadas["pontos"]:
        return

    import pydeck as pdk

    lat, lon = camadas["centro"]
    layers = []

    if camadas["features"]:
        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                data={"type": "FeatureCollection", "features": camadas["features"]},
                stroked=True,
                filled=True,
                get_fill_color="properties.cor",
                get_line_color="properties.cor",
                get_line_width=2,
                opacity=0.35,
                pickable=True,
            )
        )

    if camadas["pontos"]:
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                data=camadas["pontos"],
                get_position="[lon, lat]",
                get_fill_color="cor",
                get_radius=250,
                pickable=True,
            )
        )

    st.pydeck_chart(
        pdk.Deck(
            layers=layers,
            initial_view_state=pdk.ViewState(
                latitude=lat,
                longitude=lon,
                zoom=_zoom_do_raio(camadas["raio_km"]),
                pitch=0,
            ),
            tooltip={"text": "{sigla} {nome}"},
        ),
        width="stretch",
        height=420,
    )


def tabelas_do_dossie(dossie, idioma=None):
    """Monta as tabelas de litologia e de idades a partir das unidades (F5).

    Devolve duas listas de dicionários prontas para st.dataframe; vazias
    quando o dossiê não trouxe unidade litoestratigráfica.
    """

    unidades = ((dossie or {}).get("mapa_oficial") or {}).get("unidades") or []
    litologia = []
    idades = []

    for unidade in unidades:
        if not isinstance(unidade, dict):
            continue

        litologia.append({
            t("f6_dossie_col_sigla", idioma): unidade.get("sigla") or "—",
            t("f6_dossie_col_nome", idioma): unidade.get("nome") or "—",
            t("f6_dossie_col_hierarquia", idioma): unidade.get("hierarquia") or "—",
            t("f6_dossie_col_litotipos", idioma): unidade.get("litologia") or "—",
            t("f6_dossie_col_legenda", idioma): _curto(unidade.get("legenda")) or "—",
            t("f6_dossie_col_escala", idioma): unidade.get("escala") or "—",
        })
        idades.append({
            t("f6_dossie_col_sigla", idioma): unidade.get("sigla") or "—",
            t("f6_dossie_col_nome", idioma): unidade.get("nome") or "—",
            t("f6_dossie_col_era", idioma): unidade.get("era") or "—",
            t("f6_dossie_col_idade", idioma): _faixa_de_idade(unidade),
        })

    return litologia, idades


def renderizar_pagina_dossie(idioma=None):
    """Renderiza a página Dossiê de Área com plano fixo de 10 passos."""

    idioma = idioma or st.session_state.get("idioma", IDIOMA_PADRAO)

    st.subheader(t("f6_dossie_titulo", idioma))
    st.caption(t("f6_dossie_subtitulo", idioma))

    modo = st.segmented_control(
        t("f6_dossie_entrada", idioma),
        options=[MODO_COORDENADA, MODO_CIM],
        default=MODO_COORDENADA,
        format_func=lambda valor: t(f"f6_dossie_modo_{valor}", idioma),
        key="f6_dossie_modo",
        label_visibility="collapsed",
    ) or MODO_COORDENADA

    col_esq, col_dir = st.columns([1.2, 1.0], gap="large")

    with col_esq:
        lat_val = None
        lon_val = None
        folha_val = None

        if modo == MODO_COORDENADA:
            c1, c2, c3 = st.columns([1.0, 1.0, 0.8])
            lat_txt = c1.text_input(
                t("f6_dossie_lat", idioma),
                value="-3.1190",
                key="f6_dossie_lat",
            )
            lon_txt = c2.text_input(
                t("f6_dossie_lon", idioma),
                value="-60.0217",
                key="f6_dossie_lon",
            )
            raio_km = c3.number_input(
                t("f6_dossie_raio", idioma),
                min_value=1.0,
                max_value=float(RAIO_MAXIMO_KM),
                value=float(RAIO_PADRAO_KM),
                step=1.0,
                key="f6_dossie_raio",
            )

            try:
                lat_val = float(str(lat_txt).replace(",", "."))
                lon_val = float(str(lon_txt).replace(",", "."))
            except ValueError:
                lat_val = None
                lon_val = None
        else:
            c1, c2 = st.columns([1.4, 0.8])
            folha_val = c1.text_input(
                t("f6_dossie_folha", idioma),
                value="SA.20-Z-D-III",
                key="f6_dossie_cim",
            )
            raio_km = c2.number_input(
                t("f6_dossie_raio", idioma),
                min_value=1.0,
                max_value=float(RAIO_MAXIMO_KM),
                value=float(RAIO_PADRAO_KM),
                step=1.0,
                key="f6_dossie_raio_cim",
            )

        c_mun, c_uf = st.columns([1.6, 0.4])
        municipio_val = (
            c_mun.text_input(
                t("f6_dossie_municipio", idioma),
                value="",
                key="f6_dossie_municipio",
                placeholder=t("f6_dossie_municipio_dica", idioma),
            )
            or ""
        ).strip()
        uf_val = (
            c_uf.text_input(
                t("f6_dossie_uf", idioma),
                value="",
                max_chars=2,
                key="f6_dossie_uf",
            )
            or ""
        ).strip().upper()

        area_km2, ok_teto, msg_teto = _area_efetiva(raio_km)

        if not ok_teto:
            st.error(msg_teto)
        else:
            st.caption(
                tf(
                    "f6_dossie_teto_info",
                    idioma,
                    area=f"{area_km2:,.1f}",
                    teto=f"{int(TETO_AREA_KM2):,}",
                )
            )

        gerar = st.button(
            t("f6_gerar_dossie", idioma),
            type="primary",
            disabled=not ok_teto,
            key="f6_dossie_gerar_btn",
            icon=":material/play_arrow:",
        )

    with col_dir:
        st.markdown(f"**{t('f6_dossie_plano_titulo', idioma)}**")

        for indice, passo in enumerate(PLANO_DOSSIE_PASSOS, start=1):
            st.caption(f"{indice}. `{passo}`")

    if gerar:
        with st.status(
            t("f6_dossie_executando", idioma),
            expanded=True,
            state="running",
            type="step",
        ) as status_box:
            resultado = executar_dossie_area(
                lat=lat_val,
                lon=lon_val,
                folha_cim=folha_val,
                municipio=municipio_val or None,
                uf=uf_val or None,
                raio_km=raio_km,
                escala_mapa=ESCALA_MAPA_PADRAO,
                idioma=idioma,
            )

            for passo in resultado.get("passos") or ():
                st.write(
                    f"`{passo['passo']}` — **{passo['estado']}** "
                    f"({passo['duracao_s']} s)"
                )

            if resultado.get("ok"):
                status_box.update(
                    label=t("f6_dossie_concluido", idioma),
                    state="complete",
                    expanded=False,
                )
            else:
                status_box.update(
                    label=t("f6_dossie_falhou", idioma),
                    state="error",
                    expanded=True,
                )

        st.session_state["f6_dossie_ultimo"] = resultado

    dossie = st.session_state.get("f6_dossie_ultimo")

    if not isinstance(dossie, dict):
        return

    if not dossie.get("ok"):
        st.error(dossie.get("erro") or t("f6_dossie_erro_geral", idioma))
        return

    lacunas = sum(
        1
        for passo in dossie.get("passos") or ()
        if passo.get("estado") in ("vazio", "falha", "prazo", "timeout")
    )
    nao_avaliados = int(dossie.get("passos_nao_avaliados") or 0)

    with st.container(horizontal=True):
        st.metric(
            t("f6_dossie_metric_area", idioma),
            f"{dossie['area_km2']:,.1f}",
            border=True,
        )
        st.metric(
            t("f6_dossie_metric_folha", idioma),
            dossie.get("folha_cim") or "—",
            border=True,
        )
        st.metric(
            t("f6_dossie_metric_passos", idioma),
            # Passos só contam como executados quando de fato consultaram algo;
            # os stubs aparecem na métrica "Passos não avaliados".
            f"{len(dossie.get('passos') or []) - nao_avaliados}/{len(PLANO_DOSSIE_PASSOS)}",
            border=True,
        )

    with st.container(horizontal=True):
        st.metric(
            t("f6_dossie_metric_lacunas", idioma),
            f"{lacunas}",
            border=True,
        )
        st.metric(
            t("f6_dossie_metric_nao_avaliados", idioma),
            f"{nao_avaliados}",
            border=True,
        )

    mapa_html = html_cartao_unidade_ponto(
        dossie.get("mapa_oficial"),
        idioma=idioma,
    )

    if mapa_html:
        st.markdown(mapa_html, unsafe_allow_html=True)

    _renderizar_mapa_dossie(dossie, idioma=idioma)

    litologia, idades = tabelas_do_dossie(dossie, idioma=idioma)

    if litologia:
        st.markdown(f"**{t('f6_dossie_tabela_litologia', idioma)}**")
        st.dataframe(litologia, hide_index=True, width="stretch")

    if idades:
        st.markdown(f"**{t('f6_dossie_tabela_idades', idioma)}**")
        st.dataframe(idades, hide_index=True, width="stretch")

    st.markdown(dossie["markdown"])

    col_md, col_geo, col_jsonl = st.columns(3)
    col_md.download_button(
        t("f6_dossie_baixar_md", idioma),
        data=dossie["markdown"].encode("utf-8"),
        file_name=f"dossie_{dossie.get('folha_cim') or 'area'}.md",
        mime="text/markdown",
        key="f6_dossie_dl_md",
        width="stretch",
    )
    col_geo.download_button(
        t("f6_dossie_baixar_geojson", idioma),
        data=dossie["geojson"].encode("utf-8"),
        file_name=f"dossie_{dossie.get('folha_cim') or 'area'}.geojson",
        mime="application/geo+json",
        key="f6_dossie_dl_geojson",
        width="stretch",
    )
    col_jsonl.download_button(
        t("f6_dossie_baixar_jsonl", idioma),
        data=dossie["jsonl"].encode("utf-8"),
        file_name=f"dossie_{dossie.get('folha_cim') or 'area'}_auditoria.jsonl",
        mime="application/x-ndjson",
        key="f6_dossie_dl_jsonl",
        width="stretch",
    )
