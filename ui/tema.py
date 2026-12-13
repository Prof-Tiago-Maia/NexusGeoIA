"""Sistema visual único e componentes reutilizáveis da F6.

Centraliza a paleta semântica (tema escuro GIS), a faixa de status por
fonte, o cabeçalho de veredito, o cartão de unidade geológica no ponto e
o visualizador de evidência ``[E-...]`` (coluna fixa ou gaveta).
"""

from __future__ import annotations

import html
import re

from utils.i18n import t, tf


COR_FUNDO = "#0E1117"
COR_SUPERFICIE = "#161B22"
COR_SIDEBAR = "#11151C"
COR_BORDA = "#262C36"
COR_DESTAQUE = "#00B4D8"
COR_TEXTO = "#E6EDF3"
COR_TEXTO_SUAVE = "#8B949E"

COR_OBSERVED = "#3FB950"
COR_INFERRED = "#E3B341"
COR_DERIVED = "#58A6FF"
COR_FAIL = "#F85149"

PALETA_GRAFICOS = (
    "#00B4D8",
    "#3FB950",
    "#E3B341",
    "#58A6FF",
    "#F85149",
    "#A371F7",
)

_COR_VEREDITO = {
    "PASS": COR_OBSERVED,
    "HOLD": COR_INFERRED,
    "FAIL": COR_FAIL,
}

_COR_ESTADO_FONTE = {
    "ok": COR_OBSERVED,
    "cache": COR_DERIVED,
    "vazio": COR_TEXTO_SUAVE,
    "falha": COR_FAIL,
    "prazo": COR_FAIL,
    "timeout": COR_FAIL,
}

_RE_MARCADOR = re.compile(r"\[([Ee]-[A-Za-z0-9_-]+)\]")


def extrair_marcadores_citados(texto_md):
    """Lista ordenada e sem duplicatas dos marcadores ``[E-...]`` no texto."""

    vistos = []
    for bruto in _RE_MARCADOR.findall(str(texto_md or "")):
        norm = bruto.upper()
        if norm not in vistos:
            vistos.append(norm)
    return vistos


def html_cabecalho_veredito(resumo_gov, telemetria_fontes=None, duracao_s=None, idioma=None):
    """Gera o HTML do cabeçalho de resposta com veredito grande e contagens."""

    veredito = str((resumo_gov or {}).get("veredito") or "HOLD").upper()
    cor = _COR_VEREDITO.get(veredito, COR_INFERRED)
    obs = int((resumo_gov or {}).get("observed") or 0)
    inf = int((resumo_gov or {}).get("inferred") or 0)
    der = int((resumo_gov or {}).get("derived") or 0)

    fontes = telemetria_fontes if isinstance(telemetria_fontes, list) else []
    total_f = len(fontes)
    ok_f = sum(
        1 for f in fontes
        if isinstance(f, dict) and str(f.get("estado") or "").lower() in ("ok", "cache", "vazio")
    )
    meta_partes = []
    if total_f:
        meta_partes.append(tf("f6_fontes_responderam", idioma, ok=ok_f, total=total_f))
    if duracao_s is not None:
        meta_partes.append(f"{float(duracao_s):.1f} s")
    meta_txt = html.escape(" · ".join(meta_partes))

    return (
        f'<div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap;'
        f'padding:12px 16px;border-radius:8px;background:{COR_SUPERFICIE};'
        f'border:1px solid {COR_BORDA};margin-bottom:8px;">'
        f'<span style="font-size:18px;font-weight:700;padding:4px 12px;'
        f'border-radius:8px;border:1px solid {cor};color:{cor};'
        f'background:rgba(255,255,255,0.03);">{html.escape(veredito)}</span>'
        f'<div style="display:flex;flex-direction:column;gap:4px;">'
        f'<div style="display:flex;gap:12px;flex-wrap:wrap;font-size:13px;font-weight:600;">'
        f'<span style="color:{COR_OBSERVED};">{obs} OBSERVED</span>'
        f'<span style="color:{COR_DERIVED};">{der} DERIVED</span>'
        f'<span style="color:{COR_INFERRED};">{inf} INFERRED</span>'
        f'</div>'
        f'<div style="font-size:13px;color:{COR_TEXTO_SUAVE};">{meta_txt}</div>'
        f'</div></div>'
    )


def html_faixa_status_fontes(telemetria_fontes, idioma=None):
    """Gera a faixa de chips por fonte (registros, tempo e estado)."""

    fontes = [f for f in (telemetria_fontes or ()) if isinstance(f, dict)]
    if not fontes:
        return ""

    chips = []
    for item in fontes:
        nome = html.escape(str(item.get("fonte") or item.get("nome") or "fonte"))
        estado = str(item.get("estado") or "ok").lower()
        cor = _COR_ESTADO_FONTE.get(estado, COR_TEXTO_SUAVE)
        registros = item.get("registros")
        duracao_ms = item.get("duracao_ms")

        detalhes = []
        if registros is not None:
            detalhes.append(str(int(registros)))
        if estado == "cache":
            detalhes.append(t("f6_estado_cache", idioma))
        elif estado == "vazio":
            detalhes.append(t("f6_estado_vazio", idioma))
        elif estado in ("falha", "prazo", "timeout"):
            detalhes.append(t("f6_estado_falha", idioma))
        elif duracao_ms is not None:
            detalhes.append(f"{float(duracao_ms) / 1000.0:.1f} s")

        sufixo = f" · {' · '.join(detalhes)}" if detalhes else ""
        chips.append(
            f'<span style="display:inline-flex;align-items:center;gap:6px;'
            f'padding:4px 10px;border-radius:999px;font-size:13px;'
            f'background:{COR_SUPERFICIE};border:1px solid {COR_BORDA};'
            f'color:{COR_TEXTO};">'
            f'<span style="width:8px;height:8px;border-radius:50%;'
            f'background:{cor};display:inline-block;"></span>'
            f'{nome}{html.escape(sufixo)}</span>'
        )

    return (
        '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;">'
        + "".join(chips)
        + "</div>"
    )


def html_cartao_unidade_ponto(mapa_oficial, idioma=None):
    """Gera o cartão 'Unidade no ponto' a partir do retorno da F5."""

    if not isinstance(mapa_oficial, dict) or not mapa_oficial.get("unidades"):
        return ""

    unidade = mapa_oficial["unidades"][0]
    nome = html.escape(str(unidade.get("nome") or unidade.get("sigla") or "—"))
    era = html.escape(str(unidade.get("era") or "—"))
    escala = html.escape(str(mapa_oficial.get("escala") or "—"))
    fonte = html.escape(str(mapa_oficial.get("fonte") or "SGB"))

    return (
        f'<div style="padding:12px 14px;border-radius:8px;background:{COR_SUPERFICIE};'
        f'border:1px solid {COR_BORDA};margin-bottom:12px;font-size:13px;">'
        f'<div style="font-weight:700;color:{COR_TEXTO};margin-bottom:8px;">'
        f'{html.escape(t("f6_unidade_no_ponto", idioma))}</div>'
        f'<div><span style="color:{COR_TEXTO_SUAVE};">{html.escape(t("f6_campo_unidade", idioma))}:</span> {nome}</div>'
        f'<div><span style="color:{COR_TEXTO_SUAVE};">{html.escape(t("f6_campo_idade", idioma))}:</span> {era}</div>'
        f'<div><span style="color:{COR_TEXTO_SUAVE};">{html.escape(t("f6_campo_escala", idioma))}:</span> {escala}</div>'
        f'<div><span style="color:{COR_TEXTO_SUAVE};">{html.escape(t("f6_campo_fonte", idioma))}:</span> {fonte}</div>'
        f'</div>'
    )


def buscar_evidencia_no_catalogo(evidence_id, catalogo_evidencias):
    """Localiza um item do catálogo pelo seu ``evidence_id``."""

    alvo = str(evidence_id or "").strip().upper()
    for item in catalogo_evidencias or ():
        if isinstance(item, dict) and str(item.get("evidence_id") or "").strip().upper() == alvo:
            return item
    return None


def renderizar_painel_evidencia(evidence_id, catalogo_evidencias, mapa_oficial=None, idioma=None):
    """Renderiza o painel de evidência para um marcador ``[E-...]``."""

    import streamlit as st

    if mapa_oficial and mapa_oficial.get("unidades"):
        st.markdown(html_cartao_unidade_ponto(mapa_oficial, idioma=idioma), unsafe_allow_html=True)

    item = buscar_evidencia_no_catalogo(evidence_id, catalogo_evidencias)
    if not item:
        st.caption(t("f6_selecione_marcador", idioma))
        return

    eid = html.escape(str(item.get("evidence_id") or evidence_id))
    titulo = html.escape(str(item.get("titulo") or item.get("fonte") or eid))
    trecho = html.escape(str(item.get("trecho") or item.get("resumo") or item.get("detalhe") or ""))
    fonte = html.escape(str(item.get("fonte") or ""))
    link = str(item.get("link") or "").strip()

    st.markdown(
        f'<div style="padding:12px 14px;border-radius:8px;background:{COR_SUPERFICIE};'
        f'border:1px solid {COR_BORDA};font-size:13px;">'
        f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:6px;">'
        f'<strong style="color:{COR_TEXTO};">{eid}</strong>'
        f'<span style="color:{COR_OBSERVED};font-weight:600;">OBSERVED</span>'
        f'</div>'
        f'<div style="color:{COR_TEXTO};font-weight:600;margin-bottom:6px;">{titulo}</div>'
        f'<div style="color:{COR_TEXTO_SUAVE};font-style:italic;margin-bottom:8px;">{trecho[:420]}</div>'
        f'<div style="color:{COR_TEXTO_SUAVE};">{fonte}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    if link.startswith(("http://", "https://")):
        st.link_button(t("f6_abrir_fonte", idioma), link, width="stretch")
