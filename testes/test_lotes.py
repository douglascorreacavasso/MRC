import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ferramentas import calculos_json as e

class BatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=e.HOME; e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old; self.tmp.cleanup()
    def job(self,n,project="mega"):
        return e.submit(project,{"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":i+1,"p":.5,"minimo":1} for i in range(n)]})
    def test_order_and_resume(self):
        a,b,c=self.job(3),self.job(1),self.job(2)
        other=self.job(4,"other")
        self.assertEqual(e.prepare_batch("mega")["jobs"],[b,c,a])
        original=e.process_one
        visited=[]
        def stop(job):
            visited.append(job)
            if job==c: raise RuntimeError("falha simulada")
            return original(job)
        with patch.object(e,"process_one",side_effect=stop):
            with self.assertRaisesRegex(RuntimeError,"falha simulada"):e.process_batch("mega")
        self.assertEqual(visited,[b,c])
        self.assertEqual(e.status(b)["state"],"concluido")
        self.assertEqual(e.batch_status("mega")["state"],"erro")
        self.assertEqual(e.prepare_batch("mega")["jobs"],[c,a])
        e.process_batch("mega")
        self.assertEqual(e.batch_status("mega")["state"],"concluido")
        self.assertEqual(e.status(other)["finished"],0)
        with self.assertRaises(ValueError):e.prepare_batch("mega")

if __name__=="__main__":unittest.main()
