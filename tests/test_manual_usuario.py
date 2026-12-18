"""Testes unitários da documentação oficial bilíngue ilustrada e resolução Base64."""

import re
import tempfile
import unittest
from pathlib import Path

from ui import sidebar as ui_sidebar
from utils.i18n import TEXTOS_I18N, t


class TestManualUsuarioBilíngue(unittest.TestCase):
    """Valida caminhos, imagens reais e conversão Base64 offline-ready."""

    def test_chaves_i18n_do_guia_existem_nos_dois_idiomas(self):
        chaves = (
            "sidebar_guia_botao",
            "ajuda_sidebar_guia",
            "modal_guia_titulo",
            "modal_guia_baixar_md",
            "modal_guia_indisponivel",
        )
        for chave in chaves:
            self.assertIn(chave, TEXTOS_I18N["pt"])
            self.assertIn(chave, TEXTOS_I18N["en"])

        self.assertIn("Guia & Tutorial", t("sidebar_guia_botao", "pt"))
        self.assertIn("Guide & Tutorial", t("sidebar_guia_botao", "en"))

    def test_caminhos_dos_manuais_existem(self):
        pt = ui_sidebar.caminho_manual_usuario("pt")
        en = ui_sidebar.caminho_manual_usuario("en")

        self.assertEqual(pt.name, "MANUAL_USUARIO.md")
        self.assertEqual(en.name, "USER_GUIDE.md")
        self.assertTrue(pt.is_file(), f"Manual PT-BR ausente: {pt}")
        self.assertTrue(en.is_file(), f"Manual EN ausente: {en}")

    def test_carregar_manual_ilustrado_converte_todas_imagens_em_base64(self):
        for idioma, subpasta in (("pt", "images/pt-br/"), ("en", "images/en/")):
            manual = ui_sidebar.carregar_manual_ilustrado(idioma=idioma)
            self.assertTrue(manual["ok"], f"Falha ao carregar manual {idioma}")
            self.assertTrue(manual["conteudo_bruto"])
            self.assertNotIn(
                f"]({subpasta}",
                manual["conteudo_markdown"],
                f"Caminho relativo não convertido em {idioma}",
            )
            uris = re.findall(
                r"data:image/png;base64,[A-Za-z0-9+/=]+",
                manual["conteudo_markdown"],
            )
            self.assertEqual(
                len(uris),
                6,
                f"Esperadas 6 imagens Base64 em {idioma}, obtidas {len(uris)}",
            )
            imgs_html = re.findall(
                r'<img src="data:image/png;base64,[A-Za-z0-9+/=]+"',
                manual["conteudo_exibicao"],
            )
            self.assertEqual(len(imgs_html), 6)

    def test_guias_tem_cores_de_campos_e_seis_passos_numerados(self):
        marcadores = {
            "pt": ("Legenda de cores", "Passo {} —", "Mapa da tela Consulta"),
            "en": ("Colour legend", "Step {} —", "Query screen map"),
        }
        for idioma, (legenda, passo, mapa) in marcadores.items():
            with self.subTest(idioma=idioma):
                caminho = ui_sidebar.caminho_manual_usuario(idioma)
                texto = caminho.read_text(encoding="utf-8")

                self.assertIn(legenda, texto)
                self.assertIn(mapa, texto)
                for numero in range(1, 7):
                    self.assertIn(passo.format(numero), texto)

                cores = re.findall(
                    r":(blue|green|orange|violet|yellow|gray)-background\[",
                    texto,
                )
                self.assertGreaterEqual(len(cores), 20)
                for cor in ("blue", "green", "orange", "violet", "yellow", "gray"):
                    self.assertIn(cor, cores)

                for selo in ("PASS", "HOLD", "FAIL", "OBSERVED", "DERIVED", "INFERRED"):
                    self.assertIn(selo, texto)

    def test_protecao_contra_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "docs"
            base.mkdir()
            segredo = Path(tmp) / "segredo.png"
            segredo.write_bytes(b"\x89PNG\r\n\x1a\n")

            md = "![fora](../segredo.png)"
            resultado = ui_sidebar.resolver_imagens_markdown_base64(md, base)
            self.assertEqual(resultado, md)


if __name__ == "__main__":
    unittest.main()
