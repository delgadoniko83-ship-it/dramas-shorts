import unittest
from unittest.mock import patch
import comprobar_entorno_animacion as checker


class CapacidadTests(unittest.TestCase):
    @patch.object(checker, "detectar_gpu", return_value={
        "disponible": True, "dispositivo": "GPU de prueba", "memoria_vram_mb": 12000
    })
    @patch.object(checker, "detectar_cuda_python", return_value={
        "torch_instalado": True, "cuda_disponible": True,
        "dispositivo": "GPU de prueba", "memoria_vram_mb": 12000
    })
    @patch.object(checker.shutil, "disk_usage")
    def test_gpu_suficiente_no_inicia_generacion(self, disk, cuda, gpu):
        disk.return_value.free = 20 * 1024 ** 3
        informe = checker.evaluar(minimo_vram_mb=9000)
        self.assertTrue(informe["apto_para_prueba_local"])
        self.assertFalse(informe["inicia_generacion"])
        self.assertFalse(informe["descarga_modelos"])

    @patch.object(checker, "detectar_gpu", return_value={
        "disponible": False, "dispositivo": None, "memoria_vram_mb": 0
    })
    @patch.object(checker, "detectar_cuda_python", return_value={
        "torch_instalado": False, "cuda_disponible": False,
        "dispositivo": None, "memoria_vram_mb": 0
    })
    @patch.object(checker.shutil, "disk_usage")
    def test_sin_gpu_no_es_apto(self, disk, cuda, gpu):
        disk.return_value.free = 2 * 1024 ** 3
        informe = checker.evaluar()
        self.assertFalse(informe["apto_para_prueba_local"])
        self.assertEqual(informe["resultado"], "SIN_GPU_COMPATIBLE")


if __name__ == "__main__":
    unittest.main()
