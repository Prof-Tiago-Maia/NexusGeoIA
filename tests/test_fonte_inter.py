"""Testes da fonte Inter embutida (SIL OFL 1.1) e do empacotamento dela."""

import pathlib
import unittest

from ui import fontes

RAIZ = pathlib.Path(__file__).resolve().parent.parent


class TestFonteInter(unittest.TestCase):
    """A interface não pode depender de CDN para a tipografia."""

    def test_arquivo_woff2_valido(self):
        caminho = fontes.caminho_da_fonte()

        self.assertTrue(caminho.is_file(), caminho)
        dados = caminho.read_bytes()

        self.assertEqual(dados[:4], b"wOF2")
        self.assertGreater(len(dados), 20_000)

    def test_css_usa_data_uri_sem_rede(self):
        css = fontes.css_fonte_inter()

        self.assertIn("<style>", css)
        self.assertIn("font-family:'Inter'", css)
        self.assertIn("data:font/woff2;base64,", css)
        self.assertIn("font-weight:100 900", css)
        self.assertNotIn("http", css)
        self.assertNotIn("fonts.gstatic", css)

    def test_sem_arquivo_volta_string_vazia(self):
        original = fontes.DIRETORIO_RELATIVO

        try:
            fontes.DIRETORIO_RELATIVO = pathlib.Path("assets") / "inexistente"
            fontes.css_fonte_inter.cache_clear()
            self.assertEqual(fontes.css_fonte_inter(), "")
        finally:
            fontes.DIRETORIO_RELATIVO = original
            fontes.css_fonte_inter.cache_clear()

    def test_licenca_ofl_presente(self):
        licenca = fontes.caminho_da_fonte().parent / "OFL.txt"
        texto = licenca.read_text(encoding="utf-8").upper()

        self.assertIn("SIL OPEN FONT LICENSE", texto)

    def test_tema_e_empacotamento_referenciam_a_fonte(self):
        config_toml = (RAIZ / ".streamlit" / "config.toml").read_text(
            encoding="utf-8"
        )
        self.assertIn('font = "Inter', config_toml)

        spec = (RAIZ / "packaging" / "assistente.spec").read_text(
            encoding="utf-8"
        )
        self.assertIn('(str(RAIZ / "assets"), "assets")', spec)

        coleta = (RAIZ / "packaging" / "coleta_interna.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('"assets"', coleta)

        build = (RAIZ / "packaging" / "build_portatil.ps1").read_text(
            encoding="utf-8"
        )
        self.assertIn('Join-Path $Raiz "assets"', build)

        launcher = (RAIZ / "launcher_desktop.py").read_text(encoding="utf-8")
        self.assertIn("assets/fonts/Inter-latin.woff2", launcher)


if __name__ == "__main__":
    unittest.main()
