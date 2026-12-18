"""Mede custo do GeoReranker ONNX opcional em CPU (HF-2, spike técnico).

Não baixa modelo nem acessa rede. Recebe caminhos locais do ONNX e do
tokenizer.json já exportados (ou usa as variáveis NEXUSGEO_RERANKER_MODELO,
NEXUSGEO_RERANKER_TOKENIZADOR e NEXUSGEO_RERANKER_SHA256) e registra latência
p50/p95 e memória RSS. A decisão de adoção também depende de ganho de
qualidade em GeoRAG-QA e em conjunto interno PT-BR/EN (fora deste spike).
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from services import reranker_service

TEXTOS_PADRAO = [
    "A litoestratigrafia da área é dominada por granitoides e rochas metavulcanossedimentares.",
    "A bacia hidrográfica apresenta aquíferos fraturados com poços tubulares cadastrados no SIAGAS.",
    "O processo minerário ANM está na fase de pesquisa e tem como substância principal o ouro.",
    "As unidades geológicas foram mapeadas na escala 1:250.000 com articulação de folhas CIM.",
]


def memoria_rss_mb():
    """Memória residente do processo atual em MB (Windows e Linux)."""

    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class _Contadores(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            contadores = _Contadores()
            contadores.cb = ctypes.sizeof(_Contadores)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(_Contadores),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            processo = kernel32.GetCurrentProcess()
            if psapi.GetProcessMemoryInfo(
                processo, ctypes.byref(contadores), contadores.cb
            ):
                return round(contadores.WorkingSetSize / (1024 * 1024), 1)
        else:
            texto = Path("/proc/self/status").read_text(encoding="utf-8")
            for linha in texto.splitlines():
                if linha.startswith("VmRSS:"):
                    return round(int(linha.split()[1]) / 1024, 1)
    except Exception:
        pass

    return None


def _percentil(valores, p):
    ordenados = sorted(valores)

    if not ordenados:
        return None

    indice = min(len(ordenados) - 1, max(0, int(round((p / 100) * (len(ordenados) - 1)))))
    return round(ordenados[indice], 2)


def medir(modelo, tokenizador, sha256, consulta, textos, repeticoes=5, warmup=2, top_n=20):
    os.environ["NEXUSGEO_RERANKER"] = "1"
    os.environ["NEXUSGEO_RERANKER_MODELO"] = str(Path(modelo).resolve())
    os.environ["NEXUSGEO_RERANKER_TOKENIZADOR"] = str(Path(tokenizador).resolve())
    os.environ["NEXUSGEO_RERANKER_SHA256"] = str(sha256).strip().lower()
    reranker_service._SESSAO_CACHE["chave"] = None
    reranker_service._SESSAO_CACHE["sessao"] = None
    reranker_service._TOKENIZADOR_CACHE["chave"] = None
    reranker_service._TOKENIZADOR_CACHE["tokenizador"] = None

    candidatos = [
        {"posicao": indice, "texto": texto}
        for indice, texto in enumerate(textos[: max(1, top_n)])
    ]
    rss_antes = memoria_rss_mb()
    tempos = []
    ultimo = None

    for rodada in range(max(0, warmup) + max(1, repeticoes)):
        inicio = time.perf_counter()
        ultimo = reranker_service.reordenar(
            consulta, candidatos, top_n=top_n
        )
        duracao_ms = (time.perf_counter() - inicio) * 1000.0

        if rodada >= warmup:
            tempos.append(duracao_ms)

    rss_depois = memoria_rss_mb()
    modelo_path = Path(modelo)
    tokenizador_path = Path(tokenizador)

    return {
        "ok": bool(ultimo and ultimo.get("ok")),
        "motivo": ultimo.get("motivo") if ultimo else "sem_resultado",
        "modelo_bytes": modelo_path.stat().st_size if modelo_path.exists() else None,
        "tokenizador_bytes": (
            tokenizador_path.stat().st_size if tokenizador_path.exists() else None
        ),
        "modelo_sha256": str(sha256),
        "repeticoes": repeticoes,
        "warmup": warmup,
        "top_n": len(candidatos),
        "latencia_ms": {
            "min": round(min(tempos), 2) if tempos else None,
            "p50": _percentil(tempos, 50),
            "p95": _percentil(tempos, 95),
            "max": round(max(tempos), 2) if tempos else None,
            "media": round(statistics.mean(tempos), 2) if tempos else None,
        },
        "rss_mb_antes": rss_antes,
        "rss_mb_depois": rss_depois,
        "rss_mb_delta": (
            round(rss_depois - rss_antes, 1)
            if rss_antes is not None and rss_depois is not None
            else None
        ),
        "ordenados": ultimo.get("ordenados") if ultimo else None,
        "pontuacoes": ultimo.get("pontuacoes") if ultimo else None,
        "observacao": "Medição técnica; ganho de qualidade exige benchmark GeoRAG-QA + conjunto interno PT-BR/EN.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Mede latência/memória do GeoReranker ONNX.")
    parser.add_argument("--modelo", required=True)
    parser.add_argument("--tokenizador", required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--consulta", default="Qual a geologia e a hidrogeologia da área de estudo?")
    parser.add_argument("--textos-json")
    parser.add_argument("--repeticoes", type=int, default=5)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--top-n", type=int, default=20)
    parser.add_argument("--saida-json")
    args = parser.parse_args(argv)

    textos = TEXTOS_PADRAO
    if args.textos_json:
        textos = json.loads(
            Path(args.textos_json).read_text(encoding="utf-8-sig")
        )

    relatorio = medir(
        args.modelo,
        args.tokenizador,
        args.sha256,
        args.consulta,
        textos,
        repeticoes=args.repeticoes,
        warmup=args.warmup,
        top_n=args.top_n,
    )

    if args.saida_json:
        destino = Path(args.saida_json)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return 0 if relatorio["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
