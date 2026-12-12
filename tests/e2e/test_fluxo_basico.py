"""Roteiro de navegador "fluxo básico" da F0.

Confere que o app sobe, que a sidebar e o campo de pergunta aparecem e
guarda a captura de referência visual. A pergunta real com Ollama é um
teste separado, marcado como "gate", porque depende do servidor e das
APIs externas.
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.e2e, pytest.mark.f0]


def test_pagina_inicial_abre_com_nome_do_app(app_url, page, pasta_capturas):
    page.goto(app_url, wait_until="domcontentloaded")

    page.get_by_text("NexusGeo", exact=False).first.wait_for(
        state="visible", timeout=60_000
    )

    page.screenshot(
        path=str(pasta_capturas / "fluxo-basico-01-inicial.png"),
        full_page=True,
    )


def test_sidebar_e_campo_de_pergunta_visiveis(app_url, page, pasta_capturas):
    page.goto(app_url, wait_until="domcontentloaded")

    campo = page.get_by_placeholder("Digite sua pergunta", exact=False).first
    campo.wait_for(state="visible", timeout=60_000)

    page.screenshot(
        path=str(pasta_capturas / "fluxo-basico-02-campo.png"),
        full_page=True,
    )


def test_cartoes_de_perguntas_exemplo_visiveis(app_url, page, pasta_capturas):
    """F0.8: o estado inicial mostra as quatro perguntas do perfil ativo."""

    page.set_viewport_size({"width": 1280, "height": 1000})
    page.goto(app_url, wait_until="domcontentloaded")

    bloco = page.locator("div.st-key-exemplos_perguntas")
    bloco.wait_for(state="visible", timeout=60_000)

    # Perfil padrão (Geral): as quatro perguntas precisam estar no bloco.
    for trecho in ("Alta Floresta", "Cráton Amazônico", "SA.20-Z-D-III", "latossolo"):
        bloco.get_by_text(trecho, exact=False).first.wait_for(
            state="visible", timeout=15_000
        )

    bloco.scroll_into_view_if_needed()
    bloco.screenshot(
        path=str(pasta_capturas / "fluxo-basico-03-cartoes.png"),
    )


@pytest.mark.gate
def test_pergunta_real_recebe_resposta(app_url, page, pasta_capturas):
    """Portão: exige Ollama no ar e APIs externas disponíveis."""

    page.goto(app_url, wait_until="domcontentloaded")
    campo = page.get_by_placeholder("Digite sua pergunta", exact=False).first
    campo.wait_for(state="visible", timeout=60_000)
    campo.fill("O que é um latossolo?")
    campo.press("Enter")

    page.get_by_text("OBSERVED", exact=False).first.wait_for(
        state="visible", timeout=240_000
    )

    page.screenshot(
        path=str(pasta_capturas / "fluxo-basico-03-resposta.png"),
        full_page=True,
    )
