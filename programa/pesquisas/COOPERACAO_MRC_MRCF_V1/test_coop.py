import unittest
from coop_adapter import envelope_task, eligible, group_calibration, external_interval,hybrid
def task(split="holdout"):
    return {"series":{"id":"s","group":"g","unit_x":"m","unit_y":"m","precision":"alta","split":split,"samples":[{"x":i,"y":i} for i in range(60)]},"future":[{"h":1,"x":60},{"h":3,"x":62}]}
def macro(point):
    return {"state":"exploratorio","scale":10,"extreme_thresholds":[0,60],"forecast":[{"h":1,"models":{"candidate":{"diagnostic_point":point}}}],"geometry":{"curvature":[0.]}}
def micro(point=60):
    return {"status":"previsto","prediction":point,"lower":point-.1,"upper":point+.1,"radius":.1,"tolerance":.2,"calibration_n":20}
def cal():
    return {"groups":[f"train-{i}" for i in range(10)],"signed":[.01]*10,"max_abs":[.03]*10}
class Tests(unittest.TestCase):
    def test_envelope(self):
        t=task();r=envelope_task(t);self.assertIsNone(r["series"][0]["samples"][-1]["y"]);self.assertEqual(len(t["series"]["samples"]),60)
    def test_horizon(self):
        with self.assertRaises(ValueError):envelope_task(task(),3)
    def test_disagreement(self):
        self.assertEqual(eligible(task(),micro(),macro(60),macro(62))[1],"discordancia_macro_micro")
    def test_no_micro(self):
        self.assertFalse(eligible(task(),{"status":"abster"},macro(60),macro(60))[0])
    def test_units(self):
        t=task();t["series"]["unit_x"]="s";self.assertFalse(eligible(t,micro(),macro(60),macro(60))[0])
    def test_leakage(self):
        c=cal();c["groups"][0]="g";
        with self.assertRaises(ValueError):external_interval(60,10,[0,60],c,"g")
    def test_holdout_cal(self):
        with self.assertRaises(ValueError):group_calibration([{"task":task()}],"micro","alta")
    def test_hybrid(self):
        r=hybrid(task(),micro(),macro(60),macro(60),cal());self.assertTrue(r["accepted"]);self.assertEqual(r["point"],60)
    def test_insufficient(self):
        c={"groups":[],"signed":[],"max_abs":[]};self.assertFalse(hybrid(task(),micro(),macro(60),macro(60),c)["accepted"])
    def test_regime(self):
        m=macro(60);m["rolling_regime_flag"]=True;self.assertFalse(eligible(task(),micro(),macro(60),m)[0])
if __name__=="__main__":unittest.main(verbosity=2)
