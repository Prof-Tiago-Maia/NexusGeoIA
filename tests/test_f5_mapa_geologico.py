"""Testes da F5: mapa geológico oficial (20 pontos estratificados + negativos)."""

import tempfile
import unittest

import requests

from services.mapa_geologico_service import (
    CRS_OFICIAL,
    consultar_mapa_geologico_oficial,
)


PONTOS_ESTRATIFICADOS = [
    ("Manaus / Bacia do Amazonas", -3.119, -60.0217, "1:1.000.000", "K1al", "Alter do Chão"),
    ("Carajás / Província Mineral", -6.063, -50.171, "1:250.000", "A2cj", "Grupo Grão-Pará"),
    ("Alta Floresta / Cráton Amazônico", -9.875, -56.086, "1:1.000.000", "PP2af", "Suíte Alta Floresta"),
    ("Quadrilátero Ferrífero", -20.122, -43.848, "1:100.000", "A2ca", "Supergrupo Minas"),
    ("Bacia do Paraná / Guarani", -22.739, -47.649, "1:1.000.000", "JKbt", "Formação Botucatu"),
    ("Província Borborema", -7.230, -35.881, "1:250.000", "NP3br", "Complexo São Caetano"),
    ("Faixa Brasília", -15.794, -47.882, "1:1.000.000", "MP3pr", "Grupo Paranoá"),
    ("Bacia do São Francisco", -17.217, -46.874, "1:1.000.000", "NP3bm", "Grupo Bambuí"),
    ("Escudo Sul-Rio-Grandense", -30.892, -53.541, "1:250.000", "NP2ca", "Batólito Caçapava"),
    ("Pantanal Mato-Grossense", -17.651, -56.921, "1:2.500.000", "Q2pa", "Formação Pantanal"),
    ("Bacia do Parnaíba", -5.089, -42.801, "1:1.000.000", "D2cb", "Formação Cabeças"),
    ("Roraima / Escudo das Guianas", 2.819, -60.673, "1:1.000.000", "PP3su", "Supergrupo Roraima"),
    ("Rondônia / Província Estanífera", -9.913, -63.041, "1:250.000", "MP3yr", "Suíte Rondônia"),
    ("Bacia do Recôncavo", -12.662, -38.491, "1:250.000", "K1ca", "Grupo Ilhas"),
    ("Chapada Diamantina", -12.561, -41.389, "1:250.000", "MP1ch", "Supergrupo Espinhaço"),
    ("Vale do Ribeira", -24.714, -48.008, "1:100.000", "NP1ac", "Grupo Açungui"),
    ("Bacia de Campos (onshore)", -21.754, -41.324, "1:1.000.000", "Q2ba", "Formação Barreiras"),
    ("Serra do Navio / Amapá", 0.898, -52.002, "1:250.000", "PP1sn", "Grupo Vila Nova"),
    ("Bacia do Araripe", -7.234, -39.409, "1:250.000", "K1sa", "Formação Santana"),
    ("Planalto da Serra Geral", -29.168, -51.179, "1:1.000.000", "K1sg", "Formação Serra Geral"),
]


class _RespMock:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload


class TestF5MapaGeologico(unittest.TestCase):
    """Testa 20 pontos estratificados, CRS, escala, cache e casos negativos."""

    def test_20_pontos_estratificados_com_cache_e_crs(self):
        with tempfile.TemporaryDirectory() as tmp:
            for nome_regiao, lat, lon, escala, sigla, unidade in PONTOS_ESTRATIFICADOS:
                with self.subTest(regiao=nome_regiao, escala=escala):
                    chamadas = {"n": 0}

                    def fake_get(_url, params=None, timeout=None):
                        chamadas["n"] += 1
                        self.assertEqual(params["outSR"], "4326")
                        self.assertEqual(params["inSR"], "4326")
                        return _RespMock({
                            "type": "FeatureCollection",
                            "features": [{
                                "type": "Feature",
                                "properties": {
                                    "SIGLA_UNID": sigla,
                                    "NOME_UNIDA": unidade,
                                    "ERA_MAXIMA": "Fanerozoico/Proterozoico",
                                },
                            }],
                        })

                    res = consultar_mapa_geologico_oficial(
                        lat,
                        lon,
                        escala=escala,
                        cache_dir=tmp,
                        requester=fake_get,
                    )
                    self.assertEqual(res["crs"], CRS_OFICIAL)
                    self.assertEqual(res["escala"], escala)
                    self.assertFalse(res["cache"])
                    self.assertEqual(len(res["unidades"]), 1)
                    self.assertEqual(res["unidades"][0]["sigla"], sigla)
                    self.assertEqual(chamadas["n"], 1)

                    # Segunda chamada ao mesmo ponto/escala deve vir do cache sem rede.
                    res_cache = consultar_mapa_geologico_oficial(
                        lat,
                        lon,
                        escala=escala,
                        cache_dir=tmp,
                        requester=fake_get,
                    )
                    self.assertTrue(res_cache["cache"])
                    self.assertEqual(chamadas["n"], 1)

    def test_casos_negativos_crs_coordenadas_escala_e_rede(self):
        with tempfile.TemporaryDirectory() as tmp:
            # 1. Coordenadas fora de faixa e NaN
            r_lat = consultar_mapa_geologico_oficial(95.0, -50.0, cache_dir=tmp)
            self.assertEqual(r_lat["unidades"], [])
            self.assertIn("limites", r_lat["aviso"])

            r_nan = consultar_mapa_geologico_oficial(float("nan"), -50.0, cache_dir=tmp)
            self.assertEqual(r_nan["unidades"], [])
            self.assertIn("NaN", r_nan["aviso"])

            # 2. CRS não suportado
            r_crs = consultar_mapa_geologico_oficial(-3.1, -60.0, crs="EPSG:3857", cache_dir=tmp)
            self.assertEqual(r_crs["unidades"], [])
            self.assertIn("CRS", r_crs["aviso"])

            # 3. Escala não suportada
            r_esc = consultar_mapa_geologico_oficial(-3.1, -60.0, escala="1:5.000", cache_dir=tmp)
            self.assertEqual(r_esc["unidades"], [])
            self.assertIn("Escala", r_esc["aviso"])

            # 4. Ponto oceânico (resposta sem feições) + escala regional para alvo_local
            r_oceano = consultar_mapa_geologico_oficial(
                0.0,
                -30.0,
                escala="1:1.000.000",
                finalidade="alvo_local",
                cache_dir=tmp,
                requester=lambda *_a, **_kw: _RespMock({"features": []}),
            )
            self.assertEqual(r_oceano["unidades"], [])
            self.assertIn("não substitui mapeamento de detalhe", r_oceano["aviso"])

            # 5. Falha de rede sem cache e com fallback para cache expirado
            def erro_rede(*_a, **_kw):
                raise requests.Timeout("timeout")

            r_err = consultar_mapa_geologico_oficial(-3.1, -60.0, cache_dir=tmp, requester=erro_rede)
            self.assertEqual(r_err["unidades"], [])
            self.assertIn("Timeout", r_err["aviso"])

            # Popula cache e força expiração com validade_horas=-1
            consultar_mapa_geologico_oficial(
                -3.1,
                -60.0,
                cache_dir=tmp,
                requester=lambda *_a, **_kw: _RespMock({
                    "features": [{"properties": {"SIGLA_UNID": "Q2al", "NOME_UNIDA": "Aluvião"}}]
                }),
            )
            r_fallback = consultar_mapa_geologico_oficial(
                -3.1,
                -60.0,
                cache_dir=tmp,
                validade_horas=-1,
                requester=erro_rede,
            )
            self.assertTrue(r_fallback["cache"])
            self.assertEqual(len(r_fallback["unidades"]), 1)
            self.assertIn("cache expirado", r_fallback["aviso"])


if __name__ == "__main__":
    unittest.main()
