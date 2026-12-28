"""MRC .39 continuous CAIN campaign: finite, checkpointed, no automatic promotion/forecast."""
from pathlib import Path
import threading,time,uuid,json,os
import explorar_cain as X
LOCK=threading.RLock();ACTIVE={};MAX_CYCLES=12;DEFAULT_CYCLES=6;CYCLE_SECONDS=300;CAMPAIGN_SECONDS=2700;LIVE={'running','waiting_resources','pausing','stopping'};HELD=LIVE|{'paused','interrupted','needs_attention'};TERMINAL={'complete','stopped','exhausted'}
def folder(e,p):return X.lane(e,p)
def load(f):return X.read(f/'continuous.json') if (f/'continuous.json').is_file() else None
def save(f,s):
 s['updated']=time.time();X.atomic(f/'continuous.json',s);X.atomic(f/'campaigns'/(s['id']+'.json'),s);return s
def controller_dir(e):return e.HOME/'cain_explore'/'continuous_controller'
def running_thread(f):
 t=ACTIVE.get(str(f));return bool(t and t.is_alive())
def state(e,p):
 f=folder(e,p)
 with LOCK:
  s=load(f)
  if s and s['state'] in LIVE and not running_thread(f):
   d=controller_dir(e);d.mkdir(parents=True,exist_ok=True)
   with e.worker_lock(d) as lease:
    if lease:s.update(state='interrupted',message='Campanha interrompida; retome explicitamente do checkpoint.',pause_requested=False,stop_requested=False);save(f,s)
  return s

def owner(e,exclude=None):
 root=e.HOME/'cain_explore'
 for f in root.glob('*'):
  if f.name==exclude or not (f/'continuous.json').is_file():continue
  try:s=state(e,f.name)
  except (OSError,ValueError,KeyError):continue
  if s and s['state'] in HELD:return {'project':f.name,'state':s['state'],'id':s['id']}
 return None

def manual_permitted(e,p):
 s=state(e,p)
 if s and s['state'] in HELD:raise ValueError('Campanha contínua existente; use seus controles de pausa, retomada ou cancelamento')
 if owner(e,p):raise ValueError('Outra campanha CAIN reservou a lane; pause/cancele a campanha primeiro')

def visible(e,p,s=None):
 f=folder(e,p);s=state(e,p) if s is None else s;lane=X.status(e,p);other=owner(e,p);own=bool(s and s['state'] in HELD)
 if s:
  out={k:s[k] for k in ('id','state','message','cycles_limit','calls_limit','cycle_seconds','deadline_at','started_at','updated','pause_requested','stop_requested','completed_cycles','attempted_cycles','native_calls','scope','rounds') if k in s};out['remaining_cycles']=max(0,s['cycles_limit']-s['attempted_cycles']);job=lane.get('job');live_calls=job['native_calls'] if job and job.get('campaign_id')==s['id'] and not any(r['job_id']==job['id'] for r in s['rounds']) else 0;out['current_cycle_calls']=live_calls;out['confirmed_calls_total']=s['native_calls']+live_calls;out['remaining_calls']=max(0,s['calls_limit']-out['confirmed_calls_total']);out['elapsed_seconds']=max(0,round(time.time()-s['started_at']));out['no_promotion']=True
 else:out=None
 return {'schema':'mrc-cain-continuous-v1','campaign':out,'lane':lane,'can_start':bool(not own and not other and lane['enabled']),'can_pause':bool(s and s['state'] in ('running','waiting_resources')),'can_resume':bool(s and s['state'] in ('paused','interrupted','needs_attention')),'can_stop':bool(own),'manual_allowed':not own and not other,'other_campaign':other,'reason':('Outra campanha detém a lane CAIN' if other else (s['message'] if own else lane['reason']))}

def _launch(e,p,f):
 t=threading.Thread(target=supervisor,args=(e,p,f),name='cain-continuous-'+p[:8],daemon=True);ACTIVE[str(f)]=t;t.start()
def start(e,p,cycles=DEFAULT_CYCLES):
 if type(cycles) is not int or not 2<=cycles<=MAX_CYCLES:raise ValueError('Escolha de 2 a 12 ciclos')
 f=folder(e,p)
 with LOCK:
  s=state(e,p)
  if s and s['state'] in HELD:raise ValueError('Campanha já existente; use Retomar ou Cancelar')
  if owner(e,p):raise ValueError('Outra campanha CAIN reserva a lane')
  if any(t.is_alive() for t in ACTIVE.values()):raise ValueError('Aguarde supervisor atual')
  lane=X.status(e,p)
  if not lane['enabled']:raise ValueError(lane['reason'])
  scope,_=X.scope_for(e,p);now=time.time();s={'version':1,'id':uuid.uuid4().hex,'project':p,'state':'running','message':'Campanha contínua iniciada','cycles_limit':cycles,'calls_limit':cycles*X.MAX_CALLS,'cycle_seconds':CYCLE_SECONDS,'started_at':now,'deadline_at':now+CAMPAIGN_SECONDS,'pause_requested':False,'stop_requested':False,'completed_cycles':0,'attempted_cycles':0,'native_calls':0,'scope':scope,'rounds':[]};save(f,s);_launch(e,p,f);return visible(e,p,s)
def pause(e,p):
 f=folder(e,p)
 with LOCK:
  s=load(f)
  if not s or s['state'] not in ('running','waiting_resources'):raise ValueError('Nenhuma campanha contínua em execução')
  s.update(pause_requested=True,state='pausing',message='Pausando campanha no próximo checkpoint');save(f,s);return visible(e,p,s)
def resume(e,p):
 f=folder(e,p)
 with LOCK:
  s=state(e,p)
  if not s or s['state'] not in ('paused','interrupted','needs_attention'):raise ValueError('Nenhuma campanha para retomar')
  if time.time()>=s['deadline_at']:raise ValueError('Prazo da campanha expirou; cancele e inicie uma nova')
  if other:=owner(e,p):raise ValueError('Outra campanha CAIN reserva a lane')
  if any(t.is_alive() for t in ACTIVE.values()):raise ValueError('Aguarde o supervisor terminar')
  scope,_=X.scope_for(e,p)
  if scope['scope_sha256']!=s['scope']['scope_sha256']:raise ValueError('Dados ou direção mudaram; preserve a campanha anterior e cancele antes de iniciar outra')
  ls=X.status(e,p)['job']
  if ls and ls.get('campaign_id')==s['id'] and ls['state'] in ('paused','interrupted'):X.resume(e,p)
  s.update(state='running',pause_requested=False,stop_requested=False,message='Campanha retomada explicitamente');save(f,s);_launch(e,p,f);return visible(e,p,s)

def stop(e,p):
 f=folder(e,p)
 with LOCK:
  s=state(e,p)
  if not s or s['state'] not in HELD:raise ValueError('Nenhuma campanha para cancelar')
  s.update(state='stopping',stop_requested=True,pause_requested=False,message='Cancelamento solicitado; aguardando checkpoint');save(f,s)
  if not running_thread(f):_launch(e,p,f)
  return visible(e,p,s)

def supervisor(e,p,f):
 d=controller_dir(e);d.mkdir(parents=True,exist_ok=True)
 def change(**kw):
  with LOCK:s=load(f);s.update(kw);return save(f,s)
 def record(job):
  with LOCK:
   s=load(f)
   if any(r['job_id']==job['id'] for r in s['rounds']):return s
   item={'job_id':job['id'],'round':job['round'],'state':job['state'],'complete':job['completed'],'skipped_or_error':job['skipped_or_error'],'cancelled':job.get('cancelled_count',0),'native_calls':job['native_calls'],'total':job['total'],'scope_sha256':job['scope']['scope_sha256'],'promoted':False}
   s['rounds'].append(item);s['attempted_cycles']+=1;s['completed_cycles']+=int(job['state']=='complete');s['native_calls']+=job['native_calls'];return save(f,s)
 try:
  with e.worker_lock(d) as lease:
   if not lease:change(state='interrupted',message='Outro supervisor CAIN ocupa a licença; retome depois');return
   while True:
    with LOCK:s=load(f)
    ls=X.status(e,p)['job'];own=bool(ls and ls.get('campaign_id')==s['id']);
    if s['stop_requested']:
     if own and ls['state'] in ('running','waiting_resources'):
      if not ls.get('pause_requested'):X.pause(e,p)
      time.sleep(.15);continue
     if own and ls['state'] in ('paused','interrupted'):
      try:job=X.cancel_checkpoint(e,p,s['id'])
      except ValueError:time.sleep(.15);continue
      record(job)
     elif own and ls['state'] in ('complete','cancelled'):record(ls)
     change(state='stopped',message='Campanha cancelada; nenhum novo ciclo, recibos/checkpoints preservados',pause_requested=False,stop_requested=False);return
    if s['pause_requested']:
     if own and ls['state'] in ('running','waiting_resources'):
      if not ls.get('pause_requested'):X.pause(e,p)
      time.sleep(.15);continue
     if own and ls['state']=='complete':record(ls)
     worker=X.ACTIVE.get(str(f))
     if worker and worker.is_alive():time.sleep(.15);continue
     change(state='paused',message='Campanha pausada no checkpoint; retome explicitamente',pause_requested=False);return
    if time.time()>=s['deadline_at']:
     if own and ls['state'] in ('running','waiting_resources'):
      if not ls.get('pause_requested'):X.pause(e,p)
      time.sleep(.15);continue
     if own and ls['state']=='complete':record(ls)
     change(state='needs_attention',message='Prazo da campanha expirou; checkpoint preservado. Cancele antes de nova campanha.');return
    if own and ls['state'] in ('running','waiting_resources'):
     target='waiting_resources' if ls['state']=='waiting_resources' else 'running';msg='Rodada em execução; próximo ciclo só após recibo terminal' if target=='running' else 'Aguardando recursos do ciclo'
     if s['state']!=target or s['message']!=msg:change(state=target,message=msg)
     time.sleep(.35);continue
    if own and ls['state'] in ('paused','interrupted'):
     change(state='needs_attention',message='Ciclo interrompido ou limite temporal; checkpoint preservado, retome explicitamente');return
    if own and ls['state']=='complete':
     newly_recorded=not any(r['job_id']==ls['id'] for r in s['rounds']);s=record(ls)
     if newly_recorded and (ls['skipped_or_error'] or not ls['completed']):
      change(state='needs_attention',message='Rodada terminou com erro/abstenção operacional; campanha parou sem repetição automática');return
    if own and ls['state']=='cancelled':record(ls);change(state='stopped',message='Ciclo cancelado');return
    if s['attempted_cycles']>=s['cycles_limit'] or s['native_calls']+X.MAX_CALLS>s['calls_limit']:
     change(state='complete',message='Orçamento finito da campanha concluído; nenhum novo ciclo automático');return
    # Revalidate fixed scope every cycle, not the previously consulted holdout as fresh evidence.
    try:scope,_=X.scope_for(e,p)
    except (ValueError,KeyError,OSError,AssertionError) as ex:change(state='exhausted',message='Dados/recibo insuficientes: '+(str(ex) or 'escopo inválido')[:180]);return
    if scope['scope_sha256']!=s['scope']['scope_sha256']:
     change(state='exhausted',message='Escopo mudou; campanha anterior encerrada sem reutilizar hipótese indevidamente');return
    ram,cpu=X.resources()
    if ram<10.5 or cpu>=55:
     change(state='waiting_resources',message='Aguardando recursos antes de nova rodada');time.sleep(2);continue
    if any(t.is_alive() for t in X.ACTIVE.values()):time.sleep(.2);continue
    # Do not start if the user requested pause/stop while scope was being validated.
    with LOCK:s=load(f)
    if s['pause_requested'] or s['stop_requested']:continue
    try:X.start(e,p,campaign_id=s['id'],expected_scope=s['scope']['scope_sha256'],cycle_seconds=s['cycle_seconds'])
    except (ValueError,KeyError,OSError,AssertionError) as ex:
     msg=str(ex) or 'Falha ao iniciar candidato'
     # The guard may change between supervisor preflight and lane admission: no proposal/call was committed.
     if msg=='Recursos insuficientes; nenhum cálculo iniciado':
      change(state='waiting_resources',message='Recursos mudaram antes da admissão; aguardando sem iniciar/repetir cálculo');time.sleep(2);continue
     change(state='exhausted' if 'Nenhuma proposta nova' in msg else 'needs_attention',message=msg[:240]);return
    change(state='running',message='Nova rodada CAIN admitida; candidatos não repetidos');time.sleep(.1)
 except BaseException as ex:change(state='interrupted',message='Supervisor interrompido; checkpoint preservado: '+str(ex)[:180])
