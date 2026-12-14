"""Dossiê — passos 4 a 8 (ANM, ANA, SIAGAS, documentos e RIGeo).

Os conectores são injetados: nada aqui toca a rede, o acervo local ou o
Ollama. O que se verifica é o contrato do orquestrador: consultar, recortar
pelo raio, registrar estado honesto e escrever a seção correspondente.
"""

import unittest

from core.dossie_service import (
    ESTADO_NAO_EXECUTADO,
    PLANO_DOSSIE_PASSOS,
    _localidade_das_ocorrencias,
    executar_dossie_area,
    filtrar_por_raio,
)

LAT, LON = -3.119, -60.0217


def _mapa(_lat, _lon, **_kwargs):
    return {
        "unidades": [
            {
                "sigla": "E1N1ac",
                "nome": "Formação Alter do Chão",
                "era": "Cenozóico",
                "idade": "5-66 Ma",
                "escala": "1:250.000",
                "crs": "EPSG:4326",
            }
        ],
        "cache": False,
        "aviso": None,
    }


def _ocorrencias(_lat, _lon, raio_km=5.0):
    return {
        "registros": [
            {
                "substancia": "Argila",
                "municipio": "Iranduba",
                "uf": "AM",
                "lat": -3.12,
                "lon": -60.02,
                "toponimia": "Olaria Micheli",
            },
            {
                "substancia": "Areia",
                "municipio": "Iranduba",
                "uf": "AM",
                "lat": -3.13,
                "lon": -60.03,
            },
        ],
        "cache": False,
        "aviso": None,
    }


def _anm(termo, uf=None, limite=20):
    return {
        "registros": [
            {
                "processo": "850.001/2020",
                "fase": "Requerimento",
                "substancia": "Argila",
                "uf": "AM",
                "area_ha": 12.5,
                "lat": -3.13,
                "lon": -60.03,
            },
            {
                # Fora do raio: precisa ser descartado.
                "processo": "850.999/2019",
                "fase": "Concessão",
                "substancia": "Argila",
                "uf": "AM",
                "area_ha": 900.0,
                "lat": -4.5,
                "lon": -61.5,
            },
        ],
        "cache": False,
        "aviso": None,
    }


def _ana(termo, uf=None, limite=8):
    return {
        "registros": [
            {
                "codigo": "12345",
                "nome": "Estação Iranduba",
                "tipo": "Fluviométrica",
                "rio": "Solimões",
                "municipio": "Iranduba",
                "uf": "AM",
                "latitude": -3.11,
                "longitude": -60.01,
            }
        ],
        "cache": False,
        "aviso": None,
    }


def _siagas(termo, uf=None, limite=10):
    return {
        "registros": [
            {
                "codigo": "P-1",
                "municipio": "Iranduba",
                "uf": "AM",
                "profundidade": 120,
                "lat": -3.10,
                "lon": -60.00,
            }
        ],
        "cache": True,
        "aviso": None,
    }


def _documentos(termo, **_kwargs):
    return {
        "trechos": [
            {
                "documento": "laudo.pdf",
                "pagina": 3,
                "texto": "A unidade é arenito com intercalações de argilito.",
            }
        ],
        "aviso": None,
    }


def _rigeo(termo, **_kwargs):
    return {
        "registros": [
            {
                "titulo": "Geologia de Manaus",
                "ano": "2015",
                "link": "https://rigeo.sgb.gov.br/x",
            }
        ],
        "cache": False,
        "aviso": None,
    }


class TestPassosQuatroACOito(unittest.TestCase):
    def _dossie(self, municipio=None, uf=None, **substituicoes):
        conectores = {
            "consultor_mapa": _mapa,
            "consultor_ocorrencias": _ocorrencias,
            "consultor_anm": _anm,
            "consultor_ana": _ana,
            "consultor_siagas": _siagas,
            "consultor_documentos": _documentos,
            "consultor_rigeo": _rigeo,
        }
        conectores.update(substituicoes)

        return executar_dossie_area(
            lat=LAT,
            lon=LON,
            municipio=municipio,
            uf=uf,
            raio_km=5.0,
            idioma="pt",
            **conectores,
        )

    def test_todos_os_passos_consultam(self):
        dossie = self._dossie()

        self.assertTrue(dossie["ok"])
        self.assertEqual(len(dossie["passos"]), len(PLANO_DOSSIE_PASSOS))
        self.assertEqual(dossie["passos_nao_avaliados"], 0)

        estados = {passo["passo"]: passo["estado"] for passo in dossie["passos"]}

        for nome in (
            "processos_anm",
            "estacoes_ana",
            "documentos_locais",
            "literatura_rigeo",
        ):
            self.assertEqual(estados[nome], "ok", nome)

        self.assertEqual(estados["pocos_siagas"], "cache")

    def test_raio_recorta_o_processo_distante(self):
        dossie = self._dossie()
        passo = next(
            item for item in dossie["passos"] if item["passo"] == "processos_anm"
        )

        self.assertEqual(passo["registros"], 1)
        self.assertIn("850.001/2020", dossie["secoes"]["recursos_minerais"])
        self.assertNotIn("850.999/2019", dossie["secoes"]["recursos_minerais"])

    def test_secoes_trazem_as_quatro_fontes(self):
        secoes = self._dossie()["secoes"]

        self.assertIn("Processos minerários", secoes["recursos_minerais"])
        self.assertIn("Estação Iranduba", secoes["hidricos"])
        self.assertIn("P-1", secoes["hidricos"])
        self.assertIn("laudo.pdf", secoes["documentos"])
        self.assertIn("Geologia de Manaus", secoes["documentos"])

    def test_sem_ocorrencias_nao_inventa_localidade(self):
        vazio = {"registros": [], "cache": False, "aviso": None}
        dossie = self._dossie(consultor_ocorrencias=lambda *a, **k: vazio)

        estados = {passo["passo"]: passo for passo in dossie["passos"]}

        for nome in ("processos_anm", "estacoes_ana", "pocos_siagas"):
            self.assertEqual(estados[nome]["estado"], ESTADO_NAO_EXECUTADO)
            self.assertTrue(estados[nome]["detalhe"])

        # A seção precisa dizer que não avaliou, nunca "sem registros".
        self.assertIn("não avaliada", dossie["secoes"]["hidricos"])
        self.assertNotIn("nenhum registro", dossie["secoes"]["hidricos"])

    def test_falha_de_fonte_nao_derruba_o_dossie(self):
        def ana_quebrada(*_args, **_kwargs):
            raise RuntimeError("ANA fora do ar")

        dossie = self._dossie(consultor_ana=ana_quebrada)
        passo = next(
            item for item in dossie["passos"] if item["passo"] == "estacoes_ana"
        )

        self.assertTrue(dossie["ok"])
        self.assertEqual(passo["estado"], "falha")
        self.assertIn("falha na consulta", dossie["secoes"]["hidricos"])

    def test_documentos_vazios_viram_vazio(self):
        dossie = self._dossie(
            consultor_documentos=lambda *a, **k: {"trechos": [], "aviso": None}
        )
        passo = next(
            item
            for item in dossie["passos"]
            if item["passo"] == "documentos_locais"
        )

        self.assertEqual(passo["estado"], "vazio")
        self.assertIn("nenhum documento do acervo", dossie["secoes"]["documentos"])

    def test_conector_recebe_municipio_e_substancia(self):
        chamadas = {}

        def anm_espiao(termo, uf=None, limite=20):
            chamadas["anm"] = (termo, uf)
            return _anm(termo, uf=uf, limite=limite)

        def ana_espiao(termo, uf=None, limite=8):
            chamadas["ana"] = (termo, uf)
            return _ana(termo, uf=uf, limite=limite)

        def siagas_espiao(termo, uf=None, limite=10):
            chamadas["siagas"] = (termo, uf)
            return _siagas(termo, uf=uf, limite=limite)

        self._dossie(
            consultor_anm=anm_espiao,
            consultor_ana=ana_espiao,
            consultor_siagas=siagas_espiao,
        )

        self.assertEqual(chamadas["anm"], ("Argila", "AM"))
        self.assertEqual(chamadas["ana"], ("Iranduba", "AM"))
        # O extrator do SIAGAS exige a forma "em X".
        self.assertEqual(chamadas["siagas"], ("poços tubulares em Iranduba", "AM"))

    def test_municipio_informado_tem_prioridade(self):
        chamadas = {}

        def ana_espiao(termo, uf=None, limite=8):
            chamadas["ana"] = (termo, uf)
            return _ana(termo, uf=uf, limite=limite)

        # As ocorrências dizem Iranduba; o usuário informou Manaus.
        dossie = self._dossie(
            municipio="Manaus",
            uf="am",
            consultor_ana=ana_espiao,
        )

        self.assertEqual(chamadas["ana"], ("Manaus", "AM"))
        self.assertEqual(dossie["municipio"], "Manaus")
        self.assertEqual(dossie["uf"], "AM")
        self.assertEqual(dossie["localidade_origem"], "informada")

    def test_municipio_informado_dispensa_ocorrencias(self):
        vazio = {"registros": [], "cache": False, "aviso": None}
        dossie = self._dossie(
            municipio="Iranduba",
            uf="AM",
            consultor_ocorrencias=lambda *a, **k: vazio,
        )

        estados = {passo["passo"]: passo["estado"] for passo in dossie["passos"]}

        self.assertIn(estados["estacoes_ana"], {"ok", "cache"})
        self.assertIn(estados["pocos_siagas"], {"ok", "cache"})
        # A ANM ainda depende da substância, que vinha das ocorrências.
        self.assertEqual(estados["processos_anm"], ESTADO_NAO_EXECUTADO)
        self.assertEqual(dossie["localidade_origem"], "informada")


class TestRaio(unittest.TestCase):
    def test_filtra_pela_distancia_e_ignora_sem_coordenada(self):
        registros = [
            {"nome": "perto", "lat": -3.12, "lon": -60.02},
            {"nome": "longe", "lat": -10.0, "lon": -60.0},
            {"nome": "sem coordenada"},
            {"nome": "latitude", "latitude": -3.11, "longitude": -60.01},
        ]

        dentro = filtrar_por_raio(registros, LAT, LON, 5.0)

        self.assertEqual([item["nome"] for item in dentro], ["perto", "latitude"])

    def test_localidade_mais_frequente(self):
        municipio, uf = _localidade_das_ocorrencias([
            {"municipio": "Manaus", "uf": "AM"},
            {"municipio": "Iranduba", "uf": "AM"},
            {"municipio": "Iranduba", "uf": "AM"},
        ])

        self.assertEqual((municipio, uf), ("Iranduba", "AM"))
        self.assertEqual(_localidade_das_ocorrencias([]), ("", ""))


if __name__ == "__main__":
    unittest.main()
