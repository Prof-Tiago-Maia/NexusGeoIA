"""Testes P1: cache de modelos, cache de índice RAG e busca/paginação FTS5."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from services import db_service, llm_service, rag_service


class TestP1PerformanceEFTS(unittest.TestCase):
    """Valida melhorias de performance e busca FTS5 da Fase 2."""

    def test_listar_modelos_locais_com_timeout_e_fallback(self):
        with mock.patch("services.llm_service.Client", side_effect=TimeoutError("lento")) as mocked:
            modelos = llm_service.listar_modelos_locais(timeout=0.1)
            mocked.assert_called_once()
            self.assertTrue(len(modelos) >= 1)

    def test_cache_indice_rag_por_assinatura(self):
        rag_service._CACHE_INDICE.clear()
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "nota.txt"
            arq.write_text("Geologia do Quadrilátero Ferrífero com hematita.", encoding="utf-8")
            with mock.patch.object(rag_service, "_trechos_do_arquivo", return_value=[]) as mocked:
                rag_service._montar_indice([arq])
                rag_service._montar_indice([arq])
                self.assertEqual(mocked.call_count, 1)

                arq.write_text("Geologia do Quadrilátero Ferrífero com itabirito e ouro.", encoding="utf-8")
                rag_service._montar_indice([arq])
                self.assertEqual(mocked.call_count, 2)

    def test_fts5_busca_e_paginacao_conversas(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "teste_fts.db"
            db_service.inicializar_banco(db_path)
            with db_service.conexao(db_path) as con:
                for i in range(1, 4):
                    sid = f"sess-{i}"
                    con.execute(
                        "INSERT INTO chat_sessions (id, titulo, criado_em, atualizado_em) VALUES (?, ?, ?, ?)",
                        (sid, f"Projeto {i}", f"2026-01-0{i}T10:00:00", f"2026-01-0{i}T10:00:00"),
                    )
                    con.execute(
                        "INSERT INTO chat_messages (session_id, sequencia, papel, conteudo, criado_em) VALUES (?, ?, ?, ?, ?)",
                        (sid, 1, "user", "Ouro em Apuí" if i == 2 else "Hidrogeologia básica", f"2026-01-0{i}T10:00:00"),
                    )

            with db_service.conexao(db_path) as con:
                hits = con.execute(
                    "SELECT session_id FROM chat_messages_fts WHERE chat_messages_fts MATCH ?",
                    ("Ouro",),
                ).fetchall()
                self.assertEqual([r["session_id"] for r in hits], ["sess-2"])

            self.assertTrue(db_service.excluir_sessao("sess-2", caminho_db=db_path))
            with db_service.conexao(db_path) as con:
                orfaos = con.execute(
                    "SELECT COUNT(*) FROM chat_messages_fts WHERE session_id = ?",
                    ("sess-2",),
                ).fetchone()[0]
                self.assertEqual(orfaos, 0)

            total = db_service.excluir_todas_sessoes(caminho_db=db_path)
            self.assertEqual(total, 2)
            with db_service.conexao(db_path) as con:
                restante = con.execute("SELECT COUNT(*) FROM chat_messages_fts").fetchone()[0]
                self.assertEqual(restante, 0)


if __name__ == "__main__":
    unittest.main()
