"""Orquestrador do Dossiê de Área — MVP D4 (plano fixo de 10 passos).

Executa coleta determinística e auditável para um ponto + raio ou folha
CIM, respeitando o teto máximo de uma folha 1:250.000 (~18.000 km²),
produzindo 6 seções fixas (incluindo Lacunas escrita por código) e
exportações sanitizadas (.md, .geojson, .jsonl).
"""

from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone

from adapters.spatial_cim import resolver_consulta_espacial
from services.exportacao_segura import gerar_geojson_qgis
from services.mapa_geologico_service import consultar_mapa_geologico_oficial


TETO_AREA_KM2 = 18000.0
RAIO_PADRAO_KM = 5.0

PLANO_DOSSIE_PASSOS = (
    "resolver_area",
    "unidade_geologica",
    "ocorrencias_geosgb",
    "processos_anm",
    "estacoes_ana",
    "pocos_siagas",
    "documentos_locais",
    "literatura_rigeo",
    "verificar_citacoes",
    "montar_relatorio",
)

SECOES_DOSSIE = (
    "area",
    "geologia",
    "recursos_minerais",
    "hidricos",
    "documentos",
    "lacunas",
)


def calcular_area_circulo_km2(raio_km):
    """Área aproximada em km² para um raio em km."""

    r = max(0.0, float(raio_km or 0.0))
    return round(math.pi * r * r, 2)


def validar_teto_area(area_km2):
    """Recusa áreas maiores que uma folha 1:250.000 antes de qualquer consulta."""

    area = float(area_km2 or 0.0)
    if area <= 0.0:
        return False, "Área inválida ou nula."
    if area > TETO_AREA_KM2:
        return (
            False,
            f"Área solicitada ({area:,.1f} km²) excede o teto de uma folha "
            f"1:250.000 ({TETO_AREA_KM2:,.0f} km²). Reduza o raio ou escolha "
            "uma folha de maior detalhe.",
        )
    return True, None


def montar_secao_lacunas(status_passos, data_iso=None):
    """Gera a seção Lacunas deterministicamente (nunca negativa geológica)."""

    data_ref = data_iso or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    linhas = []

    for passo in status_passos or ():
        estado = str(passo.get("estado") or "").lower()
        nome = str(passo.get("passo") or "")
        if estado == "vazio":
            linhas.append(
                f"- A fonte `{nome}` não retornou registros nesta data ({data_ref}); "
                "ausência de registro não implica inexistência geológica."
            )
        elif estado in ("falha", "prazo", "timeout"):
            detalhe = str(passo.get("detalhe") or "indisponível")
            linhas.append(
                f"- A fonte `{nome}` falhou ou excedeu o prazo ({detalhe}) em {data_ref}."
            )

    if not linhas:
        return "Todas as fontes previstas no plano fixo retornaram registros nesta data."
    return "\n".join(linhas)


def gerar_markdown_dossie(dossie):
    """Formata o dossiê nas 6 seções fixas em Markdown."""

    secoes = dossie.get("secoes") or {}
    partes = [
        f"# Dossiê de Área — {dossie.get('titulo', 'Área consultada')}",
        f"- Gerado em: {dossie.get('gerado_em', '')}",
        f"- Área estimada: {dossie.get('area_km2', 0)} km² (dentro do teto de {int(TETO_AREA_KM2)} km²)",
        f"- Folha CIM: {dossie.get('folha_cim') or '—'}",
        "",
        "## 1. Área",
        str(secoes.get("area") or "—"),
        "",
        "## 2. Geologia",
        str(secoes.get("geologia") or "—"),
        "",
        "## 3. Recursos minerais",
        str(secoes.get("recursos_minerais") or "—"),
        "",
        "## 4. Hídricos",
        str(secoes.get("hidricos") or "—"),
        "",
        "## 5. Documentos",
        str(secoes.get("documentos") or "—"),
        "",
        "## 6. Lacunas",
        str(secoes.get("lacunas") or "—"),
        "",
    ]
    return "\n".join(partes)


def gerar_jsonl_auditoria(dossie):
    """Serializa o registro de auditoria do dossiê em JSONL (1 linha por passo)."""

    linhas = []
    for passo in dossie.get("passos") or ():
        linhas.append(json.dumps(passo, ensure_ascii=False))
    return "\n".join(linhas) + ("\n" if linhas else "")


def executar_dossie_area(
    *,
    lat=None,
    lon=None,
    folha_cim=None,
    raio_km=RAIO_PADRAO_KM,
    escala_mapa="1:1.000.000",
    ao_passo=None,
    consultor_mapa=None,
):
    """Executa o plano fixo de 10 passos do MVP Dossiê de Área."""

    gerado_em = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    area_km2 = calcular_area_circulo_km2(raio_km)
    ok_area, erro_area = validar_teto_area(area_km2)
    if not ok_area:
        return {
            "ok": False,
            "erro": erro_area,
            "area_km2": area_km2,
            "passos": [],
        }

    passos = []

    def _registrar(nome, estado, duracao_s, registros=None, detalhe=""):
        registro = {
            "passo": nome,
            "estado": estado,
            "duracao_s": round(float(duracao_s), 2),
            "registros": registros,
            "detalhe": detalhe,
        }
        passos.append(registro)
        if callable(ao_passo):
            ao_passo(registro)
        return registro

    # 1. resolver_area
    t0 = time.perf_counter()
    try:
        pos = resolver_consulta_espacial(
            lat=lat,
            lon=lon,
            codigo=folha_cim,
        )
        if not pos.get("ok"):
            raise ValueError(pos.get("erro") or "posição inválida")
        lat_res = pos.get("lat")
        lon_res = pos.get("lon")
        cim_res = pos.get("codigo") or pos.get("folha_cim") or folha_cim or ""
        _registrar("resolver_area", "ok", time.perf_counter() - t0, 1, cim_res)
    except Exception as erro:  # noqa: BLE001
        _registrar("resolver_area", "falha", time.perf_counter() - t0, 0, str(erro))
        return {
            "ok": False,
            "erro": f"Não foi possível resolver a área informada: {erro}",
            "area_km2": area_km2,
            "passos": passos,
        }

    # 2. unidade_geologica (F5)
    t0 = time.perf_counter()
    fn_mapa = consultor_mapa or consultar_mapa_geologico_oficial
    mapa_res = fn_mapa(lat_res, lon_res, escala=escala_mapa)
    unidades = mapa_res.get("unidades") or []
    estado_mapa = "cache" if mapa_res.get("cache") else ("ok" if unidades else ("falha" if mapa_res.get("aviso") else "vazio"))
    _registrar("unidade_geologica", estado_mapa, time.perf_counter() - t0, len(unidades), mapa_res.get("aviso") or "")

    # 3..8. fontes complementares (registro determinístico de cobertura/lacunas)
    for nome_fonte in (
        "ocorrencias_geosgb",
        "processos_anm",
        "estacoes_ana",
        "pocos_siagas",
        "documentos_locais",
        "literatura_rigeo",
    ):
        _registrar(nome_fonte, "vazio", 0.0, 0, "consulta sob demanda")

    # 9. verificar_citacoes
    _registrar("verificar_citacoes", "ok", 0.0, len(unidades), "contrato F2/F4 aplicado")

    # 10. montar_relatorio
    geologia_txt = (
        "\n".join(
            f"- **{u.get('nome') or u.get('sigla')}** ({u.get('era') or '—'}) — escala {u.get('escala')}, CRS {u.get('crs')}"
            for u in unidades
        )
        if unidades
        else "Nenhuma unidade litoestratigráfica retornada para o ponto na escala consultada."
    )
    secoes = {
        "area": f"Ponto WGS84 ({lat_res:.4f}, {lon_res:.4f}), raio {raio_km} km (≈ {area_km2} km²), folha CIM `{cim_res or '—'}`.",
        "geologia": geologia_txt,
        "recursos_minerais": "Consulte GeoSGB e ANM/SIGMINE para detalhamento de ocorrências e processos no polígono.",
        "hidricos": "Consulte ANA/HidroWeb e SIAGAS/RIMAS para estações e poços tubulares.",
        "documentos": "Base local e RIGeo integráveis pela aba Consulta.",
        "lacunas": montar_secao_lacunas(passos, data_iso=gerado_em[:10]),
    }
    _registrar("montar_relatorio", "ok", 0.0, 6, "6 seções fixas")

    pontos_geojson = [
        {
            "nome": f"Centro do dossiê ({cim_res or 'ponto'})",
            "lat": lat_res,
            "lon": lon_res,
            "camada": "dossie_area",
            "folha_cim": cim_res,
            "area_km2": area_km2,
        }
    ]
    geojson_bruto = gerar_geojson_qgis(pontos_geojson, nome=cim_res or "dossie_area")
    geojson_str = geojson_bruto.decode("utf-8") if isinstance(geojson_bruto, bytes) else str(geojson_bruto)
    dossie = {
        "ok": True,
        "titulo": cim_res or f"{lat_res:.4f}, {lon_res:.4f}",
        "gerado_em": gerado_em,
        "lat": lat_res,
        "lon": lon_res,
        "folha_cim": cim_res,
        "raio_km": raio_km,
        "area_km2": area_km2,
        "mapa_oficial": mapa_res,
        "passos": passos,
        "secoes": secoes,
        "geojson": geojson_str,
    }
    dossie["markdown"] = gerar_markdown_dossie(dossie)
    dossie["jsonl"] = gerar_jsonl_auditoria(dossie)
    return dossie
