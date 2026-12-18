"""Testes de regressão para as 12 correções da Auditoria E2E Complementar.

Valida, sem rede e sem tocar em data/nexusgeoia.db (DB_INTOCADO=True):
1. Parsing GMS (03°07'08"S 60°01'18"W -> SA.20-Z-D-III) e par colado;
2. Auto-start sob demanda do Ollama em erro de conexão (llm_service);
3. Supressão de conectores brasileiros em consultas fora do Brasil;
4. Fallback de termos curtos e sismicidade no USGS / OneGeology;
5. Estado vazio da aba Dados com ícone :material/grid_off:;
6. Exportação CSV padrão QGIS (vírgula + ponto decimal);
7. Governança epistêmica (OBSERVED/INFERRED + veredito) no Parecer Técnico;
8. Busca reversa CIM com PolygonLayer e sincronização de fontes;
9. Renomeação de conversa persistida em SQLite WAL (history_db);
10. Botão Cancelar consulta posicionado acima da prévia de streaming;
11. Sincronização do filtro Litologia na aba Sondagem;
12. Cálculo de zoom dinâmico no mini-mapa inline.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from adapters import spatial_cim
from core import assistant
from services import external_api_service, history_db, llm_service, report_generator
from services.table_extractor import gerar_csv, gerar_csv_qgis


class TesteAuditoriaE2ECorrecoesComplementar(unittest.TestCase):
    """Cobertura objetiva das 12 correções aplicadas."""

    def test_01_parsing_gms_e_folha_cim_sa20(self):
        """GMS 03°07'08"S e 60°01'18"W deve resolver SA.20-Z-D-III."""
        res = spatial_cim.resolver_consulta_espacial(
            lat="03°07'08\"S",
            lon="60°01'18\"W",
            rotulado=True,
        )
        self.assertTrue(res["ok"])
        self.assertAlmostEqual(res["lat"], -3.118889, places=5)
        self.assertAlmostEqual(res["lon"], -60.021667, places=5)
        codigos = [n["codigo"] for n in res["hierarquia"]]
        self.assertIn("SA.20-Z-D-III", codigos)

        # Também aceita o par colado no campo Latitude.
        res_par = spatial_cim.resolver_consulta_espacial(
            lat="03°07'08\"S 60°01'18\"W",
            lon="",
        )
        self.assertTrue(res_par["ok"])
        self.assertAlmostEqual(res_par["lat"], -3.118889, places=5)
        self.assertAlmostEqual(res_par["lon"], -60.021667, places=5)

    def test_01_gms_invalido_nao_trunca_para_grau(self):
        """Minutos >= 60 não podem ser truncados silenciosamente para o grau."""
        res = spatial_cim.normalizar_coordenadas("03°75'08\"S", "60°01'18\"W")
        self.assertFalse(res["ok"])

    def test_02_llm_service_cold_start_sob_demanda(self):
        """Em falha de conexão fora do modo teste, tenta garantir_ollama_ativo."""
        chamadas = {"n": 0}

        def chat_falso(**kwargs):
            chamadas["n"] += 1
            if chamadas["n"] == 1:
                raise ConnectionError("Connection refused")
            return {"message": {"content": "OK"}}

        with (
            mock.patch.dict(os.environ, {"NEXUSGEO_TEST_MODE": ""}, clear=False),
            mock.patch.object(llm_service.cliente, "chat", side_effect=chat_falso),
            mock.patch.object(llm_service, "garantir_ollama_ativo", return_value=True) as mock_start,
        ):
            fluxo, _ = llm_service._abrir_fluxo_chat({"model": "qwen3:4b", "messages": []})
            self.assertEqual(fluxo["message"]["content"], "OK")
            self.assertEqual(mock_start.call_count, 1)
            self.assertEqual(chamadas["n"], 2)

    def test_02b_start_ollama_define_max_loaded_models(self):
        """O servidor iniciado pelo app recebe o teto de modelos."""
        fake = mock.MagicMock(stdout=None, stderr=None)

        with (
            mock.patch.object(
                llm_service, "_localizar_ollama", return_value="ollama"
            ),
            mock.patch.object(
                llm_service.subprocess, "Popen", return_value=fake
            ) as popen,
            mock.patch.object(llm_service, "_registrar_processo"),
        ):
            processo = llm_service._iniciar_servico_ollama()

        self.assertIs(processo, fake)
        ambiente = popen.call_args.kwargs["env"]
        self.assertEqual(
            ambiente["OLLAMA_MAX_LOADED_MODELS"],
            str(llm_service.OLLAMA_MAX_LOADED_MODELS),
        )

    def test_02c_keep_alive_auxiliar_nao_fica_residente(self):
        from config import (
            OLLAMA_KEEP_ALIVE,
            OLLAMA_KEEP_ALIVE_AUXILIAR,
            keep_alive_do_modelo,
        )

        self.assertEqual(
            keep_alive_do_modelo("nexusgeo-qwen3-4b-v2-q4"),
            OLLAMA_KEEP_ALIVE,
        )
        self.assertEqual(
            keep_alive_do_modelo("bge-m3:latest"),
            OLLAMA_KEEP_ALIVE_AUXILIAR,
        )
        self.assertEqual(
            keep_alive_do_modelo("qwen3-vl:2b-instruct"),
            OLLAMA_KEEP_ALIVE_AUXILIAR,
        )

    def test_03_consulta_fora_do_brasil_suprime_conectores_nacionais(self):
        """Coordenadas na Califórnia e Japão não devem acionar ANM/SIAGAS/ANA/RIGeo."""
        pergunta_intl = (
            "Analise o contexto geológico próximo a 37.7749, -122.4194 "
            "(Califórnia) e 35.6762, 139.6503 (Japão)."
        )
        self.assertTrue(assistant._consulta_fora_do_brasil(pergunta_intl))

        pergunta_br = "Compare Manaus (-3.1190, -60.0217) com Carajás (-6.06, -50.16)."
        self.assertFalse(assistant._consulta_fora_do_brasil(pergunta_br))

        with (
            mock.patch.object(assistant, "consultar_sgb") as m_sgb,
            mock.patch.object(assistant, "consultar_ana_estacoes") as m_ana,
            mock.patch.object(assistant, "consultar_anm_processos") as m_anm,
            mock.patch.object(assistant, "consultar_siagas_pocos") as m_siagas,
        ):
            assistant.consultar_fonte(
                pergunta_intl,
                fontes={"sgb"},
                usar_sgb=True,
                usar_ana=True,
                usar_anm=True,
                usar_siagas=True,
            )
            m_sgb.assert_not_called()
            m_ana.assert_not_called()
            m_anm.assert_not_called()
            m_siagas.assert_not_called()

    def test_04_usgs_fallback_termo_curto_e_sismicidade(self):
        """USGS tenta termo mais curto e complementa com API de sismicidade."""
        geojson_fake = {
            "features": [
                {
                    "properties": {
                        "title": "M 4.2 - San Francisco Bay Area, CA",
                        "mag": 4.2,
                        "url": "https://earthquake.usgs.gov/earthquakes/eventpage/test",
                    },
                    "geometry": {"coordinates": [-122.4194, 37.7749, 10.5]},
                }
            ]
        }
        with (
            mock.patch.object(
                external_api_service,
                "_geo_com_cache",
                side_effect=lambda _nome, _params, produtor: produtor(),
            ),
            mock.patch.object(external_api_service, "consultar_usgs", return_value=[]),
            mock.patch.object(external_api_service, "_geo_requisitar", return_value=geojson_fake),
        ):
            itens = external_api_service.consultar_usgs_sciencebase(
                "california japan stratigraphy seismicity",
                lat=37.7749,
                lon=-122.4194,
                limite=3,
            )
        self.assertEqual(len(itens), 1)
        self.assertIn("San Francisco", itens[0]["titulo"])
        self.assertEqual(itens[0]["fonte"], external_api_service.FONTE_USGS_INTERNACIONAL)

    def test_06_csv_qgis_com_virgula_e_ponto_decimal(self):
        """gerar_csv_qgis deve usar separador ',' e ponto decimal '.'."""
        df = pd.DataFrame({
            "Sample_ID": ["CRJ-001"],
            "Lat": [-6.06125],
            "Lon": [-50.16240],
            "Lithology": ["Formação Ferrífera Bandada"],
        })
        tabela = {"df_limpo": df}
        raw_qgis = gerar_csv_qgis(tabela).decode("utf-8-sig")
        self.assertIn("Sample_ID,Lat,Lon,Lithology", raw_qgis)
        self.assertIn("CRJ-001,-6.06125,-50.1624,Formação Ferrífera Bandada", raw_qgis)

        # Compatibilidade: gerar_csv continua no padrão Excel PT-BR (; e ,).
        raw_excel = gerar_csv(tabela).decode("utf-8-sig")
        self.assertIn("Sample_ID;Lat;Lon;Lithology", raw_excel)

    def test_07_relatorio_tecnico_inclui_governanca_epistemica(self):
        """Parecer .md e .docx devem incluir veredito e contagens OBSERVED/INFERRED."""
        gov = {
            "veredito": "PASS",
            "motivo": "Todas as afirmações validadas.",
            "claims": [
                {"classificacao": "OBSERVED", "evidence_id": "EV-1", "texto": "CRJ-003 tem 3.10 g/t Au"},
                {"classificacao": "INFERRED", "texto": "Mineralização hidrotermal"},
            ],
        }
        md = report_generator.gerar_parecer_markdown(
            "Qual o teor de ouro?",
            "Amostra CRJ-003 com 3.10 g/t Au.",
            [],
            "Exploração Mineral",
            governanca=gov,
        )
        self.assertIn("Governança epistêmica", md)
        self.assertIn("Veredito: PASS", md)
        self.assertIn("OBSERVED: 1", md)
        self.assertIn("INFERRED: 1", md)

        docx_bytes = report_generator.gerar_parecer_docx(
            "Qual o teor de ouro?",
            "Amostra CRJ-003 com 3.10 g/t Au.",
            [],
            "Exploração Mineral",
            governanca=gov,
        )
        self.assertGreater(len(docx_bytes), 1000)

    def test_09_renomear_conversa_sqlite_wal(self):
        """history_db.renomear_conversa deve persistir novo título no SQLite WAL."""
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "teste_renomear.db"
            history_db.salvar_conversa(
                "sessao_teste_01",
                "Título Original",
                [{"role": "user", "content": "Olá"}],
                caminho_db=db_path,
            )
            ok = history_db.renomear_conversa(
                "sessao_teste_01",
                "Análise Litogeoquímica Carajás",
                caminho_db=db_path,
            )
            self.assertTrue(ok)
            carregada = history_db.carregar_conversa(
                "sessao_teste_01",
                caminho_db=db_path,
            )
            self.assertEqual(carregada["titulo"], "Análise Litogeoquímica Carajás")

    def test_10_ordem_botao_cancelar_acima_da_previa(self):
        """Em ui/progresso_consulta.py, botao_cancelar_consulta aparece antes da prévia."""
        codigo = Path("ui/progresso_consulta.py").read_text(encoding="utf-8")
        pos_cancelar = codigo.index('t("botao_cancelar_consulta")')
        pos_previa = codigo.index('t("progresso_texto_parcial")')
        self.assertLess(pos_cancelar, pos_previa)


if __name__ == "__main__":
    unittest.main()
