"""Reranker ONNX opcional para o RAG (HF-2, F4).

Etapa experimental desligada por padrão. Quando `NEXUSGEO_RERANKER=1`, os
candidatos do topo do RRF podem ser reordenados por um cross-encoder em ONNX
Runtime (GeoReranker), sempre com fallback para a ordem original do RRF.

Decisões de segurança e portabilidade:

- o modelo NÃO é empacotado no bundle; fica em cache de dados do usuário;
- a ativação exige `NEXUSGEO_RERANKER_SHA256` e o hash do arquivo ONNX é
  conferido antes de carregar a sessão;
- nenhuma rede é acessada durante a consulta;
- falha, modelo ausente, tokenizador ausente ou hash divergente devolvem a
  ordem do RRF com motivo registrado;
- o runtime não importa PyTorch nem transformers; tokenizador e ONNX Runtime
  são carregados apenas quando o recurso está ativo.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from config import DATA_DIR

MODELO_PADRAO = "georeranker_onnx"
NOME_ONNX = "model.onnx"
NOME_TOKENIZADOR = "tokenizer.json"
TOP_N_PADRAO = 20
LIMITE_CARACTERES_TEXTO = 2000
MAX_LENGTH_TOKENS = 512

_SESSAO_CACHE = {"chave": None, "sessao": None}
_TOKENIZADOR_CACHE = {"chave": None, "tokenizador": None}


class RerankerError(RuntimeError):
    """Falha controlada do reranker com motivo estável para telemetria."""

    def __init__(self, motivo):
        super().__init__(motivo)
        self.motivo = str(motivo)


def reranker_ativo():
    """Indica se o reranker foi ligado por ambiente (padrão: desligado)."""

    valor = str(os.environ.get("NEXUSGEO_RERANKER", "0")).strip().lower()
    return valor in {"1", "true", "sim", "yes", "on"}


def _diretorio_cache():
    return Path(DATA_DIR) / "cache_modelos" / MODELO_PADRAO


def caminho_modelo():
    """Caminho do ONNX; aceita override por ambiente."""

    valor = str(os.environ.get("NEXUSGEO_RERANKER_MODELO", "")).strip()
    return Path(valor) if valor else _diretorio_cache() / NOME_ONNX


def caminho_tokenizador():
    """Caminho do tokenizer.json; por padrão fica ao lado do ONNX."""

    valor = str(os.environ.get("NEXUSGEO_RERANKER_TOKENIZADOR", "")).strip()
    return Path(valor) if valor else caminho_modelo().with_name(NOME_TOKENIZADOR)


def top_n_padrao():
    try:
        valor = int(os.environ.get("NEXUSGEO_RERANKER_TOP_N", TOP_N_PADRAO))
    except (TypeError, ValueError):
        return TOP_N_PADRAO

    return max(1, min(50, valor))


def _sha256(caminho):
    digest = hashlib.sha256()

    with Path(caminho).open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1 << 20), b""):
            digest.update(bloco)

    return digest.hexdigest()


def _carregar_sessao(caminho):
    caminho = Path(caminho)

    if not caminho.is_file():
        raise RerankerError("modelo_indisponivel")

    esperado = str(os.environ.get("NEXUSGEO_RERANKER_SHA256", "")).strip().lower()

    if not esperado:
        raise RerankerError("hash_nao_configurado")

    chave = (
        str(caminho.resolve()),
        caminho.stat().st_mtime_ns,
        caminho.stat().st_size,
        esperado,
    )
    if _SESSAO_CACHE["chave"] == chave and _SESSAO_CACHE["sessao"] is not None:
        return _SESSAO_CACHE["sessao"]

    try:
        atual = _sha256(caminho)
    except OSError as erro:
        raise RerankerError("modelo_ilegivel") from erro

    if atual != esperado:
        raise RerankerError("hash_divergente")

    try:
        import onnxruntime as ort
    except ImportError as erro:
        raise RerankerError("onnxruntime_indisponivel") from erro

    try:
        sessao = ort.InferenceSession(
            str(caminho),
            providers=["CPUExecutionProvider"],
        )
    except Exception as erro:  # noqa: BLE001 - modelo inválido/ONNX quebrado
        raise RerankerError("modelo_invalido") from erro

    _SESSAO_CACHE["chave"] = chave
    _SESSAO_CACHE["sessao"] = sessao
    return sessao


def _carregar_tokenizador(caminho):
    caminho = Path(caminho)

    if not caminho.is_file():
        raise RerankerError("tokenizador_ausente")

    try:
        from tokenizers import Tokenizer
    except ImportError as erro:
        raise RerankerError("tokenizador_indisponivel") from erro

    chave = (str(caminho.resolve()), caminho.stat().st_mtime_ns, caminho.stat().st_size)
    if (
        _TOKENIZADOR_CACHE["chave"] == chave
        and _TOKENIZADOR_CACHE["tokenizador"] is not None
    ):
        return _TOKENIZADOR_CACHE["tokenizador"]

    try:
        tokenizador = Tokenizer.from_file(str(caminho))
        tokenizador.enable_truncation(max_length=MAX_LENGTH_TOKENS)
        try:
            tokenizador.enable_padding(pad_id=1, pad_token="<pad>")
        except Exception:  # noqa: BLE001 - alguns tokenizers já trazem padding
            pass
    except Exception as erro:  # noqa: BLE001 - arquivo inválido
        raise RerankerError("tokenizador_invalido") from erro

    _TOKENIZADOR_CACHE["chave"] = chave
    _TOKENIZADOR_CACHE["tokenizador"] = tokenizador
    return tokenizador


def _pontuador_onnx(consulta, textos):
    """Pontua pares (consulta, texto) com o cross-encoder ONNX."""

    sessao = _carregar_sessao(caminho_modelo())
    tokenizador = _carregar_tokenizador(caminho_tokenizador())

    try:
        import numpy as np
    except ImportError as erro:  # pragma: no cover - numpy vem com pandas
        raise RerankerError("numpy_indisponivel") from erro

    codificacoes = [
        tokenizador.encode(consulta, str(texto)[:LIMITE_CARACTERES_TEXTO])
        for texto in textos
    ]

    if not codificacoes:
        return []

    largura = max(len(codificacao.ids) for codificacao in codificacoes)
    entrada_ids = np.zeros((len(codificacoes), largura), dtype=np.int64)
    atencao = np.zeros((len(codificacoes), largura), dtype=np.int64)

    for linha, codificacao in enumerate(codificacoes):
        tamanho = len(codificacao.ids)
        entrada_ids[linha, :tamanho] = codificacao.ids
        atencao[linha, :tamanho] = codificacao.attention_mask

    nomes_entrada = {entrada.name for entrada in sessao.get_inputs()}

    if "input_ids" not in nomes_entrada:
        raise RerankerError("modelo_sem_input_ids")

    alimentacao = {"input_ids": entrada_ids}

    if "attention_mask" in nomes_entrada:
        alimentacao["attention_mask"] = atencao

    if "token_type_ids" in nomes_entrada:
        alimentacao["token_type_ids"] = np.zeros_like(entrada_ids)

    try:
        saidas = sessao.run(None, alimentacao)
    except Exception as erro:  # noqa: BLE001 - execução ONNX falhou
        raise RerankerError("falha_inferencia") from erro

    if not saidas:
        raise RerankerError("saida_vazia")

    matriz = np.asarray(saidas[0])

    if matriz.ndim == 1:
        valores = matriz.astype(float).tolist()
    elif matriz.ndim == 2:
        coluna = 1 if matriz.shape[1] >= 2 else 0
        valores = matriz[:, coluna].astype(float).tolist()
    else:
        raise RerankerError("saida_invalida")

    if len(valores) != len(textos):
        raise RerankerError("tamanho_saida_invalido")

    return valores


def reordenar(consulta, candidatos, top_n=None, pontuador=None):
    """Reordena candidatos por pontuação do cross-encoder.

    `candidatos` é uma lista de dicionários com `posicao` e `texto`,
    preferencialmente já ordenada pela pontuação do RRF. Devolve sempre um
    dicionário com `ok`, `ordenados` e `motivo`; nunca levanta exceção por
    falha de modelo.
    """

    candidatos = list(candidatos or [])
    limite = int(top_n or top_n_padrao())
    selecionados = candidatos[: max(1, limite)]
    originais = [item.get("posicao") for item in selecionados]

    if len(selecionados) <= 1:
        return {
            "ok": len(selecionados) == 1,
            "ordenados": originais,
            "pontuacoes": {originais[0]: 0.0} if len(selecionados) == 1 else {},
            "motivo": None if len(selecionados) == 1 else "sem_candidatos",
        }

    executor = pontuador or _pontuador_onnx
    textos = [str(item.get("texto") or "") for item in selecionados]

    try:
        valores = list(executor(consulta, textos))
    except RerankerError as erro:
        return {
            "ok": False,
            "ordenados": originais,
            "pontuacoes": {},
            "motivo": erro.motivo,
        }
    except Exception as erro:  # noqa: BLE001 - fallback obrigatório
        return {
            "ok": False,
            "ordenados": originais,
            "pontuacoes": {},
            "motivo": f"falha_reranker:{str(erro)[:120]}",
        }

    if len(valores) != len(textos):
        return {
            "ok": False,
            "ordenados": originais,
            "pontuacoes": {},
            "motivo": "tamanho_saida_invalido",
        }

    associados = []
    for ordem, (item, valor) in enumerate(zip(selecionados, valores, strict=True)):
        try:
            numero = float(valor)
        except (TypeError, ValueError):
            return {
                "ok": False,
                "ordenados": originais,
                "pontuacoes": {},
                "motivo": "pontuacao_invalida",
            }

        associados.append((numero, ordem, item.get("posicao")))

    associados.sort(key=lambda trio: (-trio[0], trio[1]))
    ordenados = [posicao for _, _, posicao in associados]

    return {
        "ok": True,
        "ordenados": ordenados,
        "pontuacoes": {
            posicao: valor for valor, _, posicao in associados
        },
        "motivo": None,
    }


def aplicar_reranker(consulta, indice, pontuacoes, top_n=None, pontuador=None):
    """Aplica o reranker aos melhores do RRF e devolve (pontuações, metadados).

    Quando desligado ou em falha, devolve as pontuações originais sem alterar
    a seleção de trechos. Com sucesso, os top-N reordenados recebem valores
    acima do maior RRF apenas para preservar a nova ordem na seleção.
    """

    originais = dict(pontuacoes or {})

    if not reranker_ativo():
        return originais, {"ativo": False, "ok": True, "motivo": "desligado"}

    if not originais:
        return originais, {"ativo": True, "ok": True, "motivo": "sem_candidatos"}

    limite = int(top_n or top_n_padrao())
    ordenados = sorted(
        originais.items(),
        key=lambda par: (
            -par[1],
            indice[par[0]].get("_ordem", par[0]) if par[0] in indice else par[0],
        ),
    )
    topo = ordenados[: max(1, limite)]
    candidatos = [
        {
            "posicao": posicao,
            "texto": (
                indice[posicao].get("texto")
                or indice[posicao].get("_texto_normalizado")
                or ""
            ),
        }
        for posicao, _ in topo
        if posicao in indice
    ]

    if len(candidatos) <= 1:
        return originais, {
            "ativo": True,
            "ok": True,
            "motivo": "poucos_candidatos",
            "top_n": len(candidatos),
        }

    resultado = reordenar(
        consulta, candidatos, top_n=limite, pontuador=pontuador
    )

    if not resultado["ok"]:
        return originais, {
            "ativo": True,
            "ok": False,
            "motivo": resultado.get("motivo") or "falha_reranker",
            "top_n": len(candidatos),
        }

    novo = dict(originais)
    base = max(originais.values(), default=0.0) + 1.0

    for posicao_ordem, posicao in enumerate(resultado["ordenados"]):
        if posicao in novo:
            novo[posicao] = base - posicao_ordem * 1e-6

    return novo, {
        "ativo": True,
        "ok": True,
        "motivo": "reordenado",
        "top_n": len(candidatos),
    }
