"""Guarda contra manifesto de build velho (F0.10).

O self-test importa cada módulo interno listado. Quando o manifesto do
build era somado à árvore de código, um artefato antigo injetava módulos
removidos e o verificador falhava. Estes testes fixam o contrato: com a
árvore presente, ela manda; sem árvore, o manifesto é o fallback.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from launcher_desktop import modulos_internos_do_projeto


class TestModulosInternos(unittest.TestCase):
    def test_arvore_ignora_manifesto_com_modulo_removido(self):
        with tempfile.TemporaryDirectory() as temporario:
            base = Path(temporario)
            pasta = base / "services"
            pasta.mkdir()
            (pasta / "vivo.py").write_text("", encoding="utf-8")

            (base / "modulos_internos.json").write_text(
                json.dumps({"modulos": ["services.removido"]}),
                encoding="utf-8",
            )

            nomes = modulos_internos_do_projeto(base)

            self.assertIn("services.vivo", nomes)
            self.assertNotIn("services.removido", nomes)

    def test_sem_arvore_usa_o_manifesto(self):
        with tempfile.TemporaryDirectory() as temporario:
            base = Path(temporario)
            (base / "modulos_internos.json").write_text(
                json.dumps({"modulos": ["services.removido"]}),
                encoding="utf-8",
            )

            self.assertIn(
                "services.removido",
                modulos_internos_do_projeto(base),
            )


if __name__ == "__main__":
    unittest.main()
