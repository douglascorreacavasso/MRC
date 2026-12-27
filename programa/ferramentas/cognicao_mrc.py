"""MRC domain adaptation of PLAYER R4.6.1 four pinned factories. Operational only."""
import hashlib,json,sqlite3,time,math,sys,importlib.util,threading
from contextlib import closing
from pathlib import Path
import numpy as np
import receitas_rastreio as rr
import neural_cognitivo as neural
CONTRACT='MRC-four-factories-r1'
PURE={'binomial','hipergeometrica','frequencia'}
LOCK=threading.RLock();FACT=None
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def factories():
 global FACT
 with LOCK:
  if FACT:return FACT
  root=(Path(sys._MEIPASS) if getattr(sys,'frozen',False) else Path(__file__).parent)/'factory_sources'
  manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8-sig'))
  for f in manifest:
   p=(root/f['dest']).resolve();b=p.read_bytes()
   if not p.is_relative_to(root.resolve()) or hashlib.sha256(b).hexdigest()!=f['sha256'] or hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=f['blob']:raise ValueError('Fonte canônica divergente')
  def load(name,rel,aliases=None):
   old={k:sys.modules.get(k) for k in aliases or {}}
   try:
    for k,v in (aliases or {}).items():sys.modules[k]=v
    spec=importlib.util.spec_from_file_location('mrc_factory_'+name,root/rel)
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod);return mod
   finally:
    for k,v in old.items():
     if v is None:sys.modules.pop(k,None)
     else:sys.modules[k]=v
  a=load('mrc','receita/mrc.py');b=load('fab','receita/fabrica.py',{'mrc':a})
  v31=load('v31','receita/receitas_v31.py',{'fabrica':b})
  FACT=dict(v31=v31,v32=load('v32','receita/receitas_v32.py',{'fabrica':b,'receitas_v31':v31}),rules=load('rules','regras/mre.py'),formula=load('formula','formula/engine.py'),meta=load('meta','meta/evolucao.py'),pins=manifest,revision=digest([CONTRACT,manifest]))
  return FACT
def connect(directory):
 directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(directory/'cognicao.sqlite',timeout=5);db.row_factory=sqlite3.Row
 db.executescript("""CREATE TABLE IF NOT EXISTS pulse(id TEXT PRIMARY KEY,body TEXT NOT NULL,stamp REAL NOT NULL);
 CREATE TABLE IF NOT EXISTS proof(id TEXT PRIMARY KEY,body TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS memory(signature TEXT PRIMARY KEY,operator TEXT NOT NULL,features TEXT NOT NULL,template TEXT NOT NULL,successes INTEGER NOT NULL,failures INTEGER NOT NULL,source TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS task_proof(id TEXT PRIMARY KEY,body TEXT NOT NULL);
 CREATE INDEX IF NOT EXISTS memory_template ON memory(template);
 CREATE TABLE IF NOT EXISTS plan(key TEXT PRIMARY KEY,body TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS issue(id TEXT PRIMARY KEY,body TEXT NOT NULL);""")
 factories()['meta'].setup(db);return db
def pulse(db,run,stage,level,phase,factory,decision,detail,scope='live'):
 raw=dict(run=run['id'],recipe_id=run['recipe_id'],stage=stage,level=level,phase=phase,factory=factory,decision=decision,detail=str(detail)[:400],scope=scope)
 key=digest([CONTRACT,raw]);db.execute('INSERT OR IGNORE INTO pulse VALUES(?,?,?)',(key,canon({**raw,'id':key,'at':rr.now()}),time.time()))
def issue(directory,context,exc):
 try:
  with LOCK,closing(connect(directory)) as db,db:
   obj={'context':str(context)[:100],'error':str(exc)[:250]};db.execute('INSERT OR IGNORE INTO issue VALUES(?,?)',(digest(obj),canon(obj)))
 except Exception:pass
def gate(f,facts,action):
 R=f['rules'];req=tuple((k,True) for k in sorted(facts));rule=R.Regra('mrc-'+action,(req,),f'permitir:{action}',1,'validado')
 motor=R.MotorRegras();motor.autorizar(rule);obs=[R.Observacao(k,v,'mrc-typed-local') for k,v in facts.items()]
 decision=motor.decidir([rule],obs,action);values={k:R.valor_fato(obs,k).value for k in facts}
 return {'approved':decision=='permitido' and all(v=='verdadeiro' for v in values.values()),'decision':decision,'facts':values,'rule_sha':rule.assinatura()}
def identity(t):
 a={k:v for k,v in t.items() if k!='nome'};return digest(a),digest([CONTRACT,t['operacao'],sorted(a)])
def native_revision(e):
 from atalhos_exatos import engine_fingerprint
 return digest([CONTRACT,engine_fingerprint(e.exact.__code__),engine_fingerprint(e.validate_task.__code__)])
def prepare(e,directory,run,scope='live'):
 f=factories();r=run['recipe_snapshot'];selected=run['combination_ids'];key=digest([f['revision'],native_revision(e),r['sha256'],sorted(selected)])
 with LOCK,closing(connect(directory)) as db,db:
  valid=r['sha256']==rr.digest({k:v for k,v in r.items() if k!='sha256'})==run['recipe_sha256']
  pulse(db,run,'preflight',1,'identificar','regras','passed' if valid else 'blocked','SHA do snapshot',scope)
  if not valid:raise ValueError('Snapshot divergente')
  cached=db.execute('SELECT body FROM plan WHERE key=?',(key,)).fetchone()
  if cached:
   p=json.loads(cached[0])
   if p['sha256']!=digest({k:v for k,v in p.items() if k!='sha256'}):raise ValueError('Plano alterado')
   pulse(db,run,'preflight',2,'atalho_preflight','receitas','passed','Revisão/contrato idênticos; validação do resultado permanece',scope);return p
  chosen=f['meta'].choose_recipe(limited=True)['escolhida'];v=f['meta'].validate(chosen['passos'])
  pulse(db,run,'preflight',2,'planejar','metacognicao','passed' if v[0] else 'blocked',v[1],scope)
  if not v[0]:raise ValueError('Metacognição rejeitou plano')
  rule=gate(f,{'snapshot':True,'local_only':True,'reserve_locked':r['project']!='mega' or r.get('config',{}).get('holdout',{}).get('locked') is True,'known_combinations':set(selected)<={x['id'] for x in r['combinations']}},'plan')
  pulse(db,run,'preflight',3,'autorizar','regras','passed' if rule['approved'] else 'blocked',rule['decision'],scope)
  if not rule['approved']:raise ValueError('Regra de escopo reprovada')
  stages={}
  for s in r['stages']:
   pure=[];other=0
   for c in selected:
    for t in s.get('calculations',{}).get(c,[]):
     e.validate_task(t)
     if t['operacao'] in PURE:
      a,b=identity(t);pure.append(dict(task_sha=rr.digest(t),signature=a,template=b,operator=t['operacao'],slot_fields=sorted(k for k in t if k not in ('operacao','nome'))))
     else:other+=1
   stages[s['id']]={'pure':pure,'other':other,'operator':s['operator']}
  pulse(db,run,'preflight',4,'registrar_formula','formulas','passed' if any(x['pure'] for x in stages.values()) else 'skipped','Operações puras registradas; demais não treinam',scope)
  ids=[s['id'] for s in r['stages']];g=f['v32'].grafo_receita({'nos':ids,'arestas':[[a,b] for a,b in zip(ids,ids[1:])]})
  ok=g['ordem']==ids
  pulse(db,run,'preflight',5,'construir_dag','receitas','passed' if ok else 'blocked','DAG canônico V32',scope)
  if not ok:raise ValueError('Ordem do DAG divergente')
  plan={'key':key,'revision':f['revision'],'native_revision':native_revision(e),'recipe_sha':r['sha256'],'selected':sorted(selected),'order':ids,'stages':stages,'meta':chosen['passos']}
  plan['sha256']=digest(plan);db.execute('INSERT INTO plan VALUES(?,?)',(key,canon(plan)));return plan
def stage_routes(directory,run,stage,plan,e=None):
 if plan['revision']!=factories()['revision'] or plan['recipe_sha']!=run['recipe_sha256'] or plan['sha256']!=digest({k:v for k,v in plan.items() if k!='sha256'}) or stage['id'] not in plan['order']:raise ValueError('Plano ou revisão cognitiva divergente')
 if e is not None and plan.get('native_revision')!=native_revision(e):raise ValueError('Motor nativo mudou desde preflight')
 out=[]
 with LOCK,closing(connect(directory)) as db:
  for t in plan['stages'][stage['id']]['pure']:
   same=db.execute('SELECT 1 FROM memory WHERE signature=?',(t['signature'],)).fetchone()
   templ=db.execute('SELECT signature FROM memory WHERE template=? LIMIT 1',(t['template'],)).fetchone()
   out.append({**t,'route':'exact_signature' if same else 'typed_instantiation' if templ else 'new'})
 return out
def instantiate(e,t,route):
 # Exact typed slots: values always come from the new validated request, never prior output.
 if rr.digest(t)!=route['task_sha'] or identity(t)!=(route['signature'],route['template']):raise ValueError('Contrato de slot divergente')
 if route['route']!='typed_instantiation':return t
 rebuilt={'operacao':route['operator']}
 if 'nome' in t:rebuilt['nome']=t['nome']
 for k in route['slot_fields']:rebuilt[k]=t[k]
 if rebuilt!=t:raise ValueError('Instanciação tipada divergiu')
 e.validate_task(rebuilt);return rebuilt
def independent(f,t,q):
 op=t['operacao']
 if op=='frequencia':
  n=len(t['valores']);h=sum(1 for x in t['valores'] if x>=t['limiar'])
  expected=float(f['formula'].compile_expr('hits/n',['hits','n'])([[h,n]])[0]);actual=q.get('probabilidade_empirica')
  shape=q.get('observacoes')==n and q.get('favoraveis')==h
 else:
  from scipy.stats import binom,hypergeom
  n=t['n'];k=t['minimo']
  expected=float(binom.sf(k-1,n,t['p']) if op=='binomial' else hypergeom.sf(k-1,t['populacao'],t['favoraveis'],n))
  actual=q.get('probabilidade_teorica');shape=q.get('evento')=='X >= minimo'
 try:return bool(shape and type(actual) in (float,int) and 0<=actual<=1 and f['formula'].metrics(np.asarray([actual]),np.asarray([expected]),atol=1e-9,rtol=1e-9)['acerto']==1)
 except (ValueError,TypeError):return False
def final(e,run,stage,out,plan,routes,folder,index,scope='live'):
 f=factories();checks=[];reason=None;native=out.get('status') in ('complete','done')
 pure=plan['stages'][stage['id']]['pure']
 if native and stage['operator']=='calculo_declarativo':
  try:
   path=folder/f'calculations-{index+1:02d}.json'
   if out.get('result_file')!=path.name or rr.sha(path)!=out.get('result_sha256') or rr.read(path)!=out.get('results'):raise ValueError('Artefato divergente')
   i=0;trace=[]
   for c in run['combination_ids']:
    ts=stage['calculations'][c];rs=out['results'][c]
    if len(ts)!=len(rs):raise ValueError('Contagem divergente')
    for t,q in zip(ts,rs):
     if rr.digest(t)!=q['task_sha256']:raise ValueError('SHA tarefa divergente')
     if t['operacao'] not in PURE:continue
     e.validate_task(t);route=routes[i];i+=1
     if route['task_sha']!=q['task_sha256']:raise ValueError('Rota divergente')
     good=independent(f,t,q['result']);trace.append(t['operacao']);sh=q.get('shortcut',{})
     checks.append({**route,'features':neural.features_for_task(t),'verified':good,'elapsed_ns':sh.get('elapsed_ns'),'kind':sh.get('kind','unmeasured')})
   match=f['v31'].conformidade({'variantes':[[x['operator'] for x in pure]],'observado':trace}) if pure else {'conforme':True}
   if i!=len(pure) or not match['conforme'] or not all(x['verified'] for x in checks):raise ValueError('Trace ou contraprova independente reprovado')
  except Exception as ex:reason=str(ex)[:200]
 if native and stage['operator']=='pesquisa_retrospectiva':
  try:
   path=folder/f'retrospective-{index+1:02d}.json'
   if out.get('result_file')!=path.name or rr.sha(path)!=out.get('result_sha256') or rr.read(path)!=out.get('research'):raise ValueError('Artefato retrospectivo divergente')
   if out['research']['descriptor']!=stage['research'] or out['research'].get('reserve_locked') is not True or out['research'].get('forecast') is not False:raise ValueError('Escopo retrospectivo divergente')
  except Exception as ex:reason=str(ex)[:200]
 meta=f['meta'].validate(plan['meta']);good=bool(pure) and native and reason is None and len(checks)==len(pure)
 rule=gate(f,{'native_verified':bool(good),'source_current':plan['revision']==f['revision'],'bounded_local':True},'learning')
 approved=bool(good and meta[0] and rule['approved'])
 audit={'contract':CONTRACT,'revision':f['revision'],'plan_key':plan['key'],'approved':approved,'scope':scope,'checks':checks,'native_status':out.get('status'),'reason':reason or (None if approved else 'Etapa não possui prova cognitiva de operação pura'),'rule':rule['decision'],'meta':meta[1]}
 if reason and native:return {**out,'status':'blocked','native_status':out['status'],'reason':'Contraprova cognitiva: '+reason,'cognitive':audit}
 return {**out,'cognitive':audit}
def record(directory,run,stage,receipt,file,audit=None,scope='live'):
 f=factories();rid=receipt['receipt_sha256']
 if rr.sha(file)!=rid or rr.read(file)!={k:v for k,v in receipt.items() if k!='receipt_sha256'}:raise ValueError('Recibo não íntegro')
 audit=audit or receipt.get('cognitive')
 if not audit or audit['revision']!=f['revision']:return False
 good=audit['approved'] and receipt['status'] in ('complete','done');fresh=False
 with LOCK,closing(connect(directory)) as db,db:
  fresh=bool(db.execute('INSERT OR IGNORE INTO proof VALUES(?,?)',(rid,canon(audit))).rowcount)
  if fresh:
   rejected='blocked' if receipt['status']=='blocked' or (audit.get('checks') and not good) else 'skipped'
   pulse(db,run,stage['id'],6,'recibo_nativo','receitas','passed' if audit['native_status'] in ('done','complete') else 'blocked','SHA do recibo íntegro',scope)
   pulse(db,run,stage['id'],7,'conformidade','receitas','passed' if good else rejected,'Trace V31 confirmado' if good else audit['reason'],scope)
   pulse(db,run,stage['id'],8,'contraprova','formulas','passed' if good else rejected,str(len(audit['checks']))+' operações verificadas',scope)
   pulse(db,run,stage['id'],9,'refletir','metacognicao','passed' if good else rejected,audit['meta'] if good else audit['reason'],scope)
   if good:
    f['meta'].assertion(db,rid,'mrc_operational_verified',True,time.time(),None,rid)
    for j,x in enumerate(audit['checks']):
     k=digest([rid,j,x['task_sha']]);item={**x,'id':k,'receipt_sha':rid,'scope':scope}
     if db.execute('INSERT OR IGNORE INTO task_proof VALUES(?,?)',(k,canon(item))).rowcount:
      db.execute('INSERT INTO memory VALUES(?,?,?,?,1,0,?) ON CONFLICT(signature) DO UPDATE SET successes=successes+1',(x['signature'],x['operator'],canon(x['features']),x['template'],rid))
   elif rejected=='blocked':
    f['meta'].reflect(db,'receita','mrc',{'receipt':rid,'reason':receipt.get('reason',audit['reason'])})
    for x in audit['checks']:
     if not x['verified']:db.execute('UPDATE memory SET failures=failures+1 WHERE signature=?',(x['signature'],))
   pulse(db,run,stage['id'],10,'persistir','metacognicao','passed' if good else rejected,'Memória verificada e deduplicada' if good else 'Nenhuma memória positiva',scope)
 # Repeated recovery is safe: model observes only unique verified measured fresh calculations.
 if good:
  samples=[{'id':digest([rid,j,x['task_sha']]),'operator':x['operator'],'features':x['features'],'elapsed_ns':x['elapsed_ns'],'kind':'calculated','verified':True,'scope':'operational'} for j,x in enumerate(audit['checks']) if x['kind']=='calculated' and type(x['elapsed_ns']) is int and x['elapsed_ns']>0]
  if samples:
   try:neural.observe_many(directory,samples)
   except Exception as ex:issue(directory,'neural',ex)
 return fresh
def reconcile(e,directory):
 stats={'checked':0,'imported':0,'skipped':0,'issues':0}
 for path in sorted((Path(directory)/'runs').glob('*/run.json'))[:128]:
  try:
   run=rr.read(path)
   if run['state'] in ('running','queued','paused'):continue
   for i,receipt in enumerate(run['receipts']):
    si,stage=next((j,st) for j,st in enumerate(run['recipe_snapshot']['stages']) if st['id']==receipt['stage'])
    if stage['operator']!='calculo_declarativo' or receipt['status']!='complete':continue
    stats['checked']+=1;rid=receipt['receipt_sha256'];file=path.parent/f'receipt-{i+1:02d}.json'
    with LOCK,closing(connect(directory)) as db:
     if db.execute('SELECT 1 FROM proof WHERE id=?',(rid,)).fetchone():stats['skipped']+=1;continue
    if rr.sha(file)!=rid or rr.read(file)!={k:v for k,v in receipt.items() if k!='receipt_sha256'}:raise ValueError('Recibo antigo divergente')
    plan=prepare(e,directory,run,'reconciliacao');routes=stage_routes(directory,run,stage,plan,e)
    out=final(e,run,stage,receipt,plan,routes,path.parent,si,'reconciliacao')
    if record(directory,run,stage,receipt,file,out['cognitive'],'reconciliacao'):stats['imported']+=int(out['cognitive']['approved'])
  except Exception as ex:stats['issues']+=1;issue(directory,'reconciliation',ex)
 return stats
def summary(directory):
 f=factories();path=Path(directory)/'cognicao.sqlite';events=[];memory=[];issues=[]
 fs={k:{'checked':0,'passed':0,'blocked':0,'skipped':0} for k in ['regras','formulas','receitas','metacognicao']}
 routes={'exact_reuses':0,'typed_instantiations':0,'validated_new':0,'blocked':0,'reconciled_tasks':0}
 if path.exists():
  with LOCK,closing(connect(directory)) as db:
   for row in db.execute('SELECT body FROM pulse ORDER BY stamp DESC'):
    x=json.loads(row['body']);a=fs[x['factory']];a['checked']+=1;a[x['decision']]+=1
    if len(events)<120:events.append(x)
    if x['phase']=='persistir' and x['decision']=='blocked':routes['blocked']+=1
   for row in db.execute('SELECT body FROM task_proof'):
    x=json.loads(row['body'])
    if x.get('scope')=='reconciliacao':routes['reconciled_tasks']+=1
    else:
     routes['exact_reuses']+=int(x['kind'] in ('reused_memory','reused_disk'));routes['typed_instantiations']+=int(x['route']=='typed_instantiation');routes['validated_new']+=int(x['route']=='new')
   rows=list(db.execute('SELECT * FROM memory ORDER BY successes DESC,signature LIMIT 512'))
   if rows:
    X=np.asarray([json.loads(x['features']) for x in rows],float);Z=X-X.mean(axis=0);_,_,v=np.linalg.svd(Z,full_matrices=False);P=Z@v[:3].T
    for i,x in enumerate(rows):
     xyz=list(map(float,P[i]));xyz+=(3-len(xyz))*[0.]
     memory.append(dict(id=x['signature'],operator=x['operator'],signature=x['signature'],features=json.loads(x['features']),xyz=xyz,weight=(x['successes']+1)/(x['successes']+x['failures']+2),successes=x['successes'],failures=x['failures'],scope='operational'))
   issues=[json.loads(x['body']) for x in db.execute('SELECT body FROM issue LIMIT 50')]
 return dict(contract=CONTRACT,revision=f['revision'],factory_pins=f['pins'],factories=fs,pulses=events,memory=memory,routes=routes,neural=neural.summary(directory),scope='Cognição operacional de cálculos puros, não previsão; quatro fábricas/pulsos de execução auditada.',limits='PCA de características de operação e peso por recibos. Reciprocidade tipada revalida parâmetros e cálculo; rede consultiva; sem generalização livre. Histórico reconciliado não é novo processamento.',issues=issues)
