"""Testes da verificação de implicação (NLI, F4).

O LLM é sempre injetado por patch: a suíte continua offline e determinística.
"""

import json
import unittest
from unittest.mock import patch

from core import nli_verifier as nli
from core.pipeline import executar_consulta_pipeline

CATALOGO = [
    {
        "evidence_id": "E-SGB-1",
        "titulo": "Mapa geológico",
        "resumo": "A unidade E1N1ac é constituída por arenito fino com "
        "intercalações de argilito.",
    }
]

AFIRMACAO = {
    "texto": "A unidade é predominantemente arenito [E-SGB-1].",
    "classificacao": "OBSERVED",
    "evidence_id": "E-SGB-1",
}


class TestInterpretacao(unittest.TestCase):
    def test_chamada_usa_think_false_e_json(self):
        """Regressão: sem think=False o qwen3 devolve content vazio."""

        capturado = {}

        class _ClienteFalso:
            def __init__(self, **_kwargs):
                pass

            def chat(self, **kwargs):
                capturado.update(kwargs)
                return {"message": {"content": '{"veredito": "SIM"}'}}

        with patch("ollama.Client", _ClienteFalso):
            bruto = nli._chat(
                [{"role": "user", "content": "x"}],
                "modelo-teste",
                10,
            )

        self.assertEqual(bruto, '{"veredito": "SIM"}')
        self.assertIs(capturado.get("think"), False)
        self.assertEqual(capturado.get("format"), "json")
        self.assertEqual(capturado.get("model"), "modelo-teste")

    def test_json_estrito(self):
        veredito, motivo = nli._interpretar(
            json.dumps({"veredito": "NAO", "motivo": "diz argilito"})
        )
        self.assertEqual(veredito, "NAO")
        self.assertEqual(motivo, "diz argilito")

    def test_texto_livre_com_veredito_no_inicio(self):
        self.assertEqual(nli._interpretar("SIM, a evidência confirma.")[0], "SIM")
        self.assertEqual(
            nli._interpretar("Não há suporte para o número.")[0], "NAO"
        )
        self.assertEqual(nli._interpretar("INCERTO sobre o tema.")[0], "INCERTO")

    def test_texto_sem_contrato_vira_incerto(self):
        self.assertEqual(nli._interpretar("resposta qualquer")[0], "INCERTO")
        self.assertEqual(nli._interpretar("")[0], "INCERTO")

    def test_sinonimos_em_ingles(self):
        self.assertEqual(nli._normalizar_veredito("supported"), "SIM")
        self.assertEqual(nli._normalizar_veredito("contradicted"), "NAO")
        self.assertEqual(nli._normalizar_veredito("unknown"), "INCERTO")
        self.assertIsNone(nli._normalizar_veredito("talvez"))


class TestVerificacao(unittest.TestCase):
    def setUp(self):
        nli.limpar_cache()
        self.addCleanup(nli.limpar_cache)

        for alvo, retorno in (
            ("core.nli_verifier._modelo", "teste"),
            ("core.nli_verifier._em_modo_teste", False),
        ):
            p = patch(alvo, return_value=retorno)
            p.start()
            self.addCleanup(p.stop)

    def test_contradicao_vira_divergencia_semantica(self):
        with patch.object(
            nli,
            "_chat",
            return_value=json.dumps(
                {"veredito": "NAO", "motivo": "a evidência fala em argilito"}
            ),
        ):
            res = nli.verificar_implicacoes([AFIRMACAO], CATALOGO)

        self.assertEqual(res["checados"], 1)
        self.assertEqual(len(res["divergencias"]), 1)
        divergencia = res["divergencias"][0]
        self.assertEqual(divergencia["tipo"], "semantica")
        self.assertEqual(divergencia["evidence_id"], "E-SGB-1")
        self.assertIn("argilito", divergencia["valor"])

    def test_suporte_nao_gera_divergencia(self):
        with patch.object(
            nli,
            "_chat",
            return_value=json.dumps({"veredito": "SIM", "motivo": "ok"}),
        ):
            res = nli.verificar_implicacoes([AFIRMACAO], CATALOGO)

        self.assertEqual(res["checados"], 1)
        self.assertEqual(res["divergencias"], [])

    def test_falha_do_modelo_nao_quebra_nem_acusa(self):
        with patch.object(nli, "_chat", side_effect=RuntimeError("caiu")):
            res = nli.verificar_implicacoes([AFIRMACAO], CATALOGO)

        self.assertEqual(res["divergencias"], [])
        self.assertTrue(res["indisponivel"])

    def test_cache_evita_segunda_chamada(self):
        chamadas = {"n": 0}

        def contar(*_args, **_kwargs):
            chamadas["n"] += 1
            return json.dumps({"veredito": "SIM", "motivo": ""})

        with patch.object(nli, "_chat", side_effect=contar):
            nli.verificar_implicacoes([AFIRMACAO], CATALOGO)
            nli.verificar_implicacoes([AFIRMACAO], CATALOGO)

        self.assertEqual(chamadas["n"], 1)

    def test_limite_de_afirmacoes_por_resposta(self):
        afirmacoes = [
            {
                "texto": f"Afirmação número {indice} sobre a unidade [E-SGB-1].",
                "classificacao": "OBSERVED",
                "evidence_id": "E-SGB-1",
            }
            for indice in range(6)
        ]
        chamadas = {"n": 0}

        def contar(*_args, **_kwargs):
            chamadas["n"] += 1
            return json.dumps({"veredito": "SIM", "motivo": ""})

        with patch.object(nli, "_chat", side_effect=contar):
            with patch.dict("os.environ", {"NEXUSGEO_NLI_MAX": "2"}):
                res = nli.verificar_implicacoes(afirmacoes, CATALOGO)

        self.assertEqual(res["checados"], 2)
        self.assertEqual(chamadas["n"], 2)

    def test_so_observado_com_evidencia_e_auditado(self):
        afirmacoes = [
            {
                "texto": "Interpretação livre.",
                "classificacao": "INFERRED",
                "evidence_id": None,
            },
            {
                "texto": "Sem vínculo [E-SGB-9].",
                "classificacao": "OBSERVED",
                "evidence_id": "E-SGB-9",
            },
        ]

        with patch.object(nli, "_chat", side_effect=AssertionError("não devia")):
            res = nli.verificar_implicacoes(afirmacoes, CATALOGO)

        self.assertEqual(res["checados"], 0)
        self.assertEqual(res["divergencias"], [])

    def test_desligado_por_ambiente(self):
        with patch.dict("os.environ", {"NEXUSGEO_NLI": "0"}):
            res = nli.verificar_implicacoes([AFIRMACAO], CATALOGO)

        self.assertEqual(res["checados"], 0)
        self.assertTrue(res["indisponivel"])

    def test_modo_de_teste_nao_chama_o_modelo(self):
        with patch("core.nli_verifier._em_modo_teste", return_value=True):
            with patch.object(nli, "_chat", side_effect=AssertionError("não devia")):
                res = nli.verificar_implicacoes([AFIRMACAO], CATALOGO)

        self.assertEqual(res["checados"], 0)


class TestPipeline(unittest.TestCase):
    """O pipeline precisa rebaixar para HOLD com o código próprio."""

    def _rodar(self, resposta, dados):
        def duble_responder(**_kwargs):
            return {
                "resposta": resposta,
                "dados": dados,
                "roteamento": {"workflow": "consulta_direta"},
            }

        return executar_consulta_pipeline(
            {"pergunta": "Como é a unidade?", "usar_sgb": True},
            idioma="pt",
            responder_fn=duble_responder,
        )

    def test_contradicao_semantica_rebaixa_para_hold(self):
        dados = {
            "sgb": {
                "registros": [
                    {
                        "titulo": "Mapa geológico",
                        "resumo": "A unidade é arenito fino com argilito.",
                        "ano": "2024",
                        "link": "https://rigeo.sgb.gov.br/1",
                    }
                ]
            }
        }
        with patch(
            "core.pipeline.verificar_implicacoes",
            return_value={
                "checados": 1,
                "divergencias": [
                    {
                        "evidence_id": "E-SGB-1",
                        "tipo": "semantica",
                        "valor": "a evidência fala de argilito",
                    }
                ],
                "indisponivel": False,
                "motivo": "",
            },
        ):
            res = self._rodar(
                "A unidade é predominantemente arenito [E-SGB-1].",
                dados,
            )

        self.assertEqual(res["governanca"].veredito, "HOLD")
        self.assertEqual(res["governanca"].motivo_codigo, "contradicao_semantica")
        self.assertFalse(res["verificacao_conteudo"]["conforme"])

    def test_sem_contradicao_mantem_pass(self):
        dados = {
            "sgb": {
                "registros": [
                    {
                        "titulo": "Mapa geológico",
                        "resumo": "A unidade é arenito fino com argilito.",
                        "ano": "2024",
                        "link": "https://rigeo.sgb.gov.br/1",
                    }
                ]
            }
        }
        with patch(
            "core.pipeline.verificar_implicacoes",
            return_value={
                "checados": 1,
                "divergencias": [],
                "indisponivel": False,
                "motivo": "",
            },
        ):
            res = self._rodar(
                "A unidade é arenito [E-SGB-1].",
                dados,
            )

        self.assertEqual(res["governanca"].veredito, "PASS")


if __name__ == "__main__":
    unittest.main()
