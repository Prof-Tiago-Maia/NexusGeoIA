"""Verificação de implicação (NLI) entre afirmação e evidência (F4).

O verificador determinístico (:mod:`core.content_verifier`) cobre números,
escalas, códigos CIM, códigos longos e topônimos. Este módulo cobre o que
sobra: a afirmação **qualitativa** que a evidência sustenta, contradiz ou
não cobre — o mesmo alvo do MiniCheck, resolvido no LLM local porque
``torch``/``transformers`` não fazem parte do ambiente (Python 3.14) e o
projeto já conversa com o Ollama.

Regras de segurança:

- só audita afirmação ``OBSERVED`` com ``evidence_id`` presente no catálogo;
- limita quantas afirmações audita por resposta (``NEXUSGEO_NLI_MAX``);
- resposta fora do contrato vira ``INCERTO`` e nunca vira divergência;
- falha de infraestrutura vira ``INDISPONIVEL`` e o veredito anterior fica
  como está (nada de HOLD por indisponibilidade);
- cache por (modelo, afirmação, evidência) evita repetir a mesma chamada.

Desligar: ``NEXUSGEO_NLI=0``. Em teste (``PYTEST_CURRENT_TEST`` ou
``NEXUSGEO_TEST_MODE=1``) o módulo se declara indisponível por padrão.
"""

import hashlib
import json
import os
import re
import threading
from collections import OrderedDict

from config import OLLAMA_HOST, OLLAMA_KEEP_ALIVE_AUXILIAR, OLLAMA_NUM_CTX_CURTO

VEREDITO_SIM = "SIM"
VEREDITO_NAO = "NAO"
VEREDITO_INCERTO = "INCERTO"
VEREDITO_INDISPONIVEL = "INDISPONIVEL"

VEREDITOS = (VEREDITO_SIM, VEREDITO_NAO, VEREDITO_INCERTO)

LIMITE_AFIRMACAO_CARACTERES = 400
LIMITE_EVIDENCIA_CARACTERES = 1200
MAXIMO_EVIDENCIAS = 3
MAXIMO_CACHE = 512

_CACHE = OrderedDict()
_LOCK = threading.Lock()

_RE_MARCADOR = re.compile(r"\[\s*(E-[A-Za-z0-9][A-Za-z0-9._-]*)\s*\]")

_CAMPOS_TEXTO = (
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
)


def nli_ativo():
    """Indica se a verificação NLI está ligada (default ligada)."""

    valor = str(os.environ.get("NEXUSGEO_NLI", "1")).strip().lower()

    return valor not in {"0", "false", "nao", "não", "no", "off"}


def _limite_afirmacoes():
    """Quantas afirmações auditar por resposta (default 3)."""

    bruto = os.environ.get("NEXUSGEO_NLI_MAX", "3")

    try:
        valor = int(bruto)
    except (TypeError, ValueError):
        valor = 3

    return min(20, max(1, valor))


def _timeout_s():
    """Timeout de cada chamada ao modelo (default 20 s)."""

    bruto = os.environ.get("NEXUSGEO_NLI_TIMEOUT_S", "20")

    try:
        valor = float(bruto)
    except (TypeError, ValueError):
        valor = 20.0

    return max(5.0, valor)


def _em_modo_teste():
    """Indica execução sob pytest (a suíte não conversa com o Ollama)."""

    if os.environ.get("PYTEST_CURRENT_TEST"):
        return True

    valor = str(os.environ.get("NEXUSGEO_TEST_MODE", "")).strip().lower()

    return valor in {"1", "true", "sim", "yes", "on"}


def _modelo():
    """Modelo usado na checagem (o mesmo padrão do sistema)."""

    try:
        from services import llm_service

        escolhido = llm_service.modelo_padrao_do_sistema(consultar_ollama=False)

        if escolhido:
            return escolhido
    except Exception:  # noqa: BLE001 - sem catálogo, cai no nome do config
        pass

    from config import OLLAMA_MODEL

    return OLLAMA_MODEL


def _texto_do_item(item):
    """Concatena os campos textuais relevantes de um item do catálogo."""

    if not isinstance(item, dict):
        return ""

    partes = [
        str(item[chave])
        for chave in _CAMPOS_TEXTO
        if item.get(chave)
    ]

    return " ".join(partes).strip()


def _limpar_afirmacao(texto):
    """Remove marcadores [E-...] e normaliza espaços da afirmação."""

    sem_marcador = _RE_MARCADOR.sub(" ", str(texto or ""))

    return " ".join(sem_marcador.split())


def _conteudo_da_resposta(resposta):
    """Extrai message.content de dict ou objeto do cliente Ollama."""

    if isinstance(resposta, dict):
        mensagem = resposta.get("message") or {}
    else:
        mensagem = getattr(resposta, "message", None) or {}

    if isinstance(mensagem, dict):
        return str(mensagem.get("content") or "")

    return str(getattr(mensagem, "content", "") or "")


def _chat(mensagens, modelo, timeout):
    """Chamada crua ao Ollama (ponto de injeção em teste)."""

    from ollama import Client

    cliente = Client(host=OLLAMA_HOST, timeout=timeout)
    argumentos = {
        "model": modelo,
        "messages": mensagens,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_ctx": OLLAMA_NUM_CTX_CURTO,
            "num_predict": 96,
        },
    }

    # ``think=False`` é obrigatório no qwen3:4b — sem ele o raciocínio consome
    # o ``num_predict`` e ``message.content`` volta vazio.
    for extra in ({"think": False, "keep_alive": OLLAMA_KEEP_ALIVE_AUXILIAR}, {"think": False}, {}):
        try:
            resposta = cliente.chat(**argumentos, **extra)
            break
        except TypeError:
            continue
    else:
        raise RuntimeError("cliente Ollama sem assinatura de chat suportada")


    return _conteudo_da_resposta(resposta)


def _prompt(afirmacao, evidencias):
    """Mensagens do verificador: contrato JSON curto e inequívoco."""

    sistema = (
        "Você audita a relação entre uma AFIRMAÇÃO e a EVIDÊNCIA que a "
        "sustenta. Responda apenas JSON válido."
    )
    bloco_evidencia = "\n\n".join(
        f"[{indice + 1}] {texto}" for indice, texto in enumerate(evidencias)
    )
    usuario = (
        "Classifique a AFIRMAÇÃO em relação à EVIDÊNCIA abaixo.\n"
        'Formato obrigatório: {"veredito": "SIM|NAO|INCERTO", '
        '"motivo": "até 140 caracteres"}.\n'
        "Critérios:\n"
        "- SIM: a evidência sustenta a afirmação (detalhes a mais não invalidam).\n"
        "- NAO: a evidência AFIRMA O CONTRÁRIO do que a afirmação diz.\n"
        "- INCERTO: a evidência NÃO MENCIONA o assunto ou é insuficiente. "
        "Ausência de informação não é contradição.\n"
        "Exemplos (evidência: \"A rocha é granito com veios de quartzo.\"):\n"
        "- \"A rocha é granito.\" -> SIM\n"
        "- \"A rocha é basalto.\" -> NAO\n"
        "- \"A rocha tem 300 m de espessura.\" -> INCERTO\n"
        "- \"A rocha tem veios de quartzo.\" -> SIM\n"
        "- Não use conhecimento externo à evidência.\n"
        "- Escreva o motivo no mesmo idioma da afirmação.\n\n"
        f"AFIRMAÇÃO:\n{afirmacao}\n\n"
        f"EVIDÊNCIA:\n{bloco_evidencia}"
    )

    return [
        {"role": "system", "content": sistema},
        {"role": "user", "content": usuario},
    ]


def _normalizar_veredito(valor):
    """Mapeia respostas livres (SIM/YES/SUPPORTED...) nos três vereditos."""

    texto = " ".join(str(valor or "").upper().split())

    if not texto:
        return None

    if texto in {"SIM", "S", "YES", "SUPORTADO", "SUPPORTED", "ENTAILED", "TRUE"}:
        return VEREDITO_SIM

    if texto in {
        "NAO",
        "NÃO",
        "N",
        "NO",
        "CONTRADIZ",
        "CONTRADICTED",
        "REFUTED",
        "FALSE",
    }:
        return VEREDITO_NAO

    if texto in {"INCERTO", "NEUTRO", "UNKNOWN", "UNCERTAIN", "NEUTRAL"}:
        return VEREDITO_INCERTO

    return None


def _interpretar(bruto):
    """Converte a saída do modelo em (veredito, motivo) sem confiar nela."""

    texto = str(bruto or "").strip()

    if not texto:
        return VEREDITO_INCERTO, ""

    candidato = texto

    if candidato.startswith("```"):
        candidato = candidato.strip("`")

    try:
        dados = json.loads(candidato)
    except (TypeError, ValueError):
        dados = None

    if isinstance(dados, dict):
        veredito = _normalizar_veredito(
            dados.get("veredito") or dados.get("verdict") or dados.get("label")
        )
        motivo = " ".join(
            str(dados.get("motivo") or dados.get("reason") or "").split()
        )[:200]

        if veredito:
            return veredito, motivo

    # Plano B: procura o veredito no começo do texto livre.
    inicial = " ".join(texto.split())[:60].upper()

    for chave in ("NAO", "NÃO", "NO", "CONTRADIZ", "SIM", "YES", "SUPORTADO"):
        if inicial.startswith(chave):
            return _normalizar_veredito(chave) or VEREDITO_INCERTO, texto[:200]

    if "INCERTO" in inicial or "UNKNOWN" in inicial:
        return VEREDITO_INCERTO, texto[:200]

    return VEREDITO_INCERTO, texto[:200]


def _chave_cache(modelo, afirmacao, evidencias):
    """Chave estável da checagem."""

    bruto = "\x1f".join([modelo, afirmacao, *evidencias])

    return hashlib.sha256(bruto.encode("utf-8", errors="ignore")).hexdigest()


def verificar_implicacao(afirmacao, itens, *, modelo=None, timeout=None):
    """Classifica uma afirmação contra as evidências vinculadas.

    Devolve ``{"veredito", "motivo", "modelo"}``; falha de infraestrutura
    devolve ``INDISPONIVEL`` sem levantar exceção.
    """

    texto = _limpar_afirmacao(afirmacao)[:LIMITE_AFIRMACAO_CARACTERES]

    evidencias = [
        _texto_do_item(item)[:LIMITE_EVIDENCIA_CARACTERES]
        for item in (itens or ())
        if isinstance(item, dict)
    ]
    evidencias = [texto_ev for texto_ev in evidencias if texto_ev][:MAXIMO_EVIDENCIAS]

    if not texto or not evidencias:
        return {
            "veredito": VEREDITO_INDISPONIVEL,
            "motivo": "",
            "modelo": modelo or _modelo(),
        }

    modelo_escolhido = modelo or _modelo()
    chave = _chave_cache(modelo_escolhido, texto, evidencias)

    with _LOCK:
        guardado = _CACHE.get(chave)

    if guardado is not None:
        _CACHE.move_to_end(chave)
        return dict(guardado)

    try:
        bruto = _chat(
            _prompt(texto, evidencias),
            modelo_escolhido,
            _timeout_s() if timeout is None else max(5.0, float(timeout)),
        )
    except Exception:  # noqa: BLE001 - indisponível não invalida o veredito
        return {
            "veredito": VEREDITO_INDISPONIVEL,
            "motivo": "",
            "modelo": modelo_escolhido,
        }

    veredito, motivo = _interpretar(bruto)
    resultado = {
        "veredito": veredito,
        "motivo": motivo,
        "modelo": modelo_escolhido,
    }

    with _LOCK:
        if len(_CACHE) >= MAXIMO_CACHE:
            _CACHE.popitem(last=False)

        _CACHE[chave] = dict(resultado)

    return resultado


def verificar_implicacoes(afirmacoes, catalogo_evidencias, *, limite=None):
    """Audita as afirmações OBSERVED com evidência e devolve as contradições.

    ``divergencias`` usa o mesmo formato do verificador determinístico
    (``evidence_id``, ``tipo``, ``valor``) para o pipeline tratar as duas
    verificações do mesmo jeito.
    """

    if not nli_ativo() or _em_modo_teste():
        return {
            "checados": 0,
            "divergencias": [],
            "indisponivel": True,
            "motivo": "desligado" if not nli_ativo() else "modo de teste",
        }

    por_id = {
        str(item.get("evidence_id") or "").strip(): item
        for item in (catalogo_evidencias or ())
        if isinstance(item, dict) and item.get("evidence_id")
    }
    limite_efetivo = _limite_afirmacoes() if limite is None else max(1, int(limite))
    checados = 0
    indisponivel = 0
    divergencias = []

    for afirmacao in afirmacoes or ():
        if checados >= limite_efetivo:
            break

        texto = (
            afirmacao.texto
            if hasattr(afirmacao, "texto")
            else str((afirmacao or {}).get("texto") or "")
        )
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

        if not _limpar_afirmacao(texto):
            continue

        resultado = verificar_implicacao(texto, [por_id[eid]])
        checados += 1

        if resultado["veredito"] == VEREDITO_INDISPONIVEL:
            indisponivel += 1
            continue

        if resultado["veredito"] == VEREDITO_NAO:
            divergencias.append({
                "evidence_id": eid,
                "tipo": "semantica",
                "valor": resultado["motivo"] or texto[:160],
            })

    return {
        "checados": checados,
        "divergencias": divergencias,
        "indisponivel": checados > 0 and indisponivel == checados,
        "motivo": "" if checados else "sem afirmações elegíveis",
    }


def limpar_cache():
    """Esvazia o cache (usado pelos testes)."""

    with _LOCK:
        _CACHE.clear()
