import tempfile
import unittest
from pathlib import Path
from ferramentas import calculos_json as e
class Auditoria(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=e.HOME;e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old;self.tmp.cleanup()
    def job(self,project,items):
        return e.submit(project,{"versao":1,"recursos":"cpu","calculos":items})
    def test_entre_arquivos(self):
        a={"operacao":"binomial","n":3,"p":0.5,"minimo":1}
        b={**a,"n":4}
        x=self.job("mega",[a]);y=self.job("mega",[{**a,"nome":"Outro nome"},b])
        self.job("outro",[a])
        e.process(x)
        before=[e.status(x),e.status(y)]
        r=e.audit_duplicates("mega")
        self.assertEqual((r["instrucoes_verificadas"],r["assinaturas_distintas"],r["repeticoes"]),(3,2,1))
        self.assertEqual(r["exemplos"][0]["primeira_fila"],x)
        self.assertEqual(before,[e.status(x),e.status(y)])
    def test_simulacao_e_zero(self):
        a={"operacao":"simular_binomial","n":3,"p":0,"minimo":1,"amostras":100}
        self.assertEqual(e.signature(a),e.signature({**a,"p":-0.0,"semente":0,"nome":"x"}))
        self.assertNotEqual(e.signature(a),e.signature({**a,"semente":1}))
if __name__=="__main__":unittest.main()
