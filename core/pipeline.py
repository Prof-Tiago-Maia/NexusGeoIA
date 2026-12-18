"""Pipeline de consulta fora da interface Streamlit (F3).

Concentra o registro central ``FONTES``, a consolidação espacial/governança
e a execução em worker assíncrono sem dependência de ``st.session_state``.
"""

from __future__ import annotations

import os
from types import MappingProxyType

from core.assistant import responder as _responder_padrao
from core.content_verifier import verificar_conteudo_deterministico
from core.evidence_catalog import montar_catalogo
from core.nli_verifier import verificar_implicacoes
from core.governance import (
    avaliar_governanca,
    extrair_afirmacoes_derivadas,
    extrair_contrato_por_marcadores,
)
from services import progress_service
from services.llm_service import eh_resposta_erro
from services.spatial_parser import consolidar_pontos_mapa
from utils.i18n import IDIOMA_PADRAO, t


FONTES = MappingProxyType({
    "documentos": MappingProxyType({
        "chave_toggle": "local_docs_enabled",
        "param_assistant": "usar_documentos",
        "chave_dados": "documentos",
        "categoria": "local",
        "camada_mapa": "documentos",
    }),
    "sgb": MappingProxyType({
        "chave_toggle": "rigeo_enabled",
        "param_assistant": "usar_sgb",
        "chave_dados": "sgb",
        "categoria": "nacional",
        "camada_mapa": "rigeo",
    }),
    "ana": MappingProxyType({
        "chave_toggle": "ana_enabled",
        "param_assistant": "usar_ana",
        "chave_dados": "ana",
        "categoria": "nacional",
        "camada_mapa": "ana",
    }),
    "geosgb": MappingProxyType({
        "chave_toggle": "geosgb_enabled",
        "param_assistant": "usar_geosgb",
        "chave_dados": "geosgb",
        "categoria": "nacional",
        "camada_mapa": "geosgb",
    }),
    "anm": MappingProxyType({
        "chave_toggle": "anm_enabled",
        "param_assistant": "usar_anm",
        "chave_dados": "anm",
        "categoria": "nacional",
        "camada_mapa": "anm",
    }),
    "siagas": MappingProxyType({
        "chave_toggle": "siagas_enabled",
        "param_assistant": "usar_siagas",
        "chave_dados": "siagas",
        "categoria": "nacional",
        "camada_mapa": "siagas",
    }),
    "geossit": MappingProxyType({
        "chave_toggle": "geossit_enabled",
        "param_assistant": "usar_geossit",
        "chave_dados": "geossit",
        "categoria": "nacional",
        "camada_mapa": "geossit",
    }),
    "macrostrat": MappingProxyType({
        "chave_toggle": "macrostrat_enabled",
        "param_assistant": "usar_macrostrat",
        "chave_dados": "macrostrat",
        "categoria": "aberta",
        "camada_mapa": "macrostrat",
    }),
    "openalex": MappingProxyType({
        "chave_toggle": "openalex_enabled",
        "param_assistant": "usar_openalex",
        "chave_dados": "openalex",
        "categoria": "aberta",
        "camada_mapa": None,
    }),
    "web": MappingProxyType({
        "chave_toggle": "web_search_enabled",
        "param_assistant": "usar_web",
        "chave_dados": "web",
        "categoria": "aberta",
        "camada_mapa": None,
    }),
    "intl_geo": MappingProxyType({
        "chave_toggle": "intl_geo_enabled",
        "param_assistant": "usar_intl_geo",
        "chave_dados": "intl_geo",
        "categoria": "internacional",
        "camada_mapa": "intl_geo",
    }),
})


ROTULOS_TELEMETRIA = MappingProxyType({
    "documentos": "Documentos",
    "sgb": "SGB/RIGeo",
    "ana": "ANA",
    "geosgb": "GeoSGB",
    "anm": "ANM",
    "siagas": "SIAGAS",
    "geossit": "GEOSSIT",
    "macrostrat": "Macrostrat",
    "openalex": "OpenAlex",
    "web": "Web",
    "intl_geo": "Internacional",
})


def anexar_telemetria_fontes(resultado, dados):
    """Publica a telemetria por fonte em ``roteamento['telemetria_fontes']``.

    O orquestrador grava ``dados['_telemetria_fontes']`` como dicionário;
    a interface consome uma **lista** ordenada em ``roteamento``. Sem esta
    conversão a faixa de status por fonte nunca renderizava.
    """

    if not isinstance(resultado, dict):
        return resultado

    telemetria = (dados or {}).get("_telemetria_fontes") if isinstance(dados, dict) else None

    if not isinstance(telemetria, dict) or not telemetria:
        return resultado

    itens = []

    for chave, item in telemetria.items():
        if not isinstance(item, dict):
            continue

        itens.append({
            "fonte": ROTULOS_TELEMETRIA.get(str(chave), str(chave)),
            "estado": str(item.get("estado") or ""),
            "duracao_ms": item.get("duracao_ms"),
            "registros": item.get("registros"),
        })

    roteamento = resultado.get("roteamento")

    if not isinstance(roteamento, dict):
        roteamento = {}

    roteamento["telemetria_fontes"] = itens
    resultado["roteamento"] = roteamento
    return resultado


def fontes_ativas_de_parametros(parametros):
    """Lista os nomes canônicos das fontes ligadas em ``parametros``."""

    params = parametros if isinstance(parametros, dict) else {}
    return [
        nome
        for nome, meta in FONTES.items()
        if bool(params.get(meta["param_assistant"]))
    ]


def metadados_espaciais(dados):
    """Reúne os registros das fontes para extração de coordenadas."""

    dados = dados if isinstance(dados, dict) else {}
    metadados = []

    for chave in ("ana", "siagas", "geosgb", "anm", "geossit", "macrostrat", "intl_geo"):
        bloco = dados.get(chave) or {}
        if isinstance(bloco, dict):
            metadados.extend(bloco.get("registros") or [])

    return metadados


def tabelas_espaciais_documentos(documentos):
    """Coleta as tabelas já extraídas dos documentos para o mapa."""

    tabelas = []
    for doc in documentos or ():
        if isinstance(doc, dict):
            tabelas.extend(doc.get("tabelas") or [])
    return tabelas


def consolidar_feicoes_pipeline(resposta, dados, documentos):
    """Consolida feições espaciais de forma segura, sem falhar a consulta."""

    try:
        return consolidar_pontos_mapa(
            resposta,
            metadados_espaciais(dados),
            tabelas_espaciais_documentos(documentos),
        )
    except Exception:  # noqa: BLE001 - falha espacial nunca derruba a resposta
        return []


def executar_consulta_pipeline(
    parametros,
    *,
    documentos=None,
    idioma=IDIOMA_PADRAO,
    progresso=None,
    cancelamento=None,
    ao_token=None,
    responder_fn=None,
):
    """Executa uma consulta completa fora da camada Streamlit.

    Retorna o dicionário de ``responder(...)`` enriquecido com
    ``catalogo_evidencias``, ``feicoes_espaciais``, ``contrato_gov`` e
    ``governanca`` (calculada deterministicamente via F2 Opção B).
    """

    executar_responder = responder_fn or _responder_padrao
    params = dict(parametros or {})
    res = executar_responder(
        **params,
        progresso=progresso,
        cancelamento=cancelamento,
        ao_token=ao_token,
    )

    if not isinstance(res, dict):
        return res

    cancelado = bool(cancelamento is not None and cancelamento.is_set())
    if cancelado:
        return res

    resp_texto = str(res.get("resposta") or "")
    dados = res.get("dados") or {}
    docs = documentos if documentos is not None else params.get("documentos") or []

    feicoes = consolidar_feicoes_pipeline(resp_texto, dados, docs)
    catalogo = montar_catalogo(dados)
    ids_evidencias = {item["evidence_id"] for item in catalogo}

    res["feicoes_espaciais"] = feicoes
    res["catalogo_evidencias"] = catalogo
    anexar_telemetria_fontes(res, dados)

    if resp_texto.strip() and not eh_resposta_erro(res):
        if callable(progresso) and not os.environ.get("PYTEST_CURRENT_TEST"):
            progresso(
                progress_service.ETAPA_GOVERNANCA,
                0.95,
                t("progresso_detalhe_governanca", idioma=idioma),
            )
        derivadas = extrair_afirmacoes_derivadas(dados, feicoes)
        contrato = extrair_contrato_por_marcadores(
            resp_texto,
            catalogo,
            afirmacoes_derivadas=derivadas,
        )
        res["contrato_gov"] = contrato
        governanca = avaliar_governanca(
            contrato,
            evidencias_validas=ids_evidencias,
            idioma=idioma,
        )
        verificacao = verificar_conteudo_deterministico(
            governanca.afirmacoes,
            catalogo,
        )

        # Sinal semântico (F4): entra só quando o determinístico não achou
        # nada, para não gastar uma chamada ao LLM com erro já provado.
        if verificacao["conforme"]:
            nli = verificar_implicacoes(governanca.afirmacoes, catalogo)
            verificacao["nli"] = nli

            if nli["divergencias"]:
                verificacao["conforme"] = False
                verificacao["divergencias"] = list(nli["divergencias"])

        res["verificacao_conteudo"] = verificacao
        if not verificacao["conforme"] and governanca.veredito == "PASS":
            from dataclasses import replace as _dc_replace

            semantica = any(
                divergencia.get("tipo") == "semantica"
                for divergencia in verificacao["divergencias"]
            )
            codigo = "contradicao_semantica" if semantica else "divergencia_factual"
            aviso_div = t(f"governanca_motivo_{codigo}", idioma=idioma)
            avisos = list(governanca.avisos or [])
            if aviso_div not in avisos:
                avisos.append(aviso_div)
            governanca = _dc_replace(
                governanca,
                veredito="HOLD",
                motivo_codigo=codigo,
                motivo=aviso_div,
                avisos=tuple(avisos),
            )
        res["governanca"] = governanca
    else:
        res["governanca"] = avaliar_governanca(
            resp_texto,
            evidencias_validas=ids_evidencias,
            idioma=idioma,
        )

    return res


def iniciar_worker_pipeline(
    parametros,
    *,
    documentos=None,
    idioma=IDIOMA_PADRAO,
    responder_fn=None,
):
    """Cria e inicia um worker assíncrono sem dependência de ``st.session_state``."""

    params_copia = dict(parametros or {})
    docs_copia = list(documentos or [])

    def executar(controle):
        return executar_consulta_pipeline(
            params_copia,
            documentos=docs_copia,
            idioma=idioma,
            progresso=controle.relatar,
            cancelamento=controle.evento,
            ao_token=controle.anexar_texto,
            responder_fn=responder_fn,
        )

    trabalho = progress_service.TrabalhoConsulta(executar)
    trabalho.iniciar()
    return trabalho
