"""Testes da F6 + MVP Dossiê (D4): tema, componentes e dossiê de área."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from core.dossie_service import (
    ESTADO_NAO_EXECUTADO,
    PLANO_DOSSIE_PASSOS,
    TETO_AREA_KM2,
    calcular_area_circulo_km2,
    executar_dossie_area,
    validar_teto_area,
    validar_teto_escala,
)
from tests._apptest_isolation import isolar_ambiente_apptest
from ui.pages.dossie import _zoom_do_raio, camadas_do_dossie, tabelas_do_dossie
from ui.tema import (
    buscar_evidencia_no_catalogo,
    extrair_marcadores_citados,
    html_cartao_unidade_ponto,
    html_faixa_status_fontes,
)

RAIZ = Path(__file__).resolve().parent.parent
APP = str(RAIZ / "app.py")


class _RespOllama:
    def raise_for_status(self):
        return None

    def json(self):
        return {"version": "teste"}


def _fake_mapa(_lat, _lon, escala="1:250.000", **_kwargs):
    return {
        "fonte": "SGB / GeoSGB · litoestratigrafia (WFS)",
        "escala": escala,
        "crs": "EPSG:4326",
        "cache": False,
        "aviso": None,
        "unidades": [
            {
                "sigla": "E1N1ac",
                "nome": "Formação Alter do Chão",
                "era": "Cenozóico",
                "idade": "5-66 Ma",
                "idade_min": 5,
                "idade_max": 66,
                "litologia": "Arenito",
                "escala": escala,
                "crs": "EPSG:4326",
                # Geometria mínima: o mapa do dossiê precisa de polígono.
                "geometria": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [-60.05, -3.15],
                            [-60.05, -3.08],
                            [-59.98, -3.08],
                            [-60.05, -3.15],
                        ]
                    ],
                },
            }
        ],
    }


def _fake_anm(_termo, uf=None, limite=20):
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
            }
        ],
        "cache": False,
        "aviso": None,
    }


def _fake_ana(_termo, uf=None, limite=8):
    return {
        "registros": [
            {
                "codigo": "12345",
                "nome": "Estação Iranduba",
                "tipo": "Fluviométrica",
                "municipio": "Iranduba",
                "uf": "AM",
                "latitude": -3.11,
                "longitude": -60.01,
            }
        ],
        "cache": False,
        "aviso": None,
    }


def _fake_siagas(_termo, uf=None, limite=10):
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
        "cache": False,
        "aviso": None,
    }


def _fake_documentos(_termo, **_kwargs):
    return {
        "trechos": [
            {"documento": "laudo.pdf", "pagina": 3, "texto": "Arenito fino."}
        ],
        "aviso": None,
    }


def _fake_rigeo(_termo, **_kwargs):
    return {
        "registros": [{"titulo": "Geologia de Manaus", "ano": "2015"}],
        "cache": False,
        "aviso": None,
    }


def _fake_ocorrencias(_lat, _lon, raio_km=5.0):
    return {
        "fonte": "SGB / GeoSGB · ocorrências minerais (WFS)",
        "cache": False,
        "aviso": None,
        "registros": [
            {
                "id": 45837,
                "substancia": "Argila",
                "municipio": "Iranduba",
                "uf": "AM",
                "toponimia": "Olaria Micheli",
                "status": "Mina",
                "importancia": "Depósito",
                "classe": "Rochas e minerais industriais",
                "lat": -3.18283529,
                "lon": -60.10193017,
            }
        ],
    }


class TestF6TemaEDossie(unittest.TestCase):
    """Cobre helpers visuais da F6 e o fluxo determinístico do Dossiê D4."""

    def test_extrair_marcadores_citados_sem_duplicatas(self):
        texto = "A unidade aflora [E-SGB-1] com ocorrências [E-GEOSGB-2] e [e-sgb-1]."
        self.assertEqual(extrair_marcadores_citados(texto), ["E-SGB-1", "E-GEOSGB-2"])

    def test_html_componentes_f6_renderizam_sem_erros(self):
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

        cartao = html_cartao_unidade_ponto(_fake_mapa(-3.119, -60.0217), idioma="pt")
        self.assertIn("Formação Alter do Chão", cartao)

        catalogo = [{"evidence_id": "E-SGB-1", "titulo": "Estudo X"}]
        self.assertEqual(buscar_evidencia_no_catalogo("e-sgb-1", catalogo)["titulo"], "Estudo X")

    def test_teto_de_area_e_de_escala(self):
        self.assertAlmostEqual(calcular_area_circulo_km2(5.0), 78.54, places=2)

        ok, err = validar_teto_area(78.54)
        self.assertTrue(ok)
        self.assertIsNone(err)

        ok_excede, err_excede = validar_teto_area(TETO_AREA_KM2 + 100.0)
        self.assertFalse(ok_excede)
        self.assertIn("teto", err_excede)

        self.assertEqual(validar_teto_escala("1:250.000"), (True, None))
        self.assertEqual(validar_teto_escala("1:25.000"), (True, None))

        ok_geral, err_geral = validar_teto_escala("1:1.000.000")
        self.assertFalse(ok_geral)
        self.assertIn("teto", err_geral)

    def test_dossie_10_passos_com_lacunas_honestas(self):
        dossie = executar_dossie_area(
            lat=-3.119,
            lon=-60.0217,
            raio_km=5.0,
            consultor_mapa=_fake_mapa,
            consultor_ocorrencias=_fake_ocorrencias,
            consultor_anm=_fake_anm,
            consultor_ana=_fake_ana,
            consultor_siagas=_fake_siagas,
            consultor_documentos=_fake_documentos,
            consultor_rigeo=_fake_rigeo,
        )

        self.assertTrue(dossie["ok"])
        self.assertEqual(len(dossie["passos"]), len(PLANO_DOSSIE_PASSOS))

        # Os dez passos agora consultam de fato: nenhum fica como stub.
        nao_avaliados = [
            passo["passo"]
            for passo in dossie["passos"]
            if passo["estado"] == ESTADO_NAO_EXECUTADO
        ]
        self.assertEqual(nao_avaliados, [])
        self.assertEqual(dossie["passos_nao_avaliados"], 0)

        lacunas = dossie["secoes"]["lacunas"]
        self.assertNotIn("não foi avaliado nesta versão", lacunas)
        self.assertNotIn("não retornou registros", lacunas)

        # Seção 3 vem da consulta real de ocorrências, não de texto fixo.
        self.assertIn("Argila", dossie["secoes"]["recursos_minerais"])
        self.assertIn("Iranduba/AM", dossie["secoes"]["recursos_minerais"])

        # Seções 4 e 5 trazem as fontes consultadas (fora do raio nada entra).
        self.assertIn("850.001/2020", dossie["secoes"]["recursos_minerais"])
        self.assertIn("Estação Iranduba", dossie["secoes"]["hidricos"])
        self.assertIn("laudo.pdf", dossie["secoes"]["documentos"])

        self.assertIn("Formação Alter do Chão", dossie["markdown"])
        self.assertIn("## 6. Lacunas", dossie["markdown"])

        geo = json.loads(dossie["geojson"])
        self.assertEqual(geo["type"], "FeatureCollection")
        self.assertGreaterEqual(len(geo["features"]), 2)

        linhas_jsonl = [ln for ln in dossie["jsonl"].splitlines() if ln.strip()]
        self.assertEqual(len(linhas_jsonl), 10)

    def test_dossie_recusa_folha_mais_generalizada_que_o_teto(self):
        dossie = executar_dossie_area(
            folha_cim="SA.20",
            consultor_mapa=_fake_mapa,
            consultor_ocorrencias=_fake_ocorrencias,
        )

        self.assertFalse(dossie["ok"])
        self.assertIn("teto", dossie["erro"])


class TestAtalhoDoDossie(unittest.TestCase):
    """O atalho da tela inicial deve trocar de aba, sem duplicar widgets.

    Regressão: o atalho abria um `st.dialog` com a mesma página da aba
    Dossiê, e as duas instâncias criavam `f6_dossie_modo` no mesmo run
    (StreamlitDuplicateElementKey).
    """

    def setUp(self):
        isolar_ambiente_apptest(self)

        self._patch_modelos = patch(
            "services.llm_service.listar_modelos_locais",
            return_value=["qwen3:4b"],
        )
        self._patch_modelos.start()
        self.addCleanup(self._patch_modelos.stop)

        self._patch_ollama = patch(
            "services.llm_service.garantir_ollama_ativo",
            return_value=True,
        )
        self._patch_ollama.start()
        self.addCleanup(self._patch_ollama.stop)

        self._patch_requests = patch(
            "requests.get",
            return_value=_RespOllama(),
        )
        self._patch_requests.start()
        self.addCleanup(self._patch_requests.stop)

    def test_atalho_troca_para_a_aba_dossie_sem_excecao(self):
        at = AppTest.from_file(APP, default_timeout=60).run()

        self.assertFalse(at.exception, [str(e.value) for e in at.exception])

        at = at.button(key="f6_abrir_dossie_inicio").click().run()

        self.assertFalse(
            at.exception,
            [str(e.value)[:400] for e in at.exception],
        )
        # A troca agora é de página (st.navigation): o rodapé da Consulta
        # desaparece e o formulário do Dossiê assume a área principal.
        self.assertEqual(len(at.chat_input), 0)
        self.assertTrue(any(b.key == "f6_dossie_gerar_btn" for b in at.button))
        # Uma única instância da página, portanto uma única chave de widget.
        chaves = [item.key for item in at.get("segmented_control")]
        self.assertEqual(chaves.count("f6_dossie_modo"), 1)


class TestGavetaDeEvidencia(unittest.TestCase):
    """Fechar a gaveta precisa limpar a seleção, senão ela reabre."""

    CHAVES = ("f6_ev_pills_msg1", "f6_ev_pills_msg2", "chave_qualquer")

    def setUp(self):
        import streamlit as st

        for chave in self.CHAVES:
            st.session_state.pop(chave, None)

        self.addCleanup(self._limpar)

    def _limpar(self):
        import streamlit as st

        for chave in self.CHAVES:
            st.session_state.pop(chave, None)

    def test_limpar_remove_apenas_as_pills_de_evidencia(self):
        import streamlit as st

        from ui import tema

        st.session_state["f6_ev_pills_msg1"] = "E-SGB-1"
        st.session_state["f6_ev_pills_msg2"] = "E-ANA-2"
        st.session_state["chave_qualquer"] = "fica"

        self.assertEqual(tema.limpar_selecao_evidencia(), 2)
        self.assertNotIn("f6_ev_pills_msg1", st.session_state)
        self.assertNotIn("f6_ev_pills_msg2", st.session_state)
        self.assertEqual(st.session_state["chave_qualquer"], "fica")

    def test_dialogo_da_gaveta_usa_on_dismiss(self):
        codigo = (RAIZ / "app.py").read_text(encoding="utf-8")

        self.assertIn("on_dismiss=_limpar_selecao_evidencia", codigo)
        self.assertIn("ui_tema.limpar_selecao_evidencia()", codigo)


class TestTabelasDoDossie(unittest.TestCase):
    """As tabelas de litologia e idades saem das unidades reais da F5."""

    DOSSIE = {
        "mapa_oficial": {
            "unidades": [
                {
                    "sigla": "E1N1ac",
                    "nome": "Formação Alter do Chão",
                    "hierarquia": "Formação",
                    "litologia": "Arenito, conglomerado",
                    "legenda": "x" * 200,
                    "escala": "1:250.000",
                    "era": "Cenozóico",
                    "idade_min": 5,
                    "idade_max": 66,
                },
                {
                    "sigla": "Q1b",
                    "nome": "Formação Belterra",
                    "hierarquia": "Formação",
                    "litologia": "Argila",
                    "legenda": "Argila caulínica",
                    "escala": "1:250.000",
                    "era": "Cenozóico",
                },
            ]
        }
    }

    def test_monta_as_duas_tabelas_em_portugues(self):
        litologia, idades = tabelas_do_dossie(self.DOSSIE, idioma="pt")

        self.assertEqual(len(litologia), 2)
        self.assertEqual(len(idades), 2)
        self.assertEqual(litologia[0]["Sigla"], "E1N1ac")
        self.assertEqual(litologia[0]["Litotipos"], "Arenito, conglomerado")
        self.assertEqual(idades[0]["Idade (Ma)"], "5–66")
        # Legenda longa é truncada para caber na tabela.
        self.assertLessEqual(len(litologia[0]["Legenda"]), 123)

    def test_sem_idade_usa_travessao(self):
        _, idades = tabelas_do_dossie(self.DOSSIE, idioma="pt")

        self.assertEqual(idades[1]["Idade (Ma)"], "—")

    def test_colunas_em_ingles(self):
        litologia, idades = tabelas_do_dossie(self.DOSSIE, idioma="en")

        self.assertEqual(litologia[0]["Code"], "E1N1ac")
        self.assertEqual(idades[0]["Age (Ma)"], "5–66")

    def test_sem_unidades_devolve_listas_vazias(self):
        self.assertEqual(tabelas_do_dossie({}, idioma="pt"), ([], []))
        self.assertEqual(
            tabelas_do_dossie({"mapa_oficial": {"unidades": []}}, idioma="pt"),
            ([], []),
        )


class TestCamadasDoDossie(unittest.TestCase):
    """O mapa do dossiê usa a geometria real e os pontos do turno."""

    DOSSIE = {
        "lat": -3.119,
        "lon": -60.0217,
        "raio_km": 5.0,
        "mapa_oficial": {
            "unidades": [
                {
                    "sigla": "E1N1ac",
                    "nome": "Formação Alter do Chão",
                    "geometria": {
                        "type": "Polygon",
                        "coordinates": [
                            [
                                [-60.05, -3.15],
                                [-60.05, -3.08],
                                [-59.98, -3.08],
                                [-60.05, -3.15],
                            ]
                        ],
                    },
                },
                {"sigla": "SEMGEO", "nome": "Sem geometria"},
            ]
        },
        "ocorrencias": {
            "registros": [
                {
                    "lat": -3.18,
                    "lon": -60.10,
                    "substancia": "Argila",
                    "toponimia": "Olaria Micheli",
                },
                {"lat": None, "lon": None, "substancia": "Sem coordenada"},
            ]
        },
    }

    def test_features_e_pontos_do_dossie(self):
        camadas = camadas_do_dossie(self.DOSSIE)

        # Unidade sem geometria não vira feature.
        self.assertEqual(len(camadas["features"]), 1)
        self.assertEqual(camadas["features"][0]["properties"]["sigla"], "E1N1ac")
        self.assertEqual(camadas["features"][0]["geometry"]["type"], "Polygon")

        # Centro + ocorrência com coordenada (a sem coordenada é ignorada).
        self.assertEqual(len(camadas["pontos"]), 2)
        tipos = {ponto["tipo"] for ponto in camadas["pontos"]}
        self.assertEqual(tipos, {"centro", "ocorrencia"})

    def test_dossie_vazio_nao_quebra(self):
        vazio = camadas_do_dossie({})
        self.assertEqual(vazio["features"], [])
        self.assertEqual(vazio["pontos"], [])
        self.assertEqual(camadas_do_dossie(None)["features"], [])

    def test_zoom_por_raio(self):
        self.assertEqual(_zoom_do_raio(5), 12)
        self.assertEqual(_zoom_do_raio(12), 11)
        self.assertEqual(_zoom_do_raio(30), 10)
        self.assertEqual(_zoom_do_raio(80), 9)


if __name__ == "__main__":
    unittest.main()
