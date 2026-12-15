import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from ferramentas import calculos_json as e
class FilaAtual(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=e.HOME; e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old; self.tmp.cleanup()
    def job(self,n):
        j=e.submit("mega",{"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":i+1,"p":.5,"minimo":1} for i in range(n)]})
        e.queue_add("mega",j); return j
    def test_append_and_clear(self):
        a,c=self.job(1),self.job(3); e.prepare_batch("mega")
        original=e.process_one; visited=[]
        def step(j):
            visited.append(j);original(j)
            if j==a:self.b=self.job(2)
        with patch.object(e,"process_one",side_effect=step):e.process_batch("mega")
        self.assertEqual(visited,[a,self.b,c])
        self.assertEqual(e.queue_clear("mega"),3)
        self.assertEqual(e.queue_rows("mega"),[])
        self.assertEqual(len(e.jobs("mega")),3)
        self.job(4);self.assertEqual(len(e.queue_rows("mega")),1)
        with self.assertRaises(ValueError):e.queue_clear("mega")
if __name__=="__main__":unittest.main()
