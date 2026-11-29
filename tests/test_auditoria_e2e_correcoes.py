"""Testes de regressão das correções levantadas na auditoria E2E ao vivo."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from unittest import mock

from streamlit.string_util import validate_material_icon

from services import external_api_service
from ui import workstation_layout
from utils.i18n import TEXTOS_I18N

RAIZ = Path(__file__).resolve().parent.parent


class TestCorrecoesAuditoriaE2E(unittest.TestCase):
    """Garante que os bugs e melhorias da auditoria E2E não regridam."""

    def test_todos_icones_material_sao_validos_no_streamlit(self):
        """Nenhum arquivo de interface deve usar ícone Material inválido."""

        alvos = [RAIZ / "app.py", *sorted((RAIZ / "ui").glob("*.py"))]
        invalidos = []

        for caminho in alvos:
            texto = caminho.read_text(encoding="utf-8")
            for icone in sorted(set(re.findall(r":material/[a-z0-9_]+:", texto))):
                try:
                    validate_material_icon(icone)
                except Exception as erro:  # noqa: BLE001
                    invalidos.append((caminho.name, icone, str(erro)))

        self.assertEqual(invalidos, [])

    def test_json_governanca_modo_offline_rag_local(self):
        """Exportação JSON deve refletir modo offline RAG local e evidências."""

        bruto = workstation_layout.gerar_json_governanca(
            evidencias=[{"evidence_id": "DOC-1", "citacoes": 2, "aderencia": 100.0}],
            proporcoes={
                "observed": 2,
                "inferred": 0,
                "total": 2,
                "observed_pct": 100.0,
                "inferred_pct": 0.0,
            },
            modelo="nexusgeo-qwen3-4b-v2-q4",
            online=True,
            fontes_externas_ativas=False,
        )
        dados = json.loads(bruto)

        self.assertEqual(dados["modo_operacao"], "offline_rag_local")
        self.assertTrue(dados["ollama_online"])
        self.assertFalse(dados["fontes_externas_ativas"])
        self.assertEqual(dados["modelo"], "nexusgeo-qwen3-4b-v2-q4")
        self.assertEqual(dados["evidencias_ranqueadas"][0]["evidence_id"], "DOC-1")

    def test_geossit_ignora_termos_genericos_de_sondagem_e_documentos(self):
        """Palavras como 'furo', 'teores' e 'documento' não viram filtro GEOSSIT."""

        termos = external_api_service._termos_geossit(
            "Compare os teores de Ni do furo FDH-99 no documento anexado "
            "com processos minerarios e noticias recentes."
        )
        chaves = {external_api_service._chave_termo(t) for t in termos}

        for bloqueado in ("furo", "teores", "documento", "anexado", "processos", "noticias"):
            self.assertNotIn(bloqueado, chaves)

    def test_consultar_ddgs_usa_fallback_backend_lite_em_retentativa(self):
        """Falha na 1ª tentativa do DDGS aciona fallback com backend='lite'."""

        chamadas = []

        class _FakeDDGS:
            def text(self, consulta, region=None, max_results=5, **kwargs):
                chamadas.append(dict(kwargs))
                if not kwargs.get("backend"):
                    raise RuntimeError("falha temporaria backend padrao")
                return [{"title": "Resultado Lite", "href": "https://exemplo.org", "body": "ok"}]

            def __exit__(self, exc_type, exc, tb):
                return False

        with (
            mock.patch.object(external_api_service, "DDGS", _FakeDDGS),
            mock.patch.object(external_api_service, "WEB_TENTATIVAS", 2),
            mock.patch.object(external_api_service, "WEB_ESPERA_ENTRE_TENTATIVAS", 0),
        ):
            resultados, aviso = external_api_service._consultar_ddgs("niquel brasil", 3)

        self.assertIsNone(aviso)
        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0]["title"], "Resultado Lite")
        self.assertEqual(chamadas, [{}, {"backend": "lite"}])

    def test_novas_chaves_i18n_presentes_em_pt_e_en(self):
        """Todas as novas chaves de UI devem existir nos dois idiomas."""

        chaves = (
            "doc_previa_expander",
            "doc_previa_seletor",
            "doc_previa_baixar_md",
            "doc_previa_vazia",
            "workstation_modo_offline_rag",
            "workstation_baixar_json",
            "rede_offline_rag_local",
            "ajuda_rede_offline_rag_local",
        )
        for chave in chaves:
            self.assertIn(chave, TEXTOS_I18N["pt"])
            self.assertIn(chave, TEXTOS_I18N["en"])
            self.assertTrue(TEXTOS_I18N["pt"][chave].strip())
            self.assertTrue(TEXTOS_I18N["en"][chave].strip())


if __name__ == "__main__":
    unittest.main()
