"""Testes da orientação de primeira abertura (F6)."""

import json
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

import streamlit as st

from ui import onboarding

RAIZ = pathlib.Path(__file__).resolve().parent.parent


class TestOrientacaoPrimeiraAbertura(unittest.TestCase):
    """O diálogo aparece uma vez, some na sessão e pode ser desativado."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

        self._original = onboarding.DIRETORIO_PREFERENCIAS
        onboarding.DIRETORIO_PREFERENCIAS = pathlib.Path(self._tmp.name)
        self.addCleanup(self._restaurar_diretorio)

        st.session_state.pop(onboarding.CHAVE_SESSAO, None)
        st.session_state.pop(onboarding.CHAVE_CACHE, None)

    def _restaurar_diretorio(self):
        onboarding.DIRETORIO_PREFERENCIAS = self._original
        st.session_state.pop(onboarding.CHAVE_SESSAO, None)
        st.session_state.pop(onboarding.CHAVE_CACHE, None)

    def _ambiente_fora_do_pytest(self):
        ambiente = dict(os.environ)
        ambiente.pop("PYTEST_CURRENT_TEST", None)
        return patch.dict(os.environ, ambiente, clear=True)

    def test_sem_preferencia_mostra(self):
        with self._ambiente_fora_do_pytest():
            self.assertTrue(onboarding.deve_mostrar_orientacao())

    def test_dispensado_na_sessao_nao_mostra(self):
        with self._ambiente_fora_do_pytest():
            onboarding.marcar_orientacao_vista()
            self.assertFalse(onboarding.deve_mostrar_orientacao())

    def test_nao_mostrar_de_novo_persiste(self):
        with self._ambiente_fora_do_pytest():
            self.assertTrue(onboarding.marcar_orientacao_vista(persistir=True))

            arquivo = onboarding.caminho_preferencias()
            self.assertTrue(arquivo.is_file())
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            self.assertTrue(dados[onboarding.CHAVE_ARQUIVO])

            # Nova sessão simulada: o cache em memória é descartado.
            st.session_state.pop(onboarding.CHAVE_SESSAO, None)
            st.session_state.pop(onboarding.CHAVE_CACHE, None)
            self.assertFalse(onboarding.deve_mostrar_orientacao())

    def test_arquivo_corrompido_volta_a_mostrar(self):
        caminho = onboarding.caminho_preferencias()
        caminho.write_text("{invalido", encoding="utf-8")
        st.session_state.pop(onboarding.CHAVE_CACHE, None)

        with self._ambiente_fora_do_pytest():
            self.assertTrue(onboarding.deve_mostrar_orientacao())

    def test_diretorio_sem_permissao_nao_quebra(self):
        with patch.object(
            onboarding,
            "_gravar_preferencias",
            return_value=False,
        ):
            self.assertFalse(onboarding.marcar_orientacao_vista(persistir=True))
            self.assertTrue(st.session_state.get(onboarding.CHAVE_SESSAO))

    def test_nunca_abre_durante_pytest(self):
        # O pytest define PYTEST_CURRENT_TEST: o diálogo não pode poluir AppTest.
        self.assertFalse(onboarding.deve_mostrar_orientacao())

    def test_textos_de_orientacao_existem_nos_dois_idiomas(self):
        from utils.i18n import t

        for chave in onboarding.PASSOS + (
            "f6_orientacao_titulo",
            "f6_orientacao_subtitulo",
            "f6_orientacao_comecar",
            "f6_orientacao_nao_mostrar",
        ):
            for idioma in ("pt", "en"):
                self.assertTrue(t(chave, idioma), (chave, idioma))
                self.assertNotEqual(t(chave, idioma), chave, (chave, idioma))


if __name__ == "__main__":
    unittest.main()
