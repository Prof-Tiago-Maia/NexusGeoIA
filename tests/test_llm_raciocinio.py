"""Raciocínio interno: limpeza de texto e filtro do stream (F7/qualidade).

O modelo local às vezes devolve raciocínio no ``content`` ou emite as tags
``<think>`` no meio do stream. A regra é: nada de raciocínio chega ao
usuário — e nada de texto legítimo é cortado por um ``</think>`` perdido.
"""

import os
import unittest
from unittest.mock import patch

from services import llm_service


class TestLimpezaDeTexto(unittest.TestCase):
    def test_bloco_think_completo_sai(self):
        self.assertEqual(
            llm_service._limpar_raciocinio_residual("<think>pensa</think>resposta"),
            "resposta",
        )

    def test_marcador_de_fechamento_no_inicio_sai(self):
        self.assertEqual(
            llm_service._limpar_raciocinio_residual("</think>\nresposta"),
            "resposta",
        )

    def test_marcador_no_meio_nao_corta_texto_legitimo(self):
        texto = (
            "A tabela usa o rótulo </think> como exemplo de markup e segue "
            "com o restante da resposta técnica."
        )

        self.assertEqual(llm_service._limpar_raciocinio_residual(texto), texto)

    def test_texto_vazio(self):
        self.assertEqual(llm_service._limpar_raciocinio_residual(""), "")
        self.assertEqual(llm_service._limpar_raciocinio_residual(None), "")

    def test_fechamento_solto_apos_raciocinio_longo_sai_do_conteudo(self):
        raciocinio = ("Okay, let's check the data.\n\n" * 100).rstrip()
        texto = (
            f"{raciocinio}\n</think>\n\n"
            "As principais ocorrências de ouro primário em Roraima são:"
        )

        self.assertEqual(
            llm_service._limpar_raciocinio_residual(texto),
            "As principais ocorrências de ouro primário em Roraima são:",
        )

    def test_fechamento_com_crlf_apos_raciocinio_longo_sai_do_conteudo(self):
        texto = ("rascunho em inglês\r\n" * 200) + "</think>\r\n\r\nResposta em PT-BR."

        self.assertEqual(
            llm_service._limpar_raciocinio_residual(texto),
            "Resposta em PT-BR.",
        )

    def test_fallback_sem_conteudo_nao_expoe_raciocinio_bruto(self):
        texto = llm_service._texto_final(
            "",
            "Okay, let's think about the user's question in English.",
        )

        self.assertIn("A resposta final não foi produzida", texto)
        self.assertNotIn("Okay, let's think", texto)


class TestCapacidadeRaciocinio(unittest.TestCase):
    def setUp(self):
        llm_service.limpar_cache_capacidades_raciocinio()

        def limpar():
            llm_service.limpar_cache_capacidades_raciocinio()

        self.addCleanup(limpar)

    def test_modelo_somente_thinking_exige_think_nativo(self):
        self.assertTrue(
            llm_service._exige_raciocinio_nativo(
                {"thinking": {"values": [True], "default": True}}
            )
        )

    def test_modelo_hibrido_permite_desligar_raciocinio(self):
        self.assertFalse(
            llm_service._exige_raciocinio_nativo(
                {"thinking": {"values": [True, False], "default": True}}
            )
        )

    def test_modelo_sem_metadados_mantem_comportamento_anterior(self):
        self.assertFalse(llm_service._exige_raciocinio_nativo({}))
        self.assertFalse(llm_service._exige_raciocinio_nativo(None))
        self.assertFalse(
            llm_service._exige_raciocinio_nativo(
                {"thinking": {"values": [], "default": False}}
            )
        )

    def test_consulta_api_show_e_reaproveita_o_cache(self):
        class _Resposta:
            def __enter__(self):
                return self

            def __exit__(self, *_exc):
                return False

            def read(self):
                return b'{"thinking": {"values": [true], "default": true}}'

        with patch.dict(
            os.environ, {"PYTEST_CURRENT_TEST": ""}, clear=False
        ), patch.object(
            llm_service.urllib.request, "urlopen", return_value=_Resposta()
        ) as urlopen:
            primeiro = llm_service._modelo_exige_raciocinio("qwen-teste")
            segundo = llm_service._modelo_exige_raciocinio("qwen-teste")

        self.assertTrue(primeiro)
        self.assertTrue(segundo)
        self.assertEqual(urlopen.call_count, 1)


class TestFiltroDoStream(unittest.TestCase):
    def test_passa_texto_sem_tags(self):
        filtro = llm_service._FiltroRaciocinio()

        self.assertEqual(filtro.alimentar("Olá, "), "Olá, ")
        self.assertEqual(filtro.alimentar("mundo"), "mundo")

    def test_remove_bloco_no_meio_do_stream(self):
        filtro = llm_service._FiltroRaciocinio()

        self.assertEqual(filtro.alimentar("a<think>b"), "a")
        self.assertEqual(filtro.alimentar("c</think>d"), "d")

    def test_tag_quebrada_entre_pedacos(self):
        filtro = llm_service._FiltroRaciocinio()

        self.assertEqual(filtro.alimentar("antes <thi"), "antes ")
        self.assertEqual(filtro.alimentar("nk>pensa"), "")
        self.assertEqual(filtro.alimentar("ndo</think>depois"), "depois")

    def test_so_raciocinio_nao_vaza_nada(self):
        filtro = llm_service._FiltroRaciocinio()

        self.assertEqual(filtro.alimentar("<think>só pensamento"), "")
        self.assertEqual(filtro.alimentar("</think>"), "")
        self.assertEqual(filtro.alimentar(" resposta"), " resposta")


class TestStreamSemRaciocinio(unittest.TestCase):
    def test_ao_token_nao_recebe_tag_de_pensamento(self):
        pedacos = [
            {"message": {"content": "<think>pensando</think>Olá"}},
            {"message": {"content": " mundo"}},
        ]
        vistos = []

        with patch.object(
            llm_service, "_abrir_fluxo_chat", return_value=(iter(pedacos), True)
        ), patch.object(
            llm_service, "modelo_padrao_do_sistema", return_value="teste"
        ), patch.object(
            llm_service, "montar_prompt_sistema", return_value="sistema"
        ):
            texto = llm_service.gerar_resposta(
                "pergunta",
                prompt_sistema="sistema",
                ao_token=vistos.append,
            )

        self.assertEqual(texto, "Olá mundo")
        self.assertEqual("".join(vistos), "Olá mundo")
        self.assertNotIn("<think>", "".join(vistos))

    def test_falha_do_observador_nao_interrompe(self):
        pedacos = [{"message": {"content": "resposta"}}]

        def quebra(_texto):
            raise RuntimeError("consumidor quebrou")

        with patch.object(
            llm_service, "_abrir_fluxo_chat", return_value=(iter(pedacos), True)
        ), patch.object(
            llm_service, "modelo_padrao_do_sistema", return_value="teste"
        ), patch.object(
            llm_service, "montar_prompt_sistema", return_value="sistema"
        ):
            texto = llm_service.gerar_resposta(
                "pergunta",
                prompt_sistema="sistema",
                ao_token=quebra,
            )

        self.assertEqual(texto, "resposta")

    def test_modelo_somente_thinking_separa_raciocinio_e_amplia_orcamento(self):
        capturado = {}
        vistos = []
        pedacos = [
            {"message": {"thinking": "Okay, let's think in English..."}},
            {"message": {"content": "Resposta em PT-BR."}},
        ]

        def abrir(argumentos, _cancelamento=None):
            capturado.update(argumentos)
            return iter(pedacos), True

        with patch.object(
            llm_service, "_abrir_fluxo_chat", side_effect=abrir
        ), patch.object(
            llm_service, "_modelo_exige_raciocinio", return_value=True
        ), patch.object(
            llm_service, "modelo_padrao_do_sistema", return_value="qwen3:4b"
        ), patch.object(
            llm_service, "montar_prompt_sistema", return_value="sistema"
        ):
            texto = llm_service.gerar_resposta(
                "Resuma a geologia regional.",
                prompt_sistema="sistema",
                ao_token=vistos.append,
            )

        self.assertEqual(texto, "Resposta em PT-BR.")
        self.assertEqual("".join(vistos), "Resposta em PT-BR.")
        self.assertIs(capturado["think"], True)
        self.assertEqual(capturado["options"]["num_predict"], 8192)

    def test_modelo_hibrido_mantem_think_false_e_orcamento_padrao(self):
        capturado = {}

        def abrir(argumentos, _cancelamento=None):
            capturado.update(argumentos)
            return iter([{"message": {"content": "Resposta."}}]), True

        with patch.object(
            llm_service, "_abrir_fluxo_chat", side_effect=abrir
        ), patch.object(
            llm_service, "_modelo_exige_raciocinio", return_value=False
        ), patch.object(
            llm_service, "modelo_padrao_do_sistema", return_value="qwen3:4b"
        ), patch.object(
            llm_service, "montar_prompt_sistema", return_value="sistema"
        ):
            llm_service.gerar_resposta(
                "Resuma a geologia regional.",
                prompt_sistema="sistema",
            )

        self.assertIs(capturado["think"], False)
        self.assertEqual(capturado["options"]["num_predict"], 4096)


if __name__ == "__main__":
    unittest.main()
