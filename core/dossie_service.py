"""Orquestrador do Dossiê de Área — MVP D4 (plano fixo de 10 passos).

Executa coleta determinística e auditável para um ponto + raio ou folha CIM,
respeitando o teto de uma folha 1:250.000, produzindo 6 seções fixas
(incluindo Lacunas escrita por código) e exportações sanitizadas
(.md, .geojson, .jsonl).

Honestidade do artefato: os passos 1–8 consultam fontes reais. Quando falta o
insumo de um passo (município ou substância não identificados nas ocorrências,
por exemplo), ele é registrado como `nao_executado` **com o motivo** e a seção
diz por que não foi avaliado. Nunca se afirma que uma fonte "não retornou
registros" sem tê-la consultado.
"""

from __future__ import annotations

import json
import math
import time
from collections import Counter
from datetime import datetime, timezone

from adapters.spatial_cim import resolver_consulta_espacial
from services.exportacao_segura import gerar_geojson_qgis
from services.mapa_geologico_service import (
    consultar_mapa_geologico_oficial,
    consultar_ocorrencias_minerais_oficiais,
)
from utils.i18n import IDIOMA_PADRAO, t, tf

# Teto de área: uma folha 1:250.000 cobre 1,5° de longitude por 1° de
# latitude (~18,4 mil km² no equador). O valor anterior (18.000 km²)
# recusava a própria folha que deveria servir de teto.
TETO_AREA_KM2 = 18500.0
ESCALA_TETO = "1:250.000"
ESCALA_TETO_DENOMINADOR = 250000
RAIO_PADRAO_KM = 5.0
RAIO_MAXIMO_KM = 74.0
ESCALA_MAPA_PADRAO = "1:250.000"

ESTADO_NAO_EXECUTADO = "nao_executado"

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


def _area_bbox_km2(lat_min, lat_max, lon_min, lon_max):
    """Área geodésica aproximada de uma caixa WGS84, em km²."""

    try:
        lat_min = float(lat_min)
        lat_max = float(lat_max)
        lon_min = float(lon_min)
        lon_max = float(lon_max)
    except (TypeError, ValueError):
        return 0.0

    altura_km = abs(lat_max - lat_min) * 111.32
    largura_km = (
        abs(lon_max - lon_min)
        * 111.32
        * math.cos(math.radians((lat_min + lat_max) / 2.0))
    )
    return round(abs(altura_km * largura_km), 2)


def validar_teto_area(area_km2, idioma=None):
    """Recusa áreas maiores que uma folha 1:250.000 antes de qualquer consulta."""

    try:
        area = float(area_km2 or 0.0)
    except (TypeError, ValueError):
        area = 0.0

    if area <= 0.0:
        return False, t("dossie_erro_area_invalida", idioma)

    if area > TETO_AREA_KM2:
        return False, tf(
            "dossie_erro_teto_area",
            idioma,
            area=area,
            teto=TETO_AREA_KM2,
        )

    return True, None


def denominador_da_escala(escala):
    """Converte "1:250.000" no denominador inteiro (0 quando inválida)."""

    texto = str(escala or "").strip()

    if not texto.startswith("1:"):
        return 0

    bruto = texto[2:].replace(".", "").replace(",", "").strip()

    try:
        return int(bruto)
    except ValueError:
        return 0


def validar_teto_escala(escala, idioma=None):
    """Recusa folhas mais generalizadas que o teto 1:250.000."""

    denominador = denominador_da_escala(escala)

    if denominador <= 0:
        return False, tf("dossie_erro_escala_invalida", idioma, escala=escala)

    if denominador > ESCALA_TETO_DENOMINADOR:
        return False, tf(
            "dossie_erro_teto_escala",
            idioma,
            escala=escala,
            teto=ESCALA_TETO,
        )

    return True, None


def montar_secao_lacunas(status_passos, data_iso=None, idioma=None):
    """Gera a seção Lacunas deterministicamente, sem inventar ausência."""

    data_ref = data_iso or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    linhas = []

    for passo in status_passos or ():
        estado = str(passo.get("estado") or "").lower()
        nome = str(passo.get("passo") or "")

        if estado == ESTADO_NAO_EXECUTADO:
            linhas.append(
                tf(
                    "dossie_lacuna_nao_avaliado",
                    idioma,
                    passo=nome,
                    motivo=str(passo.get("detalhe") or "sem insumo"),
                )
            )
        elif estado == "vazio":
            linhas.append(
                tf("dossie_lacuna_vazio", idioma, passo=nome, data=data_ref)
            )
        elif estado in ("falha", "prazo", "timeout"):
            detalhe = str(passo.get("detalhe") or "indisponível")
            linhas.append(
                tf(
                    "dossie_lacuna_falha",
                    idioma,
                    passo=nome,
                    detalhe=detalhe,
                    data=data_ref,
                )
            )

    if not linhas:
        return t("dossie_todas_fontes_ok", idioma)

    return "\n".join(linhas)


def gerar_markdown_dossie(dossie, idioma=None):
    """Formata o dossiê nas 6 seções fixas em Markdown."""

    secoes = dossie.get("secoes") or {}

    partes = [
        "# " + tf("dossie_md_titulo", idioma, titulo=dossie.get("titulo", "")),
        "- " + tf("dossie_md_gerado", idioma, data=dossie.get("gerado_em", "")),
        "- " + tf("dossie_md_area", idioma, area=dossie.get("area_km2", 0)),
        "- " + tf("dossie_md_folha", idioma, folha=dossie.get("folha_cim") or "—"),
        "- " + tf("dossie_md_escala", idioma, escala=dossie.get("escala_mapa") or "—"),
        "",
    ]

    for indice, chave in enumerate(SECOES_DOSSIE, start=1):
        partes.append(f"## {indice}. {t('dossie_secao_' + chave, idioma)}")
        partes.append(str(secoes.get(chave) or "—"))
        partes.append("")

    return "\n".join(partes)


def gerar_jsonl_auditoria(dossie):
    """Serializa o registro de auditoria do dossiê em JSONL (1 linha por passo)."""

    linhas = []

    for passo in dossie.get("passos") or ():
        linhas.append(json.dumps(passo, ensure_ascii=False))

    return "\n".join(linhas) + ("\n" if linhas else "")


def _texto_ocorrencias(estado, registros, aviso, idioma):
    """Seção 3 a partir do estado real da consulta de ocorrências."""

    if estado == "falha":
        return tf("dossie_ocorrencias_falha", idioma, detalhe=aviso or "?")

    if estado == "vazio":
        return t("dossie_ocorrencias_vazio", idioma)

    linhas = []

    for registro in registros:
        substancia = registro.get("substancia") or "—"
        local = "/".join(
            parte
            for parte in (registro.get("municipio"), registro.get("uf"))
            if parte
        ) or "—"
        detalhe = " · ".join(
            parte
            for parte in (
                registro.get("status"),
                registro.get("importancia"),
                registro.get("classe"),
            )
            if parte
        )
        linhas.append(
            f"- **{substancia}** — {local}"
            + (f" · {detalhe}" if detalhe else "")
        )

    return "\n".join(linhas)


def _distancia_km(lat1, lon1, lat2, lon2):
    """Distância em km entre dois pontos (haversine, raio médio da Terra)."""

    raio_terra = 6371.0088
    rad = math.radians
    dlat = rad(lat2 - lat1)
    dlon = rad(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(rad(lat1)) * math.cos(rad(lat2)) * math.sin(dlon / 2) ** 2
    )

    return 2 * raio_terra * math.asin(math.sqrt(a))


def _coordenadas_do_registro(registro):
    """Lat/lon de um registro, aceitando os dois pares de nomes do projeto."""

    if not isinstance(registro, dict):
        return None, None

    lat = registro.get("lat", registro.get("latitude"))
    lon = registro.get("lon", registro.get("longitude"))

    try:
        return float(lat), float(lon)
    except (TypeError, ValueError):
        return None, None


def filtrar_por_raio(registros, lat, lon, raio_km):
    """Mantém só os registros com coordenada dentro do raio do dossiê."""

    dentro = []

    for registro in registros or ():
        lat_r, lon_r = _coordenadas_do_registro(registro)

        if lat_r is None or lon_r is None:
            continue

        if _distancia_km(lat, lon, lat_r, lon_r) <= raio_km:
            dentro.append(registro)

    return dentro


def _localidade_das_ocorrencias(registros):
    """Município/UF dominantes nas ocorrências do entorno.

    A camada de ocorrências do SGB é a única fonte espacial do dossiê que
    publica município; sem ela não há como consultar ANM/ANA/SIAGAS, que
    filtram por município ou substância.
    """

    contagem = Counter(
        (
            str(registro.get("municipio") or "").strip(),
            str(registro.get("uf") or "").strip(),
        )
        for registro in registros or ()
        if registro.get("municipio")
    )

    if not contagem:
        return "", ""

    (municipio, uf), _ = contagem.most_common(1)[0]

    return municipio, uf


def _substancias_das_ocorrencias(registros, limite=3):
    """Substâncias citadas nas ocorrências, na ordem em que aparecem."""

    vistas = []

    for registro in registros or ():
        substancia = str(registro.get("substancia") or "").strip()

        if substancia and substancia not in vistas:
            vistas.append(substancia)

        if len(vistas) >= limite:
            break

    return vistas


def _estado_da_fonte(resposta):
    """Classifica a resposta de um conector como ok/cache/vazio/falha."""

    registros = (resposta or {}).get("registros") or []

    if (resposta or {}).get("cache"):
        return "cache", registros

    if registros:
        return "ok", registros

    if (resposta or {}).get("aviso"):
        return "falha", registros

    return "vazio", registros


def _bloco_fonte(
    chave,
    estado,
    registros,
    aviso,
    idioma,
    formatar,
    vazio="dossie_fonte_vazio",
):
    """Um bloco de seção: título, linhas e o motivo quando não há dado."""

    titulo = t("dossie_fonte_" + chave, idioma)

    if estado == ESTADO_NAO_EXECUTADO:
        return tf(
            "dossie_fonte_nao_avaliada",
            idioma,
            fonte=titulo,
            motivo=aviso or "",
        )

    if estado == "falha":
        return tf("dossie_fonte_falha", idioma, fonte=titulo, detalhe=aviso or "?")

    if estado == "vazio":
        return tf(vazio, idioma, fonte=titulo)

    linhas = "\n".join(formatar(registro) for registro in registros)

    if not linhas:
        return tf(vazio, idioma, fonte=titulo)

    return "**" + titulo + "**\n" + linhas


def _linha_anm(registro):
    """Linha de um processo minerário do SIGMINE."""

    partes = [
        str(registro.get("substancia") or "—"),
        str(registro.get("fase") or "—"),
    ]

    if registro.get("area_ha") is not None:
        partes.append(f"{registro['area_ha']} ha")

    if registro.get("titular"):
        partes.append(str(registro["titular"]))

    return "- **{processo}** — {partes}".format(
        processo=registro.get("processo") or "—",
        partes=" · ".join(partes),
    )


def _linha_ana(registro):
    """Linha de uma estação hidrometeorológica da ANA."""

    local = "/".join(
        parte
        for parte in (registro.get("municipio"), registro.get("uf"))
        if parte
    )
    detalhe = " · ".join(
        parte
        for parte in (registro.get("tipo"), registro.get("rio"))
        if parte
    )
    linha = "- **{nome}** ({codigo})".format(
        nome=registro.get("nome") or registro.get("codigo") or "—",
        codigo=registro.get("codigo") or "—",
    )

    if local:
        linha += f" — {local}"

    if detalhe:
        linha += f" · {detalhe}"

    return linha


def _linha_siagas(registro):
    """Linha de um poço tubular do SIAGAS/RIMAS."""

    local = "/".join(
        parte
        for parte in (registro.get("municipio"), registro.get("uf"))
        if parte
    )
    profundidade = registro.get("profundidade")
    linha = "- **{codigo}** — {local}".format(
        codigo=registro.get("codigo") or "—",
        local=local or "—",
    )

    if profundidade is not None:
        linha += f" · {profundidade} m"

    return linha


def _linha_documento(registro):
    """Linha de um trecho de documento local (RAG)."""

    trecho = " ".join(str(registro.get("texto") or "").split())[:180]
    pagina = registro.get("pagina")
    local = f"p. {pagina}" if pagina else "—"

    return "- `{doc}` ({local}) — {trecho}".format(
        doc=registro.get("documento") or "—",
        local=local,
        trecho=trecho or "—",
    )


def _linha_rigeo(registro):
    """Linha de um estudo do RIGeo."""

    titulo = registro.get("titulo") or "—"
    link = registro.get("link") or registro.get("link_pdf")
    alvo = f"[{titulo}]({link})" if link else titulo
    ano = registro.get("ano")

    return f"- **{alvo}**" + (f" ({ano})" if ano else "")


def _anm_padrao(termo, **kwargs):
    """Conector ANM carregado sob demanda (mantém o módulo leve em teste)."""

    from services.external_api_service import consultar_anm_processos

    return consultar_anm_processos(termo, **kwargs)


def _ana_padrao(termo, **kwargs):
    """Conector ANA carregado sob demanda."""

    from services.external_api_service import consultar_ana_estacoes

    return consultar_ana_estacoes(termo, **kwargs)


def _siagas_padrao(termo, **kwargs):
    """Conector SIAGAS carregado sob demanda."""

    from services.external_api_service import consultar_siagas_pocos

    return consultar_siagas_pocos(termo, **kwargs)


def _rigeo_padrao(termo, **kwargs):
    """Conector RIGeo/SGB carregado sob demanda."""

    from services.external_api_service import consultar_sgb

    return consultar_sgb(termo, **kwargs)


def _documentos_padrao(termo, **kwargs):
    """RAG dos documentos locais carregado sob demanda."""

    from services.rag_service import consultar_documentos

    return consultar_documentos(termo, **kwargs)


def executar_dossie_area(
    *,
    lat=None,
    lon=None,
    folha_cim=None,
    municipio=None,
    uf=None,
    raio_km=RAIO_PADRAO_KM,
    escala_mapa=ESCALA_MAPA_PADRAO,
    idioma=None,
    ao_passo=None,
    consultor_mapa=None,
    consultor_ocorrencias=None,
    consultor_anm=None,
    consultor_ana=None,
    consultor_siagas=None,
    consultor_documentos=None,
    consultor_rigeo=None,
):
    """Executa o plano fixo de 10 passos do MVP Dossiê de Área."""

    idioma = idioma or IDIOMA_PADRAO
    gerado_em = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    raio_km = max(0.1, float(raio_km or RAIO_PADRAO_KM))
    area_circulo = calcular_area_circulo_km2(raio_km)

    # Pré-checagem barata: recusa o raio antes de qualquer chamada de rede.
    ok_area, erro_area = validar_teto_area(area_circulo, idioma=idioma)

    if not ok_area:
        return {
            "ok": False,
            "erro": erro_area,
            "area_km2": area_circulo,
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
        pos = resolver_consulta_espacial(lat=lat, lon=lon, codigo=folha_cim)

        if not pos.get("ok"):
            raise ValueError(pos.get("erro") or "posição inválida")

        lat_res = pos.get("lat")
        lon_res = pos.get("lon")
        cim_res = pos.get("codigo") or pos.get("folha_cim") or folha_cim or ""

        if pos.get("origem") == "codigo":
            # Entrada por folha CIM: o teto é de escala (uma folha
            # 1:250.000) e a área vem dos limites da própria folha.
            ok_escala, erro_escala = validar_teto_escala(
                pos.get("escala"),
                idioma=idioma,
            )

            if not ok_escala:
                _registrar(
                    "resolver_area",
                    "falha",
                    time.perf_counter() - t0,
                    0,
                    erro_escala,
                )
                return {
                    "ok": False,
                    "erro": erro_escala,
                    "area_km2": area_circulo,
                    "passos": passos,
                }

            area_km2 = (
                _area_bbox_km2(
                    pos.get("lat_min"),
                    pos.get("lat_max"),
                    pos.get("lon_min"),
                    pos.get("lon_max"),
                )
                or area_circulo
            )
        else:
            # Entrada por coordenada: a área é o círculo do raio informado.
            area_km2 = area_circulo

        ok_area_res, erro_area_res = validar_teto_area(area_km2, idioma=idioma)

        if not ok_area_res:
            _registrar(
                "resolver_area",
                "falha",
                time.perf_counter() - t0,
                0,
                erro_area_res,
            )
            return {
                "ok": False,
                "erro": erro_area_res,
                "area_km2": area_km2,
                "passos": passos,
            }

        _registrar("resolver_area", "ok", time.perf_counter() - t0, 1, cim_res)
    except Exception as erro:  # noqa: BLE001 - entrada do usuário nunca derruba a UI
        detalhe = str(erro)
        _registrar("resolver_area", "falha", time.perf_counter() - t0, 0, detalhe)
        return {
            "ok": False,
            "erro": tf("dossie_erro_resolver", idioma, erro=detalhe),
            "area_km2": area_circulo,
            "passos": passos,
        }

    # 2. unidade_geologica (F5, WFS oficial do SGB)
    t0 = time.perf_counter()
    fn_mapa = consultor_mapa or consultar_mapa_geologico_oficial
    # Janela do mapa acompanha o raio: os polígonos precisam cobrir a área
    # do dossiê, não só o ponto.
    delta_mapa = max(0.02, raio_km / 111.0)
    mapa_res = fn_mapa(
        lat_res,
        lon_res,
        escala=escala_mapa,
        com_geometria=True,
        delta_graus=delta_mapa,
    )
    unidades = mapa_res.get("unidades") or []

    if mapa_res.get("cache"):
        estado_mapa = "cache"
    elif unidades:
        estado_mapa = "ok"
    elif mapa_res.get("aviso"):
        estado_mapa = "falha"
    else:
        estado_mapa = "vazio"

    _registrar(
        "unidade_geologica",
        estado_mapa,
        time.perf_counter() - t0,
        len(unidades),
        mapa_res.get("aviso") or "",
    )

    # 3. ocorrencias_geosgb (F5, WFS oficial do SGB)
    t0 = time.perf_counter()
    fn_ocorrencias = consultor_ocorrencias or consultar_ocorrencias_minerais_oficiais
    ocor_res = fn_ocorrencias(lat_res, lon_res, raio_km=raio_km)
    registros_ocor = ocor_res.get("registros") or []

    if ocor_res.get("cache"):
        estado_ocor = "cache"
    elif registros_ocor:
        estado_ocor = "ok"
    elif ocor_res.get("aviso"):
        estado_ocor = "falha"
    else:
        estado_ocor = "vazio"

    _registrar(
        "ocorrencias_geosgb",
        estado_ocor,
        time.perf_counter() - t0,
        len(registros_ocor),
        ocor_res.get("aviso") or "",
    )

    # Localidade: o que o usuário informou tem prioridade; senão, as
    # ocorrências do entorno (única camada espacial que publica município).
    municipio_informado = str(municipio or "").strip()
    uf_informada = str(uf or "").strip().upper()
    municipio_ocor, uf_ocor = _localidade_das_ocorrencias(registros_ocor)
    municipio = municipio_informado or municipio_ocor
    uf = uf_informada or uf_ocor
    localidade_origem = (
        "informada" if municipio_informado else ("ocorrencias" if municipio_ocor else None)
    )
    substancias = _substancias_das_ocorrencias(registros_ocor)

    # 4. processos_anm — a camada do SIGMINE é estadual: consulta por
    # substância/UF e recorta o raio depois, para o dossiê não herdar
    # processos do estado inteiro.
    t0 = time.perf_counter()
    anm_res = {}

    motivo_anm = ""

    if not substancias or not uf:
        estado_anm = ESTADO_NAO_EXECUTADO
        regs_anm = []
        motivo_anm = t("dossie_sem_substancia", idioma)
        _registrar(
            "processos_anm",
            ESTADO_NAO_EXECUTADO,
            0.0,
            0,
            motivo_anm,
        )
    else:
        fn_anm = consultor_anm or _anm_padrao

        try:
            anm_res = fn_anm(substancias[0], uf=uf, limite=20)
        except Exception as erro:  # noqa: BLE001 - fonte externa não derruba o dossiê
            anm_res = {"registros": [], "aviso": str(erro)}

        estado_anm, brutos_anm = _estado_da_fonte(anm_res)
        regs_anm = filtrar_por_raio(brutos_anm, lat_res, lon_res, raio_km)

        if estado_anm in {"ok", "cache"} and not regs_anm:
            estado_anm = "vazio"

        _registrar(
            "processos_anm",
            estado_anm,
            time.perf_counter() - t0,
            len(regs_anm),
            anm_res.get("aviso") or f"{substancias[0]} · {uf}",
        )

    # 5. estacoes_ana — inventário por município, recortado pelo raio.
    t0 = time.perf_counter()
    ana_res = {}

    motivo_ana = ""

    if not municipio:
        estado_ana = ESTADO_NAO_EXECUTADO
        regs_ana = []
        motivo_ana = t("dossie_sem_municipio", idioma)
        _registrar(
            "estacoes_ana",
            ESTADO_NAO_EXECUTADO,
            0.0,
            0,
            motivo_ana,
        )
    else:
        fn_ana = consultor_ana or _ana_padrao

        try:
            ana_res = fn_ana(municipio, uf=uf or None, limite=8)
        except Exception as erro:  # noqa: BLE001
            ana_res = {"registros": [], "aviso": str(erro)}

        estado_ana, brutos_ana = _estado_da_fonte(ana_res)
        regs_ana = filtrar_por_raio(brutos_ana, lat_res, lon_res, raio_km)

        if estado_ana in {"ok", "cache"} and not regs_ana:
            estado_ana = "vazio"

        _registrar(
            "estacoes_ana",
            estado_ana,
            time.perf_counter() - t0,
            len(regs_ana),
            ana_res.get("aviso") or f"{municipio}/{uf}" if uf else ana_res.get("aviso") or municipio,
        )

    # 6. pocos_siagas — poços tubulares do município, recortados pelo raio.
    t0 = time.perf_counter()
    siagas_res = {}

    motivo_siagas = ""

    if not municipio:
        estado_siagas = ESTADO_NAO_EXECUTADO
        regs_siagas = []
        motivo_siagas = t("dossie_sem_municipio", idioma)
        _registrar(
            "pocos_siagas",
            ESTADO_NAO_EXECUTADO,
            0.0,
            0,
            motivo_siagas,
        )
    else:
        fn_siagas = consultor_siagas or _siagas_padrao

        # O extrator do SIAGAS só reconhece o município na forma "em X";
        # sem isso o conector devolve uma amostra do estado inteiro.
        termo_siagas = f"poços tubulares em {municipio}"

        try:
            siagas_res = fn_siagas(termo_siagas, uf=uf or None, limite=10)
        except Exception as erro:  # noqa: BLE001
            siagas_res = {"registros": [], "aviso": str(erro)}

        estado_siagas, brutos_siagas = _estado_da_fonte(siagas_res)
        regs_siagas = filtrar_por_raio(brutos_siagas, lat_res, lon_res, raio_km)

        if estado_siagas in {"ok", "cache"} and not regs_siagas:
            estado_siagas = "vazio"

        _registrar(
            "pocos_siagas",
            estado_siagas,
            time.perf_counter() - t0,
            len(regs_siagas),
            siagas_res.get("aviso") or municipio,
        )

    # 7. documentos_locais — RAG sobre o acervo, com o termo do dossiê.
    t0 = time.perf_counter()
    docs_res = {}
    termo_dossie = " ".join(
        parte
        for parte in (
            cim_res,
            (unidades[0].get("nome") if unidades else ""),
        )
        if parte
    ).strip()

    motivo_docs = ""

    if not termo_dossie:
        estado_docs = ESTADO_NAO_EXECUTADO
        trechos_docs = []
        motivo_docs = t("dossie_sem_termo", idioma)
        _registrar(
            "documentos_locais",
            ESTADO_NAO_EXECUTADO,
            0.0,
            0,
            motivo_docs,
        )
    else:
        fn_docs = consultor_documentos or _documentos_padrao

        try:
            docs_res = fn_docs(termo_dossie, usar_llm=False) or {}
        except Exception as erro:  # noqa: BLE001
            docs_res = {"trechos": [], "aviso": str(erro)}

        trechos_docs = list(docs_res.get("trechos") or [])[:5]
        estado_docs = "ok" if trechos_docs else (
            "falha" if docs_res.get("aviso") else "vazio"
        )
        _registrar(
            "documentos_locais",
            estado_docs,
            time.perf_counter() - t0,
            len(trechos_docs),
            docs_res.get("aviso") or "",
        )

    # 8. literatura_rigeo — estudos do SGB para a folha/unidade.
    t0 = time.perf_counter()
    rigeo_res = {}
    termo_rigeo = " ".join(
        parte
        for parte in (
            cim_res,
            (unidades[0].get("nome") if unidades else ""),
        )
        if parte
    ).strip()

    motivo_rigeo = ""

    if not termo_rigeo:
        estado_rigeo = ESTADO_NAO_EXECUTADO
        regs_rigeo = []
        motivo_rigeo = t("dossie_sem_termo", idioma)
        _registrar(
            "literatura_rigeo",
            ESTADO_NAO_EXECUTADO,
            0.0,
            0,
            motivo_rigeo,
        )
    else:
        fn_rigeo = consultor_rigeo or _rigeo_padrao

        try:
            rigeo_res = fn_rigeo(termo_rigeo, limite=5)
        except Exception as erro:  # noqa: BLE001
            rigeo_res = {"registros": [], "aviso": str(erro)}

        estado_rigeo, regs_rigeo = _estado_da_fonte(rigeo_res)
        _registrar(
            "literatura_rigeo",
            estado_rigeo,
            time.perf_counter() - t0,
            len(regs_rigeo),
            rigeo_res.get("aviso") or "",
        )

    # 9. verificar_citacoes: o dossiê é 100% determinístico, sem claims de LLM.
    _registrar(
        "verificar_citacoes",
        "ok",
        0.0,
        len(unidades) + len(registros_ocor),
        "dados de consulta direta; nenhuma inferência de LLM",
    )

    # 10. montar_relatorio
    geologia_txt = (
        "\n".join(
            f"- **{unidade.get('nome') or unidade.get('sigla')}** "
            f"({unidade.get('era') or '—'})"
            + (f" — {unidade.get('idade')}" if unidade.get("idade") else "")
            + f" · {unidade.get('escala')} · {unidade.get('crs')}"
            for unidade in unidades
        )
        if unidades
        else t("dossie_sem_unidade", idioma)
    )

    secoes = {
        "area": tf(
            "dossie_area_linha",
            idioma,
            lat=lat_res,
            lon=lon_res,
            raio=raio_km,
            area=area_km2,
            folha=cim_res or "—",
        ),
        "geologia": geologia_txt,
        "recursos_minerais": "\n\n".join(
            bloco
            for bloco in (
                _texto_ocorrencias(
                    estado_ocor,
                    registros_ocor,
                    ocor_res.get("aviso"),
                    idioma,
                ),
                _bloco_fonte(
                    "anm",
                    estado_anm,
                    regs_anm,
                    anm_res.get("aviso") or motivo_anm,
                    idioma,
                    _linha_anm,
                ),
            )
            if bloco
        ),
        "hidricos": "\n\n".join(
            bloco
            for bloco in (
                _bloco_fonte(
                    "ana",
                    estado_ana,
                    regs_ana,
                    ana_res.get("aviso") or motivo_ana,
                    idioma,
                    _linha_ana,
                ),
                _bloco_fonte(
                    "siagas",
                    estado_siagas,
                    regs_siagas,
                    siagas_res.get("aviso") or motivo_siagas,
                    idioma,
                    _linha_siagas,
                ),
            )
            if bloco
        ),
        "documentos": "\n\n".join(
            bloco
            for bloco in (
                _bloco_fonte(
                    "documentos",
                    estado_docs,
                    trechos_docs,
                    docs_res.get("aviso") or motivo_docs,
                    idioma,
                    _linha_documento,
                    vazio="dossie_fonte_vazio_acervo",
                ),
                _bloco_fonte(
                    "rigeo",
                    estado_rigeo,
                    regs_rigeo,
                    rigeo_res.get("aviso") or motivo_rigeo,
                    idioma,
                    _linha_rigeo,
                ),
            )
            if bloco
        ),
        "lacunas": montar_secao_lacunas(passos, data_iso=gerado_em[:10], idioma=idioma),
    }

    _registrar("montar_relatorio", "ok", 0.0, len(SECOES_DOSSIE), "6 seções fixas")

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

    for registro in registros_ocor:
        if registro.get("lat") is None or registro.get("lon") is None:
            continue

        pontos_geojson.append({
            "nome": registro.get("toponimia")
            or registro.get("substancia")
            or "Ocorrência",
            "lat": registro["lat"],
            "lon": registro["lon"],
            "camada": "dossie_ocorrencias",
            "substancia": registro.get("substancia"),
            "municipio": registro.get("municipio"),
            "uf": registro.get("uf"),
        })

    geojson_bruto = gerar_geojson_qgis(
        pontos_geojson,
        nome=cim_res or "dossie_area",
    )
    geojson_str = (
        geojson_bruto.decode("utf-8")
        if isinstance(geojson_bruto, bytes)
        else str(geojson_bruto)
    )

    nao_avaliados = sum(
        1 for passo in passos if passo.get("estado") == ESTADO_NAO_EXECUTADO
    )

    dossie = {
        "ok": True,
        "titulo": cim_res or f"{lat_res:.4f}, {lon_res:.4f}",
        "gerado_em": gerado_em,
        "lat": lat_res,
        "lon": lon_res,
        "folha_cim": cim_res,
        "municipio": municipio or None,
        "uf": uf or None,
        "localidade_origem": localidade_origem,
        "raio_km": raio_km,
        "area_km2": area_km2,
        "escala_mapa": escala_mapa,
        "mapa_oficial": mapa_res,
        "ocorrencias": ocor_res,
        "passos": passos,
        "passos_nao_avaliados": nao_avaliados,
        "secoes": secoes,
        "geojson": geojson_str,
    }
    dossie["markdown"] = gerar_markdown_dossie(dossie, idioma=idioma)
    dossie["jsonl"] = gerar_jsonl_auditoria(dossie)
    return dossie
