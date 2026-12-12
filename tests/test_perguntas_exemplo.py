"""Testes dos cartões de perguntas-exemplo do estado inicial (F0.8).

Garantem que todo perfil analítico tem quatro perguntas, que as chaves
existem nos dois idiomas com textos distintos e que um perfil desconhecido
cai no conjunto geral.
"""

from __future__ import annotations

import unittest

from core.analytical_profiles import (
    PERFIL_PADRAO,
    PERFIL_PERSONALIZADO,
    PERFIS_ANALITICOS,
    PERGUNTAS_EXEMPLO,
    perguntas_exemplo,
)
from utils.i18n import TEXTOS_I18N


class TestPerguntasExemplo(unittest.TestCase):
    def test_todo_perfil_tem_quatro_chaves(self):
        for perfil in PERFIS_ANALITICOS:
            with self.subTest(perfil=perfil):
                chaves = PERGUNTAS_EXEMPLO[perfil]
                self.assertEqual(len(chaves), 4)
                self.assertEqual(len(set(chaves)), 4)

    def test_chaves_existem_nos_dois_idiomas(self):
        for chaves in PERGUNTAS_EXEMPLO.values():
            for chave in chaves:
                with self.subTest(chave=chave):
                    self.assertIn(chave, TEXTOS_I18N["pt"])
                    self.assertIn(chave, TEXTOS_I18N["en"])
                    self.assertTrue(TEXTOS_I18N["pt"][chave].strip())
                    self.assertTrue(TEXTOS_I18N["en"][chave].strip())
                    self.assertNotEqual(
                        TEXTOS_I18N["pt"][chave],
                        TEXTOS_I18N["en"][chave],
                    )

    def test_perfil_personalizado_reaproveita_o_geral(self):
        self.assertEqual(
            PERGUNTAS_EXEMPLO[PERFIL_PERSONALIZADO],
            PERGUNTAS_EXEMPLO[PERFIL_PADRAO],
        )

    def test_perfil_desconhecido_cai_no_geral(self):
        self.assertEqual(
            perguntas_exemplo("perfil que não existe"),
            PERGUNTAS_EXEMPLO[PERFIL_PADRAO],
        )
        self.assertEqual(perguntas_exemplo(None), PERGUNTAS_EXEMPLO[PERFIL_PADRAO])


if __name__ == "__main__":
    unittest.main()
