"""Testes do stepper de progresso da consulta (F6: st.status type="step")."""

import pathlib
import unittest

from services.progress_service import (
    STATUS_CANCELADO,
    STATUS_CONCLUIDO,
    STATUS_ERRO,
    STATUS_EXECUTANDO,
)
from ui import progresso_consulta

RAIZ = pathlib.Path(__file__).resolve().parent.parent


class TestStepperDeProgresso(unittest.TestCase):
    """O progresso precisa ser um passo, não só uma barra solta."""

    def test_estado_visual_por_status(self):
        self.assertEqual(
            progresso_consulta._estado_visual(STATUS_EXECUTANDO),
            "running",
        )
        self.assertEqual(
            progresso_consulta._estado_visual(STATUS_CONCLUIDO),
            "complete",
        )
        self.assertEqual(
            progresso_consulta._estado_visual(STATUS_ERRO),
            "error",
        )
        # Cancelar não é erro: fecha o passo como concluído.
        self.assertEqual(
            progresso_consulta._estado_visual(STATUS_CANCELADO),
            "complete",
        )
        self.assertEqual(
            progresso_consulta._estado_visual("desconhecido"),
            "running",
        )

    def test_modulo_usa_st_status_com_type_step(self):
        codigo = (RAIZ / "ui" / "progresso_consulta.py").read_text(
            encoding="utf-8"
        )

        self.assertIn("st.status(", codigo)
        self.assertIn('type="step"', codigo)
        self.assertIn("state=_estado_visual(status)", codigo)
        self.assertIn("st.progress(float(fracao))", codigo)

    def test_rotulo_monta_etapa_e_detalhe(self):
        rotulo = progresso_consulta._rotulo_etapa(
            {"etapa": "progresso_etapa_llm", "detalhe": "qwen3:4b"}
        )

        self.assertIn("qwen3:4b", rotulo)
        self.assertIn("·", rotulo)

    def test_previa_limita_o_fim_do_texto(self):
        texto = "x" * (progresso_consulta.LIMITE_TEXTO_PARCIAL + 50)
        previa = progresso_consulta._previa({"texto_parcial": texto})

        self.assertEqual(len(previa), progresso_consulta.LIMITE_TEXTO_PARCIAL)
        self.assertTrue(previa.endswith("x"))


if __name__ == "__main__":
    unittest.main()
