"""Original 31: auditor de confiança, prova estatística sequencial civil/sintética.
Não lê sorteios, não faz previsões, não altera receitas/recibos/fila nativos.
Todas as decisões são especificadas antes da primeira simulação.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse, hashlib, json, math, pathlib
import numpy as np

VERSION=1; P0=.1; Q=np.array([.03,.06,.15,.2,.3]); ALPHA=.05; HORIZON=512; TRIALS=5000; CHUNK=250; FAMILY=4
SCENARIOS=[('calibracao_nulo',.1,0.,1,1101),('calibracao_positivo',.2,0.,1,1102),('validacao_nulo_independente',.1,0.,1,2101),('validacao_positivo_independente',.2,0.,1,2102),('adversarial_dependencia',.1,.7,1,2103),('familia_independente',.1,0.,FAMILY,2104)]
STAGES=('01-entradas','02-extracao','03-cruzamento','04-controles','05-criterio')

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
PROTOCOL={'version':VERSION,'null':'Bernoulli condicional p=0.10 por observação','p0':P0,'mixture_q':Q.tolist(),'weights':[.2]*5,'alpha':ALPHA,'horizon':HORIZON,'trials_per_scenario':TRIALS,'chunk':CHUNK,'family_size':FAMILY,'seeds_scenarios':SCENARIOS,'stop_rule':'first e_t >= m/alpha; no stop beyond horizon; family bound Bonferroni','assumption':'conditional null mean p0 and pre-specified mixture; if known violation, abstain','empirical_criterion':'Wilson 95% upper bound <= 0.05 on independent holdout null AND family; positive control detection >= 0.80; adversarial abstention 100%','mode':'synthetic_only','not_forecast':True}
CONTRACT=digest(PROTOCOL)

def wilson(k,n):
 z=1.959963984540054;p=k/n;den=1+z*z/n;center=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;return [max(0.,center-half),min(1.,center+half)]

def trial(p,rho,m,seed,offset,n):
 rng=np.random.default_rng(np.random.SeedSequence([seed,offset]));u=rng.random((n,m,HORIZON));x=u<p
 if rho:
  for t in range(1,HORIZON):x[:,:,t]=u[:,:,t]<(p*(1-rho)+rho*x[:,:,t-1])
 count=np.cumsum(x,axis=2,dtype=np.int16);t=np.arange(1,HORIZON+1);lr=np.zeros((n,m,HORIZON),dtype=np.float64)
 for q in Q:lr+=np.exp(count*np.log(q/P0)+(t-count)*np.log((1-q)/(1-P0)))/len(Q)
 hit=np.any(lr>=m/ALPHA,axis=(1,2));raw=np.any(lr>=1/ALPHA,axis=(1,2));z=(count[:,:,49:]-P0*t[49:])/np.sqrt(P0*(1-P0)*t[49:]);naive=np.any(np.abs(z)>1.959963984540054,axis=(1,2));return {'trials':n,'anytime_raw_rejections':int(hit.sum()),'anytime_unadjusted_family':int(raw.sum()),'reported_valid_rejections':int(hit.sum()) if not rho else 0,'abstained':n if rho else 0,'repeated_naive_rejections':int(naive.sum())}

def atomic_json(p,obj):
 t=p.with_name(p.name+'.pending');assert not t.exists();t.write_text(canonical(obj),encoding='utf-8');os.replace(t,p)

def summary(state,id):
 a=state['scenarios'][id]['chunks']; s={k:sum(c['result'][k] for c in a) for k in a[0]['result']};s['anytime_rate']=s['reported_valid_rejections']/s['trials'];s['anytime_wilson95']=wilson(s['reported_valid_rejections'],s['trials']);s['raw_rate']=s['anytime_raw_rejections']/s['trials'];s['naive_rate']=s['repeated_naive_rejections']/s['trials'];return s

def run(root,recipe,max_chunks=None):
 data=json.loads(recipe.read_text(encoding='utf-8-sig'));assert data['id']=='mega-sequencia-31' and all(x in {s['id'] for s in data['stages']} for x in STAGES);raw_sha=hashlib.sha256(recipe.read_bytes()).hexdigest();sha=data['sha256'];root.mkdir(parents=True,exist_ok=True);p=root/'checkpoint.json';state=json.loads(p.read_text()) if p.exists() else {'contract':CONTRACT,'recipe_id':data['id'],'recipe_sha256':sha,'recipe_bytes_sha256':raw_sha,'scenarios':{},'native_state_unchanged':True};assert state['contract']==CONTRACT and state['recipe_sha256']==sha and state['recipe_bytes_sha256']==raw_sha
 done=0
 for id,v,rho,m,seed in SCENARIOS:
  c=state['scenarios'].setdefault(id,{'chunks':[]});off=0
  for block in c['chunks']:
   assert block['offset']==off and block['receipt']==digest([CONTRACT,id,off,block['result']]);off+=block['result']['trials']
  while off<TRIALS:
   if max_chunks is not None and done>=max_chunks:return {'state':'running','completed_trials':sum(sum(b['result']['trials'] for b in x['chunks']) for x in state['scenarios'].values())}
   out=trial(v,rho,m,seed,off,min(CHUNK,TRIALS-off));c['chunks'].append({'offset':off,'result':out,'receipt':digest([CONTRACT,id,off,out])});off+=out['trials'];done+=1;atomic_json(p,state)
  c['summary']=summary(state,id);atomic_json(p,state)
 s={k:summary(state,k) for k,*_ in SCENARIOS};checks={'holdout_null_upper_le_alpha':s['validacao_nulo_independente']['anytime_wilson95'][1]<=ALPHA,'family_null_upper_le_alpha':s['familia_independente']['anytime_wilson95'][1]<=ALPHA,'positive_control_detection':s['validacao_positivo_independente']['anytime_rate']>=.8,'adversarial_abstention':s['adversarial_dependencia']['abstained']==TRIALS};outputs={
 '01-entradas':{'protocol':PROTOCOL,'contract_sha256':CONTRACT},
 '02-extracao':{k:s[k] for k in ('calibracao_nulo','calibracao_positivo')},
 '03-cruzamento':{'anytime_vs_repeated_naive':{k:{'anytime':v['anytime_rate'],'repeated_naive':v['naive_rate'],'wilson95':v['anytime_wilson95']} for k,v in s.items()},'theory':'Ville inequality for nonnegative likelihood-ratio martingale under conditional null; union bound for family.'},
 '04-controles':{k:s[k] for k in ('validacao_nulo_independente','validacao_positivo_independente','adversarial_dependencia','familia_independente')},
 '05-criterio':{'checks':checks,'passed':all(checks.values()),'claims':'Synthetic calibration only; abstention when assumption violated; no forecast or real-data effect asserted.'}}
 records=[]
 for i,id in enumerate(STAGES,1):
  descriptor=next(z for z in data['stages'] if z['id']==id);out={'recipe_id':data['id'],'recipe_sha256':sha,'stage_id':id,'original_stage_description':descriptor['description'],'status':'external_evidence_candidate','native_completed':False,'contract_sha256':CONTRACT,'output':outputs[id]};name=f'stage-{i:02d}.json';atomic_json(root/name,out);records.append({'stage_id':id,'artifact':name,'artifact_sha256':hashlib.sha256((root/name).read_bytes()).hexdigest()})
 proof={'recipe_id':data['id'],'recipe_sha256':sha,'native_completed':False,'contract_sha256':CONTRACT,'external_candidate_stages':len(records),'receipts':records,'checks':checks,'total_trials':sum(v['trials'] for v in s.values()),'checkpoints':sum(len(v['chunks']) for v in state['scenarios'].values()),'synthetic_only':True,'native_state_unchanged':True};atomic_json(root/'proof.json',proof);return proof
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',type=pathlib.Path,required=True);a.add_argument('--recipe',type=pathlib.Path,required=True);a.add_argument('--max-chunks',type=int);x=a.parse_args();print(json.dumps(run(x.output,x.recipe,x.max_chunks),sort_keys=True))
