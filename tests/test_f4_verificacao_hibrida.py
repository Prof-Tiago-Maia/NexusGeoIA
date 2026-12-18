"""Testes da F4: verificador determinístico de conteúdo e busca híbrida RRF/SHA."""

import pathlib
import tempfile
import unittest

from core.content_verifier import (
    extrair_entidades_verificaveis,
    verificar_conteudo_deterministico,
)
from core.pipeline import executar_consulta_pipeline
from core.evidence_catalog import montar_catalogo
from services.rag_service import (
    _assinatura_arquivos,
    _formatar_trecho,
    _sha256_arquivo,
    fusao_rrf,
)


class TestF4VerificacaoEHibrida(unittest.TestCase):
    """Cobre verificador determinístico (números/unidades/códigos) e RRF/SHA."""

    def test_extrair_entidades_e_conferencia_sem_divergencia(self):
        ent = extrair_entidades_verificaveis(
            "Teor de 12,5 ppm na folha SA.20-Z-D-III (escala 1:25.000), processo 48001.001234/2020-11."
        )
        self.assertIn("12.5 ppm", ent["medidas"])
        self.assertIn("1:25.000", ent["escalas"])
        self.assertIn("SA.20-Z-D-III", ent["cims"])
        self.assertIn("48001.001234/2020-11", ent["codigos"])

        catalogo = [
            {
                "evidence_id": "E-ANM-1",
                "titulo": "Processo 48001.001234/2020-11",
                "resumo": "Teor médio 12.5 ppm na folha SA.20-Z-D-III em 1:25.000.",
            }
        ]
        res = verificar_conteudo_deterministico(
            [
                {
                    "texto": "Teor de 12,5 ppm na folha SA.20-Z-D-III.",
                    "classificacao": "OBSERVED",
                    "evidence_id": "E-ANM-1",
                }
            ],
            catalogo,
        )
        self.assertTrue(res["conforme"])
        self.assertEqual(res["verificados"], 1)
        self.assertEqual(res["divergencias"], [])

    def test_divergencia_factual_rebaixa_veredito_no_pipeline(self):
        def duble_responder(**_kwargs):
            return {
                "resposta": "O teor medido foi de 500 ppm na amostra [E-SGB-1].",
                "dados": {
                    "sgb": {
                        "registros": [
                            {
                                "titulo": "Boletim Geoquímico",
                                "resumo": "O teor medido na amostra foi de 50 ppm.",
                                "ano": "2024",
                                "link": "https://rigeo.sgb.gov.br/2",
                            }
                        ]
                    }
                },
                "roteamento": {"workflow": "consulta_direta"},
            }

        res = executar_consulta_pipeline(
            {"pergunta": "Qual o teor?", "usar_sgb": True},
            idioma="pt",
            responder_fn=duble_responder,
        )
        self.assertFalse(res["verificacao_conteudo"]["conforme"])
        self.assertEqual(res["governanca"].veredito, "HOLD")
        self.assertEqual(res["governanca"].motivo_codigo, "divergencia_factual")

    def test_separador_de_milhar_pt_nao_gera_falso_positivo(self):
        """Regressão: 1.250 m e 1250 m são o mesmo valor."""

        catalogo = [
            {
                "evidence_id": "E-SGB-1",
                "titulo": "Boletim de sondagem",
                "resumo": "Profundidade final de 1250 m na folha SA.20-Z-D-III.",
            }
        ]
        res = verificar_conteudo_deterministico(
            [
                {
                    "texto": "Profundidade final de 1.250 m na folha SA.20-Z-D-III [E-SGB-1].",
                    "classificacao": "OBSERVED",
                    "evidence_id": "E-SGB-1",
                }
            ],
            catalogo,
        )

        self.assertTrue(res["conforme"], res["divergencias"])
        self.assertEqual(res["divergencias"], [])

    def test_milhar_nao_esconde_divergencia_real(self):
        catalogo = [
            {
                "evidence_id": "E-SGB-1",
                "titulo": "Boletim de sondagem",
                "resumo": "Profundidade final de 1250 m.",
            }
        ]
        res = verificar_conteudo_deterministico(
            [
                {
                    "texto": "Profundidade final de 2.500 m [E-SGB-1].",
                    "classificacao": "OBSERVED",
                    "evidence_id": "E-SGB-1",
                }
            ],
            catalogo,
        )

        self.assertFalse(res["conforme"])
        self.assertEqual(res["divergencias"][0]["valor"], "2.500 m")

    def test_multiplos_marcadores_verificam_todas_as_evidencias(self):
        """O número pode vir da segunda fonte citada na mesma frase."""

        catalogo = [
            {"evidence_id": "E-SGB-1", "titulo": "Unidade", "resumo": "Afloramento de gnaisse."},
            {"evidence_id": "E-ANA-2", "titulo": "Base", "resumo": "Escala 1:250.000 na área."},
        ]

        ok = verificar_conteudo_deterministico(
            [
                {
                    "texto": "Escala 1:250.000 na área [E-SGB-1] [E-ANA-2].",
                    "classificacao": "OBSERVED",
                    "evidence_id": "E-SGB-1",
                }
            ],
            catalogo,
        )
        self.assertTrue(ok["conforme"], ok["divergencias"])

        divergente = verificar_conteudo_deterministico(
            [
                {
                    "texto": "Escala 1:100.000 na área [E-SGB-1] [E-ANA-2].",
                    "classificacao": "OBSERVED",
                    "evidence_id": "E-SGB-1",
                }
            ],
            catalogo,
        )
        self.assertFalse(divergente["conforme"])
        self.assertEqual(divergente["divergencias"][0]["valor"], "1:100.000")

    def test_fusao_rrf_prioriza_itens_consistentes_em_multiplos_rankings(self):
        r1 = {0: 5.0, 1: 4.0, 2: 1.0}
        r2 = {2: 10.0, 1: 9.0, 3: 1.0}
        combinado = fusao_rrf([r1, r2], k=60)
        # Posição 1 aparece em rank 2 nos dois rankings (2/62); posição 2 em rank 3 e 1 (1/63 + 1/61)
        self.assertIn(1, combinado)
        self.assertGreater(combinado[1], combinado[3])

    def test_assinatura_arquivos_inclui_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = pathlib.Path(tmp) / "doc.txt"
            arq.write_text("litologia gnaisse", encoding="utf-8")
            sha = _sha256_arquivo(arq)
            self.assertEqual(len(sha), 64)
            assinatura = _assinatura_arquivos([arq])
            self.assertEqual(assinatura[0][3], sha)


    def test_toponimo_com_uf_trocada_gera_divergencia(self):
        catalogo = [
            {
                "evidence_id": "E-ANM-1",
                "titulo": "Processo minerário",
                "resumo": "Mina de argila em Iranduba/AM.",
            }
        ]
        res = verificar_conteudo_deterministico(
            [
                {
                    "texto": "A ocorrência fica em Iranduba/PA [E-ANM-1].",
                    "classificacao": "OBSERVED",
                    "evidence_id": "E-ANM-1",
                }
            ],
            catalogo,
        )

        self.assertFalse(res["conforme"])
        tipos = {d["tipo"] for d in res["divergencias"]}
        self.assertIn("toponimo", tipos)

    def test_toponimo_ausente_na_evidencia(self):
        catalogo = [
            {
                "evidence_id": "E-ANM-1",
                "titulo": "Processo minerário",
                "resumo": "Mina de argila em Iranduba/AM.",
            }
        ]
        res = verificar_conteudo_deterministico(
            [
                {
                    "texto": "A ocorrência fica em Manaus/AM [E-ANM-1].",
                    "classificacao": "OBSERVED",
                    "evidence_id": "E-ANM-1",
                }
            ],
            catalogo,
        )

        self.assertFalse(res["conforme"])
        self.assertEqual(res["divergencias"][0]["tipo"], "toponimo")

    def test_rotulo_de_tabela_nao_vira_toponimo(self):
        catalogo = [
            {"evidence_id": "E-ANM-1", "titulo": "Tabela", "resumo": "Origem dos dados."}
        ]
        res = verificar_conteudo_deterministico(
            [
                {
                    "texto": "A coluna Município de Origem indica a fonte [E-ANM-1].",
                    "classificacao": "OBSERVED",
                    "evidence_id": "E-ANM-1",
                }
            ],
            catalogo,
        )

        self.assertTrue(res["conforme"], res["divergencias"])

    def test_pipeline_rebaixa_hold_por_toponimo(self):
        def duble_responder(**_kwargs):
            return {
                "resposta": "A mina está em Iranduba/PA [E-SGB-1].",
                "dados": {
                    "sgb": {
                        "registros": [
                            {
                                "titulo": "Mapa de Iranduba/AM",
                                "resumo": "Ocorrência de argila em Iranduba/AM.",
                                "ano": "2024",
                                "link": "https://rigeo.sgb.gov.br/3",
                            }
                        ]
                    }
                },
                "roteamento": {"workflow": "consulta_direta"},
            }

        res = executar_consulta_pipeline(
            {"pergunta": "Onde fica a mina?", "usar_sgb": True},
            idioma="pt",
            responder_fn=duble_responder,
        )

        self.assertFalse(res["verificacao_conteudo"]["conforme"])
        self.assertEqual(res["governanca"].veredito, "HOLD")
        self.assertEqual(res["governanca"].motivo_codigo, "divergencia_factual")


    def test_sha256_memoizado_por_versao_e_exposto(self):
        with tempfile.TemporaryDirectory() as tmp:
            arquivo = pathlib.Path(tmp) / "doc.txt"
            arquivo.write_text("litologia gnaisse", encoding="utf-8")

            primeiro = _sha256_arquivo(arquivo)
            segundo = _sha256_arquivo(arquivo)

            self.assertEqual(primeiro, segundo)
            self.assertEqual(len(primeiro), 64)

            # Mudar o conteúdo invalida a memoização (a chave tem mtime/tamanho).
            arquivo.write_text("litologia xisto", encoding="utf-8")
            terceiro = _sha256_arquivo(arquivo)

            self.assertNotEqual(primeiro, terceiro)

            trecho = _formatar_trecho(
                {
                    "documento": "doc.txt",
                    "caminho": "doc.txt",
                    "pagina": 1,
                    "texto": "litologia gnaisse",
                    "_sha256": terceiro,
                },
                0.9,
            )

            self.assertEqual(trecho["sha256"], terceiro)

    def test_catalogo_carrega_hash_do_documento(self):
        catalogo = montar_catalogo({
            "documentos": {
                "trechos": [
                    {
                        "documento": "laudo.pdf",
                        "pagina": 3,
                        "texto": "Afloramento de gnaisse.",
                        "sha256": "a" * 64,
                    }
                ]
            }
        })

        self.assertEqual(catalogo[0]["hash"], "a" * 64)


if __name__ == "__main__":
    unittest.main()
