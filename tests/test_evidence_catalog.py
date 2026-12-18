"""Testes unitários para o empacotamento por orçamento de tokens em core/evidence_catalog.py."""

import unittest

from core.evidence_catalog import (
    LIMITE_TOKENS_CATALOGO_PADRAO,
    empacotar_catalogo,
)


class TestEmpacotarCatalogo(unittest.TestCase):
    """Garante o rodízio por fonte e o respeito ao orçamento de tokens."""

    def test_catalogo_vazio_ou_invalido(self):
        self.assertEqual(empacotar_catalogo([]), ([], 0))
        self.assertEqual(empacotar_catalogo(None), ([], 0))
        self.assertEqual(empacotar_catalogo(["invalido", 123]), ([], 0))

    def test_catalogo_dentro_do_limite_preserva_todos(self):
        itens = [
            {"evidence_id": "E-SGB-1", "titulo": "A"},
            {"evidence_id": "E-ANA-1", "titulo": "B"},
        ]
        selecionados, cortados = empacotar_catalogo(itens, limite_tokens=100)
        self.assertEqual(selecionados, itens)
        self.assertEqual(cortados, 0)

    def test_rodizio_evita_monopolio_de_uma_fonte_e_preserva_ordem(self):
        itens = [
            {"evidence_id": "E-SGB-1", "texto": "x" * 20},
            {"evidence_id": "E-SGB-2", "texto": "x" * 20},
            {"evidence_id": "E-SGB-3", "texto": "x" * 20},
            {"evidence_id": "E-ANA-1", "texto": "y" * 20},
            {"evidence_id": "E-ANM-1", "texto": "z" * 20},
        ]
        # Com custo unitário = 10 caracteres e limite = 8 tokens (32 chars),
        # cabem 3 itens: 1º de SGB, 1º de ANA, 1º de ANM, cortando SGB-2 e SGB-3.
        selecionados, cortados = empacotar_catalogo(
            itens,
            limite_tokens=8,
            custo=lambda _item: 10,
        )
        ids = [item["evidence_id"] for item in selecionados]
        self.assertEqual(ids, ["E-SGB-1", "E-ANA-1", "E-ANM-1"])
        self.assertEqual(cortados, 2)

    def test_limite_nao_positivo_corta_tudo(self):
        itens = [{"evidence_id": "E-SGB-1"}, {"evidence_id": "E-ANA-1"}]
        self.assertEqual(empacotar_catalogo(itens, limite_tokens=0), ([], 2))
        self.assertEqual(empacotar_catalogo(itens, limite_tokens=-5), ([], 2))

    def test_limite_invalido_usa_padrao(self):
        itens = [{"evidence_id": "E-SGB-1", "titulo": "ok"}]
        selecionados, cortados = empacotar_catalogo(itens, limite_tokens="invalido")
        self.assertEqual(LIMITE_TOKENS_CATALOGO_PADRAO, 8000)
        self.assertEqual(selecionados, itens)
        self.assertEqual(cortados, 0)


if __name__ == "__main__":
    unittest.main()
