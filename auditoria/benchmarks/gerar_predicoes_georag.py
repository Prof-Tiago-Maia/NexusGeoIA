r"""Gera predições do GeoRAG-QA com Ollama local (HF-1, Trilha A).

Executa uma amostra determinística do split de teste, usando os contextos do
próprio item como evidências numeradas [E-...], e grava um JSONL de predições
compatível com auditoria/benchmarks/georag_qa.py. Não altera o runtime do
aplicativo nem o bundle.

Uso:
    .\.venv\Scripts\python.exe auditoria\benchmarks\gerar_predicoes_georag.py --limite 30 \
      --modelo qwen3:4b --saida auditoria\relatorios\georag_trilha_a_2026-12-15_predicoes.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from auditoria.benchmarks import georag_qa
from config import OLLAMA_HOST

DIR_GEORAG = RAIZ / "auditoria" / "benchmarks" / "dados_externos" / "georag_qa"
ARQ_GEORAG = DIR_GEORAG / "georag_qa.jsonl"
ARQ_MANIFESTO = DIR_GEORAG / "split_manifest.json"

PROMPT_SISTEMA = (
    "You are a geoscience research assistant. Answer the question using ONLY "
    "the provided evidence. Every factual claim must cite the exact evidence "
    "marker such as [E-001]. If the evidence is insufficient, say so. Output "
    "only the final answer in English, with no reasoning or meta-commentary."
)


def _selecionar_ids(itens, limite, semente):
    por_id = {item["id"]: item for item in itens}
    manifesto = json.loads(ARQ_MANIFESTO.read_text(encoding="utf-8"))
    ids = [int(valor) for valor in manifesto.get("teste_ids") or [] if int(valor) in por_id]
    ids.sort(
        key=lambda valor: hashlib.sha256(
            f"{semente}:{valor}".encode("utf-8")
        ).hexdigest()
    )
    return ids[: int(limite)] if limite and limite > 0 else ids


def _montar_mensagens(item):
    evidencias = [
        f"[{evidencia['evidence_id']}] {evidencia['texto']}"
        for evidencia in georag_qa.contextos_com_evidencias(item["contextos"])
    ]
    usuario = (
        "EVIDENCE:\n" + "\n\n".join(evidencias)
        + "\n\nQUESTION:\n" + item["pergunta"]
    )
    return [
        {"role": "system", "content": PROMPT_SISTEMA},
        {"role": "user", "content": usuario},
    ]


def _conteudo_da_resposta(resposta):
    mensagem = (
        resposta.get("message")
        if isinstance(resposta, dict)
        else getattr(resposta, "message", None)
    ) or {}
    if isinstance(mensagem, dict):
        return str(mensagem.get("content") or "").strip()
    return str(getattr(mensagem, "content", "") or "").strip()


def gerar(limite, semente, modelo, saida, retomar=True):
    from ollama import Client

    itens = georag_qa.carregar_jsonl(ARQ_GEORAG)
    por_id = {item["id"]: item for item in itens}
    ids = _selecionar_ids(itens, limite=limite, semente=semente)
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    feitos = set()

    if retomar and saida.exists():
        for linha in saida.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                try:
                    feitos.add(int(json.loads(linha)["id"]))
                except (ValueError, KeyError, TypeError):
                    continue

    cliente = Client(host=OLLAMA_HOST, timeout=600.0)
    total = len(ids)

    with saida.open("a", encoding="utf-8") as arquivo:
        for numero, identificador in enumerate(ids, start=1):
            if identificador in feitos:
                print(f"[{numero}/{total}] id={identificador} já gerado; pulando")
                continue

            item = por_id[identificador]
            mensagens = _montar_mensagens(item)
            inicio = time.perf_counter()
            resposta = cliente.chat(
                model=modelo,
                messages=mensagens,
                think=False,
                options={
                    "temperature": 0,
                    "num_ctx": 8192,
                    "num_predict": 1024,
                },
            )
            tempo_ms = (time.perf_counter() - inicio) * 1000
            conteudo = _conteudo_da_resposta(resposta)
            registro = {
                "id": identificador,
                "resposta": conteudo,
                "modelo": modelo,
                "tempo_ms": round(tempo_ms, 2),
            }
            arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
            arquivo.flush()
            print(
                f"[{numero}/{total}] id={identificador} {tempo_ms:.0f} ms "
                f"chars={len(conteudo)}"
            )

    return len(ids)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gera predições da Trilha A do GeoRAG-QA.")
    parser.add_argument("--limite", type=int, default=30)
    parser.add_argument("--semente", type=int, default=42)
    parser.add_argument("--modelo", default="qwen3:4b")
    parser.add_argument(
        "--saida",
        default=str(
            RAIZ
            / "auditoria"
            / "benchmarks"
            / "dados_externos"
            / "georag_qa"
            / "trilha_a_predicoes_2026-12-15.jsonl"
        ),
    )
    parser.add_argument("--sem-retomar", action="store_true")
    args = parser.parse_args(argv)
    total = gerar(
        args.limite,
        args.semente,
        args.modelo,
        args.saida,
        retomar=not args.sem_retomar,
    )
    print(f"Concluído: {total} itens selecionados; predições em {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
