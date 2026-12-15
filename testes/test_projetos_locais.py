import tempfile
import unittest
from pathlib import Path
from ferramentas import calculos_json as e, projetos_locais as p
class Projetos(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=e.HOME;e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old;self.tmp.cleanup()
    def test_isolamento(self):
        a=p.create(e,{"name":"A","types":["codigo"]}); b=p.create(e,{"name":"B","types":["valores"]})
        self.assertEqual(p.list_projects(e)[0]["id"],"mega")
        f=e.HOME/"tmp.py";f.write_text("def broken(:\n",encoding="utf8")
        digest=p.add_source(e,a,"a.py",f)
        self.assertEqual(p.sources(e,b),[])
        with self.assertRaises(ValueError): p.prepare(e,b)
        j=p.prepare(e,a);e.process(j);self.assertEqual(e.status(j)["finished"],1)
        graph=p.evidence(e,a)
        self.assertEqual(next(n["resultado"] for n in graph["nos"] if n["tipo"]=="evidencia")["resultados"]["sintaxe_python"]["estado"],"erro sintático")
        self.assertEqual(len(p.evidence(e,b)["nos"]),1)
        with self.assertRaises(ValueError): e.submit(b,{"versao":1,"calculos":[{"operacao":"analise_fonte","projeto":a,"digest":digest,"ext":"py","tipos":["codigo"]}]})
    def test_cross_key(self):
        pid=p.create(e,{"name":"C","types":["valores"]})
        for name,rows in [("a.csv",["id;a"]+[f"{i};{i*2}" for i in range(12)]),("b.csv",["id;b"]+[f"{i};{i*3}" for i in reversed(range(12))])]:
            path=e.HOME/name;path.write_text("\n".join(rows),encoding="utf8");p.add_source(e,pid,name,path)
        job=p.prepare_cross(e,pid,"id");e.process(job)
        result=next(n["resultado"] for n in p.evidence(e,pid)["nos"] if n["tipo"]=="evidencia")
        self.assertEqual(result["pares_testados"],1)
        self.assertAlmostEqual(result["correlacoes"][0]["r"],1.0)
        self.assertEqual(result["alinhamento"][0]["chaves_em_comum"],12)
    def test_mega_presente(self):
        self.assertEqual(p.list_projects(e)[0]["types"],["valores"])
        with self.assertRaises(ValueError): p.require(e,"../mega")
if __name__=="__main__": unittest.main()
