import copy,unittest
from test_curvatura import fixture,calibration
from ferramentas import curvatura_series_v2 as V
class Tests(unittest.TestCase):
    def t(self):
        return {**fixture(),"operacao":V.OP}
    def test_deterministic(self):
        t=self.t();t["calibration"]=calibration();self.assertEqual(V.avaliar(t),V.avaliar(t))
    def test_line(self):
        t=self.t();t["calibration"]=calibration();r=V.avaliar(t);self.assertLess(abs(r["forecast"][0]["models"]["candidate"]["diagnostic_point"]-13),1e-7)
    def test_no_cal(self):
        self.assertFalse(V.avaliar(self.t())["forecast"][0]["models"]["candidate"]["accepted"])
    def test_far(self):
        t=self.t();t["future"]=[{"h":1,"x":12}];t["calibration"]=calibration();self.assertEqual(V.avaliar(t)["forecast"][0]["models"]["candidate"]["reason"],"fora do domínio suportado")
    def test_wide(self):
        t=self.t();t["calibration"]=calibration();t["calibration"]["scores"]["candidate"]["1"]["max_abs"]=[1.6]*10;self.assertEqual(V.avaliar(t)["forecast"][0]["models"]["candidate"]["reason"],"intervalo largo")
    def test_overlap(self):
        t=self.t();t["calibration"]=calibration();t["calibration"]["groups"][0]="g"
        with self.assertRaises(ValueError):V.validar(t)
    def test_calibration_does_not_change_diagnostic(self):
        t=self.t();p=V.avaliar(t)["forecast"][0]["models"]["candidate"]["diagnostic_point"];t["calibration"]=calibration();self.assertEqual(p,V.avaliar(t)["forecast"][0]["models"]["candidate"]["diagnostic_point"])
if __name__=="__main__":unittest.main(verbosity=2)
