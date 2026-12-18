"""Testes da F5: litoestratigrafia oficial do SGB (WFS GeoServer).

O conector usa o WFS público `geoservicos.sgb.gov.br/geoserver/ows`, cujas
camadas reais são `geosgb:litoestratigrafia_{1m,250k,100k,50k,25k}`. O host
NÃO publica ArcGIS REST (rotas /arcgis/rest/* devolvem HTTP 404), por isso o
teste fixa o protocolo WFS e o mapeamento escala -> camada.

Os testes são offline: a resposta real de Manaus/1:1.000.000 foi gravada em
`tests/fixtures/sgb_litoestratigrafia_1m_manaus.json` e é usada para validar
o parser de atributos. A validação geológica ampla continua sendo do gate
(com rede), não deste teste.
"""

import json
import pathlib
import tempfile
import time
import unittest
from unittest.mock import patch

import requests

from services.mapa_geologico_service import (
     CRS_OFICIAL,
    ESCALAS_OFICIAIS,
    MAX_VERTICES_POLIGONO,
    VERSAO_CACHE_MAPA,
    WFS_URL,
    _gravar_cache_mapa,
    _ler_cache_mapa,
    consultar_mapa_geologico_oficial,
    consultar_ocorrencias_minerais_oficiais,
)


FIXTURE = (
    pathlib.Path(__file__).resolve().parent
    / "fixtures"
    / "sgb_litoestratigrafia_1m_manaus.json"
)

# Pontos usados para conferir o mapeamento escala -> camada oficial. A
# geologia de cada ponto é validada no gate, com rede; aqui garantimos que a
# consulta vai para a camada certa em cada escala.
PONTOS = [
    ("Manaus / Bacia do Amazonas", -3.119, -60.0217, "1:1.000.000"),
    ("Carajás / Província Mineral", -6.063, -50.171, "1:250.000"),
    ("Quadrilátero Ferrífero", -20.122, -43.848, "1:100.000"),
    ("Vale do Ribeira", -24.714, -48.008, "1:50.000"),
    ("Bacia de Taubaté", -23.05, -45.63, "1:25.000"),
    ("Província Borborema", -7.230, -35.881, "1:250.000"),
    ("Faixa Brasília", -15.794, -47.882, "1:1.000.000"),
    ("Bacia do São Francisco", -17.217, -46.874, "1:1.000.000"),
    ("Escudo Sul-Rio-Grandense", -30.892, -53.541, "1:250.000"),
    ("Pantanal Mato-Grossense", -17.651, -56.921, "1:1.000.000"),
    ("Bacia do Parnaíba", -5.089, -42.801, "1:1.000.000"),
    ("Roraima / Escudo das Guianas", 2.819, -60.673, "1:1.000.000"),
    ("Rondônia / Província Estanífera", -9.913, -63.041, "1:250.000"),
    ("Bacia do Recôncavo", -12.662, -38.491, "1:250.000"),
    ("Chapada Diamantina", -12.561, -41.389, "1:250.000"),
    ("Serra do Navio / Amapá", 0.898, -52.002, "1:250.000"),
    ("Bacia do Araripe", -7.234, -39.409, "1:250.000"),
    ("Planalto da Serra Geral", -29.168, -51.179, "1:1.000.000"),
    ("Bacia do Paraná / Guarani", -22.739, -47.649, "1:1.000.000"),
    ("Bacia de Campos (onshore)", -21.754, -41.324, "1:100.000"),
]


class _RespMock:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code

    def json(self):
        return self._payload


def _payload_do_fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class TestF5MapaGeologico(unittest.TestCase):
    """Cobre o protocolo WFS, o parser real, CRS, escala e cache."""

    def test_mapeamento_de_escala_para_camada_oficial(self):
        esperado = {
            "1:1.000.000": "geosgb:litoestratigrafia_1m",
            "1:250.000": "geosgb:litoestratigrafia_250k",
            "1:100.000": "geosgb:litoestratigrafia_100k",
            "1:50.000": "geosgb:litoestratigrafia_50k",
            "1:25.000": "geosgb:litoestratigrafia_25k",
        }

        self.assertEqual(
            {chave: meta["camada"] for chave, meta in ESCALAS_OFICIAIS.items()},
            esperado,
        )
        self.assertIn("geoserver", WFS_URL)
        # A camada 1:2.500.000 não existe no serviço e não pode ser inventada.
        self.assertNotIn("1:2.500.000", ESCALAS_OFICIAIS)

    def test_parser_da_resposta_real_de_manaus(self):
        capturado = {}

        def fake_get(url, params=None, timeout=None):
            capturado["url"] = url
            capturado["params"] = dict(params or {})
            return _RespMock(_payload_do_fixture())

        with tempfile.TemporaryDirectory() as tmp:
            res = consultar_mapa_geologico_oficial(
                -3.119,
                -60.0217,
                escala="1:1.000.000",
                cache_dir=tmp,
                requester=fake_get,
            )

        params = capturado["params"]
        self.assertEqual(capturado["url"], WFS_URL)
        self.assertEqual(params["request"], "GetFeature")
        self.assertEqual(params["typeNames"], "geosgb:litoestratigrafia_1m")
        self.assertEqual(params["outputFormat"], "application/json")
        self.assertEqual(params["srsName"], "EPSG:4326")
        # bbox = lon_min,lat_min,lon_max,lat_max,CRS centrado no ponto.
        partes = params["bbox"].split(",")
        centro_lon = (float(partes[0]) + float(partes[2])) / 2
        centro_lat = (float(partes[1]) + float(partes[3])) / 2
        self.assertAlmostEqual(centro_lon, -60.0217, places=4)
        self.assertAlmostEqual(centro_lat, -3.119, places=4)
        self.assertEqual(partes[4], "EPSG:4326")

        self.assertEqual(res["crs"], CRS_OFICIAL)
        self.assertEqual(res["escala"], "1:1.000.000")
        self.assertFalse(res["cache"])
        self.assertIsNone(res["aviso"])

        siglas = {unidade["sigla"] for unidade in res["unidades"]}
        self.assertIn("E1N1ac", siglas)

        alter = next(
            unidade
            for unidade in res["unidades"]
            if unidade["sigla"] == "E1N1ac"
        )
        # Valores reais da resposta gravada, não inventados pelo teste.
        self.assertIn("Alter do Ch", alter["nome"])
        self.assertEqual(alter["era"], "Cenozóico")
        self.assertEqual(alter["idade"], "5-66 Ma")
        self.assertIn("arenito", alter["litologia"].lower())

    def test_20_pontos_consultam_a_camada_da_escala(self):
        for nome, lat, lon, escala in PONTOS:
            with self.subTest(regiao=nome, escala=escala):
                camadas = []

                def fake_get(url, params=None, timeout=None, _camadas=camadas):
                    _camadas.append((params or {}).get("typeNames"))
                    return _RespMock(_payload_do_fixture())

                with tempfile.TemporaryDirectory() as tmp:
                    res = consultar_mapa_geologico_oficial(
                        lat,
                        lon,
                        escala=escala,
                        cache_dir=tmp,
                        requester=fake_get,
                    )

                self.assertEqual(
                    camadas,
                    [ESCALAS_OFICIAIS[escala]["camada"]],
                )
                self.assertEqual(res["escala"], escala)
                self.assertTrue(res["unidades"])

    def test_cache_evita_segunda_chamada(self):
        chamadas = {"n": 0}

        def fake_get(url, params=None, timeout=None):
            chamadas["n"] += 1
            return _RespMock(_payload_do_fixture())

        with tempfile.TemporaryDirectory() as tmp:
            consultar_mapa_geologico_oficial(
                -3.119,
                -60.0217,
                cache_dir=tmp,
                requester=fake_get,
            )
            res_cache = consultar_mapa_geologico_oficial(
                -3.119,
                -60.0217,
                cache_dir=tmp,
                requester=fake_get,
            )

        self.assertTrue(res_cache["cache"])
        self.assertEqual(chamadas["n"], 1)

    def test_casos_negativos_crs_coordenadas_escala_e_rede(self):
        with tempfile.TemporaryDirectory() as tmp:
            r_lat = consultar_mapa_geologico_oficial(95.0, -50.0, cache_dir=tmp)
            self.assertEqual(r_lat["unidades"], [])
            self.assertIn("limites", r_lat["aviso"])

            r_nan = consultar_mapa_geologico_oficial(
                float("nan"),
                -50.0,
                cache_dir=tmp,
            )
            self.assertEqual(r_nan["unidades"], [])
            self.assertIn("NaN", r_nan["aviso"])

            r_crs = consultar_mapa_geologico_oficial(
                -3.1,
                -60.0,
                crs="EPSG:3857",
                cache_dir=tmp,
            )
            self.assertEqual(r_crs["unidades"], [])
            self.assertIn("CRS", r_crs["aviso"])

            r_esc = consultar_mapa_geologico_oficial(
                -3.1,
                -60.0,
                escala="1:5.000",
                cache_dir=tmp,
            )
            self.assertEqual(r_esc["unidades"], [])
            self.assertIn("Escala", r_esc["aviso"])

            # Escala mais generalizada que a publicada pelo SGB.
            r_25m = consultar_mapa_geologico_oficial(
                -3.1,
                -60.0,
                escala="1:2.500.000",
                cache_dir=tmp,
            )
            self.assertEqual(r_25m["unidades"], [])
            self.assertIn("Escala", r_25m["aviso"])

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

            def erro_rede(*_a, **_kw):
                raise requests.Timeout("timeout")

            r_err = consultar_mapa_geologico_oficial(
                -3.1,
                -60.0,
                cache_dir=tmp,
                requester=erro_rede,
            )
            self.assertEqual(r_err["unidades"], [])
            self.assertIn("Timeout", r_err["aviso"])

            consultar_mapa_geologico_oficial(
                -3.1,
                -60.0,
                cache_dir=tmp,
                requester=lambda *_a, **_kw: _RespMock(_payload_do_fixture()),
            )
            r_fallback = consultar_mapa_geologico_oficial(
                -3.1,
                -60.0,
                cache_dir=tmp,
                validade_horas=-1,
                requester=erro_rede,
            )
            self.assertTrue(r_fallback["cache"])
            self.assertTrue(r_fallback["unidades"])
            self.assertIn("cache expirado", r_fallback["aviso"])

    def test_crs_sirgas_e_propagado_para_o_wfs(self):
        capturado = {}

        def fake_get(url, params=None, timeout=None):
            capturado["params"] = dict(params or {})
            return _RespMock({"features": []})

        with tempfile.TemporaryDirectory() as tmp:
            res = consultar_mapa_geologico_oficial(
                -3.119,
                -60.0217,
                crs="EPSG:4674",
                cache_dir=tmp,
                requester=fake_get,
            )

        self.assertEqual(res["crs"], "EPSG:4674")
        self.assertEqual(capturado["params"]["srsName"], "EPSG:4674")
        self.assertIn("EPSG:4674", capturado["params"]["bbox"])

    def test_ocorrencias_minerais_usam_a_camada_oficial(self):
        capturado = {}

        def fake_get(url, params=None, timeout=None):
            capturado["params"] = dict(params or {})
            return _RespMock({
                "features": [
                    {
                        "properties": {
                            "id_ocorrencia": 45837,
                            "substancias": "Argila",
                            "municipio": "Iranduba",
                            "uf": "AM",
                            "toponimia": "Olaria Micheli",
                            "status_economico": "Mina",
                            "importancia": "Depósito",
                            "classes_utilitarias": "Rochas e minerais industriais",
                            "latitude": -3.18283529,
                            "longitude": -60.10193017,
                        }
                    }
                ]
            })

        with tempfile.TemporaryDirectory() as tmp:
            res = consultar_ocorrencias_minerais_oficiais(
                -3.119,
                -60.0217,
                limite=5,
                raio_km=50,
                cache_dir=tmp,
                requester=fake_get,
            )

        self.assertEqual(
            capturado["params"]["typeNames"],
            "geosgb:ocorrencias_recursos_minerais",
        )
        self.assertEqual(len(res["registros"]), 1)
        self.assertEqual(res["registros"][0]["substancia"], "Argila")
        self.assertAlmostEqual(res["registros"][0]["lat"], -3.18283529)
        self.assertIsNone(res["aviso"])

    def test_cache_de_versao_antiga_e_ignorado(self):
        """Formato antigo não pode servir dado incompleto ao Dossiê."""

        with tempfile.TemporaryDirectory() as tmp:
            caminho = pathlib.Path(tmp) / "antigo.json"
            caminho.write_text(
                json.dumps(
                    {
                        "_cached_at": time.time(),
                        "payload": {"unidades": [{"sigla": "X"}]},
                    }
                ),
                encoding="utf-8",
            )

            payload, expirado = _ler_cache_mapa(caminho)

            self.assertIsNone(payload)
            self.assertFalse(expirado)

    def test_cache_novo_guarda_versao_e_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = pathlib.Path(tmp) / "novo.json"
            _gravar_cache_mapa(caminho, {"unidades": [{"sigla": "E1N1ac"}]})

            bruto = json.loads(caminho.read_text(encoding="utf-8"))
            self.assertEqual(bruto["_versao"], VERSAO_CACHE_MAPA)

            payload, expirado = _ler_cache_mapa(caminho)
            self.assertEqual(payload["unidades"][0]["sigla"], "E1N1ac")
            self.assertFalse(expirado)


    def test_geometria_entra_no_pedido_e_na_unidade(self):
        capturado = {}
        geometria = {
            "type": "Polygon",
            "coordinates": [
                [[-60.05, -3.15], [-60.05, -3.08], [-59.98, -3.08], [-60.05, -3.15]]
            ],
        }

        def fake_get(url, params=None, timeout=None):
            capturado["params"] = dict(params or {})
            return _RespMock({
                "features": [
                    {
                        "properties": {"sigla": "E1N1ac", "nome": "Alter do Chão"},
                        "geometry": geometria,
                    }
                ]
            })

        with tempfile.TemporaryDirectory() as tmp:
            res = consultar_mapa_geologico_oficial(
                -3.119,
                -60.0217,
                escala="1:250.000",
                com_geometria=True,
                delta_graus=0.05,
                cache_dir=tmp,
                requester=fake_get,
            )

        # Com geometria o pedido NÃO usa propertyName (que a descartaria).
        self.assertNotIn("propertyName", capturado["params"])
        unidade = res["unidades"][0]
        self.assertEqual(unidade["geometria"], geometria)
        self.assertEqual(unidade["vertices"], 4)

    def test_geometria_acima_do_teto_e_descartada(self):
        geometria = {
            "type": "Polygon",
            "coordinates": [
                [[-60.05, -3.15], [-60.05, -3.08], [-59.98, -3.08], [-60.05, -3.15]]
            ],
        }

        def fake_get(url, params=None, timeout=None):
            return _RespMock({
                "features": [
                    {
                        "properties": {"sigla": "X", "nome": "Unidade"},
                        "geometry": geometria,
                    }
                ]
            })

        with tempfile.TemporaryDirectory() as tmp:
            with patch("services.mapa_geologico_service.MAX_VERTICES_POLIGONO", 3):
                res = consultar_mapa_geologico_oficial(
                    -3.119,
                    -60.0217,
                    escala="1:250.000",
                    com_geometria=True,
                    cache_dir=tmp,
                    requester=fake_get,
                )

        self.assertNotIn("geometria", res["unidades"][0])
        self.assertGreater(MAX_VERTICES_POLIGONO, 3)

    def test_cache_de_geometria_nao_se_mistura_com_o_de_unidade(self):
        chamadas = []

        def fake_get(url, params=None, timeout=None):
            chamadas.append("propertyName" in (params or {}))
            return _RespMock(_payload_do_fixture())

        with tempfile.TemporaryDirectory() as tmp:
            consultar_mapa_geologico_oficial(
                -3.119,
                -60.0217,
                cache_dir=tmp,
                requester=fake_get,
            )
            consultar_mapa_geologico_oficial(
                -3.119,
                -60.0217,
                com_geometria=True,
                cache_dir=tmp,
                requester=fake_get,
            )

        # Duas entradas de cache distintas: a segunda não lê a primeira.
        self.assertEqual(chamadas, [True, False])


if __name__ == "__main__":
    unittest.main()
