"""Catálogo determinístico de evidências do turno para governança epistêmica."""

import hashlib
from datetime import datetime, timezone


def _agora_iso():
    return datetime.now(timezone.utc).isoformat()


LIMITE_CARACTERES_TRECHO_CONTEXTO = 800


def _limpar_texto(valor, limite=LIMITE_CARACTERES_TRECHO_CONTEXTO):
    texto = " ".join(str(valor or "").split())
    if len(texto) > limite:
        return texto[:limite].rstrip() + "..."
    return texto


def _sha8(texto):
    return hashlib.sha256(str(texto or "").encode("utf-8", errors="ignore")).hexdigest()[:8]


def _id_documento(trecho, indice):
    doc = str(trecho.get("documento") or trecho.get("arquivo") or "doc")
    pagina = trecho.get("pagina") or trecho.get("page") or 0
    ordem = trecho.get("ordem_no_arquivo") or indice
    return f"E-DOC-{_sha8(doc)}-P{pagina}-T{ordem}"


def _extrair_itens(bloco):
    if not isinstance(bloco, dict):
        return []
    for chave in ("registros", "itens", "estacoes", "resultados", "documentos", "trechos"):
        valor = bloco.get(chave)
        if isinstance(valor, list):
            return valor
    return []


def montar_catalogo(dados):
    """Monta catálogo estável de evidências a partir dos dados consultados no turno."""
    if not isinstance(dados, dict):
        return []

    catalogo = []
    vistos = set()
    coletado_padrao = str(dados.get("coletado_em") or _agora_iso())

    def _adicionar(item):
        eid = item["evidence_id"]
        if eid in vistos:
            return
        vistos.add(eid)
        catalogo.append(item)

    # 1. Documentos locais (trechos RAG)
    docs = dados.get("documentos") or {}
    trechos = docs.get("trechos") if isinstance(docs, dict) else []
    if isinstance(trechos, list):
        for idx, trecho in enumerate(trechos, start=1):
            if not isinstance(trecho, dict):
                continue
            eid = trecho.get("evidence_id") or _id_documento(trecho, idx)
            doc_nome = str(trecho.get("documento") or trecho.get("arquivo") or "documento")
            pagina = trecho.get("pagina") or trecho.get("page")
            secao = trecho.get("secao") or trecho.get("section")
            localizador = f"p.{pagina}" if pagina else (str(secao) if secao else f"trecho {idx}")
            _adicionar({
                "evidence_id": eid,
                "tipo": "documento",
                "fonte": doc_nome,
                "titulo": doc_nome,
                "localizador": localizador,
                "trecho": _limpar_texto(trecho.get("texto")),
                "coletado_em": str(trecho.get("coletado_em") or coletado_padrao),
            })

    # 2. Fontes externas e nacionais
    mapa_fontes = [
        ("sgb", "SGB", "SGB / RIGeo"),
        ("ana", "ANA", "ANA / HidroWeb"),
        ("web", "WEB", "Web"),
        ("openalex", "OAX", "OpenAlex"),
        ("usgs", "USGS", "USGS"),
        ("intl_geo", "INTL", "Serviços Geológicos Internacionais"),
        ("geosgb", "GEOSGB", "SGB / GeoSGB"),
        ("anm", "ANM", "ANM / SIGMINE"),
        ("macrostrat", "MACRO", "Macrostrat"),
        ("siagas", "SIAGAS", "SIAGAS / RIMAS"),
        ("geossit", "GEOSSIT", "INDE / GEOSSIT"),
    ]

    for chave, prefixo, rotulo in mapa_fontes:
        bloco = dados.get(chave)
        itens = _extrair_itens(bloco)
        coletado = str((bloco or {}).get("coletado_em") or coletado_padrao) if isinstance(bloco, dict) else coletado_padrao
        for idx, reg in enumerate(itens, start=1):
            if not isinstance(reg, dict):
                continue
            eid = f"E-{prefixo}-{idx}"
            titulo = str(
                reg.get("titulo")
                or reg.get("nome")
                or reg.get("title")
                or reg.get("estacao")
                or reg.get("substancia")
                or reg.get("codigo")
                or f"{rotulo} #{idx}"
            )
            localizador = str(
                reg.get("url")
                or reg.get("uri")
                or reg.get("codigo")
                or reg.get("municipio")
                or reg.get("uf")
                or f"reg {idx}"
            )
            trecho = _limpar_texto(
                reg.get("resumo")
                or reg.get("descricao")
                or reg.get("abstract")
                or reg.get("trecho")
                or reg.get("texto")
                or ""
            )
            _adicionar({
                "evidence_id": eid,
                "tipo": "api" if chave != "web" else "web",
                "fonte": rotulo,
                "titulo": _limpar_texto(titulo, 160),
                "localizador": _limpar_texto(localizador, 160),
                "trecho": trecho,
                "coletado_em": coletado,
            })

    return catalogo
