import unittest
from preparar_piloto import ROOT, cargar, validar, construir_plan

class PilotoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.personajes = cargar(ROOT / "personajes/biblia_visual.json")
        cls.escena = cargar(ROOT / "piloto/escena_lina_marco.json")

    def test_piloto_valido_y_duracion(self):
        errores, duracion = validar(self.personajes, self.escena)
        self.assertEqual(errores, [])
        self.assertEqual(duracion, 12)

    def test_dos_personajes_tienen_ficha(self):
        self.assertEqual(set(self.escena["personajes"]), {"lina_shen", "marco_han"})
        self.assertTrue(all(p in self.personajes["personajes"] for p in self.escena["personajes"]))

    def test_plan_no_afirma_que_video_existe(self):
        errores, duracion = validar(self.personajes, self.escena)
        self.assertEqual(errores, [])
        plan = construir_plan(self.personajes, self.escena, duracion)
        self.assertFalse(plan["video_generado"])
        self.assertEqual(len(plan["planos"]), 4)

if __name__ == "__main__":
    unittest.main()
