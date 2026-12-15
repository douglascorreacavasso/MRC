import tempfile
import unittest
from pathlib import Path
from ferramentas import calculos_json as e, catalogos_mrc as c

class FormalizacaoLote(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=e.HOME;e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old;self.tmp.cleanup()
    def import_lines(self,project,lines):
        f=e.HOME/"ideas.txt";f.write_text("\n".join(lines),encoding="utf8")
        c.submit_text(e,project,f)
    def test_safe_grammar(self):
        self.assertEqual(c.receita_explicita(e,"Binomial: n=10; p=0.5; minimo=4"),{"operacao":"binomial","n":10,"p":.5,"minimo":4})
        self.assertIsNone(c.receita_explicita(e,"Usar ausência e comparar janela longa"))
        for text in ['MRC: {"operacao":"binomial","n":10,"p":NaN,"minimo":4}', 'MRC: {"operacao":"binomial","n":10,"n":5,"p":0.5,"minimo":4}', 'MRC: {"operacao":"exec","codigo":"print(1)"}', 'Binomial: n=10; p=0.5; minimo=11']:
            with self.assertRaises(ValueError):c.receita_explicita(e,text)
    def test_preview_apply_and_reuse(self):
        self.import_lines("mega",['Binomial: n=10; p=0.5; minimo=4','MRC: {"operacao":"binomial","n":10,"p":0.5,"minimo":4}','Hipergeometrica: populacao=60; favoraveis=6; n=6; minimo=2','Texto sem fórmula','MRC: {"operacao":"binomial","n":10,"p":2,"minimo":4}'])
        q=c.formalizar_lote(e,"mega",limite=1)
        self.assertEqual(q["elegiveis"],1);self.assertEqual(c.library_count(e,"mega")["formalizadas"],0)
        first=c.formalizar_lote(e,"mega",aplicar=True,limite=1)
        rest=c.formalizar_lote(e,"mega",cursor=first["proximo"],aplicar=True)
        self.assertEqual((rest["formalizadas"],rest["sem_receita_explicita"],rest["invalidas"]),(2,1,1))
        self.assertIn(first["nova_fila"],rest["filas"]);self.assertEqual(c.library_count(e,"mega")["formalizadas"],3)
        for j in rest["filas"]:e.process(j)
        rows=c.list_ideas(e,"mega")
        for row in rows[:3]:
            evidence=c.evidencias(e,"mega",row["chave"])
            self.assertEqual(len(evidence[0]["amostra"]),1)
        self.assertEqual(c.formalizar_lote(e,"mega",aplicar=True)["formalizadas"],0)
        other=e.projetos.create(e,{"name":"Outro","types":["valores"]})
        self.assertEqual(c.formalizar_lote(e,other)["lidas"],0)
    def test_mapping_same_batch(self):
        self.import_lines("mega",['Binomial: n=10; p=0.5; minimo=4','Hipergeometrica: populacao=60; favoraveis=6; n=6; minimo=2'])
        r=c.formalizar_lote(e,"mega",aplicar=True);e.process(r["nova_fila"])
        self.assertEqual(e.status(r["nova_fila"])["total"],2)
        rows=c.list_ideas(e,"mega")
        first,second=[c.evidencias(e,"mega",x["chave"])[0]["amostra"] for x in rows]
        self.assertEqual(len(first),1);self.assertEqual(len(second),1)
        self.assertNotEqual(first[0]["id"],second[0]["id"])
if __name__=="__main__":unittest.main()
