"""Testes offline do harness GeoRAG-QA (HF-1).

Nenhum teste acessa rede, Ollama ou banco real; os dados usados são sintéticos.
"""

import json
import pathlib
import tempfile
import unittest

from auditoria.benchmarks import georag_qa


def _item(identificador=1, contextos=None, referencia="Ouro em veio de quartzo."):
    if contextos is None:
        contextos = ["O ouro ocorre em veio de quartzo.", "A prata ocorre em galena."]

    return {
        "idx": identificador,
        "question": "Onde ocorre o ouro?",
        "contexts": contextos,
        "original_ground_truth": referencia,
    }


class TestNormalizacao(unittest.TestCase):
    def test_normaliza_campos_esperados(self):
        item = georag_qa.normalizar_item(_item())

        self.assertEqual(item["id"], 1)
        self.assertEqual(len(item["contextos"]), 2)
        self.assertEqual(item["resposta_referencia"], "Ouro em veio de quartzo.")

    def test_contexto_texto_e_aceito_como_lista(self):
        bruto = _item()
        bruto["contexts"] = "  texto unico  "
        item = georag_qa.normalizar_item(bruto)
        self.assertEqual(item["contextos"], ["texto unico"])

    def test_campo_obrigatorio_ausente_reprova(self):
        bruto = _item()
        del bruto["original_ground_truth"]

        with self.assertRaises(ValueError):
            georag_qa.normalizar_item(bruto)

    def test_contextos_vazios_reprovam(self):
        with self.assertRaises(ValueError):
            georag_qa.normalizar_item(_item(contextos=[]))

    def test_ids_duplicados_reprovam(self):
        with self.assertRaises(ValueError):
            georag_qa._validar_lista([_item(1), _item(1)])


class TestSplit(unittest.TestCase):
    def test_split_deterministico_e_disjunto(self):
        itens = [_item(indice) for indice in range(1, 21)]
        primeiro = georag_qa.split_deterministico(itens, fracao_dev=0.3, semente=42)
        segundo = georag_qa.split_deterministico(itens, fracao_dev=0.3, semente=42)

        ids_dev = [item["id"] for item in primeiro["dev"]]
        ids_teste = [item["id"] for item in primeiro["teste"]]

        self.assertEqual(ids_dev, [item["id"] for item in segundo["dev"]])
        self.assertEqual(ids_teste, [item["id"] for item in segundo["teste"]])
        self.assertFalse(set(ids_dev) & set(ids_teste))
        self.assertEqual(len(ids_dev) + len(ids_teste), 20)
        self.assertEqual(len(ids_dev), 6)

    def test_manifesto_nao_carrega_textos(self):
        itens = [_item(indice) for indice in range(1, 11)]
        split = georag_qa.split_deterministico(itens)
        manifesto = georag_qa.montar_manifesto_split(
            itens, split, sha256_entrada="abc"
        )

        self.assertEqual(manifesto["licenca"], "CC-BY-NC-4.0")
        self.assertEqual(manifesto["total"], 10)
        self.assertNotIn("question", json.dumps(manifesto))

    def test_fracao_invalida_reprova(self):
        itens = [_item(1), _item(2)]

        with self.assertRaises(ValueError):
            georag_qa.split_deterministico(itens, fracao_dev=1.5)

        with self.assertRaises(ValueError):
            georag_qa.split_deterministico(itens[:1])


class TestAvaliacao(unittest.TestCase):
    def setUp(self):
        self.item = georag_qa.normalizar_item(_item())

    def test_avaliar_citacoes_validas_e_invalidas(self):
        predicao = {
            "id": 1,
            "resposta": "O ouro ocorre em [E-001]; a prata em [E-999].",
            "veredito": "HOLD",
            "contradicao_semantica": True,
        }
        resultado = georag_qa.avaliar_predicao(self.item, predicao)

        self.assertEqual(resultado["citacoes_total"], 2)
        self.assertEqual(resultado["citacoes_validas"], 1)
        self.assertEqual(resultado["citacoes_invalidas"], 1)
        self.assertEqual(resultado["taxa_citacoes_validas"], 0.5)
        self.assertTrue(resultado["resposta_citada"])
        self.assertTrue(resultado["revisao_humana"])
        self.assertTrue(resultado["contradicao_semantica"])
        self.assertIsNotNone(resultado["f1_lexico_referencia"])

    def test_agregacao_conta_itens_sem_predicao(self):
        itens = [
            georag_qa.normalizar_item(_item(1)),
            georag_qa.normalizar_item(_item(2)),
        ]
        predicoes = [
            {"id": 1, "resposta": "Ouro [E-001].", "veredito": "PASS"},
        ]
        metricas = georag_qa.avaliar_predicoes(itens, predicoes)

        self.assertEqual(metricas["total_itens"], 2)
        self.assertEqual(metricas["total_avaliados"], 1)
        self.assertEqual(metricas["sem_predicao"], 1)
        self.assertEqual(metricas["sem_predicao_ids"], [2])
        self.assertEqual(metricas["distribuicao_veredito"], {"PASS": 1})
        self.assertEqual(metricas["taxa_revisao_humana"], 0.0)

    def test_predicao_duplicada_reprova(self):
        itens = [georag_qa.normalizar_item(_item(1))]

        with self.assertRaises(ValueError):
            georag_qa.avaliar_predicoes(
                itens,
                [{"id": 1, "resposta": "x"}, {"id": 1, "resposta": "y"}],
            )

    def test_contextos_viram_evidencias_numeradas(self):
        evidencias = georag_qa.contextos_com_evidencias(["a", "b"])
        self.assertEqual(
            [item["evidence_id"] for item in evidencias],
            ["E-001", "E-002"],
        )


class TestRelatorioEPersistencia(unittest.TestCase):
    def test_relatorio_sem_predicoes_declara_trilhas_nao_executadas(self):
        itens = [georag_qa.normalizar_item(_item(1))]
        split = georag_qa.split_deterministico(itens + [georag_qa.normalizar_item(_item(2))])
        manifesto = georag_qa.montar_manifesto_split(itens, split)
        relatorio = georag_qa.gerar_relatorio(
            itens, manifesto=manifesto, sha256_entrada="abc"
        )

        self.assertEqual(relatorio["trilhas"]["trilha_a_grounding"]["status"], "nao_executado")
        self.assertEqual(relatorio["trilhas"]["trilha_b_recuperacao"]["status"], "nao_executado")
        self.assertIsNone(relatorio["metricas_trilha_a"])

        markdown = georag_qa.renderizar_markdown(relatorio)
        self.assertIn("CC-BY-NC-4.0", markdown)
        self.assertIn("Trilha B", markdown)

    def test_jsonl_roundtrip_e_relatorio(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = pathlib.Path(tmp)
            entrada = raiz / "itens.jsonl"
            georag_qa.salvar_jsonl(entrada, [_item(1), _item(2)])
            itens = georag_qa.carregar_jsonl(entrada)

            self.assertEqual(len(itens), 2)
            self.assertEqual(len(georag_qa.hash_sha256_arquivo(entrada)), 64)

            saida_json = raiz / "rel.json"
            saida_md = raiz / "rel.md"
            relatorio = georag_qa.gerar_relatorio(itens, sha256_entrada="abc")
            georag_qa._salvar_relatorio(relatorio, saida_json, saida_md)
            self.assertTrue(saida_json.exists())
            self.assertTrue(saida_md.exists())

    def test_conversao_parquet_para_jsonl(self):
        try:
            import pandas as pd
        except ImportError:
            self.skipTest("pandas indisponível")

        with tempfile.TemporaryDirectory() as tmp:
            raiz = pathlib.Path(tmp)
            parquet = raiz / "dados.parquet"
            jsonl = raiz / "dados.jsonl"
            bruto = _item(1)
            tabela = pd.DataFrame({
                "idx": [bruto["idx"]],
                "question": [bruto["question"]],
                "contexts": [bruto["contexts"]],
                "original_ground_truth": [bruto["original_ground_truth"]],
            })

            try:
                tabela.to_parquet(parquet, index=False)
            except Exception as erro:  # pragma: no cover - ambiente sem pyarrow
                self.skipTest(f"parquet indisponível: {erro}")

            meta = georag_qa.converter_parquet_para_jsonl(parquet, jsonl)

            self.assertEqual(meta["total"], 1)
            self.assertEqual(len(georag_qa.carregar_jsonl(jsonl)), 1)


if __name__ == "__main__":
    unittest.main()
