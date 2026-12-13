"""Verificador determinístico de conteúdo contra evidências (F4).

Compara afirmações ``OBSERVED`` com o registro correspondente do catálogo
de evidências verificando números com unidades, códigos CIM e códigos
técnicos/processos. Não depende de LLM nem de rede.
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
        "autores",
        "ano",
        "fonte",
        "identificador",
        "processo",
        "codigo",
    ):
        valor = item.get(chave)
        if valor:
            partes.append(str(valor))
    return " ".join(partes)


def verificar_afirmacao_contra_evidencia(afirmacao, item_catalogo):
    """Verifica se entidades numéricas/códigos da afirmação existem na evidência."""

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
    texto_ev = _texto_do_item_catalogo(item_catalogo)

    if not texto_af or not texto_ev:
        return []

    ent_af = extrair_entidades_verificaveis(texto_af)
    ent_ev = extrair_entidades_verificaveis(texto_ev)
    ev_norm = _normalizar(texto_ev).replace(",", ".")

    divergencias = []

    for med in ent_af["medidas"]:
        if med not in ent_ev["medidas"] and med not in ev_norm:
            divergencias.append({
                "evidence_id": eid,
                "tipo": "medida",
                "valor": med,
            })

    for esc in ent_af["escalas"]:
        if esc not in ent_ev["escalas"] and esc not in ev_norm:
            divergencias.append({
                "evidence_id": eid,
                "tipo": "escala",
                "valor": esc,
            })

    for cim in ent_af["cims"]:
        if cim not in ent_ev["cims"] and cim.lower() not in ev_norm:
            divergencias.append({
                "evidence_id": eid,
                "tipo": "cim",
                "valor": cim,
            })

    for cod in ent_af["codigos"]:
        if cod not in ent_ev["codigos"] and cod not in ev_norm:
            divergencias.append({
                "evidence_id": eid,
                "tipo": "codigo",
                "valor": cod,
            })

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

        verificados += 1
        divergencias.extend(
            verificar_afirmacao_contra_evidencia(afirmacao, por_id[eid])
        )

    return {
        "conforme": len(divergencias) == 0,
        "verificados": verificados,
        "divergencias": divergencias,
    }
