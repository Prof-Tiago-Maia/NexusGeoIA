"""Conector oficial de mapa geológico (WFS GeoServer SGB) com escala, CRS e cache (F5).

O Serviço Geológico do Brasil publica a litoestratigrafia oficial como WFS 2.0
no GeoServer `geoservicos.sgb.gov.br/geoserver/ows`. As camadas existentes são
`geosgb:litoestratigrafia_1m`, `_250k`, `_100k`, `_50k` e `_25k`. O host NÃO
expõe ArcGIS REST (todas as rotas /arcgis/rest/* respondem HTTP 404), então o
conector usa WFS e valida o conteúdo real dos atributos.
"""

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

# Versão do payload guardado no cache. Suba este número sempre que o formato
# mudar: sem isso uma entrada antiga continua válida e serve dado incompleto
# (foi o que aconteceu ao adicionar idade_min/idade_max às unidades).
VERSAO_CACHE_MAPA = 2


# Endereço público do WFS oficial. É o mesmo host usado pelos conectores
# SIAGAS/GEOSSIT de services/external_api_service.py.
WFS_URL = os.getenv(
    "SGB_WFS_URL",
    "https://geoservicos.sgb.gov.br/geoserver/ows",
).strip()

CRS_OFICIAL = "EPSG:4326"
CRS_ACEITOS = frozenset({"EPSG:4326", "4326", "EPSG:4674", "4674"})

# Camadas e escalas realmente publicadas no WFS do SGB. Não existe camada
# 1:2.500.000; escalas mais generalizadas que 1:1.000.000 são recusadas.
ESCALAS_OFICIAIS = {
    "1:1.000.000": {
        "camada": "geosgb:litoestratigrafia_1m",
        "uso_admitido": "continental_regional",
        "denominador": 1000000,
    },
    "1:250.000": {
        "camada": "geosgb:litoestratigrafia_250k",
        "uso_admitido": "semi_regional",
        "denominador": 250000,
    },
    "1:100.000": {
        "camada": "geosgb:litoestratigrafia_100k",
        "uso_admitido": "semi_detalhe",
        "denominador": 100000,
    },
    "1:50.000": {
        "camada": "geosgb:litoestratigrafia_50k",
        "uso_admitido": "detalhe",
        "denominador": 50000,
    },
    "1:25.000": {
        "camada": "geosgb:litoestratigrafia_25k",
        "uso_admitido": "detalhe",
        "denominador": 25000,
    },
}

FONTE_MAPA_OFICIAL = "SGB / GeoSGB · litoestratigrafia (WFS)"
FONTE_OCORRENCIAS_OFICIAL = "SGB / GeoSGB · ocorrências minerais (WFS)"

CAMADA_OCORRENCIAS = "geosgb:ocorrencias_recursos_minerais"

CAMPOS_LITOESTRATIGRAFIA = (
    "sigla",
    "nome",
    "hierarquia",
    "legenda",
    "litotipos",
    "escala",
    "mapa",
    "range",
    "era_min",
    "era_max",
    "idade_min",
    "idade_max",
)

CAMPOS_OCORRENCIAS = (
    "id_ocorrencia",
    "substancias",
    "municipio",
    "uf",
    "toponimia",
    "status_economico",
    "importancia",
    "classes_utilitarias",
    "latitude",
    "longitude",
)

# Meia-largura da janela de consulta em graus (~1,1 km no equador). Um ponto
# exato pode cair na borda de um polígono; a janela evita falso "vazio".
DELTA_BBOX_GRAUS = 0.01

# Teto de vértices por geometria devolvida ao mapa. As feições medidas no
# WFS ficam abaixo de 7 mil vértices para 5 polígonos; acima do teto a
# geometria é descartada (a unidade continua na tabela).
MAX_VERTICES_POLIGONO = 20000


def validar_coordenadas_crs(lat, lon, crs=CRS_OFICIAL):
    """Valida coordenadas geográficas e devolve o CRS normalizado."""

    bruto = str(crs or CRS_OFICIAL).strip().upper()

    if bruto not in CRS_ACEITOS:
        return None, None, None, f"CRS não suportado: {bruto}"

    crs_norm = "EPSG:4674" if bruto.endswith("4674") else CRS_OFICIAL

    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return None, None, None, "Coordenadas não numéricas."

    if not (math.isfinite(lat_f) and math.isfinite(lon_f)):
        return None, None, None, "Coordenadas inválidas (NaN/Inf)."

    if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
        return None, None, None, "Coordenadas fora dos limites WGS84 (±90 / ±180)."

    return round(lat_f, 6), round(lon_f, 6), crs_norm, None


def avaliar_escala_mapa(escala, finalidade="triagem"):
    """Classifica o uso admitido da escala e alerta sobre incompatibilidade."""

    chave = str(escala or "1:1.000.000").strip()
    meta = ESCALAS_OFICIAIS.get(chave)

    if not meta:
        suportadas = ", ".join(
            sorted(
                ESCALAS_OFICIAIS,
                key=lambda e: -ESCALAS_OFICIAIS[e]["denominador"],
            )
        )
        return None, (
            f"Escala oficial não suportada: {chave} "
            f"(disponíveis: {suportadas})"
        )

    uso = meta["uso_admitido"]
    aviso = None

    if (
        str(finalidade or "").strip().lower() == "alvo_local"
        and meta["denominador"] > 100000
    ):
        aviso = (
            f"Escala {chave} ({uso}) é regional/semi-regional; "
            "não substitui mapeamento de detalhe de alvo local."
        )

    return meta, aviso


def _caminho_cache_mapa(nome, lat, lon, escala, cache_dir=None):
    base = Path(cache_dir) if cache_dir else (Path(CACHE_API_DIR) / "mapa_geologico")
    chave = f"{nome}|{round(lat, 4):.4f}|{round(lon, 4):.4f}|{escala}"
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

    if dados.get("_versao") != VERSAO_CACHE_MAPA:
        return None, False

    horas = float(
        CACHE_API_VALIDADE_HORAS if validade_horas is None else validade_horas
    )
    expirado = (time.time() - ts) > (horas * 3600.0)
    return dados.get("payload"), expirado


def _gravar_cache_mapa(caminho, payload):
    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(
            json.dumps(
                {
                    "_cached_at": time.time(),
                    "_versao": VERSAO_CACHE_MAPA,
                    "payload": payload,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    except OSError:
        pass


def _texto(valor, limite=500):
    texto = " ".join(str(valor or "").split())

    if len(texto) > limite:
        return texto[:limite].rstrip() + "..."

    return texto


def _consultar_wfs(
    camada,
    lat,
    lon,
    *,
    count=20,
    campos=(),
    crs=CRS_OFICIAL,
    timeout=8,
    delta_graus=None,
    com_geometria=False,
    requester=None,
):
    """Executa um GetFeature por janela ao redor do ponto e devolve features."""

    delta = DELTA_BBOX_GRAUS if delta_graus is None else max(0.001, float(delta_graus))
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": camada,
        "bbox": (
            f"{round(lon - delta, 6)},{round(lat - delta, 6)},"
            f"{round(lon + delta, 6)},{round(lat + delta, 6)},{crs}"
        ),
        "count": str(max(1, int(count))),
        "outputFormat": "application/json",
        "srsName": crs,
    }

    # propertyName reduz o payload, mas também descarta a geometria; quando
    # o mapa precisa do polígono, o pedido vai completo.
    if campos and not com_geometria:
        params["propertyName"] = ",".join(campos)

    http_get = requester or requests.get
    resp = http_get(WFS_URL, params=params, timeout=timeout)
    status = getattr(resp, "status_code", 200)

    if status >= 400:
        raise requests.HTTPError(f"HTTP {status}")

    dados = resp.json()

    if not isinstance(dados, dict):
        return []

    if dados.get("exceptions"):
        raise ValueError("WFS respondeu com exceção")

    feicoes = dados.get("features")

    return feicoes if isinstance(feicoes, list) else []


def _contar_vertices(coordenadas):
    """Conta pontos de uma geometria GeoJSON (Polygon/MultiPolygon)."""

    if isinstance(coordenadas, (list, tuple)) and coordenadas:
        if isinstance(coordenadas[0], (int, float)):
            return 1

        return sum(_contar_vertices(item) for item in coordenadas)

    return 0


def _normalizar_unidades(feicoes, escala, crs, com_geometria=False):
    """Normaliza as features reais de litoestratigrafia do GeoSGB."""

    unidades = []
    vistos = set()

    for feat in feicoes or ():
        if not isinstance(feat, dict):
            continue

        props = feat.get("properties") or feat.get("attributes") or {}

        if not isinstance(props, dict) or not props:
            continue

        sigla = _texto(props.get("sigla") or props.get("SIGLA_UNID"), 40)
        nome = _texto(
            props.get("nome") or props.get("NOME_UNIDA") or sigla,
            160,
        )

        if not (nome or sigla):
            continue

        chave = (sigla, nome)

        if chave in vistos:
            continue

        vistos.add(chave)

        idade_min = props.get("idade_min")
        idade_max = props.get("idade_max")
        idade = ""

        if idade_min is not None or idade_max is not None:
            inicio = idade_min if idade_min is not None else "?"
            fim = idade_max if idade_max is not None else "?"
            idade = f"{inicio}-{fim} Ma"

        unidade = {
            "sigla": sigla,
            "nome": nome,
            "hierarquia": _texto(props.get("hierarquia"), 60),
            "era": _texto(props.get("era_max") or props.get("era_min"), 80),
            "era_min": _texto(props.get("era_min"), 80),
            "era_max": _texto(props.get("era_max"), 80),
            "idade": idade,
            "idade_min": idade_min,
            "idade_max": idade_max,
            "litologia": _texto(
                props.get("litotipos") or props.get("legenda"),
                240,
            ),
            "legenda": _texto(props.get("legenda"), 400),
            "escala": _texto(props.get("escala") or escala, 40),
            "mapa": _texto(props.get("mapa"), 120),
            "crs": crs,
        }

        if com_geometria:
            geometria = feat.get("geometry")

            if isinstance(geometria, dict):
                vertices = _contar_vertices(geometria.get("coordinates") or [])

                if vertices and vertices <= MAX_VERTICES_POLIGONO:
                    unidade["geometria"] = geometria
                    unidade["vertices"] = vertices

        unidades.append(unidade)

    return unidades


def consultar_mapa_geologico_oficial(
    lat,
    lon,
    *,
    escala="1:1.000.000",
    crs=CRS_OFICIAL,
    finalidade="triagem",
    timeout=8,
    usar_cache=True,
    cache_dir=None,
    validade_horas=None,
    com_geometria=False,
    delta_graus=None,
    requester=None,
):
    """Consulta a litoestratigrafia oficial do SGB (WFS) com CRS, escala e cache."""

    lat_ok, lon_ok, crs_ok, erro_crs = validar_coordenadas_crs(lat, lon, crs=crs)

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
            "crs": crs_ok,
            "escala": str(escala),
            "uso_admitido": None,
            "unidades": [],
            "cache": False,
            "aviso": aviso_escala,
        }

    caminho_cache = _caminho_cache_mapa(
        "lito_geo" if com_geometria else "lito",
        lat_ok,
        lon_ok,
        escala,
        cache_dir=cache_dir,
    )
    cache_expirado = None

    if usar_cache:
        payload_cache, expirado = _ler_cache_mapa(
            caminho_cache,
            validade_horas=validade_horas,
        )

        if payload_cache is not None and not expirado:
            copia = dict(payload_cache)
            copia["cache"] = True

            if aviso_escala and not copia.get("aviso"):
                copia["aviso"] = aviso_escala

            return copia

        if payload_cache is not None and expirado:
            cache_expirado = payload_cache

    try:
        feicoes = _consultar_wfs(
            meta_escala["camada"],
            lat_ok,
            lon_ok,
            count=20,
            campos=CAMPOS_LITOESTRATIGRAFIA,
            crs=crs_ok,
            timeout=timeout,
            delta_graus=delta_graus,
            com_geometria=com_geometria,
            requester=requester,
        )
    except Exception as erro:  # noqa: BLE001 - fallback silencioso/cache expirado
        motivo = f"Falha ao consultar o WFS oficial: {type(erro).__name__}"

        if cache_expirado is not None:
            copia = dict(cache_expirado)
            copia["cache"] = True
            copia["aviso"] = f"{motivo}. Usando cache expirado."

            if aviso_escala:
                copia["aviso"] += f" {aviso_escala}"

            return copia

        return {
            "fonte": FONTE_MAPA_OFICIAL,
            "crs": crs_ok,
            "escala": escala,
            "uso_admitido": meta_escala["uso_admitido"],
            "unidades": [],
            "cache": False,
            "aviso": motivo,
        }

    unidades = _normalizar_unidades(
        feicoes,
        escala,
        crs_ok,
        com_geometria=com_geometria,
    )
    resultado = {
        "fonte": FONTE_MAPA_OFICIAL,
        "crs": crs_ok,
        "escala": escala,
        "camada": meta_escala["camada"],
        "uso_admitido": meta_escala["uso_admitido"],
        "unidades": unidades,
        "cache": False,
        "aviso": aviso_escala,
    }

    if usar_cache and unidades:
        _gravar_cache_mapa(caminho_cache, resultado)

    return resultado


def consultar_ocorrencias_minerais_oficiais(
    lat,
    lon,
    *,
    limite=10,
    raio_km=50.0,
    crs=CRS_OFICIAL,
    timeout=8,
    usar_cache=True,
    cache_dir=None,
    validade_horas=None,
    requester=None,
):
    """Consulta as ocorrências minerais oficiais do GeoSGB para o ponto."""

    lat_ok, lon_ok, crs_ok, erro_crs = validar_coordenadas_crs(lat, lon, crs=crs)

    if erro_crs:
        return {
            "fonte": FONTE_OCORRENCIAS_OFICIAL,
            "registros": [],
            "cache": False,
            "aviso": erro_crs,
        }

    caminho_cache = _caminho_cache_mapa(
        f"ocorrencias|{limite}",
        lat_ok,
        lon_ok,
        "ponto",
        cache_dir=cache_dir,
    )
    cache_expirado = None

    if usar_cache:
        payload_cache, expirado = _ler_cache_mapa(
            caminho_cache,
            validade_horas=validade_horas,
        )

        if payload_cache is not None and not expirado:
            copia = dict(payload_cache)
            copia["cache"] = True
            return copia

        if payload_cache is not None and expirado:
            cache_expirado = payload_cache

    # Ocorrências são pontos esparsos: a janela acompanha o raio do dossiê
    # (1 grau de latitude ~ 111 km) com piso de ~2 km.
    delta = max(0.02, float(raio_km or 0.0) / 111.0)

    try:
        feicoes = _consultar_wfs(
            CAMADA_OCORRENCIAS,
            lat_ok,
            lon_ok,
            count=limite,
            campos=CAMPOS_OCORRENCIAS,
            crs=crs_ok,
            timeout=timeout,
            delta_graus=delta,
            requester=requester,
        )
    except Exception as erro:  # noqa: BLE001 - o dossiê registra a lacuna
        motivo = f"Falha ao consultar ocorrências no WFS: {type(erro).__name__}"

        if cache_expirado is not None:
            copia = dict(cache_expirado)
            copia["cache"] = True
            copia["aviso"] = f"{motivo}. Usando cache expirado."
            return copia

        return {
            "fonte": FONTE_OCORRENCIAS_OFICIAL,
            "registros": [],
            "cache": False,
            "aviso": motivo,
        }

    registros = []

    for feat in feicoes or ():
        props = (feat or {}).get("properties") or {}

        if not isinstance(props, dict) or not props:
            continue

        try:
            lat_reg = float(props.get("latitude"))
            lon_reg = float(props.get("longitude"))
        except (TypeError, ValueError):
            lat_reg = None
            lon_reg = None

        registros.append({
            "id": props.get("id_ocorrencia"),
            "substancia": _texto(props.get("substancias"), 120),
            "municipio": _texto(props.get("municipio"), 80),
            "uf": _texto(props.get("uf"), 4),
            "toponimia": _texto(props.get("toponimia"), 120),
            "status": _texto(props.get("status_economico"), 60),
            "importancia": _texto(props.get("importancia"), 60),
            "classe": _texto(props.get("classes_utilitarias"), 120),
            "lat": lat_reg,
            "lon": lon_reg,
        })

    resultado = {
        "fonte": FONTE_OCORRENCIAS_OFICIAL,
        "registros": registros,
        "cache": False,
        "aviso": None,
    }

    if usar_cache and registros:
        _gravar_cache_mapa(caminho_cache, resultado)

    return resultado
