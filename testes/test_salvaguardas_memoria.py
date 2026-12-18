"""MRC 0.1.20 — salvaguardas de memória (MemoryError de 18/12/2026)."""
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from ferramentas import cobertura_mega as cm
from ferramentas import orquestrador as oq


class Memoria(unittest.TestCase):
    def test_processos_respeitam_ram(self):
        with patch.object(cm, "ram_livre_gb", return_value=64.0):
            self.assertLessEqual(cm.processos_seguros(), 12)
            self.assertGreaterEqual(cm.processos_seguros(), 1)
        with patch.object(cm, "ram_livre_gb", return_value=4.0):
            self.assertEqual(cm.processos_seguros(), 1)          # (4 − 3) // 1,5 = 0 → mínimo 1
        with patch.object(cm, "ram_livre_gb", return_value=None):
            self.assertGreaterEqual(cm.processos_seguros(3), 1)
        self.assertEqual(cm.processos_seguros(1), 1)

    def test_ram_livre_mede(self):
        v = cm.ram_livre_gb()
        self.assertTrue(v is None or v > 0)

    def test_ciclo_adiado_sem_memoria(self):
        with tempfile.TemporaryDirectory() as tmp:
            e = types.SimpleNamespace(MEGA_DATA=Path(tmp), ROOT=Path(tmp), jobs=lambda p=None: [])
            with patch.object(cm, "ram_livre_gb", return_value=0.5):
                r = oq.ciclo(e, forcar=True, log=lambda *_: None)
            self.assertIn("memoria_baixa", r)
            self.assertIn("rodada adiada", oq.status(e).get("aviso", ""))


if __name__ == "__main__":
    unittest.main()
