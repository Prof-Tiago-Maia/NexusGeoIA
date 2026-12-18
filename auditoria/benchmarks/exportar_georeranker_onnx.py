"""Exporta o GeoReranker (MIT) para ONNX — utilitário de desenvolvimento (HF-2).

Este script NÃO faz parte do runtime e não é importado pelo aplicativo. Deve
ser executado em ambiente de desenvolvimento separado, com PyTorch,
transformers, tokenizers, sentencepiece, onnx e onnxruntime (não adicionar
essas dependências ao requirements.txt de produção):

    uv venv build/spike_reranker/venv --python 3.14
    uv pip install --python build/spike_reranker/venv/Scripts/python.exe torch --index-url https://download.pytorch.org/whl/cpu
    uv pip install --python build/spike_reranker/venv/Scripts/python.exe transformers tokenizers sentencepiece onnx onnxruntime
    build/spike_reranker/venv/Scripts/python.exe auditoria/benchmarks/exportar_georeranker_onnx.py --quantizar

Licença do GeoReranker: MIT (base BAAI/bge-m3, MIT). O modelo exportado não
deve ser adicionado ao bundle; fica em cache do usuário com SHA-256.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

REPO_PADRAO = "GeoGPT-Research-Project/GeoReranker"


def _sha256(caminho):
    digest = hashlib.sha256()

    with Path(caminho).open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1 << 20), b""):
            digest.update(bloco)

    return digest.hexdigest()


def exportar(repo, saida, quantizar=False, opset=17):
    try:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
    except ImportError as erro:
        raise RuntimeError(
            "Ambiente de desenvolvimento sem torch/transformers. "
            "Este script não roda no runtime do NexusGeo IA."
        ) from erro

    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)

    tokenizador = AutoTokenizer.from_pretrained(repo, use_fast=True)
    modelo = AutoModelForSequenceClassification.from_pretrained(repo)
    modelo.eval()

    salvo_tokenizador = tokenizador.save_pretrained(saida)
    tokenizer_json = saida / "tokenizer.json"

    if not tokenizer_json.exists():
        # Tokenizadores fast normalmente gravam tokenizer.json; se não houver,
        # tenta obter o backend serializado explicitamente.
        backend = getattr(tokenizador, "backend_tokenizer", None)
        if backend is not None:
            tokenizer_json.write_text(backend.to_str(), encoding="utf-8")

    if not tokenizer_json.exists():
        raise RuntimeError(
            "Não foi possível gerar tokenizer.json em " + str(saida)
        )

    class _Wrapper(torch.nn.Module):
        def __init__(self, interno):
            super().__init__()
            self.interno = interno

        def forward(self, input_ids, attention_mask):
            return self.interno(
                input_ids=input_ids,
                attention_mask=attention_mask,
            ).logits

    modelo_wrapper = _Wrapper(modelo).eval()
    exemplo = tokenizador(
        ["pergunta de exemplo", "texto candidato de exemplo"],
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=32,
    )
    fp32 = saida / "model_fp32.onnx"

    with torch.no_grad():
        torch.onnx.export(
            modelo_wrapper,
            (exemplo["input_ids"], exemplo["attention_mask"]),
            str(fp32),
            input_names=["input_ids", "attention_mask"],
            output_names=["logits"],
            dynamic_axes={
                "input_ids": {0: "batch", 1: "sequence"},
                "attention_mask": {0: "batch", 1: "sequence"},
                "logits": {0: "batch"},
            },
            opset_version=opset,
            dynamo=False,
            # Mantém os pesos dentro de um único .onnx (sem sidecars
            # externos); a quantização gera o model.onnx final leve.
            external_data=False,
        )

    final = saida / "model.onnx"

    if quantizar:
        try:
            from onnxruntime.quantization import QuantType, quantize_dynamic
        except ImportError as erro:
            raise RuntimeError(
                "Quantização dinâmica exige o pacote onnx no ambiente de desenvolvimento."
            ) from erro

        quantize_dynamic(
            str(fp32),
            str(final),
            weight_type=QuantType.QInt8,
        )
    else:
        shutil.copyfile(fp32, final)

    metadados = {
        "repo": repo,
        "licenca": "MIT",
        "opset": opset,
        "quantizado": bool(quantizar),
        "tokenizer_json": str(tokenizer_json),
        "tokenizer_arquivos": sorted(salvo_tokenizador),
        "modelo_onnx": str(final),
        "modelo_bytes": final.stat().st_size,
        "modelo_sha256": _sha256(final),
        "fp32_bytes": fp32.stat().st_size,
        "fp32_sha256": _sha256(fp32),
        "aviso": "Modelo de desenvolvimento; não empacotar no bundle do NexusGeo IA.",
    }
    (saida / "metadados.json").write_text(
        json.dumps(metadados, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return metadados


def main(argv=None):
    parser = argparse.ArgumentParser(description="Exporta GeoReranker para ONNX (dev).")
    parser.add_argument("--repo", default=REPO_PADRAO)
    parser.add_argument(
        "--saida",
        default=str(Path("build") / "spike_reranker" / "georeranker_onnx"),
    )
    parser.add_argument("--quantizar", action="store_true")
    parser.add_argument("--opset", type=int, default=17)
    args = parser.parse_args(argv)

    try:
        metadados = exportar(
            args.repo, args.saida, quantizar=args.quantizar, opset=args.opset
        )
    except Exception as erro:  # noqa: BLE001 - diagnóstico de ambiente dev
        print(f"Falha na exportação: {erro}", file=sys.stderr)
        return 1

    print(json.dumps(metadados, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
