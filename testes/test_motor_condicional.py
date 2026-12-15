import unittest, random
from ferramentas import motor_condicional as m
class Motor(unittest.TestCase):
    def task(self,y): return dict(operacao='padrao_condicional',serie=y,corte=len(y)//2,janela=30,ordem=2,regularizacao=3)
    def test_alternancia(self):
        x=m.avaliar(self.task([0,1]*100)); self.assertGreater(x['teste']['ganho_brier'],0); self.assertEqual(x['veredito'],'candidato_exploratorio')
    def test_sem_vazamento(self):
        t=self.task([0,1]*100); u={**t,'serie':t['serie'][:120]+[1]*80}; self.assertEqual(list(m.previsoes(t))[:121],list(m.previsoes(u))[:121])
    def test_referencia_ingenua(self):
        r=random.Random(42); y=[r.randrange(2) for _ in range(200)]; t=self.task(y)
        for i,(p,b,n) in enumerate(m.previsoes(t)):
            lo=max(0,i-t['janela']); ctx=y[max(0,i-2):i]; hist=[y[j] for j in range(max(2,lo),i) if y[j-2:j]==ctx] if i>=2 else []
            base=(sum(y[lo:i])+1)/(i-lo+2); self.assertAlmostEqual(b,base); self.assertEqual(n,len(hist)); self.assertAlmostEqual(p,(sum(hist)+3*base)/(len(hist)+3))
    def test_constante(self):
        x=m.avaliar(self.task([0]*100)); self.assertEqual(x['teste']['n'],50)
    def test_invalido(self):
        t=self.task([0,1]*40); t['ordem']=9
        with self.assertRaises(ValueError): m.avaliar(t)
if __name__=='__main__': unittest.main()
