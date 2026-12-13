"""Testes da F3: core/pipeline.py, registro FONTES e worker sem st.session_state."""

import ast
import pathlib
import sys
import unittest

from core.pipeline import (
    FONTES,
    executar_consulta_pipeline,
    fontes_ativas_de_parametros,
    iniciar_worker_pipeline,
)


class TestF3Pipeline(unittest.TestCase):
    """Garante execução fora da interface Streamlit e registro central FONTES."""

    def test_pipeline_nao_importa_streamlit_nem_usa_session_state(self):
        caminho = pathlib.Path("core/pipeline.py")
        codigo = caminho.read_text(encoding="utf-8")
        arvore = ast.parse(codigo)
        imports = set()
        for no in ast.walk(arvore):
            if isinstance(no, ast.Import):
                imports.update(alias.name.split(".")[0] for alias in no.names)
            elif isinstance(no, ast.ImportFrom) and no.module:
                imports.add(no.module.split(".")[0])
        atributos = {
            no.attr for no in ast.walk(arvore) if isinstance(no, ast.Attribute)
        }
        self.assertNotIn("streamlit", imports)
        self.assertNotIn("session_state", atributos)

    def test_registro_fontes_e_fontes_ativas(self):
        self.assertEqual(len(FONTES), 11)
        ativas = fontes_ativas_de_parametros({
            "usar_sgb": True,
            "usar_ana": True,
            "usar_anm": False,
        })
        self.assertEqual(ativas, ["sgb", "ana"])

    def test_executar_consulta_pipeline_enriquece_governanca_e_feicoes(self):
        def duble_responder(**_kwargs):
            return {
                "resposta": "Estudo na folha SA.20-Z-D-III confirma anomalia [E-SGB-1].",
                "dados": {
                    "sgb": {
                        "registros": [
                            {"titulo": "Mapa SA.20-Z-D-III", "ano": "2024", "link": "https://rigeo.sgb.gov.br/1"}
                        ]
                    }
                },
                "roteamento": {"workflow": "consulta_direta"},
            }

        res = executar_consulta_pipeline(
            {"pergunta": "Teste", "usar_sgb": True},
            idioma="pt",
            responder_fn=duble_responder,
        )
        self.assertEqual(res["governanca"].veredito, "PASS")
        tipos = {a.classificacao for a in res["governanca"].afirmacoes}
        self.assertIn("OBSERVED", tipos)
        self.assertIn("DERIVED", tipos)
        self.assertTrue(any(f.get("folha_cim") == "SA.20-Z-D-III" for f in res["feicoes_espaciais"]))

    def test_iniciar_worker_pipeline_executa_em_background_sem_streamlit(self):
        def duble_responder(**_kwargs):
            return {
                "resposta": "Resposta simples sem citações.",
                "dados": {},
                "roteamento": {"workflow": "consulta_direta"},
            }

        trabalho = iniciar_worker_pipeline(
            {"pergunta": "Teste"},
            idioma="pt",
            responder_fn=duble_responder,
        )
        self.assertTrue(trabalho.aguardar(2.0))
        self.assertIsNotNone(trabalho.resultado)
        self.assertEqual(trabalho.resultado["governanca"].veredito, "PASS")
        trabalho.descartar(esperar=True)


if __name__ == "__main__":
    unittest.main()
