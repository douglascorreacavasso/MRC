import itertools
import tempfile
import unittest
from pathlib import Path
from ferramentas import catalogos_mrc as c

class TesteCatalogos(unittest.TestCase):
    def test_eixos(self):
        for lea,total,start in [(2,1000000,500001),(3,5000000,1500001)]:
            m=c.manifest(lea)
            self.assertEqual(m["total"],total)
            self.assertEqual(m["inicio"],start)
            self.assertEqual(__import__("math").prod(map(len,m["eixos"].values())),total)
        self.assertFalse(set(c.manifest(2)["eixos"]["peso"]) & set(c.manifest(3)["eixos"]["peso"]))
    def test_texto(self):
        i,params=next(c.recipes(2))
        line=c.text_line(2,i,*params)
        key,desc,fields=c.parse_line(line)
        self.assertEqual(key,500001)
        self.assertIn("tratamento",fields)
        self.assertIn("metrica",fields)
        self.assertEqual(c.normalize("  A  B "),"a b")

if __name__=="__main__":
    unittest.main()
