import json
import math
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from ferramentas import calculos_json as m

class Teste(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=m.HOME
        m.HOME=Path(self.tmp.name)
    def tearDown(self):
        m.HOME=self.old
        self.tmp.cleanup()
    def test_exato(self):
        self.assertAlmostEqual(m.exact({"operacao":"binomial","n":2,"p":.5,"minimo":1})["probabilidade_teorica"],.75)
        self.assertAlmostEqual(m.exact({"operacao":"hipergeometrica","populacao":4,"favoraveis":2,"n":2,"minimo":1})["probabilidade_teorica"],5/6)
    def test_grade_e_retomada(self):
        doc={"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":2,"minimo":1,"grade":{"p":[.25,.5]}}]}
        job=m.submit("mega",doc)
        self.assertEqual(job,m.submit("mega",doc))
        self.assertNotEqual(job,m.submit("outro",doc))
        m.process(job)
        self.assertEqual(m.status(job)["finished"],2)
        m.process(job)
        self.assertEqual(m.status(job)["state"],"concluido")
    def test_simulacao(self):
        try: import numpy
        except ImportError: self.skipTest("NumPy indisponível")
        doc={"versao":1,"recursos":"cpu","calculos":[{"operacao":"simular_binomial","n":3,"p":1,"minimo":3,"amostras":50001}]}
        job=m.submit("teste",doc)
        m.process(job)
        self.assertEqual(m.status(job)["samples"],50001)
        with closing(sqlite3.connect(m.job_path(job)/"job.sqlite")) as db:
            result=json.loads(db.execute("SELECT result FROM tasks").fetchone()[0])
        self.assertEqual(result["favoraveis"],50001)
        # Windows deve permitir renomear o banco após o encerramento do leitor.
        original=m.job_path(job)/"job.sqlite"
        moved=original.with_suffix(".verified")
        original.rename(moved)
        moved.rename(original)
    def test_rejeita_codigo(self):
        with self.assertRaises(ValueError):
            m.submit("teste",{"versao":1,"calculos":[{"operacao":"exec","codigo":"print(1)"}]})

if __name__=="__main__":
    unittest.main()
