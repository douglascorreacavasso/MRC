import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"MCR_V6"))

class Midia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import mcr6_extratores
            cls.ex=mcr6_extratores
        except ImportError as exc:
            raise unittest.SkipTest(str(exc))
    def test_audio_curto(self):
        with self.assertRaises(ValueError): self.ex.extrair_audio((np.zeros(1),8000))
    def test_audio_estereo(self):
        x,nomes,meta=self.ex.extrair_audio((np.zeros((320,2)),8000))
        self.assertEqual(x.shape,(1,len(nomes)))
    def test_video_vazio(self):
        with self.assertRaises(ValueError): self.ex.extrair_video([])
    def test_video_limite(self):
        x,n,meta=self.ex.extrair_video([np.zeros((4,4,4))]*4,max_frames=2)
        self.assertEqual(x.shape,(2,len(n)))
    def test_imagem_invalida(self):
        try: import cv2
        except ImportError: self.skipTest("OpenCV ausente")
        with self.assertRaises(ValueError): self.ex.extrair_imagem(np.zeros((1,1)))

if __name__=="__main__": unittest.main()
