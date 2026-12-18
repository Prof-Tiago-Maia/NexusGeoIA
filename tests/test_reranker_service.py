"""Testes offline do reranker ONNX opcional (HF-2).

Nenhum teste baixa modelo, acessa rede, Ollama ou banco real; o pontuador é
injetado ou simulado e o serviço deve cair no RRF original em qualquer falha.
"""

import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

from services import reranker_service


class TestRerankerServico(unittest.TestCase):
    def setUp(self):
        reranker_service._SESSAO_CACHE["chave"] = None
        reranker_service._SESSAO_CACHE["sessao"] = None
        reranker_service._TOKENIZADOR_CACHE["chave"] = None
        reranker_service._TOKENIZADOR_CACHE["tokenizador"] = None

    def test_desligado_por_padrao(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(reranker_service.reranker_ativo())
            originais = {0: 0.2, 1: 0.1}
            novo, meta = reranker_service.aplicar_reranker(
                "pergunta", [{"texto": "a"}], originais
            )

        self.assertEqual(novo, originais)
        self.assertFalse(meta["ativo"])
        self.assertTrue(meta["ok"])
        self.assertEqual(meta["motivo"], "desligado")

    def test_ativo_pela_variavel_de_ambiente(self):
        with patch.dict(os.environ, {"NEXUSGEO_RERANKER": "1"}):
            self.assertTrue(reranker_service.reranker_ativo())

        with patch.dict(os.environ, {"NEXUSGEO_RERANKER": "0"}):
            self.assertFalse(reranker_service.reranker_ativo())

    def test_modelo_ausente_cai_no_rrf_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            ausente = pathlib.Path(tmp) / "nao_existe.onnx"
            with patch.dict(
                os.environ,
                {
                    "NEXUSGEO_RERANKER": "1",
                    "NEXUSGEO_RERANKER_MODELO": str(ausente),
                },
            ):
                originais = {0: 0.2, 1: 0.1}
                novo, meta = reranker_service.aplicar_reranker(
                    "pergunta",
                    {0: {"texto": "a"}, 1: {"texto": "b"}},
                    originais,
                )

        self.assertEqual(novo, originais)
        self.assertTrue(meta["ativo"])
        self.assertFalse(meta["ok"])
        self.assertEqual(meta["motivo"], "modelo_indisponivel")

    def test_hash_ausente_reprova_antes_de_carregar_sessao(self):
        with tempfile.TemporaryDirectory() as tmp:
            modelo = pathlib.Path(tmp) / "model.onnx"
            modelo.write_bytes(b"onnx falso")
            ambiente = {
                "NEXUSGEO_RERANKER": "1",
                "NEXUSGEO_RERANKER_MODELO": str(modelo),
            }
            with patch.dict(os.environ, ambiente, clear=False):
                os.environ.pop("NEXUSGEO_RERANKER_SHA256", None)
                novo, meta = reranker_service.aplicar_reranker(
                    "p",
                    {0: {"texto": "a"}, 1: {"texto": "b"}},
                    {0: 0.2, 1: 0.1},
                )

        self.assertEqual(meta["motivo"], "hash_nao_configurado")
        self.assertEqual(novo, {0: 0.2, 1: 0.1})

    def test_hash_divergente_reprova(self):
        with tempfile.TemporaryDirectory() as tmp:
            modelo = pathlib.Path(tmp) / "model.onnx"
            modelo.write_bytes(b"onnx falso")
            with patch.dict(
                os.environ,
                {
                    "NEXUSGEO_RERANKER": "1",
                    "NEXUSGEO_RERANKER_MODELO": str(modelo),
                    "NEXUSGEO_RERANKER_SHA256": "0" * 64,
                },
            ):
                novo, meta = reranker_service.aplicar_reranker(
                    "p",
                    {0: {"texto": "a"}, 1: {"texto": "b"}},
                    {0: 0.2, 1: 0.1},
                )

        self.assertEqual(meta["motivo"], "hash_divergente")
        self.assertEqual(novo, {0: 0.2, 1: 0.1})

    def test_reordenar_com_pontuador_falso(self):
        candidatos = [
            {"posicao": 0, "texto": "a"},
            {"posicao": 1, "texto": "b"},
            {"posicao": 2, "texto": "c"},
        ]

        def falso(_consulta, textos):
            self.assertEqual(textos, ["a", "b", "c"])
            return [0.1, 0.9, 0.5]

        resultado = reranker_service.reordenar(
            "pergunta", candidatos, pontuador=falso
        )

        self.assertTrue(resultado["ok"])
        self.assertEqual(resultado["ordenados"], [1, 2, 0])
        self.assertEqual(resultado["pontuacoes"][1], 0.9)

    def test_pontuador_com_tamanho_errado_cai_no_fallback(self):
        candidatos = [
            {"posicao": 0, "texto": "a"},
            {"posicao": 1, "texto": "b"},
        ]
        resultado = reranker_service.reordenar(
            "p", candidatos, pontuador=lambda _q, _t: [1.0]
        )

        self.assertFalse(resultado["ok"])
        self.assertEqual(resultado["motivo"], "tamanho_saida_invalido")
        self.assertEqual(resultado["ordenados"], [0, 1])

    def test_excecao_do_pontuador_cai_no_fallback(self):
        def quebra(_q, _t):
            raise RuntimeError("falha simulada")

        resultado = reranker_service.reordenar(
            "p",
            [{"posicao": 0, "texto": "a"}, {"posicao": 1, "texto": "b"}],
            pontuador=quebra,
        )

        self.assertFalse(resultado["ok"])
        self.assertEqual(resultado["ordenados"], [0, 1])
        self.assertIn("falha_reranker", resultado["motivo"])

    def test_aplicar_reordena_topo_e_preserva_resto(self):
        indice = {posicao: {"texto": f"texto {posicao}", "_ordem": posicao} for posicao in range(4)}

        def falso(_consulta, textos):
            return [0.1, 0.9, 0.5, 0.2][: len(textos)]

        with patch.dict(os.environ, {"NEXUSGEO_RERANKER": "1"}):
            with patch.object(reranker_service, "_pontuador_onnx", falso):
                novo, meta = reranker_service.aplicar_reranker(
                    "pergunta",
                    indice,
                    {0: 0.1, 1: 0.2, 2: 0.3, 3: 0.4},
                    top_n=3,
                )

        self.assertTrue(meta["ok"])
        self.assertEqual(meta["motivo"], "reordenado")
        self.assertEqual(meta["top_n"], 3)
        # Candidatos ao topo do RRF: posições 3, 2, 1 (nessa ordem).
        # O falso pontua [0.1, 0.9, 0.5], logo a ordem fica 2, 1, 3.
        ordenados = sorted(novo.items(), key=lambda par: -par[1])
        self.assertEqual([posicao for posicao, _ in ordenados[:3]], [2, 1, 3])
        self.assertEqual(novo[0], 0.1)

    def test_sem_candidatos_declara_motivo(self):
        with patch.dict(os.environ, {"NEXUSGEO_RERANKER": "1"}):
            novo, meta = reranker_service.aplicar_reranker("p", [], {})

        self.assertEqual(novo, {})
        self.assertEqual(meta["motivo"], "sem_candidatos")


if __name__ == "__main__":
    unittest.main()
