"""Testes da F6 + MVP Dossiê (D4): tema único, componentes e dossiê de área."""

import json
import unittest

from core.dossie_service import (
    PLANO_DOSSIE_PASSOS,
    TETO_AREA_KM2,
    calcular_area_circulo_km2,
    executar_dossie_area,
    validar_teto_area,
)
from ui.tema import (
    buscar_evidencia_no_catalogo,
    extrair_marcadores_citados,
    html_cabecalho_veredito,
    html_cartao_unidade_ponto,
    html_faixa_status_fontes,
)


class TestF6TemaEDossie(unittest.TestCase):
    """Cobre helpers visuais da F6 e o fluxo determinístico do Dossiê D4."""

    def test_extrair_marcadores_citados_sem_duplicatas(self):
        texto = "A unidade aflora [E-SGB-1] com ocorrências [E-GEOSGB-2] e [e-sgb-1]."
        self.assertEqual(extrair_marcadores_citados(texto), ["E-SGB-1", "E-GEOSGB-2"])

    def test_html_componentes_f6_renderizam_sem_erros(self):
        cab = html_cabecalho_veredito(
            {"veredito": "PASS", "observed": 7, "derived": 1, "inferred": 2},
            telemetria_fontes=[{"fonte": "SGB", "estado": "ok", "registros": 12, "duracao_ms": 1800}],
            duracao_s=14.2,
            idioma="pt",
        )
        self.assertIn("PASS", cab)
        self.assertIn("7 OBSERVED", cab)
        self.assertIn("1 DERIVED", cab)

        faixa = html_faixa_status_fontes(
            [
                {"fonte": "SGB/RIGeo", "estado": "ok", "registros": 12, "duracao_ms": 1800},
                {"fonte": "ANM", "estado": "cache", "registros": 8},
                {"fonte": "ANA", "estado": "vazio", "registros": 0},
            ],
            idioma="pt",
        )
        self.assertIn("SGB/RIGeo", faixa)
        self.assertIn("cache", faixa)
        self.assertIn("vazio", faixa)

        cartao = html_cartao_unidade_ponto(
            {
                "fonte": "SGB / Mapa Geológico Oficial (ArcGIS)",
                "escala": "1:1.000.000",
                "unidades": [{"nome": "Formação Alter do Chão", "era": "Cretáceo Superior"}],
            },
            idioma="pt",
        )
        self.assertIn("Formação Alter do Chão", cartao)

        catalogo = [{"evidence_id": "E-SGB-1", "titulo": "Estudo X"}]
        self.assertEqual(buscar_evidencia_no_catalogo("e-sgb-1", catalogo)["titulo"], "Estudo X")

    def test_dossie_teto_area_e_execucao_10_passos_offline(self):
        self.assertAlmostEqual(calcular_area_circulo_km2(5.0), 78.54, places=2)
        ok, err = validar_teto_area(78.54)
        self.assertTrue(ok)
        self.assertIsNone(err)

        ok_excede, err_excede = validar_teto_area(TETO_AREA_KM2 + 100.0)
        self.assertFalse(ok_excede)
        self.assertIn("teto", err_excede)

        def fake_mapa(_lat, _lon, escala="1:1.000.000"):
            return {
                "fonte": "SGB / Mapa Geológico Oficial (ArcGIS)",
                "escala": escala,
                "crs": "EPSG:4326",
                "cache": False,
                "aviso": None,
                "unidades": [
                    {
                        "sigla": "K1al",
                        "nome": "Formação Alter do Chão",
                        "era": "Cretáceo Superior",
                        "escala": escala,
                        "crs": "EPSG:4326",
                    }
                ],
            }

        dossie = executar_dossie_area(
            lat=-3.119,
            lon=-60.0217,
            raio_km=5.0,
            consultor_mapa=fake_mapa,
        )
        self.assertTrue(dossie["ok"])
        self.assertEqual(len(dossie["passos"]), len(PLANO_DOSSIE_PASSOS))
        self.assertIn("Formação Alter do Chão", dossie["markdown"])
        self.assertIn("## 6. Lacunas", dossie["markdown"])
        geo = json.loads(dossie["geojson"])
        self.assertEqual(geo["type"], "FeatureCollection")
        linhas_jsonl = [ln for ln in dossie["jsonl"].splitlines() if ln.strip()]
        self.assertEqual(len(linhas_jsonl), 10)


if __name__ == "__main__":
    unittest.main()
