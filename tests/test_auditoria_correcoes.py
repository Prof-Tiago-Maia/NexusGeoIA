"""Testes unitários das correções da auditoria cruzada (P0.1 a P2.4)."""

import ast
import concurrent.futures
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from services import db_service, document_parser, llm_service, rag_service
import setup_llm


class TestAuditoriaCorrecoes(unittest.TestCase):
    """Cobertura das correções de governança, VACUUM, OCR, RAG, GGUF e i18n."""

    def test_classificar_intencao_repara_uma_vez(self):
        fake_client = mock.MagicMock()
        fake_client.chat.side_effect = [
            {"message": {"content": "nao-eh-json"}},
            {
                "message": {
                    "content": (
                        '{"intencao": "RIGEO_ONLY", '
                        '"justificativa": "pedido do SGB"}'
                    )
                }
            },
        ]
        with mock.patch.object(llm_service, "cliente", fake_client):
            res = llm_service.classificar_intencao_fontes(
                "Estudos do SGB sobre o Amazonas",
                [],
                modelo="qwen3:4b",
            )
        self.assertEqual(res["intencao"], "RIGEO_ONLY")
        self.assertTrue(res["reparado"])
        self.assertEqual(fake_client.chat.call_count, 2)

    def test_classificar_intencao_falha_apos_reparo(self):
        fake_client = mock.MagicMock()
        fake_client.chat.return_value = {"message": {"content": "nao-eh-json"}}
        with mock.patch.object(llm_service, "cliente", fake_client):
            with self.assertRaises(llm_service.ClassificacaoIntencaoError):
                llm_service.classificar_intencao_fontes(
                    "Pergunta",
                    [],
                    modelo="qwen3:4b",
                )
        self.assertEqual(fake_client.chat.call_count, 2)

    def test_extrair_contrato_governanca_sucesso_observed_inferred(self):
        fake_resp = {
            "message": {
                "content": '{"claims": [{"texto": "Poço P1", "classificacao": "OBSERVED", "evidence_id": "E1"}, {"texto": "Hipótese", "classificacao": "INFERRED", "evidence_id": null}]}'
            }
        }
        fake_client = mock.MagicMock()
        fake_client.chat.return_value = fake_resp
        with mock.patch.object(llm_service, "Client", return_value=fake_client):
            res = llm_service.extrair_contrato_governanca(
                "Poço P1 com água.",
                [{"evidence_id": "E1", "fonte": "SIAGAS", "localizador": "p.1"}],
            )
        self.assertIsNotNone(res)
        self.assertEqual(res["veredito"], "PASS")
        self.assertEqual(len(res["claims"]), 2)

    def test_extrair_contrato_governanca_timeout_retorna_none(self):
        fake_client = mock.MagicMock()
        fake_client.chat.side_effect = TimeoutError("timeout")
        with mock.patch.object(llm_service, "Client", return_value=fake_client):
            res = llm_service.extrair_contrato_governanca("Texto", [])
        self.assertIsNone(res)

    def test_extrair_contrato_governanca_json_invalido_retorna_hold(self):
        fake_client = mock.MagicMock()
        fake_client.chat.return_value = {"message": {"content": "nao-eh-json"}}
        with mock.patch.object(llm_service, "Client", return_value=fake_client):
            res = llm_service.extrair_contrato_governanca("Texto", [])
        self.assertIsNotNone(res)
        self.assertEqual(res["veredito"], "HOLD")
        self.assertEqual(
            res["motivo_codigo"],
            "governanca_extracao_invalida",
        )
        self.assertTrue(res["abstencao"])
        self.assertEqual(fake_client.chat.call_count, 2)

    def test_extrair_contrato_governanca_repara_uma_vez(self):
        fake_client = mock.MagicMock()
        fake_client.chat.side_effect = [
            {"message": {"content": "nao-eh-json"}},
            {
                "message": {
                    "content": (
                        '{"claims": [{"texto": "Poço P1", '
                        '"classificacao": "OBSERVED", '
                        '"evidence_id": "E1"}]}'
                    )
                }
            },
        ]
        with mock.patch.object(llm_service, "Client", return_value=fake_client):
            res = llm_service.extrair_contrato_governanca(
                "Poço P1 com água.",
                [{"evidence_id": "E1", "fonte": "SIAGAS", "localizador": "p.1"}],
            )
        self.assertIsNotNone(res)
        self.assertEqual(res["veredito"], "PASS")
        self.assertTrue(res["reparado"])
        self.assertEqual(fake_client.chat.call_count, 2)

    def test_extrair_contrato_governanca_claims_vazias_retorna_hold(self):
        fake_client = mock.MagicMock()
        fake_client.chat.return_value = {"message": {"content": '{"claims": []}'}}
        with mock.patch.object(llm_service, "Client", return_value=fake_client):
            res = llm_service.extrair_contrato_governanca("Texto", [])
        self.assertIsNotNone(res)
        self.assertEqual(res["veredito"], "HOLD")
        self.assertEqual(res["motivo_codigo"], "governanca_sem_afirmacoes")

    def test_extrair_contrato_governanca_truncamento_marca_parcial_hold(self):
        fake_client = mock.MagicMock()
        fake_client.chat.return_value = {
            "message": {"content": '{"claims": [{"texto": "A", "classificacao": "INFERRED", "evidence_id": null}]}'}
        }
        with mock.patch.dict("os.environ", {"NEXUSGEO_GOVERNANCA_MAX_CARACTERES": "250"}):
            with mock.patch.object(llm_service, "Client", return_value=fake_client):
                res = llm_service.extrair_contrato_governanca("X" * 500, [])
        self.assertIsNotNone(res)
        self.assertTrue(res.get("parcial"))
        self.assertEqual(res["veredito"], "HOLD")
        self.assertEqual(res["motivo_codigo"], "governanca_parcial")

    def test_governanca_auditoria_desligada_por_env(self):
        with mock.patch.dict("os.environ", {"NEXUSGEO_GOVERNANCA_ATIVA": "0"}):
            self.assertFalse(llm_service.governanca_auditoria_ativa())

    def test_excluir_sessao_nao_falha_se_vacuum_falhar(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "vac.db"
            db_service.inicializar_banco(db_path)
            sid = db_service.criar_sessao(titulo="Teste", caminho_db=db_path)
            with mock.patch.object(db_service, "compactar_banco", side_effect=RuntimeError("boom")):
                self.assertTrue(db_service.excluir_sessao(sid, caminho_db=db_path))

    def test_ocr_a0_reduz_dpi_e_renderiza(self):
        pagina = mock.MagicMock()
        pagina.rect = mock.Mock(width=3000, height=4500)  # Prancha A0+ alongada em pt
        pixmap = mock.MagicMock(width=100, height=100)
        pixmap.tobytes.return_value = b"png"
        pagina.get_pixmap.return_value = pixmap
        with mock.patch.object(document_parser, "obter_motor_ocr", return_value=lambda _b: [(None, "A0 OK", 0.99)]):
            texto = document_parser.ocr_pagina(pagina)
        self.assertEqual(texto, "A0 OK")
        dpi_usado = pagina.get_pixmap.call_args.kwargs["dpi"]
        self.assertGreaterEqual(dpi_usado, document_parser.DPI_OCR_MINIMO)
        self.assertLess(dpi_usado, document_parser.DPI_OCR)

    def test_cache_indice_rag_eviction_limpeza_e_concorrencia(self):
        rag_service.limpar_cache()
        with tempfile.TemporaryDirectory() as tmp:
            arqs = []
            for i in range(4):
                p = Path(tmp) / f"doc_{i}.txt"
                p.write_text(f"conteudo {i}", encoding="utf-8")
                arqs.append(p)

            with mock.patch.object(rag_service, "_trechos_do_arquivo", return_value=[{"documento": "d", "texto": "t", "pagina": 1}]):
                for p in arqs:
                    rag_service._montar_indice([p])
                self.assertLessEqual(len(rag_service._CACHE_INDICE), rag_service.MAXIMO_CACHE_INDICE)

                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    futs = [pool.submit(rag_service._montar_indice, [arqs[0]]) for _ in range(4)]
                    for fut in futs:
                        ind, _freq = fut.result()
                        self.assertEqual(len(ind), 1)

            rag_service.limpar_cache()
            self.assertEqual(len(rag_service._CACHE_INDICE), 0)

    def test_caminho_gguf_local_hash_divergente_retorna_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            modelo = Path(tmp) / "models" / setup_llm.ARQUIVO_GGUF_LOCAL
            modelo.parent.mkdir(parents=True, exist_ok=True)
            modelo.write_bytes(b"conteudo-gguf-fake")
            with mock.patch.object(setup_llm.config, "diretorio_do_projeto", return_value=tmp):
                with mock.patch.object(setup_llm, "GGUF_CACHE_PADRAO", Path(tmp) / "inexistente.gguf"):
                    self.assertIsNone(setup_llm.caminho_gguf_local())

    def test_upload_pdf_com_lixo_inicial_e_cota_invalida(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(rag_service, "DIRETORIO_DOCS", Path(tmp)):
                with mock.patch.dict("os.environ", {"NEXUSGEO_DOCS_COTA_BYTES": "invalido"}):
                    md_fake = Path(tmp) / "valido.md"
                    md_fake.write_text("Texto PDF válido suficiente para indexação. " * 3, encoding="utf-8")
                    res_fake = mock.MagicMock(
                        texto="Texto PDF válido suficiente para indexação. " * 3,
                        paginas=1,
                        paginas_ocr=0,
                        do_cache=False,
                        caminho_md=md_fake,
                    )
                    with mock.patch.object(rag_service.document_parser, "converter_arquivo", return_value=res_fake):
                        salvo = rag_service.salvar_documento("valido.pdf", b"\x00\x00%PDF-1.4\n%%EOF")
                        self.assertTrue(Path(salvo.caminho).exists())

    def test_i18n_sem_chaves_duplicadas_ast(self):
        caminho = Path(__file__).resolve().parent.parent / "utils" / "i18n.py"
        arvore = ast.parse(caminho.read_text(encoding="utf-8"), filename=str(caminho))
        duplicatas = []
        for node in ast.walk(arvore):
            if isinstance(node, ast.Dict):
                vistas = set()
                for k in node.keys:
                    if isinstance(k, ast.Constant) and isinstance(k.value, str):
                        if k.value in vistas:
                            duplicatas.append(k.value)
                        vistas.add(k.value)
        self.assertEqual(duplicatas, [], f"Chaves duplicadas em utils/i18n.py: {duplicatas}")


if __name__ == "__main__":
    unittest.main()
