"""Otimizações de geração da Etapa 5 (§8 do plano).

Reúne cache de síntese em memória, orçamento adaptativo de saída e o
modelo opcional de triagem. Módulo isolado para manter o serviço de LLM
enxuto e testável sem Ollama, rede ou banco real.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from collections import OrderedDict

from config import OLLAMA_NUM_PREDICT

_CACHE_SINTESE = OrderedDict()

_PADROES_PERGUNTA_AMPLA = (
    r"\bresum",
    r"\bpanorama",
    r"\bcompare\b",
    r"\bcomparar\b",
    r"\bcomparacao\b",
    r"\bcomparação\b",
    r"\bliste\b",
    r"\blistar\b",
    r"\btabela\b",
    r"\brelatorio\b",
    r"\brelatório\b",
    r"\bparecer\b",
    r"\bdiscuta\b",
    r"\banalise\b",
    r"\banálise\b",
    r"\bdetalh",
    r"\bpasso a passo\b",
    r"\bsummary\b",
    r"\breport\b",
    r"\btable\b",
    r"\blist\b",
    r"\boverview\b",
)

_PREFIXOS_ERRO = (
    "Erro ao consultar",
    "Falha na comunicação com o Ollama",
    "Não foi possível conectar ao Ollama",
    "A resposta final não foi produzida",
    "O modelo não devolveu texto de resposta",
)


def cache_sintese_ativa():
    """Cache em memória da síntese; desligado automaticamente sob pytest.

    Pode ser desligado em produção com NEXUSGEO_CACHE_SINTESE=0.
    """

    if os.getenv("PYTEST_CURRENT_TEST") and os.getenv(
        "NEXUSGEO_TESTAR_CACHE_SINTESE"
    ) != "1":
        return False

    valor = os.getenv("NEXUSGEO_CACHE_SINTESE", "1").strip().lower()
    return valor not in {"0", "false", "nao", "não", "no", "off"}


def _limite_cache_sintese():
    try:
        return max(1, int(os.getenv("NEXUSGEO_CACHE_SINTESE_MAX", "64")))
    except (TypeError, ValueError):
        return 64


def _ttl_cache_sintese():
    try:
        return max(1.0, float(os.getenv("NEXUSGEO_CACHE_SINTESE_TTL_S", "1800")))
    except (TypeError, ValueError):
        return 1800.0


def limpar_cache_sintese():
    """Esvazia o cache em memória (útil em testes e ao trocar de prompt)."""

    _CACHE_SINTESE.clear()


def _chave_cache_sintese(argumentos):
    bruto = json.dumps(
        argumentos,
        ensure_ascii=False,
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()


def _obter_cache_sintese(chave):
    item = _CACHE_SINTESE.get(chave)

    if not item:
        return None

    registrado_em, texto = item

    if time.monotonic() - registrado_em > _ttl_cache_sintese():
        _CACHE_SINTESE.pop(chave, None)
        return None

    _CACHE_SINTESE.move_to_end(chave)
    return texto


def _resposta_cacheavel(texto):
    if not isinstance(texto, str):
        return False

    limpo = texto.strip()

    if not limpo:
        return False

    return not limpo.startswith(_PREFIXOS_ERRO)


def _guardar_cache_sintese_se_valido(chave, texto):
    if not chave or not _resposta_cacheavel(texto):
        return

    _CACHE_SINTESE[chave] = (time.monotonic(), texto)
    _CACHE_SINTESE.move_to_end(chave)
    limite = _limite_cache_sintese()

    while len(_CACHE_SINTESE) > limite:
        _CACHE_SINTESE.popitem(last=False)


def orcamento_adaptativo_ativo():
    valor = os.getenv("NEXUSGEO_ORCAMENTO_ADAPTATIVO", "1").strip().lower()
    return valor not in {"0", "false", "nao", "não", "no", "off"}


def _num_predict_factual():
    try:
        valor = int(os.getenv("NEXUSGEO_NUM_PREDICT_CURTO", "1536"))
    except (TypeError, ValueError):
        valor = 1536

    return max(256, min(OLLAMA_NUM_PREDICT, valor))


def _contar_itens_catalogo(dados):
    if not isinstance(dados, dict):
        return 0

    try:
        from core.evidence_catalog import montar_catalogo

        return len(montar_catalogo(dados))
    except Exception:  # noqa: BLE001 - orçamento cai no valor padrão
        return 0


def _pergunta_amplia_ou_longa(pergunta):
    texto = " ".join(str(pergunta or "").lower().split())

    if not texto:
        return True

    if len(texto) > 180 or "\n" in str(pergunta or ""):
        return True

    return any(re.search(padrao, texto) for padrao in _PADROES_PERGUNTA_AMPLA)


def orcamento_saida(pergunta, dados=None):
    """Escolhe num_predict pelo tipo de resposta.

    Respostas factuais curtas sem evidências usam um teto menor; sínteses
    com dados, perguntas amplas ou textos longos mantêm o teto padrão
    (4096) para não repetir o truncamento observado com 2048.
    """

    base = OLLAMA_NUM_PREDICT

    if not orcamento_adaptativo_ativo():
        return base

    if _pergunta_amplia_ou_longa(pergunta):
        return base

    if _contar_itens_catalogo(dados) > 0:
        return base

    return min(base, _num_predict_factual())
