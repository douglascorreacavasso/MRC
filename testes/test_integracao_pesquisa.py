import tempfile
import unittest
from pathlib import Path
from ferramentas import calculos_json as e, catalogos_mrc as c

class Integracao(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=e.HOME; e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old; self.tmp.cleanup()
    def test_pesquisa(self):
        p=e.HOME/"ideias.txt"
        p.write_text("\n".join(f"{i}. Usar frequência {i}." for i in range(1,61)),encoding="utf-8")
        c.submit_text(e,"x",p)
        a=c.pesquisar(e,"x","FREQUÊNCIA",limit=25)
        b=c.pesquisar(e,"x","FREQUÊNCIA",cursor=a["proximo"],limit=25)
        d=c.pesquisar(e,"x","FREQUÊNCIA",cursor=b["proximo"],limit=25)
        self.assertEqual([len(z["itens"]) for z in (a,b,d)],[25,25,10])
        self.assertIsNone(d["proximo"])
        self.assertEqual(len({x["chave"] for z in (a,b,d) for x in z["itens"]}),60)
        self.assertEqual(c.pesquisar(e,"outro")["itens"],[])
    def test_motor_fila(self):
        t={"operacao":"padrao_condicional","serie":[0,1]*60,"corte":60,"janela":30,"ordem":2,"regularizacao":3}
        doc={"versao":1,"recursos":"cpu","calculos":[t]}
        job=e.submit("x",doc); e.process(job)
        self.assertEqual(e.status(job)["state"],"concluido")
    def test_limite_expansao(self):
        old=e.MAX_EXPANDED_BYTES
        try:
            e.MAX_EXPANDED_BYTES=5
            with self.assertRaises(ValueError): e.submit("x",{"versao":1,"calculos":[{"operacao":"binomial","n":1,"p":.5,"minimo":1}]})
        finally: e.MAX_EXPANDED_BYTES=old
if __name__=="__main__": unittest.main()
