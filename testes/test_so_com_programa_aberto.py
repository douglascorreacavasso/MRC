"""MRC 0.1.20 — cálculo só com o programa aberto: pausa ao fechar e retoma ao abrir."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from ferramentas import calculos_json as e


class SoComProgramaAberto(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.old = e.HOME; e.HOME = Path(self.tmp.name)

    def tearDown(self):
        e.HOME = self.old; self.tmp.cleanup()

    def test_batimento(self):
        self.assertFalse(e.programa_aberto())
        e.marcar_aberto()
        self.assertTrue(e.programa_aberto())
        velho = time.time() - 200
        os.utime(e.HOME / ".programa_aberto", (velho, velho))
        self.assertFalse(e.programa_aberto())

    def test_pausa_ao_fechar_e_retoma_ao_abrir(self):
        j = e.submit("mega", {"versao": 1, "recursos": "cpu", "calculos": [{"operacao": "binomial", "n": 3, "p": .5, "minimo": 1}]})
        e.pausar_por_fechamento(job=j, project="mega")
        s = e.status(j)
        self.assertEqual((s["pause"], s["pausa_motivo"]), ("1", "programa_fechado"))
        self.assertTrue((e.batch_folder("mega") / "pause.request").exists())
        self.assertEqual(e.retomar_fechados(), 2)
        self.assertEqual(e.status(j)["pause"], "0")
        self.assertFalse((e.batch_folder("mega") / "pause.request").exists())
        self.assertEqual(e.retomar_fechados(), 0)

    def test_vigia_so_no_aplicativo(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("MRC_INSTANCE", None)
            self.assertIsNone(e.vigiar_programa(job="0" * 64))


if __name__ == "__main__":
    unittest.main()
