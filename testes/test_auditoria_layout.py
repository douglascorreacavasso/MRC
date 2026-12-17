import unittest
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("layout",Path(__file__).resolve().parents[1]/"programa/ferramentas/auditoria_layout.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class TestLayout(unittest.TestCase):
    def test_comprimido(self):
        w={"interactive":True,"rect":[448,306,210,23],"requested":[241,23],"class":"TCheckbutton","label":"Modo Aula"}
        r=m.analisar([{"screen":"minimo","size":[680,540],"widgets":[w]}])
        self.assertEqual(r["achados"][0]["perda_largura_px"],31)
        w["rect"]=[20,306,241,23]
        self.assertEqual(m.analisar([{"screen":"corrigido","size":[680,600],"widgets":[w]}])["achados"],[])
