import os,sys,json,random,subprocess,urllib.request,statistics,math,time,sqlite3,contextlib,hashlib
from pathlib import Path
import candidate as C
from admission import Admission
ROOT=C.ROOT;profile=ROOT/'profiles'/'r4-qa'
if profile.exists():raise RuntimeError('preserve previous R4')
A=Admission(profile); checks={}
def gate(k,fn):
 try:checks[k]={'pass':bool(fn())}
 except Exception as e:checks[k]={'pass':False,'error':f'{type(e).__name__}:{e}'}
 return checks[k]['pass']
def rejected(fn):
 try:fn();return False
 except (ValueError,KeyError,TypeError):return True
def case(i,compose=False):
 rng=random.Random(81000 if compose else 80000+i);split='holdout' if compose or i%12>=8 else 'train'
 if i<12 and not compose:
  t={'operacao':'frequencia','valores':[rng.uniform(-2,2) for _ in range(75+i)],'limiar':(i%5-2)/4};f=split+'-r4-threshold'
 else:
  y=[]
  for j in range(175+(i%4)*10):
   p=(.92 if y[-2] else .08) if len(y)>=2 else .5
   if compose and j%29==0:p=.5
   y.append(int(rng.random()<p))
  t={'operacao':'padrao_condicional','serie':y,'corte':len(y)//2,'janela':80,'ordem':2,'regularizacao':1+i%3};f=split+'-r4-composed' if compose else split+'-r4-conditional'
 return {'source':C.DOMAIN,'split':split,'family':f,'spec':t}
cases=[case(i) for i in range(24)]
assert len({C.digest(c['spec']) for c in cases})==24
admitted=[];control=[]
def read_job(job):
 with contextlib.closing(sqlite3.connect(C.native.job_path(job)/'job.sqlite')) as db:
  r=json.loads(db.execute('SELECT result FROM tasks WHERE id=1').fetchone()[0])
  q=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('finished','state','total')"))
  return r,q
for i,c in enumerate(cases):
 one=A.admit(c);admitted.append(one)
 C.native.HOME=profile/'native-job-store'
 job=C.native.submit('native-r4-control',{'calculos':[c['spec']],'recursos':'cpu','control_nonce':i});C.native.process_core(job);r,q=read_job(job);control.append({'job':job,'result':r,'meta':q})
gate('new_admission_24_exact',lambda:all(x['result']['approved'] and C.same(x['result']['native'],b['result']) and b['meta']['state']=='concluido' for x,b in zip(admitted,control)))
gate('four_factories_new_only',lambda:all(x['result']['recipe']['conforme'] and x['result']['meta_structural_only'] and x['result']['pulse']['semantic_match'] for x in admitted))
gate('native_control_and_admission_distinct',lambda:len({x['ticket']['nativeJob'] for x in admitted}|{x['job'] for x in control})==48)
gate('holdout_no_graph_write',lambda:A.a.counts()['graph_proof']==sum(x['result']['label']=='verified_positive' for x in admitted))
gate('novel_evidence_and_weighted_retrieval',lambda:all(x['result']['pulse']['novelty'] for x in admitted) and A.a.retrieve(cases[16])['selected'] is not None and len({round(r[0],8) for r in A.a.db.execute("SELECT weight FROM node WHERE kind='proof'")})>1)
gate('ticket_exact_revalidate',lambda:A.revalidate(cases[0],admitted[0]['ticket']))
before=A.a.counts()
gate('duplicate_admission_refuses_repeat_wrapper',lambda:rejected(lambda:A.admit(cases[0])) and A.a.counts()==before)
gate('ticket_changed_context_refused',lambda:rejected(lambda:A.revalidate({**cases[0],'family':'train-r4-threshold-other'},admitted[0]['ticket'])) and A.a.counts()==before)
gate('ticket_changed_goal_refused',lambda:rejected(lambda:A.revalidate(cases[0],admitted[0]['ticket'],'unknown')) and A.a.counts()==before)
gate('ticket_modified_refused',lambda:rejected(lambda:A.revalidate(cases[0],{**admitted[0]['ticket'],'revision':'false'})) and A.a.counts()==before)
gate('unknown_and_false_rule_refused',lambda:C.rules_gate('new',{'known':None})=='adiado' and C.rules_gate('new',{'known':False})!='permitido')
file=ROOT/'native'/'motor_condicional.py';raw=file.read_bytes()
try:
 file.write_bytes(raw+b'\n# isolated pin test\n')
 gate('source_change_new_admission_refusal',lambda:rejected(lambda:A.revalidate(cases[0],admitted[0]['ticket'])) and A.a.counts()==before)
finally:file.write_bytes(raw)
gate('source_restored_exact_rehash',lambda:C.verify_pins()=='full_verified' and file.read_bytes()==raw)
before=A.a.counts();co=A.a.compose(case(24,True),'compare_conditioned_event_rate')
gate('admission_goal_composition_real',lambda:co['approved'] and co['recipe']['conforme'] and len(set(co['native_receipts']))==2 and A.a.counts()['run']==before['run']+2 and A.a.counts()['graph_proof']==before['graph_proof'])
gate('no_neural_training',lambda:not list(profile.rglob('aprendizado.sqlite')))
# Freeze cognition, close sqlite. Only separate ORIGINAL native HTTP Handler handles repeats.
counts_before=A.a.counts();A.a.close();audit_path=profile/'audit.sqlite';db_hash=hashlib.sha256(audit_path.read_bytes()).hexdigest()
native_ids=[x['ticket']['nativeJob'] for x in admitted]+[x['job'] for x in control]
C.native.HOME=profile/'native-job-store'
result_before={j:C.digest(read_job(j)[0]) for j in native_ids}
before_dirs=sorted(x.name for x in (profile/'native-job-store').iterdir() if x.is_dir())
p=subprocess.Popen([sys.executable,'-B',str(ROOT/'native_http_only.py'),str(profile)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
try:
 info=json.loads(p.stdout.readline());assert not info['candidate_loaded'] and not info['admission_loaded']
 origin='http://127.0.0.1:'+str(info['port']);opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 token=json.loads(opener.open(origin+'/api/session',timeout=10).read())['token']
 # do not persist token, use only in loopback process.
 def http_repeat(job):
  start=time.perf_counter_ns();hdr={'Origin':origin,'X-MRC-Token':token,'Content-Type':'application/json'}
  rr=urllib.request.Request(origin+'/api/run',data=json.dumps({'id':job}).encode(),headers=hdr,method='POST')
  ok=json.loads(opener.open(rr,timeout=10).read())['ok']
  gr=urllib.request.Request(origin+'/api/results?id='+job,headers={'X-MRC-Token':token})
  rows=[json.loads(l) for l in opener.open(gr,timeout=10).read().splitlines()]
  return {'ms':(time.perf_counter_ns()-start)/1e6,'ok':ok,'rows':rows}
 a_http=[];b_http=[]
 for i,(x,b) in enumerate(zip(admitted,control)):
  if i%2:
   ah=http_repeat(x['ticket']['nativeJob']);bh=http_repeat(b['job'])
  else:
   bh=http_repeat(b['job']);ah=http_repeat(x['ticket']['nativeJob'])
  a_http.append(ah);b_http.append(bh)
finally:
 p.terminate()
 try:p.wait(timeout=5)
 except subprocess.TimeoutExpired:p.kill();p.wait()
# No server background process; verify exact same native job IDs/results and no extra cognition.
gate('native_http_isolated_no_cognitive_import',lambda:not info['candidate_loaded'] and not info['admission_loaded'])
gate('native_http_run_results_24_pairs_exact',lambda:all(a['ok'] and b['ok'] and len(a['rows'])==len(b['rows'])==1 and C.same(a['rows'][0]['resultado'],b['rows'][0]['resultado']) and C.same(a['rows'][0]['resultado'],x['result']['native']) for a,b,x in zip(a_http,b_http,admitted)))
gate('no_cognitive_db_write_or_profile_change',lambda:hashlib.sha256(audit_path.read_bytes()).hexdigest()==db_hash and sorted(x.name for x in (profile/'native-job-store').iterdir() if x.is_dir())==before_dirs and not list(profile.rglob('aprendizado.sqlite')))
gate('native_results_unchanged',lambda:all(C.digest(read_job(j)[0])==result_before[j] and read_job(j)[1]['state']=='concluido' for j in native_ids))
def stats(v):
 q=sorted(v);return {'n':len(v),'p50_ms':statistics.median(v),'p95_ms':q[math.ceil(.95*len(q))-1]}
def bm(lo,hi):
 a=stats([r['ms'] for r in a_http[lo:hi]]);b=stats([r['ms'] for r in b_http[lo:hi]])
 return {'admission_native_http_repeat':a,'control_native_http_repeat':b,'p50_relative_percent':(a['p50_ms']/b['p50_ms']-1)*100,'p95_relative_percent':(a['p95_ms']/b['p95_ms']-1)*100}
bench={'all':bm(0,24),'threshold':bm(0,12),'conditional':bm(12,24)}
gate('native_http_nonregression',lambda:bench['all']['p50_relative_percent']<=10 and bench['all']['p95_relative_percent']<=20)
summary={'schema':C.ADAPTER,'source_ref':C.PIN['source_ref'],'factory_revision':C.REV,'adapter_code_sha':C.ADAPTER_CODE_SHA,'source_pins':len(C.PIN['sources']),'checks':checks,'benchmark':bench,'candidate_approved':all(v['pass'] for v in checks.values()),'promoted':False,'native_http_repeat_pairs':24,'native_http_source':{'handler_blob':'c5d50e322dd3043b1282867956672f6431454aa8','routes':['POST /api/run','GET /api/results'],'port_ephemeral':True,'no_candidate_import':not info['candidate_loaded'],'no_admission_import':not info['admission_loaded'],'cognitive_db_sha_before_after':db_hash,'no_new_jobs':True},'graph':counts_before,'composition':co,'neural':{'trained':False,'R1':'rejected','R2':'rejected','runtime':'no neural weight activation'},'scope':'admission candidate + original MRC HTTP repeat; no desktop GUI/EXE/installed promotion or lottery'}
for n,obj in [('proof.json',summary),('case-receipts.json',[{'case':c,'admission':x,'control':b,'http_admission':a,'http_native_control':h} for c,x,b,a,h in zip(cases,admitted,control,a_http,b_http)])]:
 with (ROOT/n).open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
# Do not export credentials, port or fake compute.
print(json.dumps({k:v for k,v in summary.items() if k!='composition'},indent=2))
