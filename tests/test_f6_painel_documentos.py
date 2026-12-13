"""Painel de documentos: a legenda da busca semântica precisa aparecer."""

import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from tests._apptest_isolation import isolar_ambiente_apptest

RAIZ = Path(__file__).resolve().parent.parent
APP = str(RAIZ / "app.py")


class _RespOllama:
    def raise_for_status(self):
        return None

    def json(self):
        return {"version": "teste"}


MENSAGEM_COM_BUSCA = [
    {
        "role": "assistant",
        "content": "O gnaisse ocorre no embasamento.",
        "governanca": {
            "veredito": "PASS",
            "motivo_codigo": "contrato_valido",
            "motivo": "ok",
            "afirmacoes": [
                {
                    "texto": "O gnaisse ocorre no embasamento.",
                    "classificacao": "INFERRED",
                    "evidence_id": None,
                }
            ],
        },
        "roteamento": {
            "usar_documentos": True,
            "documentos_locais": ["laudo.pdf"],
            "busca_documentos": {
                "semantica": True,
                "amostragem": False,
                "trechos": 6,
            },
        },
    }
]


class TestPainelDocumentos(unittest.TestCase):
    """A explicação da busca precisa sobreviver no histórico e aparecer."""

    def setUp(self):
        isolar_ambiente_apptest(self)

        for alvo, retorno in (
            ("services.llm_service.listar_modelos_locais", ["qwen3:4b"]),
            ("services.llm_service.garantir_ollama_ativo", True),
            ("requests.get", _RespOllama()),
        ):
            p = patch(alvo, return_value=retorno)
            p.start()
            self.addCleanup(p.stop)

    def test_legenda_de_busca_semantica_no_painel(self):
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.session_state["mensagens"] = MENSAGEM_COM_BUSCA
        at.run()

        self.assertFalse(at.exception, [str(e.value)[:300] for e in at.exception])

        legendas = " ".join(item.value for item in at.caption)
        self.assertIn("sinal semântico", legendas)
        self.assertIn("bge-m3", legendas)

    def test_sem_busca_semantica_nao_mostra_a_legenda(self):
        mensagem = [dict(MENSAGEM_COM_BUSCA[0])]
        mensagem[0]["roteamento"] = {
            "usar_documentos": True,
            "documentos_locais": ["laudo.pdf"],
            "busca_documentos": {"semantica": False, "amostragem": False, "trechos": 2},
        }

        at = AppTest.from_file(APP, default_timeout=60).run()
        at.session_state["mensagens"] = mensagem
        at.run()

        legendas = " ".join(item.value for item in at.caption)
        self.assertNotIn("sinal semântico", legendas)


if __name__ == "__main__":
    unittest.main()