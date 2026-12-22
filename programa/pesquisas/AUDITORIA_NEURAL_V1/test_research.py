import tempfile,unittest,numpy as np
from research import commit,rollback
from historical_math import design,simulate,score
class Tests(unittest.TestCase):
 def test_leakage(self):
  a=simulate(np.random.default_rng(3),100);b=a.copy();b[71:]=False
  assert np.array_equal(design(a)[0][:40],design(b)[0][:40])
 def test_rollback(self):
  w=(np.ones((4,5)),np.ones(5))
  with tempfile.TemporaryDirectory() as d:
   h=commit(d,'before',w);assert np.array_equal(rollback(d,h)[0],w[0])
   with self.assertRaises(ValueError):rollback(d,'0'*64)
 def test_uniform(self):
  x,y=design(simulate(np.random.default_rng(3),100))
  assert abs(score(x,y,(np.zeros((4,5)),np.zeros(5)))['nll_delta'])<1e-10
