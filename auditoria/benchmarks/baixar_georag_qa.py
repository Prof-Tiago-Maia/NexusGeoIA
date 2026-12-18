r"""Baixa o Parquet original do GeoRAG-QA para diretório ignorado pelo git.

Uso de desenvolvimento (rede apenas nesta etapa; o benchmark roda offline):

    .\.venv\Scripts\python.exe auditoria\benchmarks\baixar_georag_qa.py

O arquivo vai para `auditoria/benchmarks/dados_externos/georag_qa/`, que está
no `.gitignore`, e NUNCA deve ir para o bundle ou para o controle de versão.
Licença do dataset: CC-BY-NC-4.0 (uso somente não comercial/pesquisa).
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

URL_PARQUET = (
    "https://huggingface.co/datasets/GeoGPT-Research-Project/GeoRAG-QA/"
    "resolve/main/data/data-00000-of-00001.parquet"
)
DESTINO_PADRAO = (
    Path(__file__).resolve().parent / "dados_externos" / "georag_qa"
    / "data-00000-of-00001.parquet"
)
LICENCA = "CC-BY-NC-4.0"
ATRIBUICAO = "GeoGPT-Research-Project/GeoRAG-QA — Copyright (c) 2025 Zhejiang Lab"


def _sha256(caminho):
    digest = hashlib.sha256()

    with Path(caminho).open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1 << 20), b""):
            digest.update(bloco)

    return digest.hexdigest()


def baixar(destino=None, url=URL_PARQUET):
    destino = Path(destino or DESTINO_PADRAO)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_suffix(destino.suffix + ".part")
    requisicao = urllib.request.Request(
        url, headers={"User-Agent": "NexusGeoIA-benchmark-offline/1.0"}
    )

    with urllib.request.urlopen(requisicao, timeout=120) as resposta:
        with temporario.open("wb") as arquivo:
            while True:
                bloco = resposta.read(1 << 16)
                if not bloco:
                    break
                arquivo.write(bloco)

    temporario.replace(destino)
    return {
        "destino": str(destino),
        "bytes": destino.stat().st_size,
        "sha256": _sha256(destino),
        "licenca": LICENCA,
        "atribuicao": ATRIBUICAO,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Baixa o Parquet do GeoRAG-QA.")
    parser.add_argument("--destino", default=str(DESTINO_PADRAO))
    parser.add_argument("--url", default=URL_PARQUET)
    args = parser.parse_args(argv)
    print(f"Dataset {LICENCA} — uso somente pesquisa/avaliação não comercial.")
    print(ATRIBUICAO)
    meta = baixar(args.destino, args.url)
    print(f"Baixado: {meta['destino']} ({meta['bytes']} bytes)")
    print(f"SHA-256: {meta['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
