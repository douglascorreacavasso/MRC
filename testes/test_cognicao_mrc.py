"""Native end-to-end four factories, receipts, typed memory and neural training. Synthetic only."""
import os,sys,tempfile,time,copy,json,pathlib,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'programa'/'ferramentas'))
with tempfile.TemporaryDirectory(prefix='mrc-cognition-test-') as p:
 os.environ['LOCALAPPDATA']=p
 import calculos_json as e, receitas_rastreio as rr,cognicao_mrc as c
 e.HOME=Path(p)/'calculos';pid=e.projetos.create(e,{'name':'Cognitive QA','types':[next(iter(e.projetos.TYPES))]});base=rr.root(e,pid)
 def recipe(id,stages):
  return {'id':id,'project':pid,'name':id,'description':'Synthetic operational benchmark','config':{},'stages':[{'id':'s'+str(j),'title':'Stage '+str(j),'description':'Synthetic stage','operator':'calculo_declarativo','calculations':{'a':ts}} for j,ts in enumerate(stages)],'combinations':[{'id':'a','title':'A','description':'QA'}]}
 def run(r):
  x=rr.save(e,pid,r);start=time.perf_counter()
  a=rr.start(e,pid,x['id'],['a'])
  for _ in range(2000):
   a=rr.status(e,pid,a['id'])
   if a['state'] in ('complete','failed','complete_with_skips'):return a,(time.perf_counter()-start)*1000
   time.sleep(.02)
  raise TimeoutError(a)
 def bin(n,k,p=.3,name='synthetic'):return dict(operacao='binomial',n=n,minimo=k,p=p,nome=name)
 a,ta=run(recipe('first',[[bin(800,300),{'operacao':'frequencia','valores':[0,1,1,2],'limiar':1}]]));assert a['state']=='complete',a.get('error')
 z=c.summary(base);assert len(z['memory'])==2 and not z['issues'],z['issues']
 assert {x['level'] for x in z['pulses']}==set(range(1,11)),z['pulses']
 assert all(x['passed']>0 for x in z['factories'].values())
 b,tb=run(recipe('similar',[[bin(810,301),bin(800,300,name='same params new label')]]));assert b['state']=='complete',b.get('error')
 audit=b['receipts'][0]['cognitive'];assert audit['checks'][0]['route']=='typed_instantiation'
 assert audit['checks'][1]['route']=='exact_signature' and audit['checks'][1]['kind'].startswith('reused')
 assert c.summary(base)['routes']['typed_instantiations']>=1
 assert c.summary(base)['routes']['exact_reuses']==1
 # Recover a persisted receipt after a simulated interruption between receipt and run checkpoint.
 proof_id=b['receipts'][0]['receipt_sha256'];bstate=copy.deepcopy(b);bstate.update(state='paused',completed_stages=0,processed_stages=0,receipts=[],pause_requested=False)
 rr.atomic(rr.run_path(e,pid,b['id']),bstate);original=rr.stage_declarative
 def forbidden(*a,**kw):raise AssertionError('native operator repeated during recovery')
 rr.stage_declarative=forbidden
 rr.resume(e,pid,b['id'])
 for _ in range(300):
  recovered=rr.status(e,pid,b['id'])
  if recovered['state'] in ('complete','failed','complete_with_skips'):break
  time.sleep(.02)
 rr.stage_declarative=original
 assert recovered['state']=='complete' and recovered['receipts'][0]['receipt_sha256']==proof_id,recovered.get('error')
 assert c.summary(base)['routes']['exact_reuses']==1

 # Failure: tamper with native output on a unique cheap operation; oracle must block it.
 exact=e.exact
 def wrong(t):
  val=exact(t)
  if t['operacao']=='binomial':val['probabilidade_teorica']=.123456789
  return val
 e.exact=wrong
 bad,tbad=run(recipe('negative',[[bin(80,10)]]))
 e.exact=exact
 assert bad['state']=='failed' and bad['completed_stages']==0,bad
 assert not bad['receipts'][0]['cognitive']['approved']
 zn=c.summary(base);assert len(zn['memory'])==3 and zn['routes']['blocked']>=1
 # Genuine measured synthetic task computations; no real data and no training on holdout.
 stages=[]
 for j in range(9):
  ts=[]
  for i in range(32):
   n=100+j*71+i; k=1+(17*i+11*j)%(n-1)
   ts.append(bin(n,k,(i%9+1)/10))
  stages.append(ts)
 d,td=run(recipe('native-training',stages));assert d['state']=='complete',d
 assert d['completed_stages']==9 and sum(len(x['cognitive']['checks']) for x in d['receipts'])==288
 s=c.summary(base);assert s['neural']['training']>100 and s['neural']['evaluation']>0
 assert not s['neural']['promoted'] and not s['issues'],s['issues']
 old=c.summary(base);again=c.reconcile(e,base);new=c.summary(base);assert again['imported']==0 and old==new
 assert all(len(m['xyz'])==3 and 0<m['weight']<1 for m in s['memory'])
 # Reject changed plan digest. Negative doesn't create learning.
 plan=rr.read(rr.run_path(e,pid,d['id']).parent/'cognitive-plan.json');plan['order'].reverse()
 try:c.stage_routes(base,d,d['recipe_snapshot']['stages'][0],plan)
 except ValueError:pass
 else:raise AssertionError('altered plan accepted')
 result={'checks':20,'native_tasks':288,'memory':len(s['memory']),'routes':s['routes'],'factories':s['factories'],'neural_training':s['neural']['training'],'neural_evaluation':s['neural']['evaluation'],'promoted':s['neural']['promoted'],'models':s['neural']['models'],'elapsed_ms':{'first':ta,'similar':tb,'288_native_tasks':td},'negative_rejected':True,'reconcile_idempotent':True,'crash_recovery_no_native_repeat':True,'scope':'synthetic'}
 print(json.dumps(result,ensure_ascii=False))
