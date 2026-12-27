from pathlib import Path
import os,sys,tempfile,time,json,copy
R=Path(__file__).resolve().parents[1];B=Path(tempfile.gettempdir())
sys.path.insert(0,str(R/'programa/ferramentas'));sys.path.insert(0,str(R/'programa/motores'))
with tempfile.TemporaryDirectory(prefix='qa34-',dir=B) as tmp:
 os.environ['LOCALAPPDATA']=tmp
 import calculos_json as e,receitas_rastreio as rr,formalizacao_adaptativa as fa
 e.HOME=Path(tmp)/'calculos';project=e.projetos.create(e,{'name':'QA format only','types':[next(iter(e.projetos.TYPES))]})
 checks={}
 def ck(k,v):checks[k]=bool(v);assert v,k
 raw={'tasks':{'a':{'task':{'operation':'frequency','values':'[1,2,3]','threshold':'2'}}}}
 good={'a':[{'operacao':'frequencia','valores':[1,2,3],'limiar':2}]}
 z,rec=fa.attempt(e,{'formalization':raw},['a']);ck('composed_transform',z==good and rec['model_used'] and len(rec['attempts'])>10)
 z,rec=fa.attempt(e,{'description':'invent a forecasting model without data'},['a']);ck('no_semantics_invented',z is None and rec['strategies_examined']==10 and rec['outcome']=='skipped')
 z,rec=fa.attempt(e,{'formalization':{'a':[{'operation':'frequency','op':'binomial','values':[1,2,3],'threshold':2}]}},['a']);ck('conflict_rejected',z is None)
 z,rec=fa.attempt(e,{'hint':'EXACT:frequencia(valores=[1,2,3], limiar=2)'},['a']);ck('explicit_safe_call',z==good)
 z,rec=fa.attempt(e,{'hint':'EXACT:__import__("os").system("echo wrong")'},['a']);ck('arbitrary_code_rejected',z is None)
 z,rec=fa.attempt(e,{'formalization':good},['a','b']);ck('no_invented_missing_combination',z is None)
 base={'project':project,'name':'QA','description':'synthetic','config':{},'combinations':[{'id':'a','title':'A','description':'synthetic'}]}
 def st(i,op,**extra):return {'id':i,'title':i,'description':'synthetic fixture','operator':op,**extra}
 def save(i,stages):return rr.save(e,project,{**base,'id':i,'name':i,'stages':stages})
 a=save('a-mixed',[st('adapt','manual',formalization=raw),st('missing','manual'),st('last','calculo_declarativo',calculations=good)])
 b=save('b-no-input',[st('missing','manual')]);c=save('c-native',[st('exact','calculo_declarativo',calculations=good)])
 def terminal(run):
  for _ in range(800):
   v=rr.status(e,project,run['id'])
   if v['state'] in ('complete','complete_with_skips','failed','paused') and not rr._WORKERS.get(str(rr.run_path(e,project,run['id']))):return v
   time.sleep(.025)
  raise TimeoutError('run')
 run=terminal(rr.start(e,project,a['id'],['a']));ck('adapt_skip_continue',run['state']=='complete_with_skips' and run['completed_stages']==2 and run['skipped_stages']==1 and run['processed_stages']==3)
 ck('independent_adapted_receipt',run['receipts'][0]['independent_adapted_checks'] is True and run['receipts'][0]['results']['a'][0]['result']['favoraveis']==2)
 ck('skip_receipt_not_done',run['receipts'][1]['status']=='skipped' and run['receipts'][1]['adaptation']['strategies_examined']==10)
 row=next(x for x in rr.progress(e,project) if x['id']==run['id']);ck('eligible_not_scope',row['stage_percent']==100 and row['scope_percent']==200/3 and row['eligible_stages']==2 and row['total_stages']==3)
 q=rr.queue_start(e,project)
 for _ in range(1000):
  q=rr.queue_status(e,project)
  if q['state'] in ('complete','complete_with_skips','failed'):break
  time.sleep(.05)
 ck('queue_serial_progress',q['state']=='complete_with_skips' and q['finished_recipes']==3 and q['completed_stages']==3 and q['skipped_stages']==2)
 ck('queue_denominator',q['eligible_stages']==3 and q['percent']==100 and q['scope_percent']==60)
 empty=next(x for x in q['entries'] if x['recipe_id']=='b-no-input');row=next(x for x in rr.progress(e,project) if x['id']==empty['run_id']);ck('all_skipped_not_100',row['stage_percent'] is None and row['eligible_stages']==0 and row['completed_stages']==0)
 ck('neural_weight_used',fa.get_model() is not None)
 path=Path(tmp)/'memory'
 a,first=fa.attempt(e,{'formalization':raw},['a'],path)
 newer={'tasks':{'a':{'task':{'operation':'frequency','values':'[4,5,6]','threshold':'5'}}}}
 b,second=fa.attempt(e,{'formalization':newer},['a'],path)
 ck('experience_generalizes_without_reusing_output',second['experience_reused'] and b['a'][0]['valores']==[4,5,6] and a!=b)
 project2=e.projetos.create(e,{'name':'QA pause','types':[next(iter(e.projetos.TYPES))]})
 base['project']=project2
 test=rr.save(e,project2,{**base,'id':'pause-test','name':'pause-test','stages':[st('first','calculo_declarativo',calculations=good),st('second','calculo_declarativo',calculations=good)]})
 original=rr.stage_declarative
 def slow(e,stage,selected,out,n,confirmed=None,routes=None):
  if stage['id']=='first':time.sleep(.6)
  return original(e,stage,selected,out,n,confirmed,routes)
 rr.stage_declarative=slow;q2=rr.queue_start(e,project2)
 for _ in range(100):
  q2=rr.queue_status(e,project2)
  if q2.get('current_run'):break
  time.sleep(.02)
 rr.queue_pause(e,project2)
 for _ in range(300):
  q2=rr.queue_status(e,project2)
  if q2['state']=='paused':break
  time.sleep(.03)
 ck('queue_real_pause',q2['state']=='paused')
 rr.stage_declarative=original;rr.queue_resume(e,project2)
 for _ in range(300):
  q2=rr.queue_status(e,project2)
  if q2['state']=='complete':break
  time.sleep(.03)
 ck('queue_real_resume',q2['state']=='complete' and q2['completed_stages']==2 and q2['skipped_stages']==0)

 proof={'checks':checks,'passed':all(checks.values()),'count':len(checks),'queue':{k:q[k] for k in ('state','total_recipes','finished_recipes','completed_stages','skipped_stages','planned_stages','eligible_stages','percent','scope_percent')},'synthetic_only':True,'no_forecast':True}
 print(json.dumps(proof))