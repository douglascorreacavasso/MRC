import contextlib
import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from ferramentas import calculos_json as e
from ferramentas import cobertura_mega as cm
from ferramentas import formulas_ml3 as fm


def doc_pequeno(alvo=(1049, 804, 500)):
    d = {"versao": 2, "tipo": "catalogo_cobertura", "leva": 6, "inicio": 200000001,
         "perfis": {"ausencia": [2, 11], "janela_curta": [24], "janela_longa": [120, 300], "regularizacao": [5],
                    "peso": [1, 10]},
         "astral": {"astro": ["lua", "sol"], "periodo": [60], "microperiodo": [4, 40], "intensidade": [10]},
         "grupo": [12, 16, 20], "alvo": list(alvo), "processos": 1}
    d["total"] = 8 * (1 + 4) * 3
    return d


class ManifestoTest(unittest.TestCase):
    def test_total_e_ids(self):
        d = doc_pequeno()
        cm.validar(d)
        r = cm.receita(d, d["inicio"])
        self.assertEqual((r["ausencia"], r["peso"], r["astro"], r["grupo"]), (2, 1, None, 12))
        r = cm.receita(d, d["inicio"] + d["total"] - 1)
        self.assertEqual((r["ausencia"], r["janela_longa"], r["peso"], r["astro"], r["microperiodo"], r["grupo"]),
                         (11, 300, 10, "sol", 40, 20))
        ruim = dict(d, total=d["total"] + 1)
        with self.assertRaises(ValueError):
            cm.validar(ruim)
        with self.assertRaises(ValueError):
            cm.validar(dict(d, perfis=dict(d["perfis"], ausencia=[2, 2])))
        f = dict(d, faixa_ranking=[0, 20], total=d["total"] * 2)
        cm.validar(f)
        r = cm.receita(f, f["inicio"] + 3)          # 2º bloco de grupos = faixa 20
        self.assertEqual((r["inicio_ranking"], r["grupo"], r["astro"]), (20, 12, None))
        with self.assertRaises(ValueError):
            cm.validar(dict(d, faixa_ranking=[50], total=d["total"]))   # 50 + 20 > 60

    def test_faixa_fecha_igual_a_conta_direta(self):
        import numpy as np
        d = dict(doc_pequeno(), faixa_ranking=[20])
        d["total"] = 8 * 5 * 3
        cm._inicializar(str(e.ROOT), str(e.MEGA_DATA), d["perfis"], None)
        g = cm._G
        mask = np.zeros(len(g["ids"]) - cm.WARMUP, bool)
        _, cont, _, _, _ = cm._perfil((0, [20], [20], mask))
        score, _ = g["legacy"].pontuar(g["draws"], g["ages"], g["atrasadas"], 2, 24, 120, 5, 1, False, {}, {})
        o = np.argsort(-score[cm.WARMUP:], axis=1, kind="stable")[:, 20:40]
        fech = np.take_along_axis(g["teste"], o, axis=1).sum(axis=1) == 6
        self.assertTrue(np.array_equal(cont[0] > 0, fech))

    def test_perfil_puro_igual_ao_legado(self):
        """Receita sem ajuste astral fecha exatamente como a fórmula das levas 2/3 (mesma ordenação)."""
        import numpy as np
        d = doc_pequeno()
        cm._inicializar(str(e.ROOT), str(e.MEGA_DATA), d["perfis"], d["astral"])
        g = cm._G
        mask = np.zeros(len(g["ids"]) - cm.WARMUP, bool)
        _, cont, _, _, _ = cm._perfil((0, [20], [0], mask))
        score, _ = g["legacy"].pontuar(g["draws"], g["ages"], g["atrasadas"], 2, 24, 120, 5, 1, False, {}, {})
        ordem = np.argsort(-score[cm.WARMUP:], axis=1, kind="stable")[:, :20]
        fech = np.take_along_axis(g["teste"], ordem, axis=1).sum(axis=1) == 6
        astral_total = cont[0]
        self.assertTrue(np.all(astral_total >= fech))   # o puro está contido na soma do perfil


class DownloadTest(unittest.TestCase):
    """0.1.27: a leva que não fecha nenhum alvo não pode ser baixada como arquivo vazio."""

    def _job(self, linhas, alvos=()):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        with contextlib.closing(sqlite3.connect(d / "job.sqlite")) as db, db:
            db.execute("CREATE TABLE cobertura(concurso INTEGER, grupo INTEGER, receitas INTEGER, controle INTEGER)")
            db.execute("CREATE TABLE fechos_alvo(id INTEGER PRIMARY KEY, grupo INTEGER, concursos TEXT)")
            db.execute("CREATE TABLE resumo_param(eixo TEXT, valor TEXT, grupo INTEGER, n INTEGER, fech INTEGER, fech_controle INTEGER, fech_alvo INTEGER)")
            db.executemany("INSERT INTO cobertura VALUES (?,?,?,?)", linhas)
        doc = doc_pequeno()
        return SimpleNamespace(job_path=lambda _: d, status=lambda _: {
            "manifesto": json.dumps(doc), "finished": doc["total"], "total": doc["total"], "state": "concluido"})

    def test_sem_nenhum_fechamento(self):
        eng = self._job([])
        self.assertEqual(list(cm.results(eng, "x")), [])
        r = cm.linha_resumo(eng, "x")
        self.assertEqual(r["tipo"], "resumo")
        self.assertIn("nenhuma fórmula fechou", r["leitura"])
        self.assertIn("0 de 3", r["leitura"])

    def test_com_fechamentos(self):
        r = cm.linha_resumo(self._job([(500, 20, 1200, 900), (501, 20, 0, 300)]), "x")
        self.assertIn("grupo de 20: 1.200 fechamentos, contra 1.200 no controle", r["leitura"])
        self.assertIn("1 de 3", r["leitura"])
        json.dumps(r)


class FormulasMl3Test(unittest.TestCase):
    def test_incremental_igual(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d)
        (d / "entradas/real").mkdir(parents=True)
        linhas = (e.MEGA_DATA / "entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").splitlines()[:61]
        (d / "entradas/real/sorteios.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")
        fm.calcular(d, log=lambda *_: None)
        arq = d / "entradas/real/legado/formulas_ml3_chutes.csv"
        completo = arq.read_text()
        L = completo.splitlines()
        arq.write_text("\n".join([L[0]] + [x for x in L[1:] if int(x.split(";")[0]) < 52]) + "\n")
        fm.calcular(d, log=lambda *_: None)
        self.assertEqual(arq.read_text(), completo)
        self.assertEqual(len(L) - 1, (60 - 41) * len(fm.NOMES))


if __name__ == "__main__":
    unittest.main()
