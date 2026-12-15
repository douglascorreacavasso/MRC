import tempfile
import unittest
from pathlib import Path
from ferramentas import calculos_json as e, aprendizado_local as a
class Learning(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=e.HOME;e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old;self.tmp.cleanup()
    def test_idempotent(self):
        t={"operacao":"padrao_condicional","serie":[0,1]*60,"corte":60,"janela":30,"ordem":2,"regularizacao":3}
        j=e.submit("a",{"versao":1,"recursos":"cpu","calculos":[t]})
        e.process(j)
        first=a.summary(e,"a")
        self.assertEqual(sum(m["treino"]+m["avaliacao_receitas"] for m in first["modelos"]),1)
        self.assertEqual(a.train_pass(e,j),0)
        self.assertEqual(first,a.summary(e,"a"))
        self.assertEqual(a.summary(e,"b")["modelos"],[])
    def test_holdout_does_not_change_weights(self):
        m=a.fresh("x");x=[.3]*6
        for _ in range(100):a.update(m,x,.4,False)
        weights=[row[:] for row in m["w"]];a.update(m,x,.4,True)
        self.assertEqual(weights,m["w"]);self.assertEqual(m["hold"],1)
if __name__=="__main__":unittest.main()
