"""Guarda de acessibilidade do painel (auditoria axe/WCAG AA em 1366x768).

A auditoria encontrou um único defeito real: texto branco sobre o azul
primário (#00B4D8) rendia 2,46:1 e o estado desabilitado 3,43:1. O fundo
dos botões primários foi para #00738A (5,3:1). Este teste impede que a
regra desapareça sem que a auditoria seja refeita.
"""

import pathlib
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent


class TestContrasteBotoesPrimarios(unittest.TestCase):
    def setUp(self):
        self.fonte = (RAIZ / "app.py").read_text(encoding="utf-8")

    def test_fundo_acessivel_nos_estados_do_botao(self):
        self.assertIn('[data-testid="stBaseButton-primary"]', self.fonte)
        self.assertIn("background-color: #00738A !important", self.fonte)
        self.assertIn("background-color: #005F73 !important", self.fonte)

    def test_regra_vive_no_bloco_de_css_renderizado(self):
        # O bloco do CSS_INTERFACE (st.html) não chega ao DOM; a regra
        # precisa estar no <style> renderizado por st.markdown.
        inicio = self.fonte.index("/* 4. Acessibilidade (axe/WCAG AA)")
        trecho = self.fonte[inicio:inicio + 900]
        self.assertIn("stBaseButton-primary", trecho)
        self.assertLess(inicio, self.fonte.index("</style>", inicio))


if __name__ == "__main__":
    unittest.main()