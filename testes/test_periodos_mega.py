import json
import unittest
import tempfile
from pathlib import Path
import base64,zlib
import numpy as np
from ferramentas import periodos_mega as p,calculos_json as e
class Periodos(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(set(p.MANIFEST["perfis_base"])),100)
        self.assertEqual(p.TOTAL,100*10**5)
        self.assertEqual(p.recipe(p.START)["grupo"],6)
        self.assertEqual(p.recipe(p.START+p.TOTAL-1)["grupo"],44)
        self.assertEqual(p.START+p.TOTAL-1,16500000)
        with tempfile.TemporaryDirectory() as d:
            old=e.HOME;e.HOME=Path(d)
            try:
                j=e.submit("mega",p.MANIFEST)
                self.assertEqual(e.status(j)["total"],10000000)
                self.assertEqual(e.status(j)["finished"],0)
                self.assertEqual(e.submit("mega",p.MANIFEST),j)
                # 0.1.21: variação do catálogo oficial não é recusada — vira estratégia nova (leva de cobertura) com ajustes
                v=e.submit("mega",{**p.MANIFEST,"total":1})
                self.assertNotEqual(v,j)
                self.assertEqual(e.status(v)["kind"],"cobertura")
                self.assertTrue(json.loads(e.status(v)["manifesto"])["ajustes"])
            finally:e.HOME=old
    def test_no_future(self):
        rng=np.random.default_rng(1);draws=rng.random((80,60))<.1;states=np.arange(80)%3
        changed=draws.copy();changed[40:]=~changed[40:]
        a=p.adjustment(draws,states,[20])[20];b=p.adjustment(changed,states,[20])[20]
        np.testing.assert_array_equal(a[:41],b[:41])
    def test_metrics(self):
        a=np.array([6,2,6,1]);b=np.array([2,6,6,1]);r=p.metrics(a,b,[301,302,303,304],6)
        self.assertEqual(r["casos_seis"],[301,303])
        self.assertEqual((r["ganhos"],r["perdas"]),(1,1))
        bits=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(r["fechamentos_bits"])),dtype=np.uint8),bitorder="little")
        self.assertEqual(bits[:4].tolist(),[1,0,1,0])
if __name__=="__main__":unittest.main()
