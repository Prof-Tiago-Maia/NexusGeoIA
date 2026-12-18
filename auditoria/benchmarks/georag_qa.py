"""Harness offline do benchmark GeoRAG-QA (HF-1, F4).

Este módulo fica isolado do runtime do aplicativo: não é importado por
`app.py`, `ui/`, `core/` ou `services/`. Ele normaliza o GeoRAG-QA,
gera um split determinístico `dev`/`teste`, avalia predições no formato
interno de evidências `[E-...]` e produz relatórios reprodutíveis.

Licença do dataset: CC-BY-NC-4.0 (somente pesquisa/avaliação não comercial).
Atribuição: GeoGPT-Research-Project/GeoRAG-QA — Copyright (c) 2025 Zhejiang Lab.
O dataset bruto e os derivados em JSONL não devem ser versionados nem
empacotados no bundle.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

LICENCA = "CC-BY-NC-4.0"
URL_FONTE = "https://huggingface.co/datasets/GeoGPT-Research-Project/GeoRAG-QA"
ATRIBUICAO = (
    "GeoGPT-Research-Project/GeoRAG-QA — Copyright (c) 2025 Zhejiang Lab "
    "— CC-BY-NC-4.0"
)

_MARCADOR_EVIDENCIA = re.compile(r"\[(E-[A-Za-z0-9_-]+)\]")
_TOKEN_TEXTO = re.compile(r"[a-z0-9]{3,}")
_CAMPOS_OBRIGATORIOS = ("question", "contexts", "original_ground_truth")


def _normalizar_texto(texto):
    decomposto = unicodedata.normalize("NFD", str(texto or ""))
    sem_acento = "".join(
        caractere
        for caractere in decomposto
        if unicodedata.category(caractere) != "Mn"
    )
    return " ".join(sem_acento.lower().split())


def _tokens(texto):
    return _TOKEN_TEXTO.findall(_normalizar_texto(texto))


def hash_sha256_arquivo(caminho):
    """SHA-256 do arquivo em blocos, sem carregar tudo na memória."""

    digest = hashlib.sha256()

    with Path(caminho).open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1 << 20), b""):
            digest.update(bloco)

    return digest.hexdigest()


def normalizar_item(bruto):
    """Valida e normaliza um registro do GeoRAG-QA."""

    if not isinstance(bruto, dict):
        raise ValueError("Registro do GeoRAG-QA deve ser um objeto JSON.")

    # Aceita tanto o esquema bruto do Hugging Face quanto o JSONL normalizado,
    # para permitir reler o resultado do próprio conversor.
    if "idx" in bruto or "question" in bruto:
        idx_bruto = bruto.get("idx")
        pergunta_bruta = bruto.get("question")
        contextos_bruto = bruto.get("contexts")
        referencia_bruta = bruto.get("original_ground_truth")
    else:
        idx_bruto = bruto.get("id")
        pergunta_bruta = bruto.get("pergunta")
        contextos_bruto = bruto.get("contextos")
        referencia_bruta = bruto.get("resposta_referencia")

    faltantes = [
        campo
        for campo, valor in (
            ("idx", idx_bruto),
            ("question", pergunta_bruta),
            ("contexts", contextos_bruto),
            ("original_ground_truth", referencia_bruta),
        )
        if valor is None
    ]

    if faltantes:
        raise ValueError(
            "Registro do GeoRAG-QA sem campos obrigatórios: "
            + ", ".join(faltantes)
        )

    try:
        identificador = int(idx_bruto)
    except (TypeError, ValueError) as erro:
        raise ValueError("Campo idx inválido no GeoRAG-QA.") from erro

    pergunta = " ".join(str(pergunta_bruta or "").split())

    if not pergunta:
        raise ValueError(f"Pergunta vazia no item {identificador}.")

    contextos_brutos = contextos_bruto

    if isinstance(contextos_brutos, str):
        contextos_brutos = [contextos_brutos]

    try:
        contextos = [
            " ".join(str(contexto or "").split())
            for contexto in contextos_brutos
        ]
    except TypeError as erro:
        raise ValueError(
            f"Campo contexts inválido no item {identificador}."
        ) from erro

    contextos = [contexto for contexto in contextos if contexto]

    if not contextos:
        raise ValueError(f"Item {identificador} sem contextos de referência.")

    return {
        "id": identificador,
        "pergunta": pergunta,
        "contextos": contextos,
        "resposta_referencia": str(referencia_bruta or "").strip(),
    }


def _validar_lista(itens):
    normalizados = [normalizar_item(item) for item in itens]
    vistos = set()

    for item in normalizados:
        if item["id"] in vistos:
            raise ValueError(f"Item duplicado no GeoRAG-QA: {item['id']}.")
        vistos.add(item["id"])

    return normalizados


def ler_parquet(caminho):
    """Lê o Parquet do GeoRAG-QA usando pandas/pyarrow de desenvolvimento."""

    caminho = Path(caminho)

    if not caminho.exists():
        raise FileNotFoundError(f"Parquet não encontrado: {caminho}")

    try:
        import pandas as pd
    except ImportError as erro:  # pragma: no cover - dependência de desenvolvimento
        raise RuntimeError(
            "pandas/pyarrow são necessários apenas para converter o Parquet "
            "em ambiente de desenvolvimento; o runtime não os importa."
        ) from erro

    try:
        tabela = pd.read_parquet(caminho)
    except Exception as erro:  # noqa: BLE001 - mensagem clara de conversão
        raise RuntimeError(
            "Não foi possível ler o Parquet; instale pyarrow no ambiente de "
            "desenvolvimento ou forneça um JSONL já normalizado."
        ) from erro

    return _validar_lista(tabela.to_dict(orient="records"))


def _escrever_jsonl(caminho, registros):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")

    with temporario.open("w", encoding="utf-8", newline="\n") as arquivo:
        for registro in registros:
            arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")

    temporario.replace(caminho)


def converter_parquet_para_jsonl(origem, destino):
    """Converte o Parquet bruto em JSONL normalizado e devolve metadados."""

    itens = ler_parquet(origem)
    _escrever_jsonl(destino, itens)

    return {
        "total": len(itens),
        "origem": str(Path(origem)),
        "destino": str(Path(destino)),
        "sha256_origem": hash_sha256_arquivo(origem),
        "sha256_destino": hash_sha256_arquivo(destino),
    }


def salvar_jsonl(caminho, itens):
    """Normaliza e grava uma lista de registros em JSONL."""

    normalizados = _validar_lista(itens)
    _escrever_jsonl(caminho, normalizados)
    return normalizados


def carregar_jsonl(caminho):
    """Carrega um JSONL normalizado e valida a estrutura."""

    caminho = Path(caminho)

    if not caminho.exists():
        raise FileNotFoundError(f"JSONL não encontrado: {caminho}")

    itens = []

    with caminho.open("r", encoding="utf-8") as arquivo:
        for numero, linha in enumerate(arquivo, start=1):
            linha = linha.strip()

            if not linha:
                continue

            try:
                bruto = json.loads(linha)
            except ValueError as erro:
                raise ValueError(
                    f"JSON inválido na linha {numero} de {caminho}."
                ) from erro

            itens.append(normalizar_item(bruto))

    if not itens:
        raise ValueError(f"JSONL vazio: {caminho}")

    return _validar_lista(itens)


def split_deterministico(itens, fracao_dev=0.3, semente=42):
    """Divide em dev/teste por hash SHA-256 do id (sem aleatoriedade global)."""

    normalizados = _validar_lista(itens)

    if len(normalizados) < 2:
        raise ValueError("São necessários ao menos dois itens para o split.")

    if not 0.0 < float(fracao_dev) < 1.0:
        raise ValueError("fracao_dev deve estar entre 0 e 1.")

    ordenados = sorted(
        normalizados,
        key=lambda item: hashlib.sha256(
            f"{semente}:{item['id']}".encode("utf-8")
        ).hexdigest(),
    )
    quantidade_dev = max(1, min(len(ordenados) - 1, round(len(ordenados) * fracao_dev)))
    dev = sorted(ordenados[:quantidade_dev], key=lambda item: item["id"])
    teste = sorted(ordenados[quantidade_dev:], key=lambda item: item["id"])

    return {"dev": dev, "teste": teste}


def montar_manifesto_split(itens, split, fracao_dev=0.3, semente=42, sha256_entrada=None):
    """Manifesto versionável do split (sem guardar os textos do dataset)."""

    ids_dev = [item["id"] for item in split["dev"]]
    ids_teste = [item["id"] for item in split["teste"]]

    return {
        "fonte": URL_FONTE,
        "licenca": LICENCA,
        "atribuicao": ATRIBUICAO,
        "sha256_entrada": sha256_entrada,
        "semente": int(semente),
        "fracao_dev": float(fracao_dev),
        "total": len(itens),
        "dev": len(ids_dev),
        "teste": len(ids_teste),
        "dev_ids": ids_dev,
        "teste_ids": ids_teste,
        "algoritmo": "sha256(semente:id) ordenado; primeiros round(total*fracao_dev) em dev",
    }


def contextos_com_evidencias(contextos):
    """Converte contextos em evidências numeradas no formato [E-...]."""

    return [
        {"evidence_id": f"E-{indice:03d}", "texto": contexto}
        for indice, contexto in enumerate(contextos or [], start=1)
    ]


def _f1_lexico(resposta, referencia):
    tokens_resposta = Counter(_tokens(resposta))
    tokens_referencia = Counter(_tokens(referencia))

    if not tokens_resposta or not tokens_referencia:
        return None

    comuns = sum((tokens_resposta & tokens_referencia).values())
    precisao = comuns / sum(tokens_resposta.values())
    recall = comuns / sum(tokens_referencia.values())

    if precisao + recall == 0:
        return 0.0

    return round(2 * precisao * recall / (precisao + recall), 4)


def _normalizar_veredito(valor):
    if valor is None:
        return None

    veredito = str(valor).strip().upper()

    return veredito if veredito in {"PASS", "HOLD", "FAIL"} else None


def avaliar_predicao(item, predicao):
    """Avalia uma predição (resposta e metadados) contra um item normalizado."""

    if not isinstance(predicao, dict):
        raise ValueError("Predição deve ser um objeto JSON.")

    resposta = str(predicao.get("resposta") or "")
    validos = {
        evidencia["evidence_id"]
        for evidencia in contextos_com_evidencias(item.get("contextos"))
    }
    citacoes = _MARCADOR_EVIDENCIA.findall(resposta)
    citacoes_validas = [marcador for marcador in citacoes if marcador in validos]
    invalidas = [marcador for marcador in citacoes if marcador not in validos]
    veredito = _normalizar_veredito(predicao.get("veredito"))
    contradicao = predicao.get("contradicao_semantica")
    total_citacoes = len(citacoes)

    return {
        "id": item["id"],
        "avaliado": True,
        "citacoes_total": total_citacoes,
        "citacoes_validas": len(citacoes_validas),
        "citacoes_invalidas": len(invalidas),
        "taxa_citacoes_validas": (
            round(len(citacoes_validas) / total_citacoes, 4)
            if total_citacoes
            else None
        ),
        "resposta_citada": bool(citacoes_validas),
        "f1_lexico_referencia": _f1_lexico(
            resposta, item.get("resposta_referencia") or ""
        ),
        "veredito": veredito,
        "revisao_humana": veredito in {"HOLD", "FAIL"} if veredito else None,
        "contradicao_semantica": (
            bool(contradicao) if contradicao is not None else None
        ),
    }


def avaliar_predicoes(itens, predicoes):
    """Agrega as métricas de uma lista de predições por id de item."""

    if isinstance(predicoes, dict):
        predicoes = list(predicoes.values())

    por_id = {}

    for predicao in predicoes:
        if not isinstance(predicao, dict):
            raise ValueError("Cada predição deve ser um objeto JSON.")

        if "id" not in predicao:
            raise ValueError("Predição sem campo id.")

        identificador = int(predicao["id"])

        if identificador in por_id:
            raise ValueError(f"Predição duplicada para o item {identificador}.")

        por_id[identificador] = predicao

    avaliacoes = []
    sem_predicao = []

    for item in itens:
        predicao = por_id.get(item["id"])

        if predicao is None:
            sem_predicao.append(item["id"])
            continue

        avaliacoes.append(avaliar_predicao(item, predicao))

    total_citacoes = sum(item["citacoes_total"] for item in avaliacoes)
    total_validas = sum(item["citacoes_validas"] for item in avaliacoes)
    citadas = sum(1 for item in avaliacoes if item["resposta_citada"])
    f1s = [
        item["f1_lexico_referencia"]
        for item in avaliacoes
        if item["f1_lexico_referencia"] is not None
    ]
    vereditos = Counter(
        item["veredito"] for item in avaliacoes if item["veredito"]
    )
    avaliados_com_veredito = sum(vereditos.values())
    contradicoes = sum(
        1 for item in avaliacoes if item["contradicao_semantica"] is True
    )
    avaliados = len(avaliacoes)

    return {
        "total_itens": len(itens),
        "total_avaliados": avaliados,
        "sem_predicao": len(sem_predicao),
        "sem_predicao_ids": sem_predicao[:50],
        "citacoes_total": total_citacoes,
        "citacoes_validas": total_validas,
        "taxa_citacoes_validas": (
            round(total_validas / total_citacoes, 4) if total_citacoes else None
        ),
        "respostas_com_citacao_valida": citadas,
        "taxa_respostas_com_citacao_valida": (
            round(citadas / avaliados, 4) if avaliados else None
        ),
        "f1_lexico_referencia_medio": (
            round(sum(f1s) / len(f1s), 4) if f1s else None
        ),
        "distribuicao_veredito": dict(sorted(vereditos.items())),
        "taxa_revisao_humana": (
            round((vereditos.get("HOLD", 0) + vereditos.get("FAIL", 0)) / avaliados_com_veredito, 4)
            if avaliados_com_veredito
            else None
        ),
        "contradicoes_semanticas": contradicoes,
    }


def gerar_relatorio(
    itens,
    split=None,
    manifesto=None,
    predicoes=None,
    sha256_entrada=None,
    motivo_trilha_a=None,
):
    """Monta o relatório reproduzível (dicionário pronto para JSON)."""

    metricas = avaliar_predicoes(itens, predicoes) if predicoes is not None else None
    contexto_contagens = [len(item["contextos"]) for item in itens]

    relatorio = {
        "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fonte": URL_FONTE,
        "licenca": LICENCA,
        "atribuicao": ATRIBUICAO,
        "escopo": "benchmark offline; não faz parte do runtime nem do bundle",
        "sha256_entrada": sha256_entrada,
        "total_itens": len(itens),
        "contextos_por_item": {
            "minimo": min(contexto_contagens) if contexto_contagens else 0,
            "maximo": max(contexto_contagens) if contexto_contagens else 0,
            "media": (
                round(sum(contexto_contagens) / len(contexto_contagens), 3)
                if contexto_contagens
                else 0.0
            ),
        },
        "split": manifesto,
        "trilhas": {
            "trilha_a_grounding": {
                "status": "executado" if metricas is not None else "nao_executado",
                "motivo": (
                    None
                    if metricas is not None
                    else motivo_trilha_a
                    or "sem arquivo de predições: a geração exige backend autorizado (ex.: Ollama) ou predições externas"
                ),
                "descricao": "avalia citações [E-...] válidas, F1 lexical contra referência, veredito/HOLD e contradição semântica quando presentes",
            },
            "trilha_b_recuperacao": {
                "status": "nao_executado",
                "motivo": "contexts do GeoRAG-QA não formam corpus de recuperação com distratores; construir corpus real antes de medir Recall@k/MRR@k/nDCG@k",
                "descricao": "Recall@5, Recall@10, MRR@10 e nDCG@10 exigem corpus real",
            },
        },
        "metricas_trilha_a": metricas,
    }

    if split is not None:
        relatorio["split_resumo"] = {
            "dev": len(split.get("dev", [])),
            "teste": len(split.get("teste", [])),
        }

    return relatorio


def renderizar_markdown(relatorio):
    """Versão humana e citável do relatório em Markdown."""

    linhas = [
        "# Relatório de linha de base — GeoRAG-QA (benchmark offline)",
        "",
        f"- **Gerado em:** {relatorio.get('gerado_em')}",
        f"- **Fonte:** {relatorio.get('fonte')}",
        f"- **Licença:** {relatorio.get('licenca')}",
        f"- **Atribuição:** {relatorio.get('atribuicao')}",
        f"- **Escopo:** {relatorio.get('escopo')}",
        f"- **SHA-256 da entrada:** `{relatorio.get('sha256_entrada') or 'n/d'}`",
        f"- **Total de itens:** {relatorio.get('total_itens')}",
        "",
        "## Split determinístico",
        "",
    ]
    split = relatorio.get("split") or {}

    if split:
        linhas.extend([
            f"- **Semente:** {split.get('semente')}",
            f"- **Fração dev:** {split.get('fracao_dev')}",
            f"- **dev:** {split.get('dev')} itens",
            f"- **teste:** {split.get('teste')} itens",
            f"- **Algoritmo:** {split.get('algoritmo')}",
        ])
    else:
        linhas.append("- Manifesto de split não informado.")

    linhas.extend([
        "",
        "## Trilhas",
        "",
    ])

    for nome, trilha in (relatorio.get("trilhas") or {}).items():
        linhas.extend([
            f"### {nome}",
            "",
            f"- **Status:** {trilha.get('status')}",
            f"- **Descrição:** {trilha.get('descricao')}",
            f"- **Motivo:** {trilha.get('motivo') or '—'}",
            "",
        ])

    metricas = relatorio.get("metricas_trilha_a")

    linhas.append("## Métricas da Trilha A")
    linhas.append("")

    if metricas is None:
        linhas.append("Não executadas nesta linha de base (sem predições).")
    else:
        for chave in (
            "total_itens",
            "total_avaliados",
            "sem_predicao",
            "taxa_citacoes_validas",
            "taxa_respostas_com_citacao_valida",
            "f1_lexico_referencia_medio",
            "taxa_revisao_humana",
            "contradicoes_semanticas",
            "distribuicao_veredito",
        ):
            linhas.append(f"- **{chave}:** {metricas.get(chave)}")

    linhas.extend([
        "",
        "## Observações metodológicas",
        "",
        "- A Trilha B não foi executada porque o GeoRAG-QA fornece `contexts` e referência, mas não um corpus completo com distratores; usar apenas os contextos como corpus seria um teste circular.",
        "- O dataset é CC-BY-NC-4.0: uso somente em pesquisa/avaliação não comercial; não versionar nem incluir no bundle.",
        "- As métricas de predição exigem um arquivo de predições JSONL com `id`, `resposta` e, opcionalmente, `veredito` e `contradicao_semantica`.",
        "",
    ])

    return "\n".join(linhas)


def _ler_predicoes(caminho):
    caminho = Path(caminho)
    predicoes = []

    with caminho.open("r", encoding="utf-8") as arquivo:
        for numero, linha in enumerate(arquivo, start=1):
            linha = linha.strip()

            if not linha:
                continue

            try:
                predicoes.append(json.loads(linha))
            except ValueError as erro:
                raise ValueError(
                    f"JSON inválido na linha {numero} de {caminho}."
                ) from erro

    return predicoes


def _salvar_relatorio(relatorio, saida_json=None, saida_md=None):
    if saida_json:
        caminho = Path(saida_json)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(
            json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    if saida_md:
        caminho = Path(saida_md)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(renderizar_markdown(relatorio), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Harness offline GeoRAG-QA (HF-1) — uso não comercial."
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_converter = sub.add_parser("converter", help="Parquet -> JSONL normalizado")
    p_converter.add_argument("--parquet", required=True)
    p_converter.add_argument("--saida", required=True)

    p_split = sub.add_parser("split", help="Gera split determinístico e manifesto")
    p_split.add_argument("--entrada", required=True)
    p_split.add_argument("--manifesto", required=True)
    p_split.add_argument("--fracao-dev", type=float, default=0.3)
    p_split.add_argument("--semente", type=int, default=42)

    p_rel = sub.add_parser("relatorio", help="Gera relatório JSON/Markdown")
    p_rel.add_argument("--entrada", required=True)
    p_rel.add_argument("--manifesto")
    p_rel.add_argument("--predicoes")
    p_rel.add_argument("--saida-json", required=True)
    p_rel.add_argument("--saida-md", required=True)
    p_rel.add_argument("--sha256-entrada")

    args = parser.parse_args(argv)

    if args.comando == "converter":
        meta = converter_parquet_para_jsonl(args.parquet, args.saida)
        print(json.dumps(meta, ensure_ascii=False, indent=2))
        return 0

    if args.comando == "split":
        itens = carregar_jsonl(args.entrada)
        split = split_deterministico(
            itens, fracao_dev=args.fracao_dev, semente=args.semente
        )
        manifesto = montar_manifesto_split(
            itens,
            split,
            fracao_dev=args.fracao_dev,
            semente=args.semente,
            sha256_entrada=hash_sha256_arquivo(args.entrada),
        )
        destino = Path(args.manifesto)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(
            f"Split: total={manifesto['total']} dev={manifesto['dev']} "
            f"teste={manifesto['teste']} manifesto={destino}"
        )
        return 0

    if args.comando == "relatorio":
        itens = carregar_jsonl(args.entrada)
        manifesto = None

        if args.manifesto and Path(args.manifesto).exists():
            manifesto = json.loads(
                Path(args.manifesto).read_text(encoding="utf-8")
            )

        predicoes = _ler_predicoes(args.predicoes) if args.predicoes else None
        relatorio = gerar_relatorio(
            itens,
            manifesto=manifesto,
            predicoes=predicoes,
            sha256_entrada=args.sha256_entrada or hash_sha256_arquivo(args.entrada),
        )
        _salvar_relatorio(relatorio, args.saida_json, args.saida_md)
        print(f"Relatório gravado: {args.saida_json} e {args.saida_md}")
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
