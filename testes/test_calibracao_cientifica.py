import unittest,math
from ferramentas import calibracao_modelo as m
from ferramentas import calibracao_sintetica as s
from ferramentas import calibracao_auditoria as a

class ScientificCalibrationContractTest(unittest.TestCase):
 def test_baseline_supported_scipy(self):
  x=m.baseline("change_point",540,.15,.05,[2.3]);y=m.baseline("change_point",540,.15,.05,[2.3])
  self.assertTrue(0<x<1);self.assertAlmostEqual(x,y,places=10)
 def test_deterministic_initial_weights_only(self):
  self.assertEqual(m.weights_hash(m.init()),m.weights_hash(m.init()))
 def test_gate_rejects_worse_holdout(self):
  t={"final_loss":.1,"initial_loss":.2,"weights_before_sha256":"a","weights_after_sha256":"b"};b={"power_mae":.01,"power_rmse":.02,"false_positive_mae":.001,"coverage_mae":.003};c={**b,"power_mae":.011};mtr={"baseline":b,"candidate":c}
  self.assertFalse(m.gate(t,{"in_family_holdout":mtr,"unseen_family_holdout":mtr})["promoted"])
 def test_independent_seeds(self):
  self.assertNotEqual(s.seed("train","mean_normal",540,"evaluation"),s.seed("holdout","mean_normal",540,"evaluation"))
 def test_reject_invalid_external_document(self):
  with self.assertRaises(ValueError):a.verify(b"{}")

if __name__=="__main__":unittest.main()

