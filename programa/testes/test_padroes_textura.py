import unittest
import numpy as np
from programa.ferramentas.padroes_textura import patterns
class Patterns(unittest.TestCase):
    def test_period(self):
        y,x=np.indices((256,256));g=(128+70*np.sin(2*np.pi*x/16)).astype(np.uint8)
        p=patterns(np.repeat(g[:,:,None],3,axis=2))
        self.assertLessEqual(abs(p['horizontal']['period_px']-16),1)
        self.assertGreater(p['horizontal']['confidence'],.5)
