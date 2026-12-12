r"""Mede a latência do fluxo completo de uma pergunta (kit de auditoria, F0.6).

Roda core.assistant.responder SEM Streamlit, com banco e diretório de dados
temporários (a guarda DB_INTOCADO continua valendo), e grava:

* JSON com cada execução (tempo total, primeiro token, etapas, modelo em VRAM);
* resumo em Markdown com p50/p95 por pergunta e agregado.

Uso:
    .\.venv\Scripts\python.exe auditoria/medir_latencia.py --repetir 3
    .\.venv\Scripts\python.exe auditoria/medir_latencia.py --perfil cpu --repetir 1

O tempo por etapa vem dos eventos de progresso (progress_service.ETAPA_*);
além disso, /api/ps é lido antes e depois de cada execução para registrar
size, size_vram e expires_at, contando carregamentos do modelo.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# O script vive em auditoria/; a raiz precisa entrar no sys.path para que
# "config", "core" e "services" sejam importáveis como no app.
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

PASTA_RELATORIOS = RAIZ / "auditoria" / "relatorios"
PERGUNTAS_PADRAO = RAIZ / "auditoria" / "perguntas.json"
TEMPO_LIMITE_PS = 2.0


def _configurar_ambiente_temporario():
    """Aponta banco e dados para um diretório temporário antes de importar o app."""

    base = Path(tempfile.mkdtemp(prefix="nexusgeo_auditoria_"))
    os.environ.setdefault("ASSISTENTE_DATA_DIR", str(base))
    os.environ.setdefault("NEXUSGEO_DB_PATH", str(base / "nexusgeoia.db"))
    return base


def _requisitar_json(url):
    try:
        with urllib.request.urlopen(url, timeout=TEMPO_LIMITE_PS) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError):
        return None


def _estado_ps(host):
    """Lê /api/ps e devolve os modelos carregados, com tamanho e VRAM."""

    dados = _requisitar_json(f"{str(host).rstrip('/')}/api/ps")

    if not isinstance(dados, dict):
        return {"disponivel": False, "modelos": []}

    modelos = []

    for item in dados.get("models") or []:
        if not isinstance(item, dict):
            continue

        modelos.append(
            {
                "nome": str(item.get("name") or ""),
                "size": item.get("size"),
                "size_vram": item.get("size_vram"),
                "expires_at": item.get("expires_at"),
            }
        )

    return {"disponivel": True, "modelos": modelos}


def _modelo_carregado(estado, modelo):
    """Diz se o modelo medido já estava carregado antes da pergunta."""

    alvo = str(modelo or "").split(":")[0].lower()

    for item in estado.get("modelos") or []:
        nome = str(item.get("nome") or "").split(":")[0].lower()

        if nome and (nome == alvo or nome.startswith(alvo) or alvo.startswith(nome)):
            return True

    return False


def _percentil(valores, fracao):
    """Percentil simples por posição (amostra pequena, sem interpolação)."""

    if not valores:
        return None

    ordenados = sorted(valores)
    indice = min(len(ordenados) - 1, max(0, round(fracao * (len(ordenados) - 1))))
    return ordenados[indice]


def _resumir(valores):
    if not valores:
        return {"n": 0, "p50": None, "p95": None, "min": None, "max": None}

    return {
        "n": len(valores),
        "p50": _percentil(valores, 0.50),
        "p95": _percentil(valores, 0.95),
        "min": min(valores),
        "max": max(valores),
    }


def _medir_uma(responder, pergunta, modelo, host):
    """Executa uma pergunta e devolve as marcas de tempo e o estado do modelo."""

    marcas = {"inicio": time.perf_counter()}
    etapas = []

    def ao_token(_texto):
        if "primeiro_token" not in marcas:
            marcas["primeiro_token"] = time.perf_counter()

    def progresso(etapa, _fracao=None, _detalhe=""):
        if not etapas or etapas[-1][0] != etapa:
            etapas.append((etapa, time.perf_counter()))

    fontes = dict(pergunta.get("fontes") or {})
    antes = _estado_ps(host)

    erro = ""
    resposta = ""
    fonte = ""

    try:
        resultado = responder(
            pergunta.get("pergunta") or "",
            modelo=modelo,
            idioma=pergunta.get("idioma") or "pt",
            limite=int(pergunta.get("limite") or 5),
            progresso=progresso,
            ao_token=ao_token,
            **fontes,
        )
        resposta = str(resultado.get("resposta") or "")
        fonte = str(resultado.get("fonte") or "")
    except Exception as falha:  # noqa: BLE001 - a auditoria registra e segue
        erro = f"{type(falha).__name__}: {falha}"

    fim = time.perf_counter()
    depois = _estado_ps(host)

    duracoes = []

    for indice, (etapa, instante) in enumerate(etapas):
        limite = etapas[indice + 1][1] if indice + 1 < len(etapas) else fim
        duracoes.append({"etapa": etapa, "ms": round((limite - instante) * 1000, 1)})

    return {
        "total_ms": round((fim - marcas["inicio"]) * 1000, 1),
        "primeiro_token_ms": (
            round((marcas["primeiro_token"] - marcas["inicio"]) * 1000, 1)
            if "primeiro_token" in marcas
            else None
        ),
        "etapas": duracoes,
        "carregou_modelo": (
            not _modelo_carregado(antes, modelo) and _modelo_carregado(depois, modelo)
        ),
        "modelo_antes": antes,
        "modelo_depois": depois,
        "tamanho_resposta": len(resposta),
        "fonte": fonte,
        "erro": erro,
    }


def _montar_markdown(relatorio):
    linhas = [
        f"# Latência — fase {relatorio['fase']} ({relatorio['perfil']})",
        "",
        f"- Gerado em: {relatorio['gerado_em']}",
        f"- Modelo: {relatorio['modelo']}",
        f"- Host: {relatorio['host']}",
        f"- Repetições por pergunta: {relatorio['repetir']}",
        f"- Banco: {relatorio['banco']} (temporário, guarda DB_INTOCADO)",
        "",
        "## p50/p95 por pergunta",
        "",
        "| Pergunta | p50 total | p95 total | p50 1º token | Carregou modelo | Erros |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for item in relatorio["perguntas"]:
        resumo = item["resumo"]
        linhas.append(
            "| {id} | {p50} ms | {p95} ms | {tok} ms | {carregou} | {erros} |".format(
                id=item["id"],
                p50=resumo["total"]["p50"],
                p95=resumo["total"]["p95"],
                tok=resumo["primeiro_token"]["p50"],
                carregou=item["carregamentos"],
                erros=len(item["erros"]),
            )
        )

    agregado = relatorio["resumo_geral"]

    linhas += [
        "",
        "## Agregado",
        "",
        f"- Execuções: {agregado['execucoes']}",
        f"- p50 total: {agregado['total']['p50']} ms",
        f"- p95 total: {agregado['total']['p95']} ms",
        f"- p50 do primeiro token: {agregado['primeiro_token']['p50']} ms",
        f"- Carregamentos do modelo: {agregado['carregamentos']}",
        f"- Erros: {agregado['erros']}",
        "",
        "## Limitações desta medição",
        "",
        "- Tokens de prompt ainda não são medidos: a telemetria por fonte entra na F1.",
        "- O perfil de hardware é declarado no argumento --perfil; não é detectado.",
        "- Carregamento do modelo é inferido por /api/ps antes/depois da pergunta.",
        "",
    ]

    return "\n".join(linhas)


def executar(args):
    base = _configurar_ambiente_temporario()

    from config import OLLAMA_HOST, OLLAMA_MODEL
    from core.assistant import responder
    from services.llm_service import modelo_padrao_do_sistema

    host = args.host or OLLAMA_HOST
    modelo = args.modelo or modelo_padrao_do_sistema() or OLLAMA_MODEL
    perguntas = json.loads(Path(args.perguntas).read_text(encoding="utf-8"))["perguntas"]

    limite_perguntas = max(0, int(getattr(args, "limite_perguntas", 0) or 0))

    if limite_perguntas:
        perguntas = perguntas[:limite_perguntas]

    registros = []
    todas_totais = []
    todos_primeiros = []
    carregamentos = 0
    erros = 0

    for pergunta in perguntas:
        medidas = []
        mensagens_erro = []

        for _ in range(max(1, args.repetir)):
            medida = _medir_uma(responder, pergunta, modelo, host)
            medidas.append(medida)
            todas_totais.append(medida["total_ms"])

            if medida["primeiro_token_ms"] is not None:
                todos_primeiros.append(medida["primeiro_token_ms"])

            if medida["carregou_modelo"]:
                carregamentos += 1

            if medida["erro"]:
                erros += 1
                mensagens_erro.append(medida["erro"])

            print(
                f"[{pergunta['id']}] {medida['total_ms']:.0f} ms "
                f"(1º token {medida['primeiro_token_ms']})",
                flush=True,
            )

        registros.append(
            {
                "id": pergunta["id"],
                "pergunta": pergunta["pergunta"],
                "idioma": pergunta.get("idioma") or "pt",
                "fontes": pergunta.get("fontes") or {},
                "medidas": medidas,
                "resumo": {
                    "total": _resumir([m["total_ms"] for m in medidas]),
                    "primeiro_token": _resumir(
                        [m["primeiro_token_ms"] for m in medidas if m["primeiro_token_ms"] is not None]
                    ),
                },
                "carregamentos": sum(1 for m in medidas if m["carregou_modelo"]),
                "erros": mensagens_erro,
            }
        )

    agora = datetime.now()
    relatorio = {
        "gerado_em": agora.strftime("%Y-%m-%d %H:%M:%S"),
        "fase": args.fase,
        "perfil": args.perfil,
        "modelo": modelo,
        "host": host,
        "repetir": args.repetir,
        "banco": os.environ.get("NEXGEO_DB_PATH_PARA_RELATORIO")
        or os.environ.get("NEXUSGEO_DB_PATH", ""),
        "perguntas": registros,
        "resumo_geral": {
            "execucoes": len(todas_totais),
            "total": _resumir(todas_totais),
            "primeiro_token": _resumir(todos_primeiros),
            "carregamentos": carregamentos,
            "erros": erros,
        },
        "base_temporaria": str(base),
    }

    PASTA_RELATORIOS.mkdir(parents=True, exist_ok=True)
    saida = Path(args.saida) if args.saida else PASTA_RELATORIOS / f"{agora:%Y-%m-%d}-{args.fase}-latencia.json"
    saida.write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    markdown = saida.with_suffix(".md")
    markdown.write_text(_montar_markdown(relatorio), encoding="utf-8")

    print(f"JSON: {saida}")
    print(f"Markdown: {markdown}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Mede a latência do fluxo completo.")
    parser.add_argument("--perguntas", default=str(PERGUNTAS_PADRAO))
    parser.add_argument("--repetir", type=int, default=3)
    parser.add_argument("--fase", default="f0")
    parser.add_argument("--perfil", default="cpu_gpu", choices=["cpu", "cpu_gpu"])
    parser.add_argument("--modelo", default="")
    parser.add_argument("--host", default="")
    parser.add_argument("--saida", default="")
    parser.add_argument(
        "--limite-perguntas",
        type=int,
        default=0,
        help="Mede apenas as N primeiras perguntas (0 = todas).",
    )
    args = parser.parse_args(argv)

    return executar(args)


if __name__ == "__main__":
    sys.exit(main())
