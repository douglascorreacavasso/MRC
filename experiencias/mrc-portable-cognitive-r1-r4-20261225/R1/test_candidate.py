from __future__ import annotations
import random,json,math,time,sqlite3,statistics,uuid,contextlib,subprocess,sys,hashlib
from pathlib import Path
import candidate as C
ROOT=C.ROOT
profile=ROOT/'profiles'/'r1-eval'
if profile.exists(): raise RuntimeError('R1 evidence already exists; no overwrite')
A=C.Candidate(profile)
def series(f,i,seed):
 r=random.Random(seed);n=100+i%5*8; y=[]
 for j in range(n):
  p={'train-persistent':.86 if y and y[-1] else .14,
     'train-alternating':.12 if y and y[-1] else .88,
     'train-iid':.35,
     'train-periodic':.9 if j%5 in (0,2) else .1,
     'holdout-switch':(.9 if y and y[-1] else .1) if j<n//2 else (.15 if y and y[-1] else .85),
     'holdout-bursts':.88 if j//9%2 else .12,
     'holdout-xor':.85 if len(y)>1 and (y[-1]^y[-2]) else .15}[f]
  y.append(int(r.random()<p))
 return y
def conditional(f,i,seed,split):
 y=series(f,i,seed)
 return {'source':C.DOMAIN,'split':split,'family':f,'spec':{'operacao':'padrao_condicional','serie':y,'corte':len(y)//2,'janela':24+(i%5)*9,'ordem':1+i%3,'regularizacao':1+i%5}}
def threshold(i,split):
 r=random.Random(9000+i); v=[r.uniform(-3,3) for _ in range(60+i)]
 return {'source':C.DOMAIN,'split':split,'family':split+'-sensor-threshold','spec':{'operacao':'frequencia','valores':v,'limiar':(i%7-3)/3}}
tr=[];te=[];freq=[];allrows=[]
for fi,f in enumerate(['train-persistent','train-alternating','train-iid','train-periodic']):
 for i in range(10): tr.append(conditional(f,i,1000+fi*10+i,'train'))
for fi,f in enumerate(['holdout-switch','holdout-bursts','holdout-xor']):
 for i in range(8): te.append(conditional(f,i,7000+fi*8+i,'holdout'))
freq=[threshold(i,'train' if i<12 else 'holdout') for i in range(18)]
assert len({C.digest(c['spec']) for c in tr+te+freq})==82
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
gate('all_valid_native_and_exact',lambda:len(records)==82 and all(r['approved'] and r['pulse']['semantic_match'] for c,r in records))
gate('all_receipts_unique',lambda:len({r['nativeJob'] for c,r in records})==82)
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
for c in freq[:12]:
 r=A.run(c);warm.append(r)
gate('warm_hits_fresh_results',lambda:all(r['cacheHit'] and r['approved'] and r['nativeJob'] not in jobs for r in warm) and len({r['nativeJob'] for r in warm})==12)
gate('warm_idempotent_graph',lambda:A.counts()['graph_proof']==before['graph_proof'] and A.counts()['node']==before['node'] and A.counts()['edge']==before['edge'])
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
baseline=[];C.native.HOME=ROOT/'profiles'/'r1-baseline'/'native-job-store'
for c in freq[:12]:
 start=time.perf_counter_ns()
 job=C.native.submit('synthetic-mrc-portable-r1-baseline',{'calculos':[c['spec']],'recursos':'cpu','benchmark_nonce':uuid.uuid4().hex})
 C.native.process_core(job);s=C.native.status(job)
 with contextlib.closing(sqlite3.connect(C.native.job_path(job)/'job.sqlite')) as db:r=json.loads(db.execute('SELECT result FROM tasks WHERE id=1').fetchone()[0])
 baseline.append({'time_ms':(time.perf_counter_ns()-start)/1e6,'native':r,'job':job,'complete':s['state']=='concluido'})
gate('baseline_native_parity',lambda:all(b['complete'] and C.same(b['native'],r['native']) for b,r in zip(baseline,warm)))
def stats(v):
 q=sorted(v);return {'n':len(v),'p50_ms':statistics.median(v),'p95_ms':q[math.ceil(.95*len(q))-1]}
cold=[r['timing_ms']['total'] for c,r in records if c['spec']['operacao']=='frequencia' and c['split']=='train'];bn=[x['time_ms'] for x in baseline];wn=[x['timing_ms']['total'] for x in warm]
bm={'native_fresh':stats(bn),'candidate_cold':stats(cold),'candidate_warm_fresh_native':stats(wn),'warm_relative_change_vs_native':(statistics.median(wn)/statistics.median(bn)-1)*100,'warm_change_vs_cold':(statistics.median(wn)/statistics.median(cold)-1)*100,'preflight_warm':stats([r['timing_ms']['preflight'] for r in warm])}
model=C.fit_compare(train_records,test_records)
gate('native_mlp_holdout_frozen',lambda:model['weight_sha_before']==model['weight_sha_after'] and model['native_holdouts']==24 and model['native_train_updates']==40*32)
# Neural quality gate independent of adapter proof; no retuning.
checks['mlp_quality_vs_strong_baseline']={'pass':model['approved']}
summary={'schema':'mrc-portable-r1/1','source_ref':C.PIN['source_ref'],'factory_revision':C.REV,'scope':'synthetic generic series; native queue entrypoint isolated; not production/GUI; no lottery','checks':checks,'native_valid':len(records),'labels':{s:sum(r['label']==s for c,r in records) for s in ['verified_positive','verified_counterevidence','holdout']},'graph':A.counts(),'benchmark':bm,'neural':{k:v for k,v in model.items() if k not in ('rows','weights')},'candidate_approved':all(v['pass'] for v in checks.values()),'promoted':False}
# Export data-only graph, separate full neural evidence with weights, only synthetic cases.
graph={'nodes':[dict(x) for x in A.db.execute('SELECT * FROM node ORDER BY id')],'edges':[dict(x) for x in A.db.execute('SELECT * FROM edge ORDER BY src,dst')],'proofs':[dict(x) for x in A.db.execute('SELECT * FROM graph_proof ORDER BY id')]}
A.close()
for name,obj in [('proof.json',summary),('neural-evidence.json',model),('graph.json',graph),('case-receipts.json',[{'case':c,'audit':r} for c,r in records])]:
 with (ROOT/name).open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
print(json.dumps(summary,indent=2,ensure_ascii=False))
