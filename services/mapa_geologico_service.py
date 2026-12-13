"""Conector oficial de mapa geológico (ArcGIS REST SGB) com escala, CRS e cache (F5)."""

from __future__ import annotations

import hashlib
import json
import math
import os
import time
from pathlib import Path

import requests

from config import DATA_DIR

CACHE_API_DIR = Path(
    os.getenv("CACHE_API_DIR", "").strip() or (DATA_DIR / "cache_api")
)
CACHE_API_VALIDADE_HORAS = float(os.getenv("CACHE_API_VALIDADE_HORAS", "12") or 12)


CRS_OFICIAL = "EPSG:4326"
CRS_ACEITOS = frozenset({"EPSG:4326", "4326", "EPSG:4674", "4674"})

ESCALAS_OFICIAIS = {
    "1:2.500.000": {
        "layer_url": "https://geoservicos.sgb.gov.br/arcgis/rest/services/cartografia/litoestratigrafia_2500k/MapServer/0/query",
        "uso_admitido": "continental_regional",
        "denominador": 2500000,
    },
    "1:1.000.000": {
        "layer_url": "https://geoservicos.sgb.gov.br/arcgis/rest/services/cartografia/litoestratigrafia_1000k/MapServer/0/query",
        "uso_admitido": "regional",
        "denominador": 1000000,
    },
    "1:250.000": {
        "layer_url": "https://geoservicos.sgb.gov.br/arcgis/rest/services/cartografia/litoestratigrafia_250k/MapServer/0/query",
        "uso_admitido": "semi_regional",
        "denominador": 250000,
    },
    "1:100.000": {
        "layer_url": "https://geoservicos.sgb.gov.br/arcgis/rest/services/cartografia/litoestratigrafia_100k/MapServer/0/query",
        "uso_admitido": "semi_detalhe",
        "denominador": 100000,
    },
}

FONTE_MAPA_OFICIAL = "SGB / Mapa Geológico Oficial (ArcGIS)"


def validar_coordenadas_crs(lat, lon, crs=CRS_OFICIAL):
    """Valida coordenadas geográficas em WGS84/SIRGAS2000 (equivalente regional)."""

    crs_norm = str(crs or CRS_OFICIAL).strip().upper()
    if crs_norm not in CRS_ACEITOS:
        return None, None, f"CRS não suportado: {crs_norm}"

    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return None, None, "Coordenadas não numéricas."

    if not (math.isfinite(lat_f) and math.isfinite(lon_f)):
        return None, None, "Coordenadas inválidas (NaN/Inf)."

    if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
        return None, None, "Coordenadas fora dos limites WGS84 (±90 / ±180)."

    return round(lat_f, 6), round(lon_f, 6), None


def avaliar_escala_mapa(escala, finalidade="triagem"):
    """Classifica o uso admitido da escala e alerta sobre incompatibilidade."""

    chave = str(escala or "1:1.000.000").strip()
    meta = ESCALAS_OFICIAIS.get(chave)
    if not meta:
        return None, f"Escala oficial não suportada: {chave}"

    uso = meta["uso_admitido"]
    aviso = None
    if str(finalidade or "").strip().lower() == "alvo_local" and meta["denominador"] > 100000:
        aviso = (
            f"Escala {chave} ({uso}) é regional/semi-regional; "
            "não substitui mapeamento de detalhe de alvo local."
        )
    return meta, aviso


def _caminho_cache_mapa(lat, lon, escala, cache_dir=None):
    base = Path(cache_dir) if cache_dir else (Path(CACHE_API_DIR) / "mapa_geologico")
    chave = f"{round(lat, 4):.4f}|{round(lon, 4):.4f}|{escala}"
    digest = hashlib.sha256(chave.encode("utf-8")).hexdigest()[:24]
    return base / f"{digest}.json"


def _ler_cache_mapa(caminho, validade_horas=None):
    if not caminho.exists():
        return None, False
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, False

    ts = float(dados.get("_cached_at") or 0.0)
    horas = float(CACHE_API_VALIDADE_HORAS if validade_horas is None else validade_horas)
    expirado = (time.time() - ts) > (horas * 3600.0)
    return dados.get("payload"), expirado


def _gravar_cache_mapa(caminho, payload):
    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(
            json.dumps(
                {"_cached_at": time.time(), "payload": payload},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    except OSError:
        pass


def _normalizar_feicoes_arcgis(resposta_json, escala):
    """Normaliza GeoJSON (features) ou ArcGIS REST JSON (attributes)."""

    if not isinstance(resposta_json, dict):
        return []

    feicoes = resposta_json.get("features") or []
    unidades = []

    for feat in feicoes:
        if not isinstance(feat, dict):
            continue
        props = feat.get("properties") or feat.get("attributes") or {}
        if not isinstance(props, dict) or not props:
            continue

        sigla = str(
            props.get("SIGLA_UNID") or props.get("sigla") or props.get("UNIT_ABBR") or ""
        ).strip()
        nome = str(
            props.get("NOME_UNIDA") or props.get("nome") or props.get("LITHO_NAME") or sigla or ""
        ).strip()
        era = str(props.get("ERA_MAXIMA") or props.get("era") or "").strip()
        litologia = str(props.get("LITOTIPOS") or props.get("litologia") or "").strip()

        if not (nome or sigla):
            continue

        unidades.append({
            "sigla": sigla,
            "nome": nome,
            "era": era,
            "litologia": litologia,
            "escala": escala,
            "crs": CRS_OFICIAL,
        })

    return unidades


def consultar_mapa_geologico_oficial(
    lat,
    lon,
    *,
    escala="1:1.000.000",
    crs=CRS_OFICIAL,
    finalidade="triagem",
    timeout=7,
    usar_cache=True,
    cache_dir=None,
    validade_horas=None,
    requester=None,
):
    """Consulta o mapa geológico oficial SGB (ArcGIS REST) com CRS, escala e cache."""

    lat_ok, lon_ok, erro_crs = validar_coordenadas_crs(lat, lon, crs=crs)
    if erro_crs:
        return {
            "fonte": FONTE_MAPA_OFICIAL,
            "crs": CRS_OFICIAL,
            "escala": str(escala),
            "uso_admitido": None,
            "unidades": [],
            "cache": False,
            "aviso": erro_crs,
        }

    meta_escala, aviso_escala = avaliar_escala_mapa(escala, finalidade=finalidade)
    if meta_escala is None:
        return {
            "fonte": FONTE_MAPA_OFICIAL,
            "crs": CRS_OFICIAL,
            "escala": str(escala),
            "uso_admitido": None,
            "unidades": [],
            "cache": False,
            "aviso": aviso_escala,
        }

    caminho_cache = _caminho_cache_mapa(lat_ok, lon_ok, escala, cache_dir=cache_dir)
    cache_expirado = None

    if usar_cache:
        payload_cache, expirado = _ler_cache_mapa(caminho_cache, validade_horas=validade_horas)
        if payload_cache is not None and not expirado:
            copia = dict(payload_cache)
            copia["cache"] = True
            if aviso_escala and not copia.get("aviso"):
                copia["aviso"] = aviso_escala
            return copia
        if payload_cache is not None and expirado:
            cache_expirado = payload_cache

    params = {
        "geometry": f"{lon_ok},{lat_ok}",
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "outSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "*",
        "returnGeometry": "false",
        "f": "geojson",
    }

    http_get = requester or requests.get
    try:
        resp = http_get(meta_escala["layer_url"], params=params, timeout=timeout)
        status = getattr(resp, "status_code", 200)
        if status >= 400:
            raise requests.HTTPError(f"HTTP {status}")
        dados_json = resp.json()
    except Exception as erro:  # noqa: BLE001 - fallback silencioso ou cache expirado
        if cache_expirado is not None:
            copia = dict(cache_expirado)
            copia["cache"] = True
            copia["aviso"] = (
                f"Fallback para cache expirado após falha de rede ({type(erro).__name__})."
            )
            return copia
        return {
            "fonte": FONTE_MAPA_OFICIAL,
            "crs": CRS_OFICIAL,
            "escala": escala,
            "uso_admitido": meta_escala["uso_admitido"],
            "unidades": [],
            "cache": False,
            "aviso": f"Falha ao consultar mapa oficial: {type(erro).__name__}",
        }

    unidades = _normalizar_feicoes_arcgis(dados_json, escala)
    resultado = {
        "fonte": FONTE_MAPA_OFICIAL,
        "crs": CRS_OFICIAL,
        "escala": escala,
        "uso_admitido": meta_escala["uso_admitido"],
        "unidades": unidades,
        "cache": False,
        "aviso": aviso_escala,
    }
    if usar_cache and unidades:
        _gravar_cache_mapa(caminho_cache, resultado)
    return resultado
