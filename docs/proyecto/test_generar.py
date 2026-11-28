# ruff: noqa: E501
"""Prueba mínima del generador: proyecto.html está al día, conserva la clave de localStorage y todos los ids."""

import importlib.util
import json
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("proyecto_generar", AQUI / "generar.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


class TestGenerar(unittest.TestCase):
    def test_al_dia(self):
        self.assertEqual(gen.SALIDA.read_bytes().decode("utf-8"), gen.construir())

    def test_clave_y_ids(self):
        datos = json.loads(gen.DATOS.read_text(encoding="utf-8"))
        h = gen.construir()
        self.assertTrue(datos["meta"]["clave"])
        self.assertIn(datos["meta"]["clave"], h)
        for lista in ("objetivos", "decisiones", "rutinas", "fases"):
            for x in datos.get(lista, []):
                self.assertIn(f'"id": "{x["id"]}"', h)


if __name__ == "__main__":
    unittest.main()
