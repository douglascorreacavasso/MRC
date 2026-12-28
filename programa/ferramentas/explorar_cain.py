"""Permanent CAIN exploration lane. Native MRC aggregate engine; separate state, no predictions."""
from pathlib import Path
import os,sys,json,hashlib,math,sqlite3,contextlib,threading,time,uuid,re,subprocess,shutil,ctypes
import numpy as np
import pesquisa_retrospectiva as M
import projetos_locais as projects
RUNTIME=Path(__file__).resolve().parent/'cain_explore_runtime'
LOCK=threading.RLock();ACTIVE={};CACHE={};REPS=199;CHUNK=25;MAX_CALLS=1600;MAX_ROUNDS=10000
FAMILY={"block_mean":"mean","block_var":"variance","hierarchical":"multiscale","haar":"wavelet","spectrum":"frequency","serial":"lag","cusum":"change","corr_stability":"relation","corr":"relation","partial":"conditional","ablation":"ablation"}

def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def read(f):return json.loads(f.read_text(encoding='utf8'))
def atomic(f,x):
 f.parent.mkdir(parents=True,exist_ok=True);tmp=f.with_name(f.name+'.tmp-'+uuid.uuid4().hex);tmp.write_text(canon(x),encoding='utf8')
 for i in range(10):
  try:os.replace(tmp,f);return
  except PermissionError:time.sleep(.05*(i+1))
 raise OSError('Não foi possível salvar checkpoint')
def sig(s):return json.dumps([s['method'],list(s['features']),s['param'],s['null']],separators=(',',':'))
def lane(e,p):projects.require(e,p);return e.HOME/'cain_explore'/p
def scope_for(e,p):
 project=projects.require(e,p);obj=project.get('objective','');
 if re.search(r'\b(previs[aã]o|prever|aposta[s]?|palpite[s]?|concurso futuro|loteria futura)\b',obj,re.I):raise ValueError('Objetivo prospectivo não suportado; reformule como investigação retrospectiva')
 if p=='mega':
  # Require a verified native result; do not invoke queue-status mutating recovery.
  root=e.HOME/'receitas_rastreio'/'mega';q=read(root/'automatic_queue.json');en=next((i for i in q['entries'] if i['recipe_id']=='mega-retro-035-01a' and i['state']=='complete'),None)
  if not en:raise ValueError('Conclua a análise retrospectiva nativa primeiro')
  if not re.fullmatch(r'[a-f0-9]{32}',en['run_id']):raise ValueError('Recibo nativo inválido')
  folder=root/'runs'/en['run_id'];run=read(folder/'run.json');
  if run['state']!='complete':raise ValueError('Recibo nativo não concluído')
  parts=[];refs=[]
  for bounds,phase in [(M.DISC,'descoberta'),(M.VAL,'validacao')]:
   r=next((z for z in run['receipts'] if z.get('research',{}).get('descriptor',{}).get('phase')==phase),None)
   if not r or Path(r['result_file']).name!=r['result_file'] or sha(folder/r['result_file'])!=r['result_sha256']:raise ValueError('Recibo nativo ausente/corrompido')
   result=r['research'];a,source=M.partition(e,bounds)
   if source!=result['source'] or source['reserved_values_parsed']!=0 or result.get('forecast') is not False:raise ValueError('Fonte histórica não corresponde ao recibo autorizado')
   parts.append(M.features(a));refs.append({'native_result_sha256':r['result_sha256'],'source':source,'protocol':result['descriptor']['protocol']})
  # Use actual verified R35 result receipts as prior evidence, never interpret prior non-significance as prediction.
  family_prior={};verified_prior=0;unavailable_prior=0
  for item in q.get('entries',[]):
   key=item.get('recipe_id','').removeprefix('mega-retro-035-')
   if key not in M.SPECS or M.SPECS[key]['null']=='synthetic' or item.get('state')!='complete':continue
   family=FAMILY.get(M.SPECS[key]['method'])
   if family is None:continue
   try:
    if not re.fullmatch(r'[a-f0-9]{32}',item['run_id']):raise ValueError('invalid run ID')
    rd=root/'runs'/item['run_id'];d=read(rd/'run.json');scores=[]
    if d['state']!='complete':raise ValueError('not complete')
    for phase,ref in zip(('descoberta','validacao'),refs):
     rr=next(z for z in d['receipts'] if z.get('research',{}).get('descriptor',{}).get('phase')==phase)
     if Path(rr['result_file']).name!=rr['result_file'] or sha(rd/rr['result_file'])!=rr['result_sha256']:raise ValueError('bad hash')
     research=rr['research'];descriptor=research['descriptor'];pp=research['output']['p_family_bonferroni']
     if descriptor['protocol']!=key or research['source']!=ref['source'] or research.get('forecast') is not False or not isinstance(pp,(int,float)) or not 0<=pp<=1:raise ValueError('bad prior')
     scores.append(pp)
    f=family_prior.setdefault(family,{'attempted':0,'negative':0});f['attempted']+=1;f['negative']+=int(max(scores)>.05);verified_prior+=1
   except (ValueError,KeyError,StopIteration,OSError):unavailable_prior+=1
  public={'kind':'mega_aggregate','project':p,'objective':'temporal','objective_label':'Alterações temporais de agregados históricos delimitados','scope':'1–2019 descoberta; 2020–2559 previamente consultada; exploração, sem previsão','source_receipts':refs,'rows':[len(x) for x in parts],'columns':7,'reserve_values_parsed':0,'data_role':'authorized_historical_snapshot','family_prior':family_prior,'prior_native_protocols_verified':verified_prior,'prior_native_protocols_unavailable':unavailable_prior}
 else:
  if 'valores' not in project['types']:raise ValueError('Não há série numérica pré-processada compatível neste projeto')
  records=projects.ordinary_sources(e,p);processed={}
  for job in e.jobs(p)[:60]:
   if job['state']!='concluido':continue
   dbpath=e.job_path(job['id'])/'job.sqlite'
   with contextlib.closing(sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True)) as db:
    for spec,result in db.execute('SELECT spec,result FROM tasks WHERE result IS NOT NULL ORDER BY id LIMIT 100'):
     t=json.loads(spec);res=json.loads(result)
     if t.get('operacao')=='analise_fonte' and t.get('projeto')==p and res.get('sha256')==t.get('digest') and res.get('estado')=='exploratorio':
      vals=res.get('resultados',{}).get('valores')
      if isinstance(vals,dict) and vals.get('linhas',0)>=240 and vals.get('colunas_analisadas',0)>=2:processed[(t['digest'],t['ext'])]={'job':job['id'],'result_sha256':hashlib.sha256(result.encode()).hexdigest(),'rows':vals['linhas']}
  if not processed:raise ValueError('Execute primeiro a análise nativa de uma fonte numérica com pelo menos 240 linhas')
  fail=[];parts=None
  for rec in records:
   ident=(rec['digest'],rec['ext']);ref=processed.get(ident)
   if not ref or rec['ext'] not in ('csv','tsv','txt','json') or rec['size']>8*1024**2:continue
   try:
    f=e.HOME/'fontes'/p/(ident[0]+'.'+ident[1]);raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==ident[0]
    for label,rows in projects.tabular_sources(raw,ident[1]):
     it=iter(rows);head=[str(x).strip().casefold() for x in next(it)];positions=[j for j,x in enumerate(head) if x in ('tempo','timestamp','t','indice_temporal','time','time_index')]
     if len(positions)!=1:raise ValueError('Coluna temporal numérica explícita ausente/ambígua')
     ti=positions[0];rows=[]
     for i,row in enumerate(it):
      if i>=20000:raise ValueError('Fonte acima de 20 mil linhas')
      vals=[]
      for j in range(len(head)):
       try:z=float(str(row[j]).replace(',','.')) if not isinstance(row[j],bool) else math.nan
       except (IndexError,ValueError,TypeError):z=math.nan
       vals.append(z)
      rows.append(vals)
     x=np.asarray(rows,float)
     if len(x)<240 or len(x)!=ref['rows'] or not np.all(np.isfinite(x[:,ti])) or not np.all(np.diff(x[:,ti])>0):raise ValueError('Ordem temporal não confirmada, linhas divergentes ou amostra insuficiente')
     cut=max(120,int(.7*len(x)));cut=min(cut,len(x)-120);good=[j for j in range(x.shape[1]) if j!=ti and np.all(np.isfinite(x[:,j])) and np.std(x[:cut,j])>1e-12 and np.std(x[cut:,j])>1e-12][:7]
     if not good:raise ValueError('Nenhuma coluna numérica completa e variável nas duas partições')
     matrix=x[:,good];parts=[matrix[:cut],matrix[cut:]];direction='association' if re.search(r'correla|associa|relaç',obj,re.I) and len(good)>=2 else 'temporal';public={'kind':'numeric_preprocessed','project':p,'objective':direction,'objective_label':('Associação entre variáveis' if direction=='association' else 'Alterações temporais de variáveis'),'scope':'partições contíguas em ordem temporal declarada; já analisadas na fonte, exploração','source_receipts':[{'source_sha256':ident[0],**ref}],'rows':[len(v) for v in parts],'columns':len(good),'reserve_values_parsed':0,'data_role':'user_registered_preprocessed_numeric'};break
    if parts is not None:break
   except (ValueError,AssertionError,StopIteration,OSError) as exc:fail.append(str(exc))
  if parts is None:raise ValueError(f'Fontes pré-processadas sem série temporal compatível: {"; ".join(fail[:2]) or "tipo não suportado"}')
 # Scope digest commits source receipt, typed direction and partition structure; no numeric rows leave receiver.
 public['scope_sha256']=digest(public);return public,parts

def node_path():
 for f in (RUNTIME/'node.exe',Path(sys.executable).resolve().parent/'node.exe'):
  if f.is_file():return str(f)
 if os.name=='nt':
  f=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'nodejs'/'node.exe'
  if f.is_file():return str(f)
 path=shutil.which('node');return path

def resources():
 try:
  import psutil
  return psutil.virtual_memory().available/2**30,psutil.cpu_percent(.15)
 except ImportError:
  if os.name!='nt':return 0,100
  class Memory(ctypes.Structure):_fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in ('total','available','page_total','page_avail','virtual_total','virtual_avail','extended')]
  class FT(ctypes.Structure):_fields_=[('low',ctypes.c_uint32),('high',ctypes.c_uint32)]
  info=Memory();info.length=ctypes.sizeof(info);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info))
  def times():
   a,b,c=FT(),FT(),FT();assert ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(a),ctypes.byref(b),ctypes.byref(c));return [x.low+(x.high<<32) for x in (a,b,c)]
  a=times();time.sleep(.15);b=times();idle,kernel,user=[y-x for x,y in zip(a,b)];return info.available/2**30,100*(1-idle/max(1,kernel+user))

def rpc(msg):
 node=node_path()
 if not node:raise ValueError('Runtime CAIN Node.js não disponível')
 q=subprocess.run([node,str(RUNTIME/'explore.cjs')],input=canon(msg),encoding='utf8',text=True,capture_output=True,timeout=20,creationflags=(subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW) if os.name=='nt' else 0)
 try:result=json.loads(q.stdout)
 except ValueError:raise ValueError('Resposta CAIN inválida')
 if q.returncode or not result.get('ok'):raise ValueError('CAIN: '+str(result.get('error','falha'))[:200])
 return result

def current(folder):
 path=folder/'state.json';return read(path) if path.is_file() else None

def visible(s):
 if s is None:return None
 records=s['records'];done=sum(z['state']=='complete' for z in records);skip=sum(z['state'] in ('skipped','error') for z in records);processed=done+skip;eligible=len(records)-skip
 return {k:s[k] for k in ('round','state','scope','id','updated','pause_requested','native_calls','max_native_calls','budget','message','prior_rounds','proposal_count','campaign_id','deadline_at','pause_reason') if k in s}|{'total':len(records),'completed':done,'skipped_or_error':skip,'processed':processed,'cancelled_count':sum(z['state']=='cancelled' for z in records),'percent':100*processed/max(1,len(records)),'eligible_percent':100*done/max(1,eligible),'records':[{k:z[k] for k in ('id','state','form','family','transformation','parent','parents','error','receipt','summary','phase','controls_completed') if k in z} for z in records],'promoted':False,'scientific_policy':'Exploratory only, no forecast, no promotion, corrected against family and round alpha spending','separate_memory':True}

def status(e,p):
 folder=lane(e,p)
 with LOCK:
  s=current(folder);active=ACTIVE.get(str(folder));busy=any(t.is_alive() for t in ACTIVE.values());
  if s and s['state'] in ('running','waiting_resources') and not(active and active.is_alive()):
   # Existing backend died or another instance owns lane; only call a stale process interrupted when lease is free.
   base=e.HOME/'cain_explore';base.mkdir(parents=True,exist_ok=True)
   with e.worker_lock(base) as acquired:
    if acquired:s.update(state='interrupted',message='Trabalho anterior interrompido; retome do checkpoint.',updated=time.time());atomic(folder/'state.json',s)
 if s and s['state'] in ('running','waiting_resources','paused','interrupted'):return {'eligible':True,'enabled':False,'reason':s['message'],'job':visible(s),'can_resume':s['state'] in ('paused','interrupted'),'can_pause':s['state'] in ('running','waiting_resources'),'global_busy':busy}
 key=(str(e.HOME),p);cx=CACHE.get(key)
 if cx and time.monotonic()-cx[0]<4:eligible,reason,scope=cx[1:]
 else:
  try:
   if not node_path():raise ValueError('Runtime CAIN indisponível')
   scope,_=scope_for(e,p);eligible=True;reason='Dados pré-processados e recibos verificados'
  except (ValueError,FileNotFoundError,KeyError,AssertionError,StopIteration,OSError,sqlite3.Error) as ex:eligible=False;reason=str(ex) or 'Dados ou recibos não confirmados';scope=None
  CACHE[key]=(time.monotonic(),eligible,reason,scope)
 return {'eligible':eligible,'enabled':eligible and not busy,'reason':reason if not busy else 'Outra exploração CAIN está em curso','scope':scope,'job':visible(s),'can_resume':False,'can_pause':False,'global_busy':busy}

def validate_form(f,scope):
 if set(f)!={'method','features','param','null'}:raise ValueError('Campos inválidos')
 method=f['method'];features=f['features'];param=f['param'];n=min(scope['rows']);obj=scope['objective'];allowed={'corr','partial','ablation'} if obj=='association' else {'block_mean','block_var','hierarchical','haar','spectrum','serial','cusum','corr_stability'}
 if method not in allowed or f['null']!=('columns' if obj=='association' else 'rows') or not isinstance(features,list) or len(features)!=len(set(features)) or not all(type(i)==int and 0<=i<scope['columns'] for i in features) or type(param)!=int:raise ValueError('Operador não autorizado')
 req=3 if method in ('partial','ablation') else 2 if method in ('corr','corr_stability') else 1
 if len(features)!=req:raise ValueError('Características incompatíveis')
 if method in ('corr','partial','ablation','cusum'):
  if param!=0:raise ValueError('Parâmetro fora do contrato')
 elif method=='serial':
  if not 1<=param<n//3:raise ValueError('Defasagem inválida')
 elif not 4<=param<=n//2 or param>120:raise ValueError('Janela inválida')
 return f

def start(e,p,campaign_id=None,expected_scope=None,cycle_seconds=None):
 folder=lane(e,p)
 with LOCK:
  s=current(folder)
  if s and s['state'] in ('running','waiting_resources','paused','interrupted'):raise ValueError('Exploração existente; aguarde ou retome')
  if any(t.is_alive() for t in ACTIVE.values()):raise ValueError('Outra exploração CAIN em andamento')
  ram,cpu=resources()
  if ram<10.5 or cpu>=55:raise ValueError('Recursos insuficientes; nenhum cálculo iniciado')
  scope,parts=scope_for(e,p)
  if expected_scope is not None and scope['scope_sha256']!=expected_scope:raise ValueError('Escopo mudou; não iniciar rodada automática')
  if campaign_id is not None and (not re.fullmatch(r'[a-f0-9]{32}',campaign_id) or type(cycle_seconds) is not int or not 1<=cycle_seconds<=300):raise ValueError('Contrato de campanha inválido')
  folder.mkdir(parents=True,exist_ok=True);ledger=read(folder/'ledger.json') if (folder/'ledger.json').is_file() else {'entries':[],'history':[]};roundno=len(ledger['history'])+1
  if roundno>MAX_ROUNDS:raise ValueError('Limite de rodadas')
  memory=read(folder/'memory.json') if (folder/'memory.json').is_file() else {}
  priors=[{'id':k,'form':{n:list(v[n]) if n=='features' else v[n] for n in ('method','features','param','null')}} for k,v in sorted(M.SPECS.items())]
  excludes={sig(x['form']) for x in priors};excludes.update(sig(x) for x in read(RUNTIME/'prior_r20_signatures.json'));excludes.update(x['key'] for x in ledger['entries'] if x['source']==scope['scope_sha256'])
  known={k:dict(v) for k,v in scope.get('family_prior',{}).items()};
  for x in ledger['entries']:
   if x['source']!=scope['scope_sha256']:continue
   f=known.setdefault(x['family'],{'attempted':0,'negative':0});f['attempted']+=1;f['negative']+=int(x.get('outcome') in ('error','skipped') or (x.get('outcome')=='complete' and not x.get('passed_exploratory_threshold',False)))
  # Actual discovery-derived feature role order, low redundancy against previously selected columns.
  x=parts[0];remaining=list(range(x.shape[1]));columns=[]
  while remaining:
   best=min(remaining,key=lambda i:(max([abs(M.corr(x[:,i],x[:,j])) for j in columns] or [0.0]),i));columns.append(best);remaining.remove(best)
  req={'version':1,'round':roundno,'objective':scope['objective'],'columns':columns,'minRows':min(scope['rows']),'excluded':sorted(excludes),'prior':priors,'family_feedback':known,'memory':memory};proposal=rpc({'action':'plan','request':req})['proposal'];records=[];used=set(excludes)
  for c in proposal['candidates']:
   f=validate_form(c['form'],scope)
   if c['key']!=sig(f) or c['key'] in used:raise ValueError('CAIN propôs duplicata')
   used.add(c['key']);records.append({**c,'state':'pending','controls_completed':0,'phase':'pending'})
  g=proposal.get('generalized')
  if g:
   if g['key'] in used or len(g['parents'])!=3 or any(x not in [v['id'] for v in records] for x in g['parents']) or g['threshold'] not in (1,2,3):raise ValueError('Composição inválida')
   rows=[{'row':i,'value':int(sum(bool(i&(1<<j)) for j in range(3))>=g['threshold'])} for i in range(8)]
   if g['rows']!=rows or not all(ast_eval(g['ast'],[bool(z['row']&(1<<j)) for j in range(3)])==bool(z['value']) for z in rows):raise ValueError('Contraprova lógica falhou')
   records.append({**g,'state':'pending','controls_completed':0,'phase':'pending','transformation':'composição CAIN R19 validada'})
  if not records:raise ValueError('Nenhuma proposta nova elegível neste escopo; altere a direção ou acrescente dados reais')
  job=uuid.uuid4().hex;s={'version':1,'id':job,'round':roundno,'state':'running','scope':scope,'request':req,'proposal':proposal,'records':records,'native_calls':0,'max_native_calls':MAX_CALLS,'budget':{'replicates_per_phase':REPS,'max_primitive_calls':MAX_CALLS,'family_alpha':.05/(roundno*(roundno+1)),'family_size':len(records)},'pause_requested':False,'message':'Rodada CAIN iniciada','updated':time.time(),'prior_rounds':roundno-1,'proposal_count':len(records),'memory_before_sha256':digest(memory),'data_scope_sha256':scope['scope_sha256'],'campaign_id':campaign_id,'cycle_seconds':cycle_seconds,'deadline_at':time.time()+cycle_seconds if campaign_id else None,'pause_reason':None}
  ledger['history'].append({'round':roundno,'id':job,'source':scope['scope_sha256']});ledger['entries'] += [{'key':r['key'],'family':r['family'],'source':scope['scope_sha256'],'round':roundno,'outcome':'admitted'} for r in records];atomic(folder/'ledger.json',ledger);atomic(folder/'state.json',s);_launch(e,p,folder,scope,parts);return visible(s)

def ast_eval(a,b,d=0):
 if d>32:raise ValueError('AST excede profundidade')
 if a['op']=='var':return b[a['i']]
 if a['op']=='const':return bool(a['v'])
 if a['op']=='nand':return not(ast_eval(a['a'],b,d+1) and ast_eval(a['b'],b,d+1))
 raise ValueError('AST inválida')

def _launch(e,p,folder,scope,parts):
 t=threading.Thread(target=worker,args=(e,p,folder,scope,parts),daemon=True,name='cain-explore-'+p[:8]);ACTIVE[str(folder)]=t;t.start()

def pause(e,p):
 folder=lane(e,p)
 with LOCK:
  s=current(folder)
  if not s or s['state'] not in ('running','waiting_resources'):raise ValueError('Nenhuma exploração ativa')
  s.update(pause_requested=True,message='Pausa solicitada; salvando checkpoint',updated=time.time());atomic(folder/'state.json',s);return visible(s)

def resume(e,p):
 folder=lane(e,p)
 with LOCK:
  s=current(folder)
  if not s or s['state'] not in ('paused','interrupted'):raise ValueError('Nenhuma exploração para retomar')
  if any(t.is_alive() for t in ACTIVE.values()):raise ValueError('Aguarde o worker atual')
  scope,parts=scope_for(e,p)
  if scope['scope_sha256']!=s['data_scope_sha256']:raise ValueError('Fonte mudou; checkpoint anterior preservado. Não retomar sobre dados diferentes.')
  s.update(state='running',pause_requested=False,message='Retomado do checkpoint',updated=time.time(),pause_reason=None,deadline_at=time.time()+s['cycle_seconds'] if s.get('campaign_id') else None);atomic(folder/'state.json',s);_launch(e,p,folder,scope,parts);return visible(s)

def cancel_checkpoint(e,p,campaign_id):
 folder=lane(e,p)
 with LOCK:
  s=current(folder);worker=ACTIVE.get(str(folder))
  if not s or s.get('campaign_id')!=campaign_id or s['state'] not in ('paused','interrupted') or (worker and worker.is_alive()):raise ValueError('Aguarde o checkpoint de pausa da campanha')
  for z in s['records']:
   if z['state'] not in ('complete','skipped','error'):
    z.update(state='cancelled',phase='não executado; checkpoint preservado',error='Cancelamento solicitado pelo usuário')
  ledger=read(folder/'ledger.json');outcome={z['key']:z['state'] for z in s['records']}
  for item in ledger['entries']:
   if item['round']==s['round']:item['outcome']=outcome.get(item['key'],'unknown')
  atomic(folder/'ledger.json',ledger);s.update(state='cancelled',message='Campanha cancelada; recibos e checkpoint preservados',pause_requested=False,pause_reason='cancelled',updated=time.time());atomic(folder/'state.json',s)
  run=folder/'rounds'/s['id'];run.mkdir(parents=True,exist_ok=True);atomic(run/'round-proof.json',visible(s));return visible(s)

def worker(e,p,folder,scope,parts):
 # Keep native backend priority unchanged; lower priority/affinity for this worker thread only on Windows.
 if os.name=='nt':
  try:
   k=ctypes.windll.kernel32;k.GetCurrentThread.restype=ctypes.c_void_p;h=k.GetCurrentThread();k.SetThreadPriority(ctypes.c_void_p(h),-1)
   # Avoid pinning entire backend; thread-only affinity to its last available core.
   k.SetThreadAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t];k.SetThreadAffinityMask.restype=ctypes.c_size_t;k.SetThreadAffinityMask(h,1<<(min(15,(os.cpu_count() or 1)-1)))
  except Exception:pass
 base=e.HOME/'cain_explore';base.mkdir(parents=True,exist_ok=True)
 def sync(fn):
  with LOCK:
   s=current(folder);fn(s);s['updated']=time.time();atomic(folder/'state.json',s);return s
 def check_pause():
  while True:
   with LOCK:
    s=current(folder)
    if s.get('pause_requested'):
     sync(lambda x:x.update(state='paused',message='Pausado no checkpoint',pause_reason='user'));return False
    if s.get('deadline_at') and time.time()>=s['deadline_at']:
     sync(lambda x:x.update(state='paused',message='Limite temporal do ciclo; checkpoint preservado',pause_reason='cycle_deadline'));return False
   ram,cpu=resources()
   if ram>=10.5 and cpu<55:
    if s['state']=='waiting_resources':sync(lambda x:x.update(state='running',message='Recursos disponíveis; retomado'))
    return True
   sync(lambda x:x.update(state='waiting_resources',message='Aguardando recursos, sem interromper outros cálculos'));time.sleep(2)
 try:
  with e.worker_lock(base) as acquired:
   if not acquired:sync(lambda x:x.update(state='interrupted',message='Outra exploração detém a licença; retome depois'));return
   s=current(folder);run=folder/'rounds'/s['id'];run.mkdir(parents=True,exist_ok=True);seedbase=s['data_scope_sha256']+str(s['round']);
   def compute(form,x,phase,z):
    if z is None:y=x
    else:
     rng=np.random.default_rng(int.from_bytes(hashlib.sha256(f'{seedbase}:{phase}:{z}'.encode()).digest()[:8],'little'))
     y=x[rng.permutation(len(x))] if form['null']=='rows' else np.column_stack([rng.permutation(x[:,j]) for j in range(x.shape[1])])
    value=M.stat(None,y,{**form,'features':tuple(form['features'])})
    if not np.isfinite(value):raise ValueError('Estatística não finita')
    return float(value)
   for idx in range(len(s['records'])):
    s=current(folder);r=s['records'][idx]
    if r['state'] in ('complete','skipped','error'):continue
    if not check_pause():return
    sync(lambda x:x['records'][idx].update(state='running',phase='preparando'))
    try:
     rf=run/(r['id']+'.json');partial=run/(r['id']+'.checkpoint.json');data=read(partial) if partial.is_file() else {'phases':[],'native_calls':0}
     if r['id']=='G':
      parents=[]
      for iid in r['parents']:
       pp=run/(iid+'.json')
       if not pp.is_file():raise ValueError('Composição sem os três recibos parentais; abstenção')
       parent=read(pp);parents.append(parent)
      for j in range(2):
       vals=np.array([a['phases'][j]['controls'] for a in parents]).T;obs=np.array([a['phases'][j]['statistic'] for a in parents]);med=np.median(vals,0);scale=np.maximum(vals.std(0),1e-9);n=4-r['threshold'];scores=np.sort((vals-med)/scale,axis=1)[:,n-1];o=float(np.sort((obs-med)/scale)[n-1]);
       if not ast_eval(r['ast'],[v>=o for v in (obs-med)/scale]):raise ValueError('Composição não corresponde à regra CAIN')
       data['phases'].append({'phase':j,'statistic':o,'controls':scores.tolist(),'p':float((1+(scores>=o).sum())/(REPS+1))})
     else:
      f=validate_form(r['form'],scope)
      for j,x in enumerate(parts):
       if j<len(data['phases']) and data['phases'][j].get('p') is not None:continue
       if j==len(data['phases']):
        data['phases'].append({'phase':j,'statistic':compute(f,x,j,None),'controls':[],'p':None});data['native_calls']+=1;atomic(partial,data);sync(lambda v:v.update(native_calls=sum((read(pf).get('native_calls',0) for pf in run.glob('*.checkpoint.json')))))
       z=data['phases'][j];
       while len(z['controls'])<REPS:
        if not check_pause():return
        for k in range(len(z['controls']),min(REPS,len(z['controls'])+CHUNK)):
         if sum(read(pf).get('native_calls',0) for pf in run.glob('*.checkpoint.json'))>=MAX_CALLS:raise ValueError('Orçamento excedido')
         z['controls'].append(compute(f,x,j,k));data['native_calls']+=1
        atomic(partial,data)
        def update(v):v['records'][idx].update(phase='descoberta' if j==0 else 'validação consultada',controls_completed=sum(len(a['controls']) for a in data['phases']));v['native_calls']=sum(read(pf).get('native_calls',0) for pf in run.glob('*.checkpoint.json'))
        sync(update)
       z['p']=float((1+sum(v>=z['statistic'] for v in z['controls']))/(REPS+1));atomic(partial,data)
     if len(data['phases'])!=2:raise ValueError('Partições não concluídas')
     joint=max(z['p'] for z in data['phases']);p_corr=min(1.,joint*len(s['records']));summary={'p_discovery':data['phases'][0]['p'],'p_validation':data['phases'][1]['p'],'p_bonferroni':p_corr,'alpha_spending_this_round':s['budget']['family_alpha'],'passed_exploratory_threshold':p_corr<=s['budget']['family_alpha'],'promotion':False,'scope':'retrospective/exploratory only, no forecast'}
     payload={'id':r['id'],'key':r['key'],'source_scope_sha256':scope['scope_sha256'],'parents':r.get('parents',[]),'form':r.get('form'),'native_calls':data['native_calls'],'phases':data['phases'],'summary':summary};receipt=digest(payload);payload['receipt']=receipt;atomic(rf,payload)
     if r['id']=='G':
      parent_receipts=[a['receipt'] for a in parents];memory=rpc({'action':'feedback','request':s['request'],'feedback':{'key':r['key'],'receipt':receipt,'rows':r['rows'],'parent_receipts':parent_receipts}})['memory'];atomic(folder/'memory.json',memory)
     sync(lambda x:x['records'][idx].update(state='complete',phase='concluído',controls_completed=2*REPS,receipt=receipt,summary=summary))
    except (ValueError,KeyError,ArithmeticError,OSError,subprocess.TimeoutExpired,AssertionError) as ex:
     kind='skipped' if r['id']=='G' and 'parentais' in str(ex) else 'error';sync(lambda x:x['records'][idx].update(state=kind,error=str(ex)[:240],phase='abstenção' if kind=='skipped' else 'erro; item seguinte'))
   with LOCK:
    s=current(folder);ledger=read(folder/'ledger.json');outcomes={r['key']:r['state'] for r in s['records']}
    for x in ledger['entries']:
     if x['round']==s['round']:
      x['outcome']=outcomes.get(x['key'],'unknown');result=next((z for z in s['records'] if z['key']==x['key']),{});x['passed_exploratory_threshold']=bool(result.get('summary',{}).get('passed_exploratory_threshold',False))
    atomic(folder/'ledger.json',ledger);s.update(state='complete',message='Rodada encerrada; novas propostas em Explorar',pause_requested=False,updated=time.time(),memory_after_sha256=digest(read(folder/'memory.json') if (folder/'memory.json').is_file() else {}));atomic(folder/'state.json',s);atomic(run/'round-proof.json',visible(s))
 except BaseException as ex:
  # Preserve all previous receipts, allow explicit restart; no indefinite blocked state.
  sync(lambda x:x.update(state='interrupted',message='Erro de execução; checkpoint preservado. Retome: '+str(ex)[:200]))
