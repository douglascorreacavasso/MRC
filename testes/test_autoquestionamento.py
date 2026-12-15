import tempfile
import unittest
from pathlib import Path
from ferramentas import calculos_json as e, autoquestionamento as a

class AutoQuestionamento(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=e.HOME;e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old;self.tmp.cleanup()
    def test_plan_isolation_and_pairs(self):
        p=e.projetos.create(e,{"name":"Teste","types":["valores","imagens"],"objective":"teste"})
        a.plan(e,p,["valores","imagens","videos","audios"])
        rows=a.report(e,p)["propostas"]
        self.assertTrue(any(x["id"]=="cross:audios+videos" for x in rows))
        self.assertFalse(any(x.get("dominio")=="mega" for x in rows))
        a.plan(e,p,["valores","imagens","videos","audios"])
        self.assertEqual(len(rows),len(a.report(e,p)["propostas"]))
        self.assertEqual(a.report(e,"mega")["propostas"],[])
        a.plan(e,"mega")
        self.assertTrue(any(x["id"]=="mega:cobertura" for x in a.report(e,"mega")["propostas"]))
    def test_formula_reference(self):
        t={"operacao":"binomial","n":10,"p":.5,"minimo":4}
        good=a.audit_result(e,t,e.exact(t))
        bad=a.audit_result(e,t,{"probabilidade_teorica":.1})
        self.assertEqual(good["estado"],"auditoria_parcial")
        self.assertEqual(bad["estado"],"falha_detectada")
    def test_frequency_and_profile(self):
        t={"operacao":"frequencia","valores":[0,2,1],"limiar":1}
        self.assertEqual(a.audit_result(e,t,e.exact(t))["estado"],"auditoria_parcial")
        self.assertEqual(a.audit_result(e,{"operacao":"perfis_mega"},{"n":10,"acertos":20,"acertos_controle":21,"fechamentos":2,"fechamentos_controle":1,"ganhos":0,"perdas":0})["estado"],"falha_detectada")
    def test_worker_and_idempotence(self):
        j=e.submit("mega",{"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":10,"p":.5,"minimo":4}]})
        e.process(j)
        self.assertEqual(a.report(e,"mega")["total_auditado"],1)
        self.assertEqual(a.observe_pass(e,j),0)
        self.assertEqual(e.status(j)["finished"],1)
if __name__=="__main__":unittest.main()
