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
            item = {
                "evidence_id": eid,
                "tipo": "documento",
                "fonte": doc_nome,
                "titulo": doc_nome,
                "localizador": localizador,
                "trecho": _limpar_texto(trecho.get("texto")),
                "coletado_em": str(trecho.get("coletado_em") or coletado_padrao),
            }

            # O SHA-256 identifica a versão do arquivo que gerou o trecho;
            # sem ele a citação não é auditável contra o documento original.
            hash_doc = str(trecho.get("sha256") or "").strip()

            if hash_doc:
                item["hash"] = hash_doc

            _adicionar(item)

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


LIMITE_TOKENS_CATALOGO_PADRAO = 8000

CARACTERES_POR_TOKEN = 4


def _origem_do_item(item):
    """Agrupa o item pela sigla da fonte no ``evidence_id`` (E-SGB-1 → SGB)."""

    partes = str(item.get("evidence_id") or "").split("-")

    return partes[1] if len(partes) > 1 else "OUTROS"


def empacotar_catalogo(catalogo, limite_tokens=None, custo=None):
    """Seleciona itens por rodízio de fontes até o orçamento de tokens.

    O rodízio evita que uma fonte grande consuma todo o orçamento e
    deixe as demais de fora. Devolve ``(selecionados, cortados)`` na
    ordem original do catálogo; o catálogo completo continua sendo o
    usado pela governança, porque o corte vale só para o texto que vai
    ao modelo.
    """

    itens = [item for item in (catalogo or []) if isinstance(item, dict)]

    if not itens:
        return [], 0

    seletor = custo or (lambda item: len(str(item)))

    try:
        limite = int(
            LIMITE_TOKENS_CATALOGO_PADRAO if limite_tokens is None
            else limite_tokens
        )
    except (TypeError, ValueError):
        limite = LIMITE_TOKENS_CATALOGO_PADRAO

    if limite <= 0:
        return [], len(itens)

    orcamento_caracteres = limite * CARACTERES_POR_TOKEN

    grupos = {}
    ordem = []

    for item in itens:
        origem = _origem_do_item(item)

        if origem not in grupos:
            grupos[origem] = []
            ordem.append(origem)

        grupos[origem].append(item)

    indices = {origem: 0 for origem in ordem}
    selecionados = []
    usados = 0
    cortados = 0
    restantes = len(itens)

    while restantes:
        avancou = False

        for origem in ordem:
            indice = indices[origem]

            if indice >= len(grupos[origem]):
                continue

            item = grupos[origem][indice]
            indices[origem] = indice + 1
            restantes -= 1
            avancou = True

            tamanho = int(seletor(item))

            if usados + tamanho <= orcamento_caracteres:
                selecionados.append(item)
                usados += tamanho
            else:
                cortados += 1

        if not avancou:
            break

    if not cortados:
        return itens, 0

    escolhidos = {id(item) for item in selecionados}

    return [item for item in itens if id(item) in escolhidos], cortados
