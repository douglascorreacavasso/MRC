import io
import tempfile
import unittest
import wave
from pathlib import Path
import numpy as np
from ferramentas import calculos_json as e, projetos_locais as p, midia_local as m
class Media(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=e.HOME;e.HOME=Path(self.tmp.name)
    def tearDown(self):
        e.HOME=self.old;self.tmp.cleanup()
    def wav(self):
        buf=io.BytesIO();rate=8000;t=np.arange(rate)/rate
        signal=(.5*32767*np.sin(2*np.pi*440*t)).astype("<i2")
        with wave.open(buf,"wb") as w:
            w.setparams((1,2,rate,0,"NONE","not compressed"));w.writeframes(signal.tobytes())
        return buf.getvalue()
    def test_wav_project(self):
        raw=self.wav();a=m.audio(raw)
        self.assertAlmostEqual(a["medidas"][0]["pico_hz"],440,places=1)
        self.assertAlmostEqual(a["medidas"][0]["rms"],.5/np.sqrt(2),places=3)
        pid=p.create(e,{"name":"Som","types":["audios"]});f=e.HOME/"tone.wav";f.write_bytes(raw)
        p.add_source(e,pid,"tone.wav",f);j=p.prepare(e,pid);e.process(j)
        self.assertEqual(e.status(j)["finished"],1)
        result=next(n["resultado"] for n in p.evidence(e,pid)["nos"] if n["tipo"]=="evidencia")
        self.assertIn("audio",result["resultados"])
        self.assertTrue(any(h["id"].startswith("evidencia:") for h in e.autoquest.report(e,pid)["propostas"]))
    def test_video(self):
        import cv2
        f=e.HOME/"test.avi";w=cv2.VideoWriter(str(f),cv2.VideoWriter_fourcc(*"MJPG"),8,(64,48))
        self.assertTrue(w.isOpened())
        try:
            for i in range(16):w.write(np.full((48,64,3),0 if i<8 else 255,dtype=np.uint8))
        finally:w.release()
        v=m.video(f);self.assertEqual(v["quadros_amostrados"],8)
        self.assertGreater(max(x["mudanca_visual"] or 0 for x in v["medidas"]),.95)
        self.assertEqual(v["medidas"][0]["t_s"],0)
    def test_explicit_alignment(self):
        a={"analisados_s":20,"medidas":[{"canal":1,"energia_janelas":[{"t_s":i/2,"rms":i/40} for i in range(40)]}]}
        v={"medidas":[{"t_s":i/2+1,"mudanca_visual":i/40} for i in range(40)]}
        r=m.cross_audio_video(a,v,1)["canais"][0]
        self.assertEqual(r["janelas_pareadas"],40)
        self.assertAlmostEqual(r["primeira_metade"]["r"],1)
        self.assertAlmostEqual(r["segunda_metade"]["r"],1)
        self.assertEqual(m.cross_audio_video(a,v,-30)["canais"][0]["janelas_pareadas"],0)
        with self.assertRaises(ValueError):m.cross_audio_video(a,v,31)
    def test_auto_alignment(self):
        rng=np.random.default_rng(83);values=rng.uniform(.05,.9,60)
        a={"analisados_s":30,"medidas":[{"canal":1,"energia_janelas":[{"t_s":i/2,"rms":float(x)} for i,x in enumerate(values)]}]}
        v={"medidas":[{"t_s":i/2,"mudanca_visual":float(values[i-2]) if i>=2 else 0.} for i in range(60)]}
        result=m.estimate_offset(a,v)["canais"][0]
        self.assertEqual(result["estado"],"candidato_replicado")
        self.assertEqual(result["offset_candidato_s"],1)
        self.assertAlmostEqual(result["r_teste"],1)
        v["medidas"]=[{"t_s":i/2,"mudanca_visual":.2} for i in range(60)]
        self.assertEqual(m.estimate_offset(a,v)["canais"][0]["estado"],"inconclusivo")
    def test_dominant_motion_100_translations(self):
        import cv2
        rng=np.random.default_rng(123);im=np.zeros((90,160),np.uint8)
        for x,y in rng.integers([8,8],[152,82],size=(100,2)):
            cv2.rectangle(im,(int(x)-2,int(y)-2),(int(x)+2,int(y)+2),int(rng.integers(80,255)),-1)
        rng=np.random.default_rng(8)
        for _ in range(100):
            dx,dy=rng.integers(-5,6,2)
            shifted=cv2.warpAffine(im,np.float32([[1,0,dx],[0,1,dy]]),(160,90))
            r=m.motion_pair(im,shifted)
            self.assertEqual(r["estado"],"estimado")
            self.assertTrue(np.allclose(r["translacao_px"],[dx,dy],atol=.5))
            self.assertLess(r["residual_mediano_px"],.5)
    def test_motion_inconclusive(self):
        blank=np.zeros((90,160),np.uint8)
        self.assertEqual(m.motion_pair(blank,blank)["estado"],"inconclusivo")
        with self.assertRaises(ValueError):m.motion_pair(blank,np.zeros((50,50),np.uint8))
    def test_pcm24_signed_stereo(self):
        rate=8000;time=np.arange(rate)/rate
        left=np.rint(.5*8388607*np.sin(2*np.pi*440*time)).astype(np.int32)
        right=np.rint(.25*8388607*np.sin(2*np.pi*660*time)).astype(np.int32)
        flat=np.column_stack((left,right)).ravel()
        packed=np.column_stack((flat&255,(flat>>8)&255,(flat>>16)&255)).astype(np.uint8)
        buf=io.BytesIO()
        with wave.open(buf,"wb") as w:
            w.setparams((2,3,rate,0,"NONE","not compressed"));w.writeframes(packed.tobytes())
        a=m.audio(buf.getvalue())
        self.assertEqual(a["bits_pcm"],24)
        for i,freq,amp in [(0,440,.5),(1,660,.25)]:
            self.assertAlmostEqual(a["medidas"][i]["pico_hz"],freq,places=1)
            self.assertAlmostEqual(a["medidas"][i]["rms"],amp/np.sqrt(2),places=4)
    def test_persistent_points_and_loss(self):
        import cv2
        rng=np.random.default_rng(71);im=np.zeros((90,160),np.uint8)
        for x,y in rng.integers([12,12],[148,78],size=(100,2)):
            cv2.rectangle(im,(int(x)-2,int(y)-2),(int(x)+2,int(y)+2),int(rng.integers(80,255)),-1)
        tracker=m.PointTrajectories()
        frames=[cv2.warpAffine(im,np.float32([[1,0,i],[0,1,0]]),(160,90)) for i in range(6)]
        for i in range(1,len(frames)):
            self.assertEqual(tracker.step(frames[i-1],frames[i],(i-1)/4,i/4)["estado"],"estimado")
        before=tracker.summary()
        long=[x for x in before["trajetorias"] if len(x["pontos"])==6]
        self.assertGreater(len(long),10)
        self.assertAlmostEqual(float(np.median([x["comprimento_px"] for x in long])),5,delta=.5)
        previous_ids=set(tracker.active)
        blank=np.zeros_like(im)
        tracker.step(frames[-1],blank,1.25,1.5)
        self.assertEqual(tracker.active,{})
        tracker.step(blank,im,1.5,1.75)
        tracker.step(im,frames[1],1.75,2)
        self.assertFalse(previous_ids&set(tracker.active))
        self.assertGreater(tracker.summary()["interrupcoes"],0)
    def test_invalid_wav(self):
        with self.assertRaises((ValueError,EOFError,wave.Error)):m.audio(b"invalid")
if __name__=="__main__":unittest.main()
