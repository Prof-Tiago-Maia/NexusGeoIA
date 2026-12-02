"""Testes de segurança P0: integridade GGUF (SHA-256), limites de PDF/OCR e upload."""

import hashlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import setup_llm
from services import document_parser, rag_service


class _RespostaFake(io.BytesIO):
    def __init__(self, dados):
        super().__init__(dados)
        self.headers = {"Content-Length": str(len(dados))}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class TestSegurancaP0(unittest.TestCase):
    """Valida verificações de segurança adicionadas na Fase 1."""

    def test_gguf_sha256_falha_fechado_sem_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "modelo.gguf"
            arq.write_bytes(b"conteudo-gguf")
            with mock.patch.dict(os.environ, {"NEXUSGEO_GGUF_SHA256": ""}, clear=False):
                with self.assertRaises(setup_llm.ErroDownload):
                    setup_llm.verificar_sha256_gguf(arq)

    def test_gguf_sha256_oficial_aceito_sem_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "nexusgeo-qwen3-4b-v2-Q4_K_M.gguf"
            dados = b"gguf-oficial-simulado"
            arq.write_bytes(dados)
            digest = hashlib.sha256(dados).hexdigest()
            with mock.patch.dict(os.environ, {"NEXUSGEO_GGUF_SHA256": ""}, clear=False), mock.patch.object(
                setup_llm, "SHA256_GGUF_OFICIAL", digest
            ):
                self.assertEqual(setup_llm.verificar_sha256_gguf(arq), digest)

    def test_gguf_sha256_correto_e_incorreto(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "modelo.gguf"
            dados = b"conteudo-gguf-valido"
            arq.write_bytes(dados)
            digest = hashlib.sha256(dados).hexdigest()
            self.assertEqual(setup_llm.verificar_sha256_gguf(arq, sha256_esperado=digest), digest)
            with self.assertRaises(setup_llm.ErroDownload):
                setup_llm.verificar_sha256_gguf(arq, sha256_esperado="0" * 64)

    def test_download_gguf_remove_part_em_divergencia(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "nexus.gguf"
            dados = b"bytes-corrompidos"
            with self.assertRaises(setup_llm.ErroDownload):
                setup_llm.baixar_gguf_oficial(
                    url="https://exemplo.invalid/nexus.gguf",
                    destino=destino,
                    abrir=lambda _u: _RespostaFake(dados),
                    sha256_esperado="f" * 64,
                )
            self.assertFalse(destino.exists())
            self.assertFalse(destino.with_name("nexus.gguf.part").exists())

    def test_ocr_pagina_recusa_dimensao_excessiva_antes_de_pixmap(self):
        pagina = mock.MagicMock()
        pagina.rect = mock.Mock(width=50000, height=50000)
        motivo = {}
        texto = document_parser.ocr_pagina(pagina, registro_motivo=motivo)
        self.assertEqual(texto, "")
        self.assertEqual(motivo.get("paginas_puladas"), 1)
        pagina.get_pixmap.assert_not_called()

    def test_upload_recusa_pdf_sem_assinatura(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(rag_service, "DIRETORIO_DOCS", Path(tmp)):
                with self.assertRaises(rag_service.DocumentoInvalidoError):
                    rag_service.salvar_documento("falso.pdf", b"NAO_E_PDF")
                self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_upload_recusa_acima_do_limite(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(rag_service, "DIRETORIO_DOCS", Path(tmp)):
                with mock.patch.object(document_parser, "TAMANHO_MAXIMO_ARQUIVO", 10):
                    with self.assertRaises(rag_service.DocumentoInvalidoError):
                        rag_service.salvar_documento("grande.txt", b"0123456789ABCDEF")
                    self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_upload_caminho_feliz_txt_e_cp1252(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            cache = Path(tmp) / "cache"
            docs.mkdir()
            cache.mkdir()
            conteudo = "Relatório geológico: bacia sedimentar\n".encode("cp1252")
            resultado_fake = SimpleNamespace(
                markdown="Relatório geológico: bacia sedimentar",
                caracteres_uteis=30,
                paginas=1,
                valido=True,
                do_cache=False,
                caminho_md="",
                paginas_totais=1,
                paginas_com_texto=1,
                paginas_ocr=0,
                paginas_vazias=0,
                motivo=None,
            )
            with mock.patch.object(rag_service, "DIRETORIO_DOCS", docs), mock.patch.object(
                document_parser, "DIRETORIO_CACHE", cache
            ), mock.patch.object(
                rag_service.document_parser,
                "converter_arquivo",
                return_value=resultado_fake,
            ):
                destino = rag_service.salvar_documento("notas.txt", conteudo)
                self.assertEqual(destino.nome, "notas.txt")
                self.assertEqual(Path(destino.caminho).read_bytes(), conteudo)

    def test_upload_pdf_binario_preserva_bytes_e_trata_colisao(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs"
            cache = Path(tmp) / "cache"
            docs.mkdir()
            cache.mkdir()
            conteudo = b"%PDF-1.4\n1 0 obj\n\x00\x01\n%%EOF\n"
            resultado_fake = SimpleNamespace(
                markdown="Mapa geológico",
                caracteres_uteis=40,
                paginas=1,
                valido=True,
                do_cache=False,
                caminho_md="",
                paginas_totais=1,
                paginas_com_texto=1,
                paginas_ocr=0,
                paginas_vazias=0,
                motivo=None,
            )
            with mock.patch.object(rag_service, "DIRETORIO_DOCS", docs), mock.patch.object(
                document_parser, "DIRETORIO_CACHE", cache
            ), mock.patch.object(
                rag_service.document_parser,
                "converter_arquivo",
                return_value=resultado_fake,
            ):
                d1 = rag_service.salvar_documento("mapa.pdf", conteudo)
                d2 = rag_service.salvar_documento("mapa.pdf", b"%PDF-1.4\nnovo\n")
                self.assertEqual(Path(d1.caminho).read_bytes(), conteudo)
                self.assertEqual(d1.nome, "mapa.pdf")
                self.assertEqual(d2.nome, "mapa_1.pdf")
                self.assertEqual(Path(d2.caminho).read_bytes(), b"%PDF-1.4\nnovo\n")


if __name__ == "__main__":
    unittest.main()
