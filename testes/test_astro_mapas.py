"""MRC 0.1.20 — mapas das 08:00 (astro_mapas)."""
import csv
import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from ferramentas import astro_mapas as a

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "programa/pesquisas/MEGA_REAL/entradas/real"


class AstroMapas(unittest.TestCase):
    def test_efemeride_bate_com_tabela_astral(self):
        # concurso 1, 20:00 UTC−3 — tabela astral existente do MRC
        L = a.longitudes(a._tempo(date(1996, 3, 11), 20))
        ref = [351.6567, 251.7757, 337.404, 36.4964, 350.0827, 283.46, 356.7489, 303.2498, 297.1222, 243.1049]
        self.assertLess(float(a._dist(L[:10], ref).max()), 0.02)

    def test_espelho_e_distancias(self):
        self.assertAlmostEqual(float(a._dist(359.0, 1.0)), 2.0)
        self.assertAlmostEqual(float(a._aspecto(181.0)), 1.0)
        self.assertEqual(len(a.palpite([0.0, 90.0])), 6)
        self.assertEqual(len(set(a.palpite([10.0, 200.0], 20))), 20)
        self.assertEqual(a.angulo_dezena(1), 3.0)

    def test_calculo_incremental_e_resumo(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp)
            (md / "entradas/real/legado").mkdir(parents=True)
            linhas = REAL.joinpath("sorteios.csv").read_text(encoding="utf-8-sig").splitlines()[:61]
            (md / "entradas/real/sorteios.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
            for arq in ("datas_concursos.csv", "financeiro_completo.csv"):
                src = REAL / "legado" / arq
                rows = src.read_text(encoding="utf-8-sig").splitlines()[:61]
                (md / "entradas/real/legado" / arq).write_text("\n".join(rows) + "\n", encoding="utf-8")
            r = a.calcular(md, log=lambda *_: None)
            self.assertEqual(r["novos"], 60)
            self.assertEqual(r["proximo"], 61)
            rows = list(csv.DictReader((md / "entradas/real/legado/astro8_por_concurso.csv").read_text(encoding="utf-8").splitlines(), delimiter=";"))
            self.assertEqual(len(rows), 60)
            self.assertIn(rows[10]["pos_astro8_classe"], a.CLASSES + ("NENHUM",))
            self.assertTrue(all(c.startswith(("pre_astro8_", "pos_astro8_", "concurso")) for c in rows[0]))
            ch = (md / "entradas/real/legado/astro8_chutes.csv").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(ch), 1 + 60 * 7)
            prox = json.loads((md / "entradas/real/legado/astro8_proximo.json").read_text(encoding="utf-8"))
            self.assertEqual(len(prox["chutes"]["ASTRO8_MARKOV"]), 6)
            res = json.loads((md / "automatico/astro8_resumo.json").read_text(encoding="utf-8"))
            self.assertIn("p_valor", res)
            self.assertEqual(a.calcular(md, log=lambda *_: None)["novos"], 0)


if __name__ == "__main__":
    unittest.main()
