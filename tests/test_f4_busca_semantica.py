"""Testes da busca semântica (F4: bge-m3 como terceiro ranking do RRF).

Nenhum teste chama o Ollama: o embedder é injetado por patch, então a
suíte continua offline. A medição real fica no roteiro de navegador.
"""

import os
import unittest
from unittest.mock import patch

from services import rag_service as rag


INDICE = [
    {"_texto_normalizado": "litologia gnaisse com granada", "_sha256": "a"},
    {"_texto_normalizado": "argila caulinica creme", "_sha256": "b"},
    {"_texto_normalizado": "arenito com estratificacao cruzada", "_sha256": "c"},
]


def _embedder_falso(textos, modelo):
    """Vetor 2D determinístico por palavra-chave (sem rede)."""

    vetores = []

    for texto in textos:
        base = texto.lower()

        if "gnaisse" in base or "metamorfic" in base:
            vetores.append([1.0, 0.0])
        elif "argila" in base:
            vetores.append([0.0, 1.0])
        else:
            vetores.append([0.2, 0.2])

    return vetores


class TestBuscaSemantica(unittest.TestCase):
    """O terceiro ranking precisa entrar no RRF e degradar sem erro."""

    def setUp(self):
        rag._CACHE_EMBEDDINGS.clear()
        rag._CACHE_MATRIZ.clear()

    def tearDown(self):
        rag._CACHE_EMBEDDINGS.clear()
        rag._CACHE_MATRIZ.clear()

    def test_cosseno(self):
        self.assertAlmostEqual(rag._cosseno([1, 0], [1, 0]), 1.0)
        self.assertAlmostEqual(rag._cosseno([1, 0], [0, 1]), 0.0)
        self.assertEqual(rag._cosseno([], [1]), 0.0)
        self.assertEqual(rag._cosseno([1, 0], [0, 0]), 0.0)

    def test_ranking_semantico_coloca_o_trecho_certo_em_primeiro(self):
        with patch.object(rag, "_embedar", side_effect=_embedder_falso):
            ranking = rag._ranking_semantico(
                INDICE,
                {"pt": "rocha gnaisse", "en": "gneiss rock"},
                ("assinatura-1",),
            )

        self.assertTrue(ranking)
        melhor = max(ranking, key=ranking.get)
        self.assertEqual(melhor, 0)
        # Cosseno zero não entra no ranking; o que importa é a ordem.
        self.assertGreater(ranking[0], ranking.get(1, 0.0))
        self.assertGreater(ranking[0], ranking.get(2, 0.0))

    def test_cache_evita_reembed_na_segunda_consulta(self):
        chamadas = {"n": 0}

        def contar(textos, modelo):
            chamadas["n"] += 1
            return _embedder_falso(textos, modelo)

        with patch.object(rag, "_embedar", side_effect=contar):
            rag._ranking_semantico(
                INDICE,
                {"pt": "argila", "en": "clay"},
                ("assinatura-2",),
            )
            primeira = chamadas["n"]
            rag._ranking_semantico(
                INDICE,
                {"pt": "argila", "en": "clay"},
                ("assinatura-2",),
            )

        # 1 chamada para a matriz + 1 para a query; a repetição não chama.
        self.assertEqual(primeira, 2)
        self.assertEqual(chamadas["n"], 2)

    def test_falha_do_modelo_degrada_para_vazio(self):
        with patch.object(rag, "_embedar", return_value=None):
            ranking = rag._ranking_semantico(
                INDICE,
                {"pt": "gnaisse", "en": "gneiss"},
                ("assinatura-3",),
            )

        self.assertEqual(ranking, {})

    def test_modelo_desligado_por_ambiente(self):
        with patch.dict(os.environ, {"NEXUSGEO_EMBEDDINGS_MODELO": ""}):
            self.assertEqual(rag.modelo_embeddings(), "")
            self.assertEqual(
                rag._ranking_semantico(
                    INDICE,
                    {"pt": "gnaisse", "en": "gneiss"},
                    ("assinatura-4",),
                ),
                {},
            )

    def test_hibrido_promove_o_item_semanticamente_proximo(self):
        lexicais = {0: 1.0, 1: 0.9, 2: 0.1}
        # O ranking semântico coloca o item 2 (o pior no lexical) em primeiro.
        semanticos = {2: 0.9, 0: 0.4, 1: 0.1}
        queries = {"pt": "rocha metamorfica", "en": "metamorphic rock"}

        sem_semantica = rag._buscar_hibrido(
            INDICE,
            {},
            queries,
            pontuacoes_lexicais=lexicais,
        )
        com_semantica = rag._buscar_hibrido(
            INDICE,
            {},
            queries,
            pontuacoes_lexicais=lexicais,
            ranking_semantico=semanticos,
        )

        self.assertLess(sem_semantica[2], sem_semantica[1])
        self.assertGreater(com_semantica[2], com_semantica[1])

    def test_sem_indice_nao_consulta_o_modelo(self):
        with patch.object(rag, "_embedar", side_effect=AssertionError("nao devia")):
            self.assertEqual(
                rag._ranking_semantico([], {"pt": "x", "en": "x"}, ()),
                {},
            )


if __name__ == "__main__":
    unittest.main()
