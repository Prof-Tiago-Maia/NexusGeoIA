r"""Mede o efeito das otimizações de geração da Etapa 5 (§8).

Sem rede externa; quando --com-ollama é informado, usa o servidor Ollama
local para medir latência de uma chamada fria e de um cache hit. O script
não é importado pelo aplicativo.

Uso:
    .\.venv\Scripts\python.exe auditoria\benchmarks\medir_geracao.py
    .\.venv\Scripts\python.exe auditoria\benchmarks\medir_geracao.py --com-ollama --modelo qwen3:4b
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from core import prompt_manager
from services import generation_optim, llm_service

DADOS_VAZIOS = {
    "documentos": {"trechos": []},
    "sgb": {},
    "ana": {},
    "siagas": {},
    "macrostrat": {},
    "geossit": {},
    "geosgb": {},
    "anm": {},
    "web": {},
    "openalex": {},
    "usgs": {},
    "intl_geo": {},
}

DADOS_REAIS = {
    "sgb": {
        "registros": [
            {
                "titulo": "Projeto Ouro Apuí",
                "municipio": "Apuí",
                "uf": "AM",
                "resumo": "Ocorrência de ouro em veios de quartzo.",
            }
        ]
    },
    "documentos": {
        "trechos": [
            {
                "documento": "relatorio_apui.pdf",
                "pagina": 4,
                "ordem_no_arquivo": 1,
                "texto": "Teor médio observado de 2,5 g/t Au em veios de quartzo.",
            }
        ]
    },
}


def medir_prompt():
    vazio = prompt_manager.montar_prompt_sistema(DADOS_VAZIOS)
    real = prompt_manager.montar_prompt_sistema(DADOS_REAIS)
    return {
        "prompt_fontes_vazias_chars": len(vazio),
        "prompt_com_fontes_reais_chars": len(real),
        "prompt_fontes_vazias_aprox_tokens": round(len(vazio) / 4),
        "prompt_com_fontes_reais_aprox_tokens": round(len(real) / 4),
    }


def medir_orcamento():
    return {
        "factual_curta_sem_dados": generation_optim.orcamento_saida(
            "Explique a diferença entre latossolo e argissolo."
        ),
        "factual_com_dados": generation_optim.orcamento_saida(
            "Qual a geologia da área?", DADOS_REAIS
        ),
        "pergunta_ampla": generation_optim.orcamento_saida(
            "Resuma a geologia regional em detalhes."
        ),
    }


def medir_cache(modelo, pergunta):
    generation_optim.limpar_cache_sintese()
    os.environ["NEXUSGEO_CACHE_SINTESE"] = "1"
    inicio = time.perf_counter()
    primeira = llm_service.gerar_resposta(
        pergunta,
        prompt_sistema="Responda de forma objetiva, em uma frase.",
        modelo=modelo,
    )
    tempo_frio_ms = (time.perf_counter() - inicio) * 1000
    inicio = time.perf_counter()
    segunda = llm_service.gerar_resposta(
        pergunta,
        prompt_sistema="Responda de forma objetiva, em uma frase.",
        modelo=modelo,
    )
    tempo_cache_ms = (time.perf_counter() - inicio) * 1000
    return {
        "ok": bool(primeira) and primeira == segunda,
        "erro": llm_service.eh_resposta_erro(primeira),
        "tempo_frio_ms": round(tempo_frio_ms, 2),
        "tempo_cache_ms": round(tempo_cache_ms, 2),
        "ganho_percentual": (
            round((1 - tempo_cache_ms / tempo_frio_ms) * 100, 2)
            if tempo_frio_ms > 0
            else None
        ),
        "tamanho_resposta": len(primeira or ""),
        "resposta_preview": str(primeira or "")[:160],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Mede otimizações de geração (§8).")
    parser.add_argument("--com-ollama", action="store_true")
    parser.add_argument("--modelo", default="qwen3:4b")
    parser.add_argument(
        "--pergunta",
        default="Responda em uma frase: o que é um aquífero?",
    )
    parser.add_argument("--saida-json")
    args = parser.parse_args(argv)

    relatorio = {
        "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prompt": medir_prompt(),
        "orcamento_saida": medir_orcamento(),
        "cache_ollama": None,
    }

    if args.com_ollama:
        relatorio["cache_ollama"] = medir_cache(args.modelo, args.pergunta)

    if args.saida_json:
        destino = Path(args.saida_json)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
