"""Raciocínio interno: limpeza de texto e filtro do stream (F7/qualidade).

O modelo local às vezes devolve raciocínio no ``content`` ou emite as tags
``<think>`` no meio do stream. A regra é: nada de raciocínio chega ao
usuário — e nada de texto legítimo é cortado por um ``</think>`` perdido.
"""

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


if __name__ == "__main__":
    unittest.main()