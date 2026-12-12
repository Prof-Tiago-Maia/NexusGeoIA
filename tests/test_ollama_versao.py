"""Testes da checagem de versão do servidor Ollama (F0.7).

Cobrem a comparação de versões, a leitura de ``/api/version`` com dublê e
a paridade PT/EN das mensagens de aviso. Nada aqui abre rede nem toca no
banco real.
"""

from __future__ import annotations

import json
import unittest
from unittest import mock

from config import OLLAMA_VERSAO_MINIMA, OLLAMA_VERSAO_MINIMA_VISAO
from services import llm_service
from utils.i18n import TEXTOS_I18N


class _RespostaImitada:
    """Resposta mínima do ``urlopen`` com ``read()`` e context manager."""

    def __init__(self, dados):
        self._corpo = json.dumps(dados).encode("utf-8")

    def read(self):
        return self._corpo

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class TestComparacaoDeVersao(unittest.TestCase):
    def test_tupla_versao_aceita_sufixo_e_recusa_lixo(self):
        self.assertEqual(llm_service._tupla_versao("0.5"), (0, 5))
        self.assertEqual(llm_service._tupla_versao("0.12.7"), (0, 12, 7))
        self.assertEqual(llm_service._tupla_versao("0.6.3-rc1"), (0, 6, 3))
        self.assertEqual(llm_service._tupla_versao(""), ())
        self.assertEqual(llm_service._tupla_versao("sem numero"), ())

    def test_versao_atende_compara_componente_a_componente(self):
        self.assertTrue(llm_service.versao_atende("0.6.3", "0.5.0"))
        self.assertTrue(llm_service.versao_atende("0.5", "0.5.0"))
        self.assertTrue(llm_service.versao_atende("0.12.7", "0.12.7"))
        self.assertFalse(llm_service.versao_atende("0.4.9", "0.5.0"))
        self.assertFalse(llm_service.versao_atende("0.12.6", "0.12.7"))
        self.assertFalse(llm_service.versao_atende("", "0.5.0"))


class TestAvaliacaoDoServidor(unittest.TestCase):
    def test_versao_antiga_aponta_o_piso_principal(self):
        avaliacao = llm_service.avaliar_versao_ollama(versao="0.4.9")

        self.assertTrue(avaliacao["disponivel"])
        self.assertFalse(avaliacao["atende_minima"])
        self.assertEqual(avaliacao["aviso"], "minima")
        self.assertEqual(avaliacao["minima"], OLLAMA_VERSAO_MINIMA)

    def test_versao_sem_visao_apenas_informa(self):
        avaliacao = llm_service.avaliar_versao_ollama(versao="0.6.3")

        self.assertTrue(avaliacao["atende_minima"])
        self.assertFalse(avaliacao["atende_visao"])
        self.assertEqual(avaliacao["aviso"], "visao")
        self.assertEqual(avaliacao["minima_visao"], OLLAMA_VERSAO_MINIMA_VISAO)

    def test_versao_atual_nao_gera_aviso(self):
        avaliacao = llm_service.avaliar_versao_ollama(versao="0.12.7")

        self.assertTrue(avaliacao["atende_minima"])
        self.assertTrue(avaliacao["atende_visao"])
        self.assertEqual(avaliacao["aviso"], "")

    def test_versao_ausente_nao_gera_aviso(self):
        avaliacao = llm_service.avaliar_versao_ollama(versao="")

        self.assertFalse(avaliacao["disponivel"])
        self.assertEqual(avaliacao["aviso"], "")


class TestLeituraDaVersao(unittest.TestCase):
    def test_le_a_versao_do_json(self):
        with mock.patch.object(
            llm_service.urllib.request,
            "urlopen",
            return_value=_RespostaImitada({"version": "0.6.3"}),
        ):
            self.assertEqual(llm_service.versao_servidor_ollama(), "0.6.3")

    def test_falha_de_rede_devolve_texto_vazio(self):
        with mock.patch.object(
            llm_service.urllib.request,
            "urlopen",
            side_effect=OSError("sem servidor"),
        ):
            self.assertEqual(llm_service.versao_servidor_ollama(), "")

    def test_json_sem_version_devolve_texto_vazio(self):
        with mock.patch.object(
            llm_service.urllib.request,
            "urlopen",
            return_value=_RespostaImitada({"status": "ok"}),
        ):
            self.assertEqual(llm_service.versao_servidor_ollama(), "")


class TestMensagensDeVersao(unittest.TestCase):
    def test_paridade_pt_en(self):
        for chave in ("ollama_versao_abaixo_minima", "ollama_versao_sem_visao"):
            with self.subTest(chave=chave):
                self.assertIn(chave, TEXTOS_I18N["pt"])
                self.assertIn(chave, TEXTOS_I18N["en"])
                self.assertTrue(TEXTOS_I18N["pt"][chave].strip())
                self.assertTrue(TEXTOS_I18N["en"][chave].strip())

                for marcador in ("{versao}", "{minima}"):
                    self.assertIn(marcador, TEXTOS_I18N["pt"][chave])
                    self.assertIn(marcador, TEXTOS_I18N["en"][chave])


if __name__ == "__main__":
    unittest.main()
