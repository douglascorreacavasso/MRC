"""CI regression: real MRC preprocessing and CAIN lane on explicitly synthetic local sources."""
from pathlib import Path
import os,sys,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class ExploreRegression(unittest.TestCase):
 def test_real_ca_in_lane_synthetic_only(self):
  with tempfile.TemporaryDirectory(prefix='mrc-explore-regression-') as tmp:
   env=dict(os.environ,LOCALAPPDATA=tmp,MRC_PROGRAM_ROOT=str(ROOT/'programa'),MRC_DISABLE_AUTOMATIC='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONPATH=str(ROOT/'programa/ferramentas')+os.pathsep+str(ROOT/'programa/motores'))
   # Runner capacity is not a product resource assertion; the manual Windows QA exercises real guard.
   script=r'''
import math,time,json,hashlib
from pathlib import Path
import calculos_json as e,projetos_locais as p,explorar_cain as x
x.resources=lambda:(16.0,0.0)
a=p.create(e,{'name':'CI empty','types':['valores'],'objective':'mudanças temporais'})
assert not x.status(e,a)['enabled']
b=p.create(e,{'name':'CI synthetic','types':['valores'],'objective':'correlação entre medidas'})
f=e.HOME/'fixture.csv';f.write_text('tempo,a,b,c\n'+'\n'.join(f'{i},{math.sin(i/11)+i/300},{math.cos(i/7)},{math.sin(i/5)}' for i in range(320))+'\n',encoding='utf8');p.add_source(e,b,'fixture.csv',f);x.CACHE.clear();assert not x.status(e,b)['enabled']
job=p.prepare(e,b);e.marcar_aberto();e.process(job);assert e.status(job)['state']=='concluido';x.CACHE.clear();assert x.status(e,b)['enabled']
def finish():
 for _ in range(300):
  st=x.status(e,b)
  if st['job'] and st['job']['state']=='complete' and st['enabled']:return st['job']
  if st['job'] and st['job']['state']=='interrupted':raise RuntimeError(st)
  time.sleep(.1)
 raise RuntimeError('exploration did not finish')
r1=x.start(e,b);assert r1['scope']['objective']=='association';one=finish();assert one['native_calls']>0 and one['completed']>=4
folder=x.lane(e,b);led=x.read(folder/'ledger.json');old={i['key'] for i in led['entries']};assert x.read(folder/'memory.json')['accepted']
r2=x.start(e,b);two=finish();assert two['round']==2 and not set(i['key'] for i in x.read(folder/'ledger.json')['entries'] if i['round']==2)&old
assert not x.status(e,a)['enabled'] and not (x.lane(e,a)/'memory.json').exists() and not two['promoted']
print('CAIN association lane regression: 2 distinct rounds, verified native preprocess, no-data refusal, project isolation')
'''
   result=subprocess.run([sys.executable,'-B','-c',script],env=env,capture_output=True,text=True,timeout=120)
   self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr)
if __name__=='__main__':unittest.main()
