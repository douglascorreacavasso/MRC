import candidate as C, json,random,math,statistics,time,sqlite3,contextlib,subprocess,sys,uuid
from pathlib import Path
ROOT=C.ROOT;profile=ROOT/'profiles'/'r3-qa';base=ROOT/'profiles'/'r3-baseline'/'native-job-store'
if profile.exists():raise RuntimeError('preserve previous R3')
A=C.Candidate(profile)
checks={}
def gate(k,fn):
 try:checks[k]={'pass':bool(fn())}
 except Exception as e:checks[k]={'pass':False,'error':f'{type(e).__name__}:{e}'}
 return checks[k]['pass']
def rejects(fn):
 try:fn();return False
 except (ValueError,KeyError,TypeError):return True
def case(i,compose=False):
 rng=random.Random(61000 if compose else 60000+i)
 split='holdout' if compose or i%12>=8 else 'train'
 if i<12 and not compose:
  spec={'operacao':'frequencia','valores':[rng.uniform(-2,2) for _ in range(70+i)],'limiar':(i%5-2)/4}
  f=split+'-r3-threshold'
 else:
  y=[]
  for j in range(180+(i%4)*10):
   p=(.95 if y[-2] else .05) if len(y)>=2 else .5
   if compose and j%31==0:p=.5
   y.append(int(rng.random()<p))
  spec={'operacao':'padrao_condicional','serie':y,'corte':len(y)//2,'janela':80,'ordem':2,'regularizacao':1+i%3}
  f=split+'-r3-composed' if compose else split+'-r3-conditional'
 return {'source':C.DOMAIN,'split':split,'family':f,'spec':spec}
cases=[case(i) for i in range(24)]
assert len({C.digest(c['spec']) for c in cases})==24
base_rows=[]
def native_call(c,doc):
 C.native.HOME=base;st=time.perf_counter_ns()
 job=C.native.submit('synthetic-mrc-r3-baseline',doc);C.native.process_core(job);s=C.native.status(job)
 with contextlib.closing(sqlite3.connect(C.native.job_path(job)/'job.sqlite')) as n:r=json.loads(n.execute('SELECT result FROM tasks WHERE id=1').fetchone()[0])
 return {'job':job,'result':r,'complete':s['state']=='concluido','ms':(time.perf_counter_ns()-st)/1e6}
for i,c in enumerate(cases):
 doc={'calculos':[c['spec']],'recursos':'cpu','benchmark_nonce':'r3-native-'+str(i)}
 base_rows.append({'doc':doc,'cold':native_call(c,doc)})
cold=[A.run_cached(c) for c in cases]
gate('cold_native_24_exact',lambda:all(r['approved'] and r['new_native_computation'] and not r['reused'] and C.same(r['native'],b['cold']['result']) for r,b in zip(cold,base_rows)))
gate('cold_native_fresh_unique',lambda:len({r['nativeJob'] for r in cold})==24)
gate('four_factories_native_trace',lambda:all(r['recipe']['conforme'] and r['stages']==['recipe_conformity','rule_gate','metacognition_validate/assertion_or_reflect'] and r['meta_structural_only'] and r['pulse']['semantic_match'] for r in cold))
gate('holdouts_no_graph',lambda:A.counts()['graph_proof']==sum(r['label']=='verified_positive' for r in cold))
gate('semantic_graph_weighted_retrieval',lambda:A.retrieve(cases[16])['selected'] is not None and len({round(x[0],9) for x in A.db.execute("SELECT weight FROM node WHERE kind='proof'")})>1)
before=A.counts();warm=[];baseline=[]
# Alternate priority per pair to reduce fixed order artifacts; both same completed native task.
for i,c in enumerate(cases):
 if i%2:
  w=A.run_cached(c,request_id='warm-'+str(i));b=native_call(c,base_rows[i]['doc'])
 else:
  b=native_call(c,base_rows[i]['doc']);w=A.run_cached(c,request_id='warm-'+str(i))
 warm.append(w);baseline.append(b)
gate('native_own_repeat_same_receipts',lambda:all(r['complete'] and r['job']==b['cold']['job'] and C.same(r['result'],b['cold']['result']) for r,b in zip(baseline,base_rows)))
gate('exact_reuse_no_new_native',lambda:all(r['approved'] and r['reused'] and not r['new_native_computation'] and r['nativeJob']==b['nativeJob'] and r['resultDigest']==b['resultDigest'] and C.same(r['native'],b['native']) for r,b in zip(warm,cold)) and A.counts()['run']==before['run'])
gate('reuse_no_duplicate_graph_weight',lambda:all(A.counts()[k]==before[k] for k in ('graph_proof','node','edge','run','audit','mmc30_afirmacoes')) and A.counts()['reuse_audit']==before['reuse_audit']+24)
gate('all_native_vs_reuse_parity',lambda:all(C.same(r['native'],b['result']) for r,b in zip(warm,baseline)))
# R3 scope and receipt corruption tests; real native fallback only on valid source/scope.
before=A.counts();gate('unsupported_goal_no_write',lambda:rejects(lambda:A.run_cached(cases[0],goal='unknown')) and A.counts()==before)
gate('unknown_fact_no_write',lambda:C.rules_gate('reuse',{'source':None,'valid':True})=='adiado' and A.counts()==before)
gate('negative_scope_no_write',lambda:rejects(lambda:A.run_cached({**cases[0],'source':'external'})) and A.counts()==before)
nan={**cases[0],'spec':{'operacao':'frequencia','valores':[1,0],'limiar':float('nan')}}
gate('negative_invalid_nan_no_write',lambda:rejects(lambda:A.run_cached(nan)) and A.counts()==before)
gate('reuse_id_context_mismatch_rejected',lambda:rejects(lambda:A.run_cached(cases[1],request_id='warm-0')) and A.counts()==before)
# existing reuse request id replay must not add reuse audit or new native run.
r=A.run_cached(cases[0],request_id='warm-0');gate('reuse_request_idempotent',lambda:r['reused'] and r['nativeJob']==warm[0]['nativeJob'] and A.counts()==before)
# new exact scope key: same input but new declared family, native fallback mandatory.
scope={**cases[0],'family':'train-r3-threshold-other-context'};r=A.run_cached(scope)
gate('changed_context_fresh_native',lambda:not r['reused'] and r['new_native_computation'] and r['nativeJob']!=cold[0]['nativeJob'] and A.counts()['run']==before['run']+1)
# stale index digest; new native receipt and graph proof dedup.
before=A.counts();key=A.reuse_key(cases[2],'statistical_audit');old=A.db.execute('SELECT digest FROM reuse_index WHERE key=?',(key,)).fetchone()[0]
with A.db:A.db.execute('UPDATE reuse_index SET digest=? WHERE key=?',('0'*64,key))
r=A.run_cached(cases[2]);gate('stale_index_native_fallback',lambda:not r['reused'] and r['new_native_computation'] and r['invalidated'] and r['nativeJob']!=cold[2]['nativeJob'] and A.counts()['reuse_invalidated']==before['reuse_invalidated']+1 and A.counts()['graph_proof']==before['graph_proof'])
# Persisted original native result tamper: force mismatch then fresh genuine native; restore original artificial receipt.
before=A.counts();C.native.HOME=profile/'native-job-store';p=C.native.job_path(cold[3]['nativeJob'])/'job.sqlite'
with contextlib.closing(sqlite3.connect(p)) as db:
 old=db.execute('SELECT result FROM tasks WHERE id=1').fetchone()[0]
 v=json.loads(old);v['favoraveis']+=1
 with db:db.execute('UPDATE tasks SET result=? WHERE id=1',(C.canonical(v),))
try:
 r=A.run_cached(cases[3]);gate('corrupt_receipt_native_fallback',lambda:not r['reused'] and r['new_native_computation'] and r['invalidated'] and r['nativeJob']!=cold[3]['nativeJob'] and C.same(r['native'],cold[3]['native']) and A.counts()['reuse_invalidated']==before['reuse_invalidated']+1 and A.counts()['graph_proof']==before['graph_proof'])
finally:
 with contextlib.closing(sqlite3.connect(p)) as db:
  with db:db.execute('UPDATE tasks SET result=? WHERE id=1',(old,))
# Source change should fail entirely, not call native fallback. Restore exact pin afterward.
file=ROOT/'native'/'motor_condicional.py';raw=file.read_bytes();before=A.counts()
try:
 file.write_bytes(raw+b'\n# isolated integrity test\n')
 gate('source_pin_change_fail_closed',lambda:rejects(lambda:A.run_cached(cases[0])) and A.counts()==before)
finally:file.write_bytes(raw)
gate('source_restore_full_hash',lambda:file.read_bytes()==raw and C.verify_pins()=='full_verified')
# Reopen independent process, durable native receipt reuse after restart, no extra graph/native.
before=A.counts();A.close()
cmd=[sys.executable,'-B','-c','import candidate as C,json,sys; a=C.Candidate(sys.argv[1]);r=a.run_cached(json.loads(sys.argv[2]),request_id="after-restart");print(json.dumps({"reused":r["reused"],"new_native_computation":r["new_native_computation"],"nativeJob":r["nativeJob"],"counts":a.counts()}));a.close()',str(profile),C.canonical(cases[0])]
remote=json.loads(subprocess.run(cmd,check=True,capture_output=True,text=True,cwd=ROOT).stdout);A=C.Candidate(profile)
gate('restart_reuse_no_recalc',lambda:remote['reused'] and not remote['new_native_computation'] and remote['nativeJob']==cold[0]['nativeJob'] and A.counts()['run']==before['run'] and A.counts()['graph_proof']==before['graph_proof'] and A.counts()['reuse_audit']==before['reuse_audit']+1)
# Carry R2 composition/actual source typed gates, one new holdout case.
before=A.counts();co=A.compose(case(24,True),'compare_conditioned_event_rate')
gate('native_two_step_composition',lambda:co['approved'] and co['recipe']['conforme'] and len(set(co['native_receipts']))==2 and co['prior_proofs'][0]!=co['prior_proofs'][1] and A.counts()['run']==before['run']+2 and A.counts()['graph_proof']==before['graph_proof'])
gate('composition_unsupported_goal_rejected',lambda:rejects(lambda:A.compose(case(24,True),'unknown')))
gate('no_neural_training_or_weight_writes',lambda:not list(profile.rglob('aprendizado.sqlite')))
def stats(v):
 q=sorted(v);return {'n':len(v),'p50_ms':statistics.median(v),'p95_ms':q[math.ceil(.95*len(q))-1]}
def bm(lo,hi):
 nc=stats([b['cold']['ms'] for b in base_rows[lo:hi]]);nr=stats([b['ms'] for b in baseline[lo:hi]]);cc=stats([r['timing_ms'] for r in cold[lo:hi]]);w=stats([r['timing_ms'] for r in warm[lo:hi]])
 return {'native_cold':nc,'native_own_repeat':nr,'candidate_cold':cc,'candidate_exact_reuse':w,'reuse_p50_gain_percent_vs_native_repeat':(1-w['p50_ms']/nr['p50_ms'])*100,'reuse_p95_gain_percent_vs_native_repeat':(1-w['p95_ms']/nr['p95_ms'])*100}
benchmark={'all':bm(0,24),'threshold':bm(0,12),'conditional':bm(12,24)}
gate('performance_vs_strong_native_repeat',lambda:benchmark['all']['reuse_p50_gain_percent_vs_native_repeat']>=10 and benchmark['all']['reuse_p95_gain_percent_vs_native_repeat']>=0 and all(benchmark[k]['reuse_p50_gain_percent_vs_native_repeat']>=0 for k in ('threshold','conditional')))
proof={'schema':C.ADAPTER,'source_ref':C.PIN['source_ref'],'factory_revision':C.REV,'adapter_code_sha':C.ADAPTER_CODE_SHA,'checks':checks,'benchmark':benchmark,'original_cases':24,'warm_reused':sum(r['reused'] for r in warm),'native_new_warm':sum(r['new_native_computation'] for r in warm),'graph':A.counts(),'compose':co,'neural':{'trained':False,'v1_quality':'rejected R1','v2_quality':'rejected R2','runtime':'consultive only / no weight activation'},'approved':all(x['pass'] for x in checks.values()),'promoted':False,'scope':'synthetic generic series only; no stable data or GUI/EXE'}
graph={'nodes':[dict(x) for x in A.db.execute('SELECT * FROM node ORDER BY id')],'edges':[dict(x) for x in A.db.execute('SELECT * FROM edge ORDER BY src,dst')],'proofs':[dict(x) for x in A.db.execute('SELECT * FROM graph_proof ORDER BY id')]}
reuses=[dict(x) for x in A.db.execute('SELECT * FROM reuse_audit ORDER BY id')]
invalidations=[dict(x) for x in A.db.execute('SELECT * FROM reuse_invalidated ORDER BY id')]
A.close()
for name,obj in [('proof.json',proof),('graph.json',graph),('reuse-evidence.json',{'reuse':reuses,'invalidated':invalidations}),('case-receipts.json',[{'case':c,'cold':r,'warm':w} for c,r,w in zip(cases,cold,warm)])]:
 with (ROOT/name).open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
print(json.dumps(proof,indent=2,ensure_ascii=False))
