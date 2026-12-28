"""Portable synthetic regression for continuous CAIN campaign, no production data."""
import os,sys,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ContinuousRegression(unittest.TestCase):
 def test_two_cycles_stop_failure_and_missing_data(self):
  with tempfile.TemporaryDirectory(prefix='mrc-continuous-qa-') as tmp:
   env=dict(os.environ,LOCALAPPDATA=tmp,MRC_PROGRAM_ROOT=str(ROOT/'programa'),MRC_DISABLE_AUTOMATIC='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONPATH=str(ROOT/'programa/ferramentas')+os.pathsep+str(ROOT/'programa/motores'))
   script=r'''
import math,time,json
import calculos_json as e,projetos_locais as p,explorar_cain as x,explorar_continuo as c
# Fixture-only portable environmental guard. Windows integrated QA uses actual resource guard.
x.resources=lambda:(16,0)
a=p.create(e,{'name':'no source','types':['valores'],'objective':'mudanças temporais'})
assert not c.visible(e,a)['can_start']
try:c.start(e,a,2);raise AssertionError('missing data accepted')
except ValueError:pass
b=p.create(e,{'name':'synthetic fixture','types':['valores'],'objective':'mudanças temporais'});f=e.HOME/'fixture.csv';f.write_text('tempo,a,b,c\n'+'\n'.join(f'{i},{math.sin(i/11)+i/300},{math.cos(i/7)},{math.sin(i/5)}' for i in range(320))+'\n',encoding='utf8');p.add_source(e,b,'fixture.csv',f);x.CACHE.clear();assert not c.visible(e,b)['can_start'];job=p.prepare(e,b);e.marcar_aberto();e.process(job);assert e.status(job)['state']=='concluido';x.CACHE.clear();assert c.visible(e,b)['can_start']
def wait(states,seconds=60):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  s=c.visible(e,b);j=s['campaign']
  if j and j['state'] in states and not c.running_thread(c.folder(e,b)):return s
  time.sleep(.1)
 raise AssertionError(s)
real_start=x.start;guard_race={'seen':False}
def transient_start(*args,**kwargs):
 if not guard_race['seen']:guard_race['seen']=True;raise ValueError('Recursos insuficientes; nenhum cálculo iniciado')
 return real_start(*args,**kwargs)
x.start=transient_start;c.start(e,b,2);s=wait({'complete','needs_attention','exhausted','interrupted'});x.start=real_start;assert guard_race['seen'];assert s['campaign']['state']=='complete',s;assert s['campaign']['attempted_cycles']==2 and s['campaign']['native_calls']==3200 and s['campaign']['completed_cycles']==2
led=x.read(x.lane(e,b)/'ledger.json');assert len({i['key'] for i in led['entries']})==10 and len(led['entries'])==10;assert not s['campaign']['no_promotion'] is False and x.read(x.lane(e,b)/'memory.json')['accepted']
# Pause/cancel while worker operates, then inspect partial progress and preserved files.
orig=x.M.stat
import time as _time
def slow(a,m,s,reference=None):_time.sleep(.002);return orig(a,m,s,reference)
x.M.stat=slow;c.start(e,b,3)
for _ in range(100):
 ss=c.visible(e,b);jj=ss['lane']['job']
 if jj and jj.get('campaign_id')==ss['campaign']['id'] and jj['native_calls']>0:break
 _time.sleep(.05)
c.pause(e,b);paused=wait({'paused'});calls=paused['lane']['job']['native_calls'];assert paused['can_resume'] and calls>=1;stored=c.load(c.folder(e,b));stored['state']='running';c.save(c.folder(e,b),stored);assert c.state(e,b)['state']=='interrupted' and not c.running_thread(c.folder(e,b));c.resume(e,b);_time.sleep(.3);c.stop(e,b);stopped=wait({'stopped'});assert stopped['campaign']['state']=='stopped' and stopped['campaign']['attempted_cycles']==1 and stopped['lane']['job']['state']=='cancelled' and stopped['lane']['job']['percent']<100 and stopped['lane']['job']['cancelled_count']>0 and stopped['campaign']['native_calls']>=calls;x.M.stat=orig
# Fault injection only in QA: complete other real candidates, stop automatically before a second cycle.
flag={'done':False}
def fail(a,m,s,reference=None):
 if not flag['done']:flag['done']=True;raise ValueError('QA deliberate operator failure')
 return orig(a,m,s,reference)
x.M.stat=fail;c.start(e,b,3);bad=wait({'needs_attention','complete','exhausted'});x.M.stat=orig;assert bad['campaign']['state']=='needs_attention' and bad['campaign']['attempted_cycles']==1 and bad['lane']['job']['skipped_or_error']>=1;_time.sleep(.2);assert c.visible(e,b)['campaign']['attempted_cycles']==1;c.stop(e,b);wait({'stopped'});assert not (x.lane(e,a)/'memory.json').exists();print('Continuous synthetic: two real cycles, pause/resume/cancel checkpoint, fault stops, no data disabled')
'''
   result=subprocess.run([sys.executable,'-B','-c',script],env=env,capture_output=True,text=True,timeout=150);self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr)
if __name__=='__main__':unittest.main()
