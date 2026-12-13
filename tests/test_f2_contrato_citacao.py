"""Testes da F2: marcadores [E-...], classificação determinística (Opção B) e DERIVED."""

import unittest

from core.governance import (
    CLASSIFICACOES,
    avaliar_governanca,
    extrair_afirmacoes_derivadas,
    extrair_contrato_por_marcadores,
    normalizar_classificacao,
)
from services.history_db import migrar_payload_governanca
from ui import governanca as ui_governanca


class TestF2ContratoCitacao(unittest.TestCase):
    """Cobre marcadores [E-...], DERIVED, opção B e retrocompatibilidade v1->v2."""

    def test_derived_esta_em_classificacoes_e_normaliza_pt_en(self):
        self.assertIn("DERIVED", CLASSIFICACOES)
        self.assertEqual(normalizar_classificacao("DERIVED"), "DERIVED")
        self.assertEqual(normalizar_classificacao("Derivado"), "DERIVED")
        self.assertEqual(normalizar_classificacao("calculado"), "DERIVED")

    def test_marcadores_validos_e_inferred_geram_pass(self):
        catalogo = [{"evidence_id": "E-SGB-1"}, {"evidence_id": "E-ANA-2"}]
        texto = (
            "O estudo aponta ocorrências de ouro na região [E-SGB-1]. "
            "A estação hidrológica confirma série histórica ativa [E-ANA-2]. "
            "Recomenda-se campanha de detalhe adicional."
        )
        contrato = extrair_contrato_por_marcadores(texto, catalogo)
        res = avaliar_governanca(contrato, evidencias_validas={"E-SGB-1", "E-ANA-2"})

        self.assertEqual(res.veredito, "PASS")
        tipos = [a.classificacao for a in res.afirmacoes]
        self.assertEqual(tipos, ["OBSERVED", "OBSERVED", "INFERRED"])
        self.assertEqual(res.afirmacoes[0].evidence_id, "E-SGB-1")
        self.assertEqual(res.afirmacoes[1].evidence_id, "E-ANA-2")

    def test_marcador_inventado_forca_hold(self):
        catalogo = [{"evidence_id": "E-SGB-1"}]
        texto = "Registro confirmado na folha [E-FAKE-99]."
        contrato = extrair_contrato_por_marcadores(texto, catalogo)
        res = avaliar_governanca(contrato, evidencias_validas={"E-SGB-1"})

        self.assertEqual(res.veredito, "HOLD")
        self.assertEqual(res.motivo_codigo, "evidencia_desconhecida")
        self.assertIsNone(res.afirmacoes[0].evidence_id)

    def test_derived_nao_exige_evidence_id_e_contabiliza_na_ui(self):
        derivadas = extrair_afirmacoes_derivadas(
            dados={"sondagem": {"assinatura": "abc123"}},
            feicoes_espaciais=[{"camada": "Folha CIM", "nome": "SA.20-Z-D-III"}],
        )
        self.assertEqual(len(derivadas), 2)

        contrato = extrair_contrato_por_marcadores(
            "Folha analisada [E-SGB-1].",
            [{"evidence_id": "E-SGB-1"}],
            afirmacoes_derivadas=derivadas,
        )
        res = avaliar_governanca(contrato, evidencias_validas={"E-SGB-1"})
        self.assertEqual(res.veredito, "PASS")

        resumo = ui_governanca.resumir(res)
        self.assertEqual(resumo["observed"], 1)
        self.assertEqual(resumo["derived"], 2)
        self.assertEqual(resumo["inferred"], 0)

    def test_migracao_retrocompativel_historico_v1(self):
        v1 = {"veredito": "PASS", "motivo_codigo": "contrato_valido"}
        migrado = migrar_payload_governanca(v1)
        self.assertEqual(migrado["schema_version"], 1)
        self.assertEqual(migrado["afirmacoes"], [])
        self.assertIsNone(migrar_payload_governanca(None))

    def test_texto_final_remove_think_completo_e_fechamento_solto(self):
        from services.llm_service import _texto_final

        self.assertEqual(
            _texto_final("<think>rascunho</think>\n\nResposta final.", ""),
            "Resposta final.",
        )
        self.assertEqual(
            _texto_final("Okay, let's think...\n</think>\n\nResposta em PT-BR.", ""),
            "Resposta em PT-BR.",
        )


if __name__ == "__main__":
    unittest.main()
