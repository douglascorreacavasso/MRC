import tempfile
import unittest
import json
from pathlib import Path
from PIL import Image
from ferramentas import calculos_json as e, projetos_locais as p, pares_multimodais as m
class Pares(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=e.HOME;e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old;self.tmp.cleanup()
    def test_image_text(self):
        pid=p.create(e,{"name":"pares","types":["imagens","textos"]})
        items=[]
        for i in range(20):
            a=f"a{i}.png";b=f"b{i}.txt";im=Image.new("L",(10,10),0)
            for x in range(5):
                for y in range(10):im.putpixel((x,y),i+1)
            f=e.HOME/a;im.save(f);p.add_source(e,pid,a,f)
            f=e.HOME/b;f.write_text(("palavra\n"*(i+1)),encoding="utf8");p.add_source(e,pid,b,f)
            items.append({"id":str(i),"a":a,"b":b})
        f=e.HOME/"pares.json";f.write_text(json.dumps(items));digest=p.add_source(e,pid,"pares.json",f)
        job=p.prepare_paired(e,pid,digest,{"tipo":"imagem","metrica":"contraste"},{"tipo":"texto","metrica":"linhas"});e.process(job)
        result=next(n["resultado"] for n in p.evidence(e,pid)["nos"] if n["tipo"]=="evidencia")
        self.assertEqual(result["pares"],20)
        self.assertAlmostEqual(result["reserva"]["r"],1)
        self.assertFalse(set(result["entidades_descoberta"])&set(result["entidades_reserva"]))
        items[1]["a"]=items[0]["a"];f=e.HOME/"bad.json";f.write_text(json.dumps(items));bad=p.add_source(e,pid,"bad.json",f)
        with self.assertRaisesRegex(ValueError,"repetida"):p.cross_paired(e,{"operacao":"cruzar_entidades","projeto":pid,"manifesto":bad,"lado_a":{"tipo":"imagem","metrica":"contraste"},"lado_b":{"tipo":"texto","metrica":"linhas"}})
    def test_constant(self):
        result=m.compare([{"id":str(i),"a":1,"b":i} for i in range(20)])
        self.assertEqual(result["estado"],"inconclusivo")
if __name__=="__main__":unittest.main()
