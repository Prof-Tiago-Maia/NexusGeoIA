"""Leitura visual de figuras e tabelas (F7, qwen3-vl).

O modelo é sempre injetado: a suíte não abre Ollama nem escreve no cache
real do usuário (vision_service._CACHE é redirecionado para um tmp).
"""

import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch

from services import vision_service


TABELA_OK = {
    "titulo": "Tabela 1 - Teores",
    "colunas": ["FURO", "Au ppm"],
    "linhas": [["F-01", "1,8"], ["F-02", "2,4"]],
}


def _resposta(tabelas=None, figuras=None, confianca=0.9, texto=""):
    return json.dumps(
        {
            "tabelas": tabelas or [],
            "figuras": figuras or [],
            "texto": texto,
            "confianca": confianca,
        },
        ensure_ascii=False,
    )


class TestJson(unittest.TestCase):
    def test_pega_o_ultimo_json_do_texto(self):
        texto = (
            "Pensando... o formato é {\"a\": 1}. Resultado final: "
            + _resposta([TABELA_OK])
        )

        dados = vision_service._json_do_texto(texto)

        self.assertEqual(dados["tabelas"][0]["titulo"], "Tabela 1 - Teores")

    def test_sem_json_devolve_none(self):
        self.assertIsNone(vision_service._json_do_texto("nada aqui"))
        self.assertIsNone(vision_service._json_do_texto(""))


class TestDescreverPagina(unittest.TestCase):
    def _descrever(self, resposta, texto_ocr=""):
        with patch.object(vision_service, "_chat", return_value=(resposta, "")):
            return vision_service.descrever_pagina(b"png", texto_ocr)

    def test_tabela_valida_sem_revisao(self):
        resultado = self._descrever(
            _resposta([TABELA_OK], texto="Furo F-01 com 1,8 ppm de ouro")
        )

        self.assertTrue(resultado["ok"])
        self.assertEqual(len(resultado["tabelas"]), 1)
        self.assertFalse(resultado["revisar"])
        self.assertEqual(resultado["motivos"], [])

    def test_confianca_baixa_marca_revisar(self):
        resultado = self._descrever(_resposta([TABELA_OK], confianca=0.2))

        self.assertTrue(resultado["revisar"])
        self.assertIn("confianca_baixa", resultado["motivos"])

    def test_linha_desalinhada_marca_revisar(self):
        tabela = {
            "titulo": "x",
            "colunas": ["A", "B", "C"],
            "linhas": [["1", "2"]],
        }
        resultado = self._descrever(_resposta([tabela]))

        self.assertIn("linha_desalinhada", resultado["motivos"])

    def test_ocr_divergente_marca_revisar(self):
        resultado = self._descrever(
            _resposta(
                [TABELA_OK],
                texto="ouro cobre zinco prata chumbo niquel cobalto",
            ),
            texto_ocr="argila caulinita arenito siltito folhelho calcario",
        )

        self.assertIn("ocr_divergente", resultado["motivos"])
        self.assertLess(resultado["sobreposicao_ocr"], 0.5)

    def test_json_invalido_nao_inventa_tabela(self):
        resultado = self._descrever("resposta sem json")

        self.assertFalse(resultado["ok"])
        self.assertTrue(resultado["revisar"])
        self.assertEqual(resultado["motivos"], ["json_invalido"])

    def test_modelo_fora_do_ar(self):
        with patch.object(vision_service, "_chat", side_effect=RuntimeError("sem ollama")):
            resultado = vision_service.descrever_pagina(b"png", "")

        self.assertFalse(resultado["ok"])
        self.assertEqual(resultado["motivos"], ["modelo_indisponivel"])

    def test_extrai_json_do_raciocinio_quando_content_vazio(self):
        with patch.object(
            vision_service, "_chat", return_value=("", _resposta([TABELA_OK]))
        ):
            resultado = vision_service.descrever_pagina(b"png", "")

        self.assertTrue(resultado["ok"])
        self.assertEqual(len(resultado["tabelas"]), 1)


class TestDocumentoPDF(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = pathlib.Path(self.tmp.name)

        self._patch_cache = patch.object(vision_service, "_CACHE", self.raiz / "cache")
        self._patch_cache.start()
        self.addCleanup(self._patch_cache.stop)

        self.pdf = self.raiz / "laudo.pdf"

        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF indisponível")

        documento = fitz.open()
        pagina = documento.new_page()
        pagina.insert_text((60, 80), "Tabela 1 - Teores", fontsize=12)
        pagina.draw_rect(fitz.Rect(60, 100, 400, 160), color=(0, 0, 0))
        documento.save(self.pdf)
        documento.close()

    def test_analisa_pagina_com_desenho(self):
        chamadas = {"n": 0}

        def fake_chat(*_args, **_kwargs):
            chamadas["n"] += 1
            return _resposta([TABELA_OK], texto="Tabela 1 Teores"), ""

        with patch.object(vision_service, "_chat", side_effect=fake_chat):
            resultado = vision_service.analisar_documento(self.pdf, forcar=True)

        self.assertTrue(resultado["ok"])
        self.assertEqual(len(resultado["tabelas"]), 1)
        self.assertEqual(resultado["tabelas"][0]["pagina"], 1)
        self.assertEqual(chamadas["n"], 1)

    def test_cache_evita_nova_chamada(self):
        chamadas = {"n": 0}

        def fake_chat(*_args, **_kwargs):
            chamadas["n"] += 1
            return _resposta([TABELA_OK]), ""

        with patch.object(vision_service, "_chat", side_effect=fake_chat):
            vision_service.analisar_documento(self.pdf, forcar=True)
            segundo = vision_service.analisar_documento(self.pdf)

        self.assertTrue(segundo.get("cache"))
        self.assertEqual(chamadas["n"], 1)

    def test_desligado_por_ambiente(self):
        with patch.dict("os.environ", {"NEXUSGEO_VISAO": "0"}):
            resultado = vision_service.analisar_documento(self.pdf)

        self.assertFalse(resultado["ok"])
        self.assertIn("desligada", resultado["erro"])


class TestSobreposicao(unittest.TestCase):
    def test_fracao_de_tokens(self):
        valor = vision_service.sobreposicao_ocr("ouro fino em arenito", "arenito com ouro")

        self.assertGreater(valor, 0.6)
        self.assertIsNone(vision_service.sobreposicao_ocr("", "arenito"))
        self.assertIsNone(vision_service.sobreposicao_ocr("ouro", ""))


class TestTriagemPaginas(unittest.TestCase):
    def setUp(self):
        try:
            import fitz
        except ImportError:
            self.skipTest("PyMuPDF indisponível")

        self.fitz = fitz

    def _documento(self):
        return self.fitz.open()

    def test_pagina_so_com_texto_e_ignorada(self):
        documento = self._documento()
        pagina = documento.new_page()
        pagina.insert_text((60, 80), "Apenas texto corrido do laudo.", fontsize=12)
        numeros = vision_service._paginas_com_imagem(documento, 3)
        documento.close()
        self.assertEqual(numeros, [])

    def test_desenho_decorativo_pequeno_e_ignorado(self):
        documento = self._documento()
        pagina = documento.new_page()
        pagina.insert_text((60, 80), "Texto com linha decorativa.", fontsize=12)
        pagina.draw_rect(self.fitz.Rect(60, 100, 90, 104), color=(0, 0, 0))
        numeros = vision_service._paginas_com_imagem(documento, 3)
        documento.close()
        self.assertEqual(numeros, [])

    def test_agrupamento_de_barras_preenchidas_e_figura(self):
        documento = self._documento()
        pagina = documento.new_page()
        for indice in range(8):
            x0 = 60 + indice * 45
            pagina.draw_rect(
                self.fitz.Rect(x0, 100, x0 + 16, 260),
                color=(0, 0, 0),
                fill=(0.2, 0.4, 0.8),
            )
        numeros = vision_service._paginas_com_imagem(documento, 3)
        documento.close()
        self.assertEqual(numeros, [0])

    def test_analise_pula_pagina_sem_figura_e_respeita_limite(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = pathlib.Path(tmp)
            arquivo = raiz / "misto.pdf"
            documento = self._documento()
            p0 = documento.new_page()
            p0.insert_text((60, 80), "Capa somente com texto.", fontsize=12)
            p1 = documento.new_page()
            p1.insert_text((60, 80), "Tabela 1 - Teores", fontsize=12)
            p1.draw_rect(self.fitz.Rect(60, 100, 400, 160), color=(0, 0, 0))
            p2 = documento.new_page()
            p2.insert_text((60, 80), "Anexo somente com texto.", fontsize=12)
            p3 = documento.new_page()
            p3.draw_rect(self.fitz.Rect(60, 100, 400, 160), color=(0, 0, 0))
            documento.save(arquivo)
            documento.close()

            patch_cache = patch.object(vision_service, "_CACHE", raiz / "cache")
            patch_cache.start()
            self.addCleanup(patch_cache.stop)
            chamadas = []

            def fake_chat(*_args, **_kwargs):
                chamadas.append(1)
                return _resposta([TABELA_OK], texto="Tabela 1 Teores"), ""

            with patch.object(vision_service, "_chat", side_effect=fake_chat):
                resultado = vision_service.analisar_documento(
                    arquivo, max_paginas=1, forcar=True
                )

            self.assertTrue(resultado["ok"])
            self.assertEqual(len(chamadas), 1)
            self.assertEqual(resultado["paginas"][0]["pagina"], 2)


if __name__ == "__main__":
    unittest.main()
