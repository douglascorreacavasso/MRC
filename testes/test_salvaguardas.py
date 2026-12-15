import tempfile
import unittest
from pathlib import Path
from ferramentas import calculos_json as e, catalogos_mrc as c, auditoria_temporal as a

class Salvaguardas(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=e.HOME
        e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old
        self.tmp.cleanup()
    def test_binomial_extremo(self):
        q=e.exact({"operacao":"binomial","n":1000,"p":.5,"minimo":500})["probabilidade_teorica"]
        self.assertAlmostEqual(q,.512612509089,places=9)
        self.assertGreater(e.wilson(0,100)[1],0)
    def test_duplicado(self):
        doc={"versao":1,"calculos":[{"operacao":"binomial","n":2,"p":1,"minimo":1},{"operacao":"binomial","n":2,"p":1.0,"minimo":1,"nome":"outro"}]}
        with self.assertRaises(ValueError): e.submit("x",doc)
    def test_auditoria(self):
        t={"operacao":"auditoria_temporal","candidato":[1]*40,"controle":[0]*40,"corte":20,"bloco":2,"hipoteses":100}
        r=a.avaliar(t)
        self.assertEqual(r["teste"]["saldo"],20)
        self.assertAlmostEqual(r["p_bonferroni"],100/1024)
        self.assertEqual(r["veredito"],"sem_evidencia_suficiente")
        t["hipoteses"]=1
        self.assertEqual(a.avaliar(t)["veredito"],"candidato_para_validacao_independente")
        job=e.submit("x",{"versao":1,"recursos":"cpu","calculos":[t]})
        e.process(job)
        self.assertEqual(e.status(job)["finished"],1)
    def test_formalizacao(self):
        p=e.HOME/"ideias.txt"
        p.write_text("1. Usar média. Tratamento — validar. Medir ganho.\n",encoding="utf-8")
        c.submit_text(e,"x",p)
        chave=c.list_ideas(e,"x")[0]["chave"]
        doc={"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":2,"p":.5,"minimo":1}]}
        job=c.formalizar(e,"x",chave,doc)
        e.process(job)
        self.assertEqual(c.evidencias(e,"x",chave)[0]["concluidos"],1)
        with self.assertRaises(ValueError): c.formalizar(e,"outro",chave,doc)
    def test_manifesto(self):
        self.assertEqual(e.status(e.submit("mega",c.manifest(2)))["total"],1000000)
        self.assertEqual(e.status(e.submit("mega",c.manifest(3)))["total"],5000000)

if __name__=="__main__": unittest.main()
