"""Originals 10 and 22: descriptive regime and recurrence audit, shared controls.
No number selection, future forecasts, physical causality, or native queue changes.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,json,hashlib,math,pathlib
import numpy as np
from universo_paralelo_mmd_auditoria import observe,uniform,features

WINDOWS=(24,48,96);REPS=999;CHUNK=25;STAGES=('01-entradas','02-extracao','03-cruzamento','04-controles','05-criterio')
SPECS={'version':1,'aggregate_features':['sum','parity','range'],'windows':list(WINDOWS),'signature':'scaled before/after aggregate means and log variance ratios with fixed 0.25 regularizer','score':'L2 norm of six-component signature; max across centers and scales','controls':['row shuffle preserving aggregate cross-feature dependence','uniform draws without replacement transformed to aggregate features'],'replicates':REPS,'two_partition_alpha':.025,'seeds':[3301,3302,4301,4302],'hierarchy':'alarm supported by another scale within half of larger window','recurrence':'fixed cosine >= .90 plus alarms in both partitions; placebo max-signature null comparison','historical_partitions_already_examined':True,'reserve_not_used':True,'no_forecast':True}
def cj(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def dg(x):return hashlib.sha256(cj(x).encode()).hexdigest()
CONTRACT=dg(SPECS)
def atomic(p,x):
 t=p.with_name(p.name+'.pending');assert not t.exists();t.write_text(cj(x),encoding='utf-8');os.replace(t,p)
def scan(a):
 n=len(a);p=np.vstack([np.zeros((1,3)),np.cumsum(a,axis=0)]);q=np.vstack([np.zeros((1,3)),np.cumsum(a*a,axis=0)]);out=[]
 for w in WINDOWS:
  c=np.arange(w,n-w+1);left=(p[c]-p[c-w])/w;right=(p[c+w]-p[c])/w;lv=np.maximum(0.,(q[c]-q[c-w])/w-left*left);rv=np.maximum(0.,(q[c+w]-q[c])/w-right*right);sig=np.concatenate([(right-left)*math.sqrt(w/2),np.log((rv+.25)/(lv+.25))*math.sqrt(w/4)],axis=1);score=np.linalg.norm(sig,axis=1);out.append((w,c,score,sig))
 return out

def maxrecord(scanout):
 candidates=[(float(s.max()),sig[int(s.argmax())]) for _,_,s,sig in scanout];score,vec=max(candidates,key=lambda x:x[0]);return {'max':score,'signature':vec.tolist()}
def nullbatch(mode,seed,off,n,amount,obs):
 g=np.random.default_rng(np.random.SeedSequence([seed,off]));out=[]
 for _ in range(amount):
  a=obs[g.permutation(n)] if mode=='shuffle' else features(uniform(g,n));out.append(maxrecord(scan(a)))
 return out

def pval(null,value):return (1+sum(v['max']>=value for v in null))/(len(null)+1)
def cos(a,b):return float(np.dot(a,b)/max(np.linalg.norm(a)*np.linalg.norm(b),1e-12))

def alarms(a,refs):
 scans=scan(a);maxrec=maxrecord(scans);p=max(pval(refs['shuffle'],maxrec['max']),pval(refs['uniform'],maxrec['max']));alarms=[]
 # family-controlled max threshold chosen before real data; compare across both controls.
 for w,c,s,v in scans:
  for i,x in enumerate(s):
   if max(pval(refs['shuffle'],float(x)),pval(refs['uniform'],float(x)))<=.025:alarms.append((w,int(c[i]),float(x),v[i]))
 hierarchy=sum(any(z[0]!=w and abs(z[1]-center)<=max(w,z[0])//2 for z in alarms) for w,center,_,__ in alarms)
 distinct=[]
 for w,c,score,v in sorted(alarms,key=lambda e:e[2],reverse=True):
  if not any(abs(c-e[1])<=max(w,e[0])//2 for e in distinct):distinct.append((w,c,score,v))
 return {'max_p_family':min(1.,2*p),'alarm_count':len(alarms),'hierarchy_supported_count':hierarchy,'distinct_alarm_count':len(distinct),'median_window_proxy':float(np.median([e[0] for e in distinct])) if distinct else None},distinct

def run(root1,root2,recipe1,recipe2,data,max_chunks=None):
 rs=[json.loads(p.read_text(encoding='utf-8-sig')) for p in (recipe1,recipe2)];assert [r['id'] for r in rs]==['mega-sequencia-10','mega-sequencia-22'] and all(r['config']['holdout']['locked'] for r in rs);obs,h=observe(data);root1.mkdir(parents=True,exist_ok=True);root2.mkdir(parents=True,exist_ok=True);p=root1/'checkpoint.json';state=json.loads(p.read_text()) if p.exists() else {'contract':CONTRACT,'recipe_hashes':[r['sha256'] for r in rs],'source_eligible_sha256':h,'partitions':{}};assert state['contract']==CONTRACT and state['recipe_hashes']==[r['sha256'] for r in rs] and state['source_eligible_sha256']==h;done=0
 for i,(label,ob) in enumerate(obs.items()):
  part=state['partitions'].setdefault(label,{})
  for j,mode in enumerate(('shuffle','uniform')):
   chunks=part.setdefault(mode,[]);off=0
   for c in chunks:assert c['offset']==off and c['receipt']==dg([CONTRACT,label,mode,off,c['records']]);off+=len(c['records'])
   while off<REPS:
    if max_chunks is not None and done>=max_chunks:return {'status':'running','batches':sum(len(c) for a in state['partitions'].values() for c in a.values())}
    z=nullbatch(mode,SPECS['seeds'][i*2+j],off,len(ob),min(CHUNK,REPS-off),ob);chunks.append({'offset':off,'records':z,'receipt':dg([CONTRACT,label,mode,off,z])});off+=len(z);done+=1;atomic(p,state)
 refs={label:{mode:[r for c in batches for r in c['records']] for mode,batches in part.items()} for label,part in state['partitions'].items()};summ={};events={}
 for label,a in obs.items():summ[label],events[label]=alarms(a,refs[label])
 rec=sum(any(cos(x[3],y[3])>=.9 for y in events['validation']) for x in events['discovery']);nullrec={}
 for mode in ('shuffle','uniform'):
  a,b=refs['discovery'][mode],refs['validation'][mode];nullrec[mode]=sum(pval(a,x['max'])<=.025 and pval(b,y['max'])<=.025 and cos(x['signature'],y['signature'])>=.9 for x,y in zip(a,b))
 recurrence={'discovery_distinct_alarms':len(events['discovery']),'validation_distinct_alarms':len(events['validation']),'recurring_signatures':rec,'reference_coincidences':nullrec,'reference_repeats':REPS,'duration_window_proxy_only':True,'criterion_pass':False if rec==0 else None,'no_forecast':True};regime={'partitions':summ,'replicated_alarm_exists':bool(events['discovery'] and events['validation']),'criterion_pass':bool(events['discovery'] and events['validation'] and rec),'no_physical_cause_inferred':True};proofs=[]
 outputs=[{'01-entradas':{'protocol':SPECS,'source_eligible_sha256':h},'02-extracao':summ,'03-cruzamento':recurrence,'04-controles':{'null_max_reps_per_type_partition':REPS,'null_reference_coincidences':nullrec},'05-criterio':{'result':recurrence,'historical_validation_previously_examined':True,'conclusion':'No recurrence if no two-partition alarms; if alarms exist, distinct full recurrence calibration required.'}}, {'01-entradas':{'protocol':SPECS,'source_eligible_sha256':h},'02-extracao':summ,'03-cruzamento':{'hierarchy_by_partition':{k:v['hierarchy_supported_count'] for k,v in summ.items()},'empirical_tail_probabilities_not_posterior':True},'04-controles':{'null_max_reps_per_type_partition':REPS,'null_types':SPECS['controls']},'05-criterio':{'result':regime,'historical_validation_previously_examined':True,'conclusion':'No replicated alteration if no alarm in both fixed partitions.'}}]
 for root,r,out in zip((root1,root2),rs,outputs):
  receipts=[]
  for i,id in enumerate(STAGES,1):
   st=next(s for s in r['stages'] if s['id']==id);name=f'stage-{i:02d}.json';atomic(root/name,{'recipe_id':r['id'],'recipe_sha256':r['sha256'],'stage_id':id,'original_stage_description':st['description'],'contract_sha256':CONTRACT,'native_completed':False,'status':'external_evidence_candidate','output':out[id]});receipts.append({'stage_id':id,'artifact':name,'artifact_sha256':hashlib.sha256((root/name).read_bytes()).hexdigest()})
  proof={'recipe_id':r['id'],'recipe_sha256':r['sha256'],'contract_sha256':CONTRACT,'external_candidate_stages':5,'native_completed':False,'receipts':receipts,'result':out['05-criterio'],'shared_controls_not_independent_of_other_original':True,'native_state_unchanged':True,'reserve_not_used':True};atomic(root/'proof.json',proof);proofs.append(proof)
 return {'proofs':proofs,'shared_checkpoints':sum(len(c) for a in state['partitions'].values() for c in a.values())}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output10',type=pathlib.Path,required=True);p.add_argument('--output22',type=pathlib.Path,required=True);p.add_argument('--recipe10',type=pathlib.Path,required=True);p.add_argument('--recipe22',type=pathlib.Path,required=True);p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--max-chunks',type=int);a=p.parse_args();print(json.dumps(run(a.output10,a.output22,a.recipe10,a.recipe22,a.source,a.max_chunks),sort_keys=True))
