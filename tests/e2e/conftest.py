"""Fixtures dos roteiros de navegador (kit de auditoria, F0.6).

Sobe o app real com "streamlit run app.py" numa porta dedicada, usando
diretório de dados e banco temporários, e encerra o processo no fim.
O Ollama não é iniciado aqui: quem roda o roteiro decide se ele já está
no ar (modo real) ou se o teste usa apenas a interface (modo offline).
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
PORTA_E2E = 8599
URL_E2E = f"http://127.0.0.1:{PORTA_E2E}"
TEMPO_LIMITE_BOOT = 90.0


def _porta_livre(porta):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as soquete:
        return soquete.connect_ex(("127.0.0.1", porta)) != 0


def _pagina_respondendo(url):
    try:
        with urllib.request.urlopen(url, timeout=2) as resposta:
            return resposta.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


@pytest.fixture(scope="session")
def app_url(tmp_path_factory):
    """Sobe o app uma vez por sessão e devolve a URL base."""

    if not _porta_livre(PORTA_E2E):
        pytest.skip(f"porta {PORTA_E2E} ocupada; encerre o processo e repita")

    base_dados = tmp_path_factory.mktemp("e2e_dados")
    ambiente = os.environ.copy()

    # O app não pode herdar o marcador do pytest: o boot do Ollama é
    # desligado quando PYTEST_CURRENT_TEST existe, e aqui queremos o app
    # real. O banco aponta para um temporário, como manda a guarda.
    ambiente.pop("PYTEST_CURRENT_TEST", None)
    ambiente["ASSISTENTE_DATA_DIR"] = str(base_dados)
    ambiente["NEXUSGEO_DB_PATH"] = str(base_dados / "nexusgeoia.db")
    ambiente["PYTHONUTF8"] = "1"

    comando = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "app.py",
        "--server.port",
        str(PORTA_E2E),
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
    ]

    processo = subprocess.Popen(
        comando,
        cwd=str(RAIZ),
        env=ambiente,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    limite = time.monotonic() + TEMPO_LIMITE_BOOT

    try:
        while time.monotonic() < limite:
            if processo.poll() is not None:
                saida = processo.stdout.read() if processo.stdout else ""
                pytest.fail(f"streamlit terminou no boot: {saida[-2000:]}")

            if _pagina_respondendo(URL_E2E):
                break

            time.sleep(0.5)
        else:
            pytest.fail(f"streamlit não respondeu em {TEMPO_LIMITE_BOOT:.0f} s")

        yield URL_E2E
    finally:
        processo.terminate()

        try:
            processo.wait(timeout=15)
        except subprocess.TimeoutExpired:
            processo.kill()
            processo.wait(timeout=10)


@pytest.fixture(scope="session")
def pasta_capturas():
    """Pasta versionável das capturas da fase corrente."""

    fase = os.getenv("NEXUSGEO_E2E_FASE", "f0").strip() or "f0"
    pasta = RAIZ / "auditoria" / "capturas" / fase
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta
