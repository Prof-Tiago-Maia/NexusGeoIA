"""Testes offline das otimizações de geração da Etapa 5 (§8).

Sem rede, Ollama ou banco real: o fluxo do LLM é substituído por dublês.
"""

import os
import unittest
from unittest.mock import patch

from core import prompt_manager
from services import generation_optim, llm_service


def _dados_sgb():
    return {
        "sgb": {
            "registros": [
                {
                    "titulo": "Projeto Ouro Apuí",
                    "municipio": "Apuí",
                    "uf": "AM",
                    "resumo": "Ocorrência de ouro em veios de quartzo.",
                }
            ]
        }
    }


class TestCacheSintese(unittest.TestCase):
    def setUp(self):
        generation_optim.limpar_cache_sintese()
        self.addCleanup(generation_optim.limpar_cache_sintese)

    def _gerar(self, chamadas, texto="resposta cacheada", **kwargs):
        pedacos = [{"message": {"content": texto}}]

        def abrir(_argumentos, _cancelamento=None):
            chamadas.append(1)
            return iter(pedacos), True

        with patch.object(llm_service, "_abrir_fluxo_chat", side_effect=abrir), \
             patch.object(llm_service, "modelo_padrao_do_sistema", return_value="teste"):
            return llm_service.gerar_resposta(
                kwargs.get("pergunta", "pergunta"),
                prompt_sistema=kwargs.get("prompt", "sistema"),
                ao_token=kwargs.get("ao_token"),
            )

    def test_repeticao_usa_cache_e_nao_chama_ollama(self):
        chamadas = []
        ambiente = {
            "NEXUSGEO_CACHE_SINTESE": "1",
            "NEXUSGEO_TESTAR_CACHE_SINTESE": "1",
        }
        with patch.dict(os.environ, ambiente, clear=False):
            primeiro = self._gerar(chamadas)
            recebidos = []
            segundo = self._gerar(chamadas, ao_token=recebidos.append)

        self.assertEqual(primeiro, "resposta cacheada")
        self.assertEqual(segundo, primeiro)
        self.assertEqual(len(chamadas), 1)
        self.assertEqual(recebidos, [primeiro])

    def test_prompt_diferente_nao_reaproveita_cache(self):
        chamadas = []
        ambiente = {
            "NEXUSGEO_CACHE_SINTESE": "1",
            "NEXUSGEO_TESTAR_CACHE_SINTESE": "1",
        }
        with patch.dict(os.environ, ambiente, clear=False):
            self._gerar(chamadas, prompt="sistema A")
            self._gerar(chamadas, prompt="sistema B")

        self.assertEqual(len(chamadas), 2)

    def test_erro_nao_entra_no_cache(self):
        chamadas = []

        def abrir_erro(*_args, **_kwargs):
            chamadas.append(1)
            raise ConnectionError("sem ollama")

        ambiente = {
            "NEXUSGEO_CACHE_SINTESE": "1",
            "NEXUSGEO_TESTAR_CACHE_SINTESE": "1",
        }
        with patch.dict(os.environ, ambiente, clear=False), \
             patch.object(llm_service, "_abrir_fluxo_chat", side_effect=abrir_erro), \
             patch.object(llm_service, "modelo_padrao_do_sistema", return_value="teste"):
            primeira = llm_service.gerar_resposta("p", prompt_sistema="s")
            segunda = llm_service.gerar_resposta("p", prompt_sistema="s")

        self.assertEqual(primeira, segunda)
        self.assertEqual(len(chamadas), 2)

    def test_cache_desligado_por_ambiente(self):
        chamadas = []
        ambiente = {"NEXUSGEO_CACHE_SINTESE": "0"}
        with patch.dict(os.environ, ambiente, clear=False):
            self._gerar(chamadas)
            self._gerar(chamadas)

        self.assertEqual(len(chamadas), 2)


class TestOrcamentoSaida(unittest.TestCase):
    def test_gerar_resposta_envia_teto_curto_para_factual_sem_dados(self):
        capturado = {}

        def abrir(argumentos, _cancelamento=None):
            capturado.update(argumentos)
            return iter([{"message": {"content": "ok"}}]), True

        with patch.object(llm_service, "_abrir_fluxo_chat", side_effect=abrir), \
             patch.object(llm_service, "modelo_padrao_do_sistema", return_value="teste"):
            llm_service.gerar_resposta("Pergunta factual curta?", prompt_sistema="s")

        self.assertEqual(capturado["options"]["num_predict"], 1536)

    def test_gerar_resposta_mantem_4096_com_dados(self):
        capturado = {}

        def abrir(argumentos, _cancelamento=None):
            capturado.update(argumentos)
            return iter([{"message": {"content": "ok"}}]), True

        with patch.object(llm_service, "_abrir_fluxo_chat", side_effect=abrir), \
             patch.object(llm_service, "modelo_padrao_do_sistema", return_value="teste"):
            llm_service.gerar_resposta(
                "Pergunta factual curta?",
                dados=_dados_sgb(),
                prompt_sistema="s",
            )

        self.assertEqual(capturado["options"]["num_predict"], 4096)

    def test_factual_curta_sem_dados_usa_teto_menor(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("NEXUSGEO_ORCAMENTO_ADAPTATIVO", None)
            os.environ.pop("NEXUSGEO_NUM_PREDICT_CURTO", None)
            self.assertEqual(
                generation_optim.orcamento_saida(
                    "Explique a diferença entre latossolo e argissolo."
                ),
                1536,
            )

    def test_sem_dados_com_dados_de_sgb_mantem_teto_padrao(self):
        self.assertEqual(
            generation_optim.orcamento_saida(
                "Qual a geologia da área?",
                _dados_sgb(),
            ),
            generation_optim.OLLAMA_NUM_PREDICT,
        )

    def test_pergunta_ampla_mantem_teto_padrao(self):
        self.assertEqual(
            generation_optim.orcamento_saida(
                "Resuma a geologia regional em detalhes."
            ),
            generation_optim.OLLAMA_NUM_PREDICT,
        )

    def test_ambiente_desliga_adaptacao_e_permite_teto_customizado(self):
        with patch.dict(os.environ, {"NEXUSGEO_ORCAMENTO_ADAPTATIVO": "0"}):
            self.assertEqual(
                generation_optim.orcamento_saida("Pergunta curta?"),
                generation_optim.OLLAMA_NUM_PREDICT,
            )

        with patch.dict(
            os.environ,
            {"NEXUSGEO_NUM_PREDICT_CURTO": "800"},
        ):
            self.assertEqual(
                generation_optim.orcamento_saida("Pergunta curta?"),
                800,
            )


class TestPromptCompacto(unittest.TestCase):
    def test_fontes_vazias_viram_linha_resumo(self):
        dados = {
            "documentos": {"trechos": []},
            "sgb": {},
            "ana": {},
            "siagas": {},
            "macrostrat": {},
            "geossit": {},
            "geosgb": {},
            "anm": {},
            "web": {},
            "openalex": {},
            "usgs": {},
            "intl_geo": {},
        }
        prompt = prompt_manager.montar_prompt_sistema(dados)

        self.assertIn("Fontes consultadas sem registros utilizáveis", prompt)
        self.assertNotIn("base pública da ANA/HidroWeb", prompt)
        self.assertLess(len(prompt), 8500)

    def test_fonte_com_registros_mantem_instrucao_especifica(self):
        prompt = prompt_manager.montar_prompt_sistema(_dados_sgb())

        self.assertIn("Estudos do SGB (RIGeo)", prompt)
        self.assertNotIn("Fontes consultadas sem registros utilizáveis", prompt)

    def test_prompt_vazio_nao_quebra(self):
        prompt = prompt_manager.montar_prompt_sistema({})
        self.assertIn("Nenhuma fonte externa foi consultada", prompt)


class TestModeloTriagem(unittest.TestCase):
    def test_variavel_de_ambiente_sobrescreve_modelo_da_triagem(self):
        with patch.dict(os.environ, {"NEXUSGEO_MODELO_TRIAGEM": "qwen3:1.7b"}):
            self.assertEqual(llm_service.modelo_triagem("qwen3:4b"), "qwen3:1.7b")

        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("NEXUSGEO_MODELO_TRIAGEM", None)
            self.assertEqual(llm_service.modelo_triagem("qwen3:4b"), "qwen3:4b")


if __name__ == "__main__":
    unittest.main()
