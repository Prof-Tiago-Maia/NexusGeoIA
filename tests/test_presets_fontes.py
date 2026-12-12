"""Testes unitários para os presets de fontes de dados."""

import ast
import unittest
from pathlib import Path


def _extrair_chaves_conectores_app() -> set[str]:
    """Extrai as chaves de CONECTORES_EXTERNOS e CONECTORES_FASE_2 via AST sem executar app.py."""
    caminho_app = Path(__file__).resolve().parent.parent / "app.py"
    arvore = ast.parse(caminho_app.read_text(encoding="utf-8"), filename=str(caminho_app))
    chaves: set[str] = set()
    alvos = {"CONECTORES_EXTERNOS", "CONECTORES_FASE_2"}
    for node in arvore.body:
        if isinstance(node, ast.Assign):
            nomes = {t.id for t in node.targets if isinstance(t, ast.Name)}
            if nomes & alvos and isinstance(node.value, (ast.List, ast.Tuple)):
                for item in node.value.elts:
                    if isinstance(item, ast.Dict):
                        for k, v in zip(item.keys, item.values, strict=False):
                            if isinstance(k, ast.Constant) and k.value == "chave" and isinstance(v, ast.Constant):
                                chaves.add(str(v.value))
    return chaves


CHAVES_CONECTORES = _extrair_chaves_conectores_app()

PRESETS_OFICIAIS = {
    "preset_mineral": {"local_docs_enabled", "rigeo_enabled", "anm_enabled", "geosgb_enabled"},
    "preset_hidro": {"local_docs_enabled", "siagas_enabled", "ana_enabled"},
    "preset_literatura": {"local_docs_enabled", "rigeo_enabled", "openalex_enabled"},
    "preset_completo": {"local_docs_enabled"} | CHAVES_CONECTORES,
}


class TestPresetsFontes(unittest.TestCase):
    """Garante que os presets de fontes usam apenas chaves válidas do catálogo."""

    def test_catalogo_nao_vazio(self):
        self.assertGreaterEqual(len(CHAVES_CONECTORES), 8)

    def test_todos_os_presets_sao_subconjunto_do_catalogo(self):
        chaves_validas = {"local_docs_enabled"} | CHAVES_CONECTORES
        for nome, chaves in PRESETS_OFICIAIS.items():
            with self.subTest(preset=nome):
                desconhecidas = chaves - chaves_validas
                self.assertEqual(desconhecidas, set(), f"Chaves inválidas no preset {nome}: {desconhecidas}")

    def test_preset_mineral_inclui_geosgb_e_anm(self):
        self.assertIn("geosgb_enabled", PRESETS_OFICIAIS["preset_mineral"])
        self.assertIn("anm_enabled", PRESETS_OFICIAIS["preset_mineral"])
        self.assertIn("rigeo_enabled", PRESETS_OFICIAIS["preset_mineral"])

    def test_preset_hidro_inclui_ana_e_siagas(self):
        self.assertIn("ana_enabled", PRESETS_OFICIAIS["preset_hidro"])
        self.assertIn("siagas_enabled", PRESETS_OFICIAIS["preset_hidro"])


if __name__ == "__main__":
    unittest.main()
