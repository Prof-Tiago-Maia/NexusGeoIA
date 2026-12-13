"""Verificador determinístico de conteúdo contra evidências (F4).

Compara afirmações `OBSERVED` com o registro correspondente do catálogo de
evidências verificando números com unidades, escalas, códigos CIM e códigos
técnicos/processos. Não depende de LLM nem de rede.

Duas regras evitam falso positivo (rebaixar PASS legítimo para HOLD):

1. separador de milhar não é decodificado como decimal: `1.250 m` e
   `1250 m` são equivalentes (variantes comparadas contra o texto normal);
2. uma frase que cita vários `[E-...]` é verificada contra **todos** os ids
   citados, não apenas contra o primeiro — o número pode vir da segunda fonte.
"""

from __future__ import annotations

import re
import unicodedata


_RE_MEDIDA = re.compile(
    r"\b(\d+(?:[.,]\d+)?)\s*(m|cm|mm|km|ha|ppm|ppb|%|mg/l|g/t|mt)\b",
    re.IGNORECASE,
)
_RE_ESCALA = re.compile(r"\b1:\d{1,3}(?:[.,]\d{3})+\b")
_RE_CIM = re.compile(
    r"\b[NS][A-Z][.-]\d{2}(?:-[VXYZ]-[A-D](?:-(?:I{1,3}|IV|VI?)(?:-[1-4](?:-(?:NE|NO|SE|SO))?)?)?)?\b",
    re.IGNORECASE,
)
_RE_PROCESSO_OU_CODIGO = re.compile(
    r"\b(?:\d{5,}(?:[./-]\d+)+|\d{6,})\b"
)
# Ponto usado como separador de milhar: seguido por exatamente três dígitos e
# depois um não dígito (ou o fim). "12.5" e "1.250,5" não são afetados.
_RE_MILHAR = re.compile(r"(?<=\d)\.(?=\d{3}(?=\D|$))")
_RE_MARCADOR = re.compile(r"\[([Ee]-[A-Za-z0-9_-]+)\]")

# Topônimos no formato que os conectores publicam: "Iranduba/AM" e
# "município de Iranduba". A UF é sempre 2 letras ("SGB/RIGeo" não casa).
_RE_LOCAL_UF = re.compile(
    r"\b([A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ÿ'’.-]*"
    r"(?:\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ÿ'’.-]*){0,3})\s*/\s*([A-Z]{2})\b"
)
_RE_MUNICIPIO = re.compile(
    r"(?i:munic[ií]pio|cidade|distrito|localidade|vila)\s+de\s+"
    r"([A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ÿ'’.-]*"
    r"(?:\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ÿ'’.-]*){0,3})"
)

# Rótulos de tabela que parecem topônimo depois de "município de", mas não
# são: sem esta lista, um cabeçalho "Município de Origem" viraria divergência.
LOCALIDADES_IGNORADAS = frozenset({
    "origem",
    "interesse",
    "referencia",
    "apoio",
    "pesquisa",
    "estudo",
    "analise",
    "cadastro",
    "controle",
    "localizacao",
    "sede",
})


def _normalizar(texto):
    """Minúsculas sem acento e espaços colapsados."""

    decomposto = unicodedata.normalize("NFD", str(texto or ""))
    sem_acento = "".join(
        ch for ch in decomposto if unicodedata.category(ch) != "Mn"
    )
    return " ".join(sem_acento.lower().split())


def _normalizar_numero_unidade(valor, unidade):
    """Normaliza separador decimal para comparação justa (12,5 m == 12.5 m)."""

    num = str(valor).replace(",", ".")
    return f"{num} {unidade.lower()}"


def _variantes(valor):
    """Formas equivalentes de um valor: original e sem separador de milhar."""

    texto = str(valor)
    variantes = {texto}
    sem_milhar = _RE_MILHAR.sub("", texto)

    if sem_milhar != texto:
        variantes.add(sem_milhar)

    return variantes


def extrair_entidades_verificaveis(texto):
    """Extrai medidas com unidade, escalas, códigos CIM e códigos longos."""

    bruto = str(texto or "")
    medidas = {
        _normalizar_numero_unidade(m.group(1), m.group(2))
        for m in _RE_MEDIDA.finditer(bruto)
    }
    escalas = {m.group(0).replace(",", ".") for m in _RE_ESCALA.finditer(bruto)}
    cims = {
        re.sub(r"^([NS][A-Z])-", r"\1.", m.group(0).upper())
        for m in _RE_CIM.finditer(bruto)
    }
    codigos = {m.group(0) for m in _RE_PROCESSO_OU_CODIGO.finditer(bruto)}
    return {
        "medidas": sorted(medidas),
        "escalas": sorted(escalas),
        "cims": sorted(cims),
        "codigos": sorted(codigos),
    }


def extrair_toponimos(texto):
    """Devolve pares (local, UF) e localidades citadas, normalizados.

    Só reconhece as formas que os conectores publicam — "Cidade/UF" e
    "município de Cidade" —, porque topônimo livre exigiria gazetteer e
    produziria falso positivo em texto técnico.
    """

    bruto = str(texto or "")
    pares = {}
    localidades = set()

    for achado in _RE_LOCAL_UF.finditer(bruto):
        nome = _normalizar(achado.group(1)).strip(" .-'’")
        uf = achado.group(2).upper()

        if not nome or nome in LOCALIDADES_IGNORADAS:
            continue

        pares.setdefault(nome, set()).add(uf)

    for achado in _RE_MUNICIPIO.finditer(bruto):
        nome = _normalizar(achado.group(1)).strip(" .-'’")

        if not nome or nome in LOCALIDADES_IGNORADAS:
            continue

        localidades.add(nome)

    return {"pares": pares, "localidades": localidades}


def _divergencias_toponimos(texto_afirmacao, texto_evidencia):
    """Compara topônimos da afirmação com os da evidência.

    Um par com a mesma cidade e UF diferente é divergência: é o erro mais
    comum ("Iranduba/AM" virando "Iranduba/PA").
    """

    af = extrair_toponimos(texto_afirmacao)
    ev = extrair_toponimos(texto_evidencia)
    normalizado_ev = _normalizar(texto_evidencia)
    divergencias = []

    for nome, ufs in sorted(af["pares"].items()):
        if nome in ev["pares"]:
            if not (ufs & ev["pares"][nome]):
                divergencias.append({
                    "tipo": "toponimo",
                    "valor": nome + "/" + sorted(ufs)[0],
                })
            continue

        if nome not in normalizado_ev:
            divergencias.append({
                "tipo": "toponimo",
                "valor": nome + "/" + sorted(ufs)[0],
            })

    for nome in sorted(af["localidades"]):
        if nome in ev["localidades"] or nome in normalizado_ev:
            continue

        divergencias.append({"tipo": "toponimo", "valor": nome})

    return divergencias


def _texto_do_item_catalogo(item):
    """Concatena os campos textuais relevantes de um item do catálogo."""

    if not isinstance(item, dict):
        return ""

    partes = []
    for chave in (
        "titulo",
        "resumo",
        "trecho",
        "texto",
        "detalhe",
        "legenda",
        "autores",
        "ano",
        "fonte",
        "identificador",
        "processo",
        "codigo",
        "localizador",
    ):
        valor = item.get(chave)
        if valor:
            partes.append(str(valor))
    return " ".join(partes)


def _textos_de_evidencia(itens):
    """Texto normalizado das evidências e a variante sem milhar."""

    bruto = " ".join(
        _texto_do_item_catalogo(item)
        for item in (itens or ())
        if isinstance(item, dict)
    )
    normalizado = _normalizar(bruto).replace(",", ".")

    return (normalizado, _RE_MILHAR.sub("", normalizado))


def _divergente(valor, entidades_ev, textos_ev):
    """True quando nenhuma variante do valor aparece na evidência."""

    variantes = _variantes(valor)

    if variantes & {str(item) for item in entidades_ev}:
        return False

    for variante in variantes:
        for texto in textos_ev:
            if variante in texto:
                return False

    return True


def _ids_citados(afirmacao, eid):
    """Ids de evidência citados pela afirmação (marcadores + vínculo)."""

    texto = (
        afirmacao.texto
        if hasattr(afirmacao, "texto")
        else str((afirmacao or {}).get("texto") or "")
    )
    ids = []

    for bruto in _RE_MARCADOR.findall(texto):
        norm = f"E-{bruto[2:]}" if bruto[:2].lower() == "e-" else bruto

        if norm not in ids:
            ids.append(norm)

    if eid and eid not in ids:
        ids.append(eid)

    return ids


def verificar_afirmacao_contra_evidencia(
    afirmacao,
    item_catalogo=None,
    *,
    itens_catalogo=None,
):
    """Verifica se entidades numéricas/códigos da afirmação existem na evidência.

    `itens_catalogo` aceita todas as evidências citadas pela afirmação; a
    checagem usa a união delas para não acusar divergência quando o dado veio
    da segunda citação.
    """

    if itens_catalogo is not None:
        itens = [item for item in itens_catalogo if isinstance(item, dict)]
    elif isinstance(item_catalogo, list):
        itens = [item for item in item_catalogo if isinstance(item, dict)]
    elif item_catalogo:
        itens = [item_catalogo]
    else:
        itens = []

    texto_af = (
        afirmacao.texto
        if hasattr(afirmacao, "texto")
        else str((afirmacao or {}).get("texto") or "")
    )
    eid = (
        afirmacao.evidence_id
        if hasattr(afirmacao, "evidence_id")
        else (afirmacao or {}).get("evidence_id")
    )

    textos_ev = _textos_de_evidencia(itens)

    if not texto_af or not any(textos_ev):
        return []

    ent_af = extrair_entidades_verificaveis(texto_af)
    ent_ev = extrair_entidades_verificaveis(" ".join(textos_ev))
    divergencias = []

    for med in ent_af["medidas"]:
        if _divergente(med, ent_ev["medidas"], textos_ev):
            divergencias.append({
                "evidence_id": eid,
                "tipo": "medida",
                "valor": med,
            })

    for esc in ent_af["escalas"]:
        if _divergente(esc, ent_ev["escalas"], textos_ev):
            divergencias.append({
                "evidence_id": eid,
                "tipo": "escala",
                "valor": esc,
            })

    for cim in ent_af["cims"]:
        variantes = {cim, cim.lower()}

        if not any(
            variante in texto
            for variante in variantes
            for texto in textos_ev
        ) and not (variantes & {str(item) for item in ent_ev["cims"]}):
            divergencias.append({
                "evidence_id": eid,
                "tipo": "cim",
                "valor": cim,
            })

    for cod in ent_af["codigos"]:
        if _divergente(cod, ent_ev["codigos"], textos_ev):
            divergencias.append({
                "evidence_id": eid,
                "tipo": "codigo",
                "valor": cod,
            })

    texto_ev_bruto = " ".join(
        _texto_do_item_catalogo(item) for item in itens
    )

    for divergencia in _divergencias_toponimos(texto_af, texto_ev_bruto):
        divergencia["evidence_id"] = eid
        divergencias.append(divergencia)

    return divergencias


def verificar_conteudo_deterministico(afirmacoes, catalogo_evidencias):
    """Executa a verificação determinística nas afirmações OBSERVED."""

    por_id = {
        str(item.get("evidence_id") or "").strip(): item
        for item in (catalogo_evidencias or ())
        if isinstance(item, dict) and item.get("evidence_id")
    }

    divergencias = []
    verificados = 0

    for afirmacao in afirmacoes or ():
        classificacao = (
            afirmacao.classificacao
            if hasattr(afirmacao, "classificacao")
            else str((afirmacao or {}).get("classificacao") or "")
        )
        eid = (
            afirmacao.evidence_id
            if hasattr(afirmacao, "evidence_id")
            else (afirmacao or {}).get("evidence_id")
        )

        if classificacao != "OBSERVED" or not eid or eid not in por_id:
            continue

        itens = [
            por_id[ident]
            for ident in _ids_citados(afirmacao, eid)
            if ident in por_id
        ]

        if not itens:
            continue

        verificados += 1
        divergencias.extend(
            verificar_afirmacao_contra_evidencia(
                afirmacao,
                itens_catalogo=itens,
            )
        )

    return {
        "conforme": len(divergencias) == 0,
        "verificados": verificados,
        "divergencias": divergencias,
    }
