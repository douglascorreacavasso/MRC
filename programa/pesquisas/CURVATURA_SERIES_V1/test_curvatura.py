import copy,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ferramentas import curvatura_series as C

def fixture():
    return {"operacao":"curvatura_series","series":{"id":"a","group":"g","unit_x":"m","unit_y":"m","split":"holdout","precision":"alta","samples":[{"x":i/10,"y":2*i/10+1} for i in range(60)]},"future":[{"h":1,"x":6.0}]}
def calibration():
    return {"schema":"mrc.series.calibration/1","groups":[f"train{i}" for i in range(10)],"scores":{m:{str(h):{"max_abs":[.12]*10,"signed":[.02]*10} for h in C.HORIZONS} for m in C.KEYS}}
class Tests(unittest.TestCase):
    def test_linear(self):
        r=C.avaliar(fixture());self.assertLess(max(abs(i-2) for i in r["geometry"]["d1"]),1e-8);self.assertLess(max(abs(i) for i in r["geometry"]["curvature"]),1e-8)
    def test_uncalibrated_abstains(self):
        self.assertIsNone(C.avaliar(fixture())["forecast"][0]["models"]["candidate"]["point"])
    def test_calibration(self):
        t=fixture();t["calibration"]=calibration();r=C.avaliar(t)["forecast"][0]["models"]["candidate"];self.assertTrue(r["accepted"]);self.assertLess(abs(r["point"]-13),1e-8);self.assertLess(r["interval90"][0],13);self.assertGreater(r["interval90"][1],13)
    def test_overlap(self):
        t=fixture();t["calibration"]=calibration();t["calibration"]["groups"][0]="g";
        with self.assertRaises(ValueError):C.validar(t)
    def test_cal_not_on_train(self):
        t=fixture();t["series"]["split"]="train";t["calibration"]=calibration()
        with self.assertRaises(ValueError):C.validar(t)
    def test_malformed_cal(self):
        t=fixture();t["calibration"]=calibration();t["calibration"]["groups"][0]=[]
        with self.assertRaises(ValueError):C.validar(t)
    def test_incompatible_units(self):
        t=fixture();t["series"]["unit_x"]="s";r=C.avaliar(t);self.assertIsNone(r["geometry"]["curvature"]);self.assertIsNotNone(r["geometry"]["curvature_normalized"])
    def test_duplicate_and_nan(self):
        for val in (0.,float("nan"),float("inf")):
            t=fixture();t["series"]["samples"][1]["x"]=val
            with self.assertRaises(ValueError):C.validar(t)
    def test_no_code(self):
        t=fixture();t["expressao"]="foo()"
        with self.assertRaises(ValueError):C.validar(t)
    def test_ood(self):
        t=fixture();t["future"][0]["x"]=10;t["calibration"]=calibration();self.assertFalse(C.avaliar(t)["forecast"][0]["models"]["candidate"]["accepted"])
    def test_missing(self):
        t=fixture()
        for r in t["series"]["samples"][5:]:r["y"]=None
        self.assertEqual(C.avaliar(t)["state"],"abstencao")
    def test_quantile(self):
        self.assertIsNone(C.quant90(list(range(8))));self.assertEqual(C.quant90(list(range(9))),8)
    def test_circle_and_reversal(self):
        t=np.linspace(0,2*np.pi,81);x=2*np.cos(t);y=2*np.sin(t);k=np.array(C.parametric_curvature(t,x,y));kr=np.array(C.parametric_curvature(t,x,-y));self.assertLess(np.max(np.abs(k[4:-4]-.5)),.015);self.assertLess(np.max(abs(k+kr)),1e-10)
    def test_stationary(self):
        t=np.arange(20,dtype=float);self.assertTrue(all(k is None for k in C.parametric_curvature(t,np.ones(20),np.ones(20))))
    def test_constant(self):
        t=fixture()
        for r in t["series"]["samples"]:r["y"]=7
        res=C.avaliar(t);self.assertLess(max(abs(x) for x in res["geometry"]["curvature"]),1e-8)
if __name__=="__main__":unittest.main(verbosity=2)
