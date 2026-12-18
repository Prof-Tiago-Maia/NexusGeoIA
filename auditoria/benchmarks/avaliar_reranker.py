"""Avalia o GeoReranker ONNX contra o RRF atual (HF-2 — portão de qualidade).

Gera um relatório reprodutível em JSON/Markdown com Recall@5, Recall@10,
MRR@10 e nDCG@10 sobre:
- uma amostra determinística do split de teste do GeoRAG-QA (passagens do
  próprio dataset como corpus, com distratores de outros itens);
- um pequeno conjunto interno PT-BR/EN construído a partir dos documentos
  públicos do repositório (fixture em auditoria/benchmarks/fixtures).

Uso (com o modelo ONNX já exportado):
    python auditoria/benchmarks/avaliar_reranker.py --com-semantica --modelo ... --tokenizador ... --sha256 ... --limite-georag 100 --saida-json ... --saida-md ...
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import statistics
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from auditoria.benchmarks import georag_qa
from services import rag_service, reranker_service

DIR_GEORAG = RAIZ / "auditoria" / "benchmarks" / "dados_externos" / "georag_qa"
ARQ_GEORAG = DIR_GEORAG / "georag_qa.jsonl"
ARQ_MANIFESTO = DIR_GEORAG / "split_manifest.json"
ARQ_FIXTURE = RAIZ / "auditoria" / "benchmarks" / "fixtures" / "busca_interna_pt_en.jsonl"

DOCS_INTERNOS = (
    "README.md",
    "README.en.md",
    "docs/MANUAL_USUARIO.md",
    "docs/USER_GUIDE.md",
    "docs/METODOLOGIA.md",
    "docs/METHODOLOGY.md",
    "docs/REFERENCIAS.md",
    "docs/REFERENCES.md",
)


def _normalizar_match(texto):
    return rag_service._normalizar(texto)


def _criar_indice(passagens):
    indice = []
    frequencia = Counter()

    for ordem, passagem in enumerate(passagens):
        item = dict(passagem)
        item["_ordem"] = ordem
        item["_tokens"] = set(rag_service._tokenizar(item["texto"]))
        item["_texto_normalizado"] = rag_service._normalizar(item["texto"])
        tokens_norm = rag_service._tokenizar(item["_texto_normalizado"])
        item["_pares"] = {
            (tokens_norm[posicao], tokens_norm[posicao + 1])
            for posicao in range(len(tokens_norm) - 1)
        }
        indice.append(item)
        frequencia.update(item["_tokens"])

    return indice, frequencia


def carregar_corpus_georag(itens):
    passagens = []
    posicao_por_texto = {}

    for item in itens:
        for contexto in item["contextos"]:
            texto = " ".join(str(contexto).split())

            if not texto:
                continue

            if texto not in posicao_por_texto:
                posicao_por_texto[texto] = len(passagens)
                passagens.append(
                    {
                        "documento": "GeoRAG-QA",
                        "texto": texto,
                        "item_origem": item["id"],
                    }
                )

    return passagens, posicao_por_texto


def carregar_casos_georag(itens, limite=100, semente=42):
    por_id = {item["id"]: item for item in itens}
    manifesto = None

    if ARQ_MANIFESTO.exists():
        manifesto = json.loads(ARQ_MANIFESTO.read_text(encoding="utf-8"))

    ids = (
        list(manifesto.get("teste_ids") or [])
        if isinstance(manifesto, dict)
        else list(por_id)
    )
    ids = [int(item) for item in ids if int(item) in por_id]
    ids.sort(
        key=lambda valor: hashlib.sha256(
            f"{semente}:{valor}".encode("utf-8")
        ).hexdigest()
    )

    if limite and limite > 0:
        ids = ids[: int(limite)]

    return [
        {
            "id": f"georag-{identificador}",
            "idioma": "en",
            "consulta": por_id[identificador]["pergunta"],
            "gold_textos": list(por_id[identificador]["contextos"]),
            "item": por_id[identificador],
        }
        for identificador in ids
    ]


def carregar_corpus_interno():
    passagens = []

    for relativo in DOCS_INTERNOS:
        caminho = RAIZ / relativo

        if not caminho.exists():
            continue

        texto = caminho.read_text(encoding="utf-8", errors="ignore")

        for indice, parte in enumerate(rag_service._dividir_texto(texto), start=1):
            passagens.append(
                {
                    "documento": relativo,
                    "texto": parte,
                    "passagem_id": f"{relativo}#{indice}",
                }
            )

    return passagens


def carregar_casos_internos(passagens):
    casos = []
    normalizadas = [
        (posicao, passagem["documento"], _normalizar_match(passagem["texto"]))
        for posicao, passagem in enumerate(passagens)
    ]

    for numero, linha in enumerate(
        ARQ_FIXTURE.read_text(encoding="utf-8").splitlines(),
        start=1,
    ):
        linha = linha.strip()

        if not linha:
            continue

        bruto = json.loads(linha)
        consulta = str(bruto.get("consulta") or "").strip()
        idioma = str(bruto.get("idioma") or "pt").strip()
        documentos = set(bruto.get("documentos") or [])
        substrings = [
            _normalizar_match(texto)
            for texto in (bruto.get("trecho_contem") or [])
        ]
        gold = [
            posicao
            for posicao, documento, texto in normalizadas
            if (not documentos or documento in documentos)
            and all(substring in texto for substring in substrings)
        ]

        if not consulta or not substrings or not gold:
            raise ValueError(
                f"Fixture interna inválida na linha {numero} ({bruto.get('id')}): "
                "nenhum trecho dourado encontrado."
            )

        casos.append(
            {
                "id": str(bruto.get("id") or f"interno-{numero}"),
                "idioma": idioma,
                "consulta": consulta,
                "gold_posicoes": gold,
                "gold_textos": [passagens[pos]["texto"] for pos in gold],
            }
        )

    return casos


def _embedar_lotes(textos, modelo, tamanho_lote=16):
    vetores = []

    for inicio in range(0, len(textos), tamanho_lote):
        lote = textos[inicio:inicio + tamanho_lote]
        vetores_lote = rag_service._embeddings_textos(
            [
                texto[: rag_service.LIMITE_CARACTERES_EMBEDDING]
                for texto in lote
            ],
            modelo,
        )

        if vetores_lote is None:
            return None

        vetores.extend(vetores_lote)

    return vetores


def _preparar_semantica(passagens, casos, modelo):
    vetores = _embedar_lotes([item["texto"] for item in passagens], modelo)

    if vetores is None:
        return None

    import numpy as np

    matriz = np.asarray(vetores, dtype=np.float32)
    normas = np.linalg.norm(matriz, axis=1)
    normas[normas == 0] = 1.0
    matriz = matriz / normas[:, None]

    vetores_consultas = _embedar_lotes(
        [caso["consulta"] for caso in casos],
        modelo,
    )

    if vetores_consultas is None:
        return None

    return {
        "matriz": matriz,
        "vetores_consultas": vetores_consultas,
        "np": np,
    }


def _pontuar_bigramas_rapido(indice, queries):
    bigramas_query = set()
    frases = []

    for idioma in ("pt", "en"):
        texto = rag_service._normalizar((queries or {}).get(idioma) or "")

        if not texto:
            continue

        if len(texto) >= 6:
            frases.append(texto)

        tokens = rag_service._tokenizar(texto)

        for posicao in range(len(tokens) - 1):
            bigramas_query.add((tokens[posicao], tokens[posicao + 1]))

    pontuacoes = {}

    if not bigramas_query and not frases:
        return pontuacoes

    for posicao, item in enumerate(indice):
        texto_norm = item["_texto_normalizado"]
        score = 0.0

        for frase in frases:
            if frase in texto_norm:
                score += 2.0

        if bigramas_query:
            casados = len(bigramas_query & item["_pares"])

            if casados:
                score += casados / len(bigramas_query)

        if score > 0:
            pontuacoes[posicao] = score

    return pontuacoes


def _ranking_rrf(consulta, idioma, indice, frequencia, ranking_semantico=None):
    queries = {
        "pt": consulta if idioma == "pt" else "",
        "en": consulta if idioma == "en" else "",
    }
    lexicais = rag_service._buscar_bilingue(indice, frequencia, queries)
    bigramas = _pontuar_bigramas_rapido(indice, queries)
    rankings = [lexicais, bigramas]

    if isinstance(ranking_semantico, dict) and ranking_semantico:
        rankings.append(ranking_semantico)

    return rag_service.fusao_rrf(rankings)


def _ordenar_ranking(ranking, indice):
    return [
        posicao
        for posicao, _ in sorted(
            ranking.items(),
            key=lambda par: (-par[1], indice[par[0]]["_ordem"]),
        )
    ]


def _metricas(ordenados, gold, k_ndcg=10):
    gold = set(gold)
    top5 = ordenados[:5]
    top10 = ordenados[:10]
    recall5 = len(set(top5) & gold) / len(gold) if gold else 0.0
    recall10 = len(set(top10) & gold) / len(gold) if gold else 0.0
    mrr = 0.0

    for posicao, item in enumerate(top10, start=1):
        if item in gold:
            mrr = 1.0 / posicao
            break

    dcg = 0.0

    for posicao, item in enumerate(top10[:k_ndcg], start=1):
        if item in gold:
            dcg += 1.0 / math.log2(posicao + 1)

    idcg = sum(
        1.0 / math.log2(posicao + 1)
        for posicao in range(1, min(k_ndcg, len(gold)) + 1)
    )
    ndcg = dcg / idcg if idcg else 0.0

    return {
        "recall5": recall5,
        "recall10": recall10,
        "mrr10": mrr,
        "ndcg10": ndcg,
    }


def _media_metricas(lista):
    chaves = ("recall5", "recall10", "mrr10", "ndcg10")
    return {
        chave: round(statistics.mean(item[chave] for item in lista), 4)
        if lista
        else 0.0
        for chave in chaves
    }


def avaliar_dataset(nome, passagens, casos, usar_semantica=False, modelo_sem="bge-m3", top_n=20):
    indice, frequencia = _criar_indice(passagens)
    preparado = _preparar_semantica(passagens, casos, modelo_sem) if usar_semantica else None
    semanticas_ativas = bool(preparado)

    metricas_base = []
    metricas_rerank = []
    falhas_reranker = 0
    tempos_reranker_ms = []

    for numero_caso, caso in enumerate(casos):
        if numero_caso == 0 or (numero_caso + 1) % 10 == 0 or numero_caso + 1 == len(casos):
            print(
                f"[{nome}] {numero_caso + 1}/{len(casos)}",
                flush=True,
            )
        ranking_sem = None

        if preparado:
            np = preparado["np"]
            consulta_vetor = np.asarray(
                preparado["vetores_consultas"][numero_caso],
                dtype=np.float32,
            )
            norma = float(np.linalg.norm(consulta_vetor))

            if norma > 0:
                similaridades = preparado["matriz"] @ (consulta_vetor / norma)
                ranking_sem = {
                    posicao: float(valor)
                    for posicao, valor in enumerate(similaridades.tolist())
                    if valor > 0
                }

        ranking_base = _ranking_rrf(
            caso["consulta"],
            caso["idioma"],
            indice,
            frequencia,
            ranking_semantico=ranking_sem,
        )
        ordenados_base = _ordenar_ranking(ranking_base, indice)
        gold = caso.get("gold_posicoes") or []

        if not gold:
            gold = [
                posicao
                for posicao, item in enumerate(passagens)
                if item["texto"] in set(caso.get("gold_textos") or [])
            ]

        metricas_base.append(_metricas(ordenados_base, gold))

        topo = ordenados_base[: max(1, top_n)]
        candidatos = [
            {"posicao": posicao, "texto": indice[posicao]["texto"]}
            for posicao in topo
        ]
        inicio = time.perf_counter()
        resultado = reranker_service.reordenar(
            caso["consulta"],
            candidatos,
            top_n=top_n,
        )
        tempos_reranker_ms.append((time.perf_counter() - inicio) * 1000)

        if not resultado.get("ok"):
            falhas_reranker += 1
            ordenados_rerank = ordenados_base
        else:
            reordenados = list(resultado.get("ordenados") or [])
            conjunto = set(reordenados)
            resto = [posicao for posicao in ordenados_base if posicao not in conjunto]
            ordenados_rerank = reordenados + resto

        metricas_rerank.append(_metricas(ordenados_rerank, gold))

    base_media = _media_metricas(metricas_base)
    rerank_media = _media_metricas(metricas_rerank)
    delta = {
        chave: round(rerank_media[chave] - base_media[chave], 4)
        for chave in base_media
    }

    return {
        "dataset": nome,
        "casos": len(casos),
        "passagens_corpus": len(passagens),
        "semantica_bge_m3": semanticas_ativas,
        "rrf_base": base_media,
        "rrf_mais_reranker": rerank_media,
        "delta": delta,
        "falhas_reranker": falhas_reranker,
        "tempo_reranker_ms_medio": round(
            statistics.mean(tempos_reranker_ms), 2
        )
        if tempos_reranker_ms
        else None,
    }


def decidir_veredito(georag, interno):
    deltas = [georag["delta"], interno["delta"]]
    ganho = any(
        delta["ndcg10"] >= 0.03 or delta["recall5"] >= 0.03
        for delta in deltas
    )
    regressao = any(
        delta["ndcg10"] < -0.01 or delta["recall5"] < -0.01
        for delta in deltas
    )
    falhas = georag["falhas_reranker"] + interno["falhas_reranker"]
    aprovado = bool(ganho and not regressao and falhas == 0)
    motivos = []

    if not ganho:
        motivos.append("ganho_minimo_0.03_nao_atingido")
    if regressao:
        motivos.append("regressao_superior_0.01")
    if falhas:
        motivos.append(f"falhas_reranker={falhas}")

    return {
        "aprovado": aprovado,
        "ganho_minimo_atingido": ganho,
        "regressao_excedida": regressao,
        "falhas_reranker": falhas,
        "motivos": motivos,
        "criterio": "delta ndcg10 ou recall5 >= 0.03 em ao menos um alvo; nenhum delta ndcg10/recall5 < -0.01; sem falhas",
    }


def renderizar_markdown(relatorio):
    linhas = [
        "# Portão de qualidade — GeoReranker ONNX (HF-2)",
        "",
        f"- **Gerado em:** {relatorio['gerado_em']}",
        f"- **Baseline:** RRF atual ({'com' if relatorio['semantica_bge_m3'] else 'sem'} bge-m3) contra RRF + GeoReranker ONNX",
        f"- **Modelo:** {relatorio['modelo']} (SHA-256 {relatorio['modelo_sha256']})",
        f"- **Top-N reranked:** {relatorio['top_n']}",
        f"- **Veredito de qualidade:** {'APROVADO' if relatorio['veredito']['aprovado'] else 'NÃO APROVADO'}",
        f"- **Motivos:** {', '.join(relatorio['veredito']['motivos']) or '—'}",
        "- **Adoção:** este relatório decide somente a qualidade; a adoção exige também o portão de custo (plano §12.3).",
        "",
    ]

    for chave in ("georag_qa", "interno_pt_en"):
        dados = relatorio[chave]
        linhas.extend([
            f"## {chave}",
            "",
            f"- Casos: {dados['casos']}",
            f"- Passagens no corpus: {dados['passagens_corpus']}",
            f"- Falhas do reranker: {dados['falhas_reranker']}",
            f"- Tempo médio de reranking: {dados['tempo_reranker_ms_medio']} ms",
            "",
            "| Métrica | RRF base | RRF + reranker | Delta |",
            "| --- | ---: | ---: | ---: |",
        ])

        for metrica in ("recall5", "recall10", "mrr10", "ndcg10"):
            linhas.append(
                f"| {metrica} | {dados['rrf_base'][metrica]:.4f} | "
                f"{dados['rrf_mais_reranker'][metrica]:.4f} | "
                f"{dados['delta'][metrica]:+.4f} |"
            )

        linhas.append("")

    linhas.extend([
        "## Observações",
        "",
        "- O corpus do GeoRAG-QA é formado pelas passagens douradas únicas do próprio dataset, com distratores de outros itens; é uma avaliação de recuperação de passagens, não de artigos completos.",
        "- O conjunto interno PT-BR/EN usa fatias dos documentos públicos do repositório descritas na fixture auditoria/benchmarks/fixtures/busca_interna_pt_en.jsonl.",
        "- Custo técnico do HF-2 (tamanho, p95 e memória) consta em auditoria/relatorios/reranker_spike_2026-12-15.md; o portão de qualidade só decide ganho.",
        "",
    ])
    return "\n".join(linhas)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Portão de qualidade do GeoReranker (HF-2).")
    parser.add_argument("--limite-georag", type=int, default=100)
    parser.add_argument("--semente", type=int, default=42)
    parser.add_argument("--modelo", required=True)
    parser.add_argument("--tokenizador", required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--modelo-semantico", default="bge-m3")
    parser.add_argument("--com-semantica", action="store_true")
    parser.add_argument("--top-n", type=int, default=20)
    parser.add_argument("--saida-json")
    parser.add_argument("--saida-md")
    args = parser.parse_args(argv)

    os.environ["NEXUSGEO_RERANKER"] = "1"
    os.environ["NEXUSGEO_RERANKER_MODELO"] = str(Path(args.modelo).resolve())
    os.environ["NEXUSGEO_RERANKER_TOKENIZADOR"] = str(Path(args.tokenizador).resolve())
    os.environ["NEXUSGEO_RERANKER_SHA256"] = args.sha256.strip().lower()
    reranker_service._SESSAO_CACHE["chave"] = None
    reranker_service._SESSAO_CACHE["sessao"] = None
    reranker_service._TOKENIZADOR_CACHE["chave"] = None
    reranker_service._TOKENIZADOR_CACHE["tokenizador"] = None

    itens_georag = georag_qa.carregar_jsonl(ARQ_GEORAG)
    corpus_georag, mapa_texto = carregar_corpus_georag(itens_georag)
    casos_georag = carregar_casos_georag(
        itens_georag,
        limite=args.limite_georag,
        semente=args.semente,
    )
    for caso in casos_georag:
        caso["gold_posicoes"] = [
            mapa_texto[texto]
            for texto in caso.get("gold_textos") or []
            if texto in mapa_texto
        ]

    corpus_interno = carregar_corpus_interno()
    casos_internos = carregar_casos_internos(corpus_interno)

    resultado_georag = avaliar_dataset(
        "georag_qa",
        corpus_georag,
        casos_georag,
        usar_semantica=args.com_semantica,
        modelo_sem=args.modelo_semantico,
        top_n=args.top_n,
    )
    resultado_interno = avaliar_dataset(
        "interno_pt_en",
        corpus_interno,
        casos_internos,
        usar_semantica=args.com_semantica,
        modelo_sem=args.modelo_semantico,
        top_n=args.top_n,
    )

    relatorio = {
        "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "modelo": str(Path(args.modelo)),
        "modelo_sha256": args.sha256.strip().lower(),
        "tokenizador": str(Path(args.tokenizador)),
        "top_n": args.top_n,
        "semantica_bge_m3": bool(resultado_georag["semantica_bge_m3"]),
        "georag_limite": args.limite_georag,
        "georag_semente": args.semente,
        "georag_qa": resultado_georag,
        "interno_pt_en": resultado_interno,
        "veredito": decidir_veredito(resultado_georag, resultado_interno),
    }

    if args.saida_json:
        destino = Path(args.saida_json)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    if args.saida_md:
        destino = Path(args.saida_md)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(renderizar_markdown(relatorio), encoding="utf-8")

    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
