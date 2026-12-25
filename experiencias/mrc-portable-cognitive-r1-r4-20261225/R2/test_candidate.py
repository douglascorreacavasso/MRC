from __future__ import annotations
import random,json,math,time,sqlite3,statistics,uuid,contextlib,subprocess,sys,hashlib
from pathlib import Path
import candidate as C
ROOT=C.ROOT
profile=ROOT/'profiles'/'r2-eval'
if profile.exists(): raise RuntimeError('R2 evidence already exists; no overwrite')
A=C.Candidate(profile)
def series(f,i,seed):
 r=random.Random(seed);n=120+i%5*12;y=[];latent=0.;hidden=0;count=0;renew=1
 for j in range(n):
  if f=='train-lag2-copy':p=.88 if len(y)>=2 and y[-2] else .12
  elif f=='train-lag3-invert':p=.1 if len(y)>=3 and y[-3] else .9
  elif f=='train-latent-hmm':
   if r.random()<.08+.02*(i%4):hidden=1-hidden
   p=.78 if hidden else .22
  elif f=='train-reset-counter':
   count=(count+1)%(3+i%5);p=.8 if count==0 else .2
   if r.random()<.08:count=0
  elif f=='train-threshold-ar':
   latent=.7*latent+r.gauss(0,1);p=.84 if latent>0 else .16
  elif f=='train-renewal':
   renew-=1
   if renew<=0:hidden=1-hidden;renew=max(1,int(r.weibullvariate(4+i%4,1.4)))
   p=.88 if hidden else .12
  elif f=='holdout-variable-order':
   k=2 if j%17<9 else 4;p=.83 if len(y)>=k and y[-k] else .17
  elif f=='holdout-delayed-reset':
   p=.82 if len(y)>=4 and not y[-4] else .18
   if j%13==0:p=.5
  elif f=='holdout-sinusoidal':p=.5+.37*math.sin(j/(2.7+i%6)+i)
  elif f=='holdout-latent-logistic':
   latent=max(-3,min(3,latent+r.gauss(0,.4)));p=1/(1+math.exp(-latent))
  elif f=='holdout-composed-latent':
   latent=.5*latent+r.gauss(0,1);p=1/(1+math.exp(-latent))
  else:raise ValueError(f)
  y.append(int(r.random()<p))
 return y
def conditional(f,i,seed,split):
 y=series(f,i,seed)
 return {'source':C.DOMAIN,'split':split,'family':f,'spec':{'operacao':'padrao_condicional','serie':y,'corte':len(y)//2,'janela':24+(i%5)*9,'ordem':1+i%4,'regularizacao':1+i%5}}
def threshold(i,split):
 r=random.Random(40000+i);v=[r.uniform(-3,3) for _ in range(60+i)]
 return {'source':C.DOMAIN,'split':split,'family':split+'-sensor-threshold-r2','spec':{'operacao':'frequencia','valores':v,'limiar':(i%7-3)/3}}
tr=[];te=[];freq=[];allrows=[]
for fi,f in enumerate(['train-lag2-copy','train-lag3-invert','train-latent-hmm','train-reset-counter','train-threshold-ar','train-renewal']):
 for i in range(20):tr.append(conditional(f,i,20000+fi*20+i,'train'))
for fi,f in enumerate(['holdout-variable-order','holdout-delayed-reset','holdout-sinusoidal','holdout-latent-logistic']):
 for i in range(12):te.append(conditional(f,i,30000+fi*12+i,'holdout'))
freq=[threshold(i,'train' if i<12 else 'holdout') for i in range(18)]
assert len({C.digest(c['spec']) for c in tr+te+freq})==186
checks={};records=[]
def gate(k,fn):
 try: ok=bool(fn());checks[k]={'pass':ok}
 except Exception as e:checks[k]={'pass':False,'error':type(e).__name__+':'+str(e)}
 return checks[k]['pass']
def run_many(cases):
 for case in cases:
  res=A.run(case);records.append((case,res))
 return all(res['approved'] for case,res in records)
if not gate('native_conditional_train',lambda:run_many(tr)):raise RuntimeError(checks)
train_records=records[:]
before_hold=A.counts()['graph_proof']
if not gate('native_conditional_holdout',lambda:run_many(te)):raise RuntimeError(checks)
test_records=records[len(tr):len(tr)+len(te)]
gate('holdout_graph_unchanged',lambda:A.counts()['graph_proof']==before_hold)
if not gate('native_threshold_train',lambda:run_many(freq[:12])):raise RuntimeError(checks)
before_hold=A.counts()['graph_proof']
if not gate('native_threshold_holdout',lambda:run_many(freq[12:])):raise RuntimeError(checks)
gate('holdout_threshold_graph_unchanged',lambda:A.counts()['graph_proof']==before_hold)
gate('all_valid_native_and_exact',lambda:len(records)==186 and all(r['approved'] and r['pulse']['semantic_match'] for c,r in records))
gate('all_receipts_unique',lambda:len({r['nativeJob'] for c,r in records})==186)
gate('counterevidence_separated',lambda:any(r['label']=='verified_counterevidence' for c,r in records) and A.counts()['graph_proof']==sum(r['label']=='verified_positive' for c,r in records))
gate('four_factories_trace',lambda:all(r['recipe']['conforme'] and r['stages']==['recipe_conformity','rule_gate','metacognition_validate/assertion_or_reflect'] and r['meta_structural_only'] for _,r in records))
gate('formula_registry',lambda:all(A.preflight(c)[0]['perStep']['formula']['status']==('evaluated' if c['spec']['operacao']=='frequencia' else 'skipped') for c,r in records))
gate('rule_unknown_false',lambda:C.rules_gate('native',{'typed':None,'source':True})=='adiado' and C.rules_gate('native',{'typed':False,'source':True})!='permitido')
# Invalid request rejected before native; preflight and graph invariants.
def rejected(fn):
 try:fn();return False
 except (ValueError,KeyError,TypeError):return True
before=A.counts()
bad=dict(freq[0],source='not-generated')
gate('invalid_scope_no_write',lambda:rejected(lambda:A.run(bad)) and A.counts()==before)
bad2=dict(freq[0],spec={'operacao':'frequencia','valores':[1,2],'limiar':float('nan')})
gate('invalid_nan_no_write',lambda:rejected(lambda:A.run(bad2)) and A.counts()==before)
bad3=dict(freq[0],family='holdout-typed-mismatch')
gate('split_mismatch_no_write',lambda:rejected(lambda:A.run(bad3)) and A.counts()==before)
k=C.initial_case(freq[0]);row=A.db.execute('SELECT digest FROM preflight WHERE key=?',(k,)).fetchone()[0]
with A.db:A.db.execute('UPDATE preflight SET digest=? WHERE key=?',('0'*64,k))
gate('stale_preflight_no_native_or_graph',lambda:rejected(lambda:A.run(freq[0])) and A.counts()==before)
with A.db:A.db.execute('UPDATE preflight SET digest=? WHERE key=?',(row,k))
gate('stale_preflight_restore',lambda:A.preflight(freq[0])[1])
# Warm exact reuse has new native receipts but graph does not duplicate.
warm=[];before=A.counts();jobs=set(r['nativeJob'] for c,r in records)
bench_cases=freq[:12]+tr[:12]
for c in bench_cases:
 r=A.run(c);warm.append(r)
gate('warm_hits_fresh_results',lambda:all(r['cacheHit'] and r['approved'] and r['nativeJob'] not in jobs for r in warm) and len({r['nativeJob'] for r in warm})==24 and all(r['oracleProofReused'] for r in warm))
gate('warm_idempotent_graph',lambda:A.counts()['graph_proof']==before['graph_proof'] and A.counts()['node']==before['node'] and A.counts()['edge']==before['edge'])
# Confirm graph weight variation, rank order, and actual retrieved train proofs. Holdout features remain isolated.
gate('semantic_weighted_retrieval',lambda:len({round(r[0],9) for r in A.db.execute("SELECT weight FROM node WHERE kind='proof'")})>1 and any(r['semanticRetrieval']['selected'] for _,r in records) and all(q['ranked']==sorted(q['ranked'],key=lambda x:(x['score'],x['id'])) for q in [A.retrieve(freq[0]),A.retrieve(te[0])]))
gate('prefix_feature_no_future_leak',lambda:C.features_v2(te[0]['spec'])==C.features_v2({**te[0]['spec'],'serie':te[0]['spec']['serie'][:te[0]['spec']['corte']]+[1-x for x in te[0]['spec']['serie'][te[0]['spec']['corte']:] ]}))
# Corrupted prior oracle proof must recompute independent oracle and repin, not reuse.
before=A.counts();k=C.initial_case(freq[0])
with A.db:A.db.execute('UPDATE oracle_cache SET digest=? WHERE key=?',('2'*64,k))
o=A.run(freq[0]);gate('invalid_oracle_cache_fresh_revalidation',lambda:o['approved'] and not o['oracleProofReused'] and A.counts()['graph_proof']==before['graph_proof'])
# Source pin change in disposable R2 copy: fail before native; restore byte-exact in finally.
file=ROOT/'native'/'motor_condicional.py';original=file.read_bytes(); before=A.counts()
try:
 file.write_bytes(original+b'\n# isolated integrity test\n')
 gate('source_change_fail_closed',lambda:rejected(lambda:A.run(freq[0])) and A.counts()==before)
finally:file.write_bytes(original)
gate('source_restore_rehash',lambda:file.read_bytes()==original and C.verify_pins()=='full_verified')
# Newly composed trajectories use same-case prefix + conditional, selected actual prior verified recipes.
compositions=[];before=A.counts()
for i in range(4):
 case=conditional('holdout-composed-latent',i,50000+i,'holdout')
 compositions.append(A.compose(case,'compare_conditioned_event_rate'))
gate('compose_actual_new_typed_sequence',lambda:len(compositions)==4 and all(q['approved'] and q['recipe']['conforme'] and len(set(q['native_receipts']))==2 and q['prior_proofs'][0]!=q['prior_proofs'][1] for q in compositions) and A.counts()['run']==before['run']+8 and A.counts()['graph_proof']==before['graph_proof'])
gate('composition_incompatible_goal_rejected',lambda:rejected(lambda:A.compose(te[0],'unsupported-goal')))
# Restart replays pending audit only; use a fresh native receipt deferred, then independent subprocess.
defer=A.run(freq[0],defer=True);before=A.counts();A.close()
cmd=[sys.executable,'-B','-c','import candidate as C,json,sys; a=C.Candidate(sys.argv[1]); r=a.finalize(sys.argv[2]); print(json.dumps({"approved":r["approved"],"counts":a.counts(),"job":r["nativeJob"]})); a.close()',str(profile),defer['id']]
remote=subprocess.run(cmd,check=True,capture_output=True,text=True,cwd=ROOT)
restart=json.loads(remote.stdout)
A=C.Candidate(profile);gate('restart_audit_without_native_rerun',lambda:restart['approved'] and A.counts()['run']==before['run'] and A.counts()['graph_proof']==before['graph_proof'] and A.counts()['audit']==before['audit']+1)
now=A.counts();gate('restart_replay_idempotent',lambda:A.finalize(defer['id'])['approved'] and A.counts()==now)
# Tampered receipt cannot gain graph/audit entry. Restore valid digest without re-execution.
d=A.run(freq[1],defer=True);before=A.counts();old=A.db.execute('SELECT result_digest FROM run WHERE id=?',(d['id'],)).fetchone()[0]
with A.db:A.db.execute('UPDATE run SET result_digest=? WHERE id=?',('1'*64,d['id']))
gate('tampered_native_receipt_no_graph',lambda:rejected(lambda:A.finalize(d['id'])) and A.counts()==before)
with A.db:A.db.execute('UPDATE run SET result_digest=? WHERE id=?',(old,d['id']))
gate('receipt_restore_native_audit',lambda:A.finalize(d['id'])['approved'] and A.counts()['run']==before['run'])
# Baseline native fresh job per threshold, measured separately, no existing cache or model.
baseline=[];C.native.HOME=ROOT/'profiles'/'r2-baseline'/'native-job-store'
for c in bench_cases:
 start=time.perf_counter_ns()
 job=C.native.submit('synthetic-mrc-portable-r2-baseline',{'calculos':[c['spec']],'recursos':'cpu','benchmark_nonce':uuid.uuid4().hex})
 C.native.process_core(job);s=C.native.status(job)
 with contextlib.closing(sqlite3.connect(C.native.job_path(job)/'job.sqlite')) as db:r=json.loads(db.execute('SELECT result FROM tasks WHERE id=1').fetchone()[0])
 baseline.append({'time_ms':(time.perf_counter_ns()-start)/1e6,'native':r,'job':job,'complete':s['state']=='concluido'})
gate('baseline_native_parity',lambda:all(b['complete'] and C.same(b['native'],r['native']) for b,r in zip(baseline,warm)))
def stats(v):
 q=sorted(v);return {'n':len(v),'p50_ms':statistics.median(v),'p95_ms':q[math.ceil(.95*len(q))-1]}
bykey={C.initial_case(c):r for c,r in records}
def bench_interval(lo,hi):
 cold=[bykey[C.initial_case(c)]['timing_ms']['total'] for c in bench_cases[lo:hi]];bn=[x['time_ms'] for x in baseline[lo:hi]];wn=[x['timing_ms']['total'] for x in warm[lo:hi]]
 return {'native_fresh':stats(bn),'candidate_cold':stats(cold),'candidate_warm_fresh_native':stats(wn),'warm_relative_change_vs_native':(statistics.median(wn)/statistics.median(bn)-1)*100,'warm_change_vs_cold':(statistics.median(wn)/statistics.median(cold)-1)*100,'preflight_warm':stats([r['timing_ms']['preflight'] for r in warm[lo:hi]])}
bm={'threshold':bench_interval(0,12),'conditional':bench_interval(12,24)}
model=C.fit_compare(train_records,test_records)
gate('native_mlp_holdout_frozen',lambda:model['weight_sha_before']==model['weight_sha_after'] and model['legacy_weight_sha_before']==model['legacy_weight_sha_after'] and model['native_holdouts']==48 and model['native_train_updates']==120*32)
# Neural quality gate independent of adapter proof; no retuning.
checks['mlp_quality_vs_strong_baseline']={'pass':model['approved']}
summary={'schema':'mrc-portable-r2/1','source_ref':C.PIN['source_ref'],'factory_revision':C.REV,'scope':'synthetic generic series; native queue entrypoint isolated; not production/GUI; no lottery','checks':checks,'native_valid':len(records),'labels':{s:sum(r['label']==s for c,r in records) for s in ['verified_positive','verified_counterevidence','holdout']},'graph':A.counts(),'composition_cases':len(compositions),'benchmark':bm,'neural':{k:v for k,v in model.items() if k not in ('rows','weights','weights_v2','weights_legacy_comparator')},'candidate_approved':all(v['pass'] for v in checks.values()),'promoted':False}
# Export data-only graph, separate full neural evidence with weights, only synthetic cases.
graph={'nodes':[dict(x) for x in A.db.execute('SELECT * FROM node ORDER BY id')],'edges':[dict(x) for x in A.db.execute('SELECT * FROM edge ORDER BY src,dst')],'proofs':[dict(x) for x in A.db.execute('SELECT * FROM graph_proof ORDER BY id')]}
A.close()
for name,obj in [('proof.json',summary),('neural-evidence.json',model),('graph.json',graph),('compositions.json',compositions),('case-receipts.json',[{'case':c,'audit':r} for c,r in records])]:
 with (ROOT/name).open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
print(json.dumps(summary,indent=2,ensure_ascii=False))
