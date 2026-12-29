"""Original 17: invariância de associações de características agregadas.
Sem ranking de números, previsão, uso da reserva ou alteração de filas nativas.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,json,hashlib,pathlib,math
import numpy as np
from universo_paralelo_mmd_auditoria import observe,uniform,features

PAIRS=((0,1),(0,2),(1,2));NAMES=('soma','paridade','amplitude');ALPHA=.05;B=999;REFERENCE=300;BLOCK=10
STAGES=('01-entradas','02-extracao','03-cruzamento','04-controles','05-criterio')
SPECS={'version':1,'variables':list(NAMES),'pairs':[list(x) for x in PAIRS],'discovery_rows':2018,'validation_rows':540,'epochs_discovery':[673,673,672],'epochs_validation':[270,270],'selection':'all three fixed pairs; discovery Bonferroni 3 tests, freeze before validation; require validation Bonferroni and same sign','stability':'same sign in all five chronological epochs and max-min observed correlation <=0.15; paired block bootstrap CI; descriptive not causal','permutations':B,'bootstrap_reps':B,'bootstrap_block':BLOCK,'control_uniform_reference_reps':REFERENCE,'seeds':{'discovery':7101,'validation':8101,'bootstrap':9101,'uniform_reference':10101},'reference':'uniform unordered sets, aggregate features only','reserve_not_used':True,'not_prediction':True}

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def dg(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
CONTRACT=dg(SPECS)
def atomic(p,x):
 t=p.with_name(p.name+'.pending');assert not t.exists();t.write_text(canonical(x),encoding='utf-8');os.replace(t,p)
def r(x,y):
 x=x-x.mean();y=y-y.mean();den=math.sqrt(float(x@x)*float(y@y));return float(x@y/den) if den else 0.
def perms(a,i,j,seed):
 g=np.random.default_rng(seed);x=a[:,i];y=a[:,j];truth=r(x,y);n=sum(abs(r(x,g.permutation(y)))>=abs(truth) for _ in range(B));return {'r':truth,'p':(1+n)/(B+1),'p_family':min(1.,3*(1+n)/(B+1))}
def boot(a,i,j,seed):
 g=np.random.default_rng(seed);n=len(a);k=math.ceil(n/BLOCK);vals=[]
 for _ in range(B):
  idx=(g.integers(0,n,size=k)[:,None]+np.arange(BLOCK)).reshape(-1)[:n]%n;vals.append(r(a[idx,i],a[idx,j]))
 return {'r':r(a[:,i],a[:,j]),'ci95':[float(x) for x in np.quantile(vals,[.025,.975])]}
def chunks(a,lengths):
 off=0;out=[]
 for k in lengths:out.append(a[off:off+k]);off+=k
 assert off==len(a);return out

def run(root,recipe,data):
 q=json.loads(recipe.read_text(encoding='utf-8-sig'));assert q['id']=='mega-sequencia-17' and q['config']['holdout']['locked'] and all(z in {s['id'] for s in q['stages']} for z in STAGES);shaft=q['sha256'];a,h=observe(data);root.mkdir(parents=True,exist_ok=True); ck=root/'checkpoint.json';state=json.loads(ck.read_text()) if ck.exists() else {'contract':CONTRACT,'recipe_sha256':shaft,'source_eligible_sha256':h,'pairs':{}};assert state['contract']==CONTRACT and state['recipe_sha256']==shaft and state['source_eligible_sha256']==h
 d=a['discovery'];v=a['validation'];epochs=chunks(d,[673,673,672])+chunks(v,[270,270]);
 for idx,(i,j) in enumerate(PAIRS):
  id=f'{NAMES[i]}:{NAMES[j]}'
  if id in state['pairs']:
   c=state['pairs'][id];assert c['receipt']==dg([CONTRACT,id,c['value']]);continue
  disc=perms(d,i,j,7101+idx);frozen=disc['p_family']<ALPHA;val=perms(v,i,j,8101+idx);env=[boot(z,i,j,9101+idx*10+k) for k,z in enumerate(epochs)];sign=1 if disc['r']>=0 else -1;stable=frozen and val['p_family']<ALPHA and sign*val['r']>0 and all(sign*z['r']>0 for z in env) and max(z['r'] for z in env)-min(z['r'] for z in env)<=.15
  rng=np.random.default_rng(10101+idx);refs=[]
  for _ in range(REFERENCE):
   x=features(uniform(rng,len(d)));y=features(uniform(rng,len(v)));refs.append((r(x[:,i],x[:,j]),r(y[:,i],y[:,j])))
  ref=np.array(refs);within_uniform={'discovery_interval95':[float(x) for x in np.quantile(ref[:,0],[.025,.975])],'validation_interval95':[float(x) for x in np.quantile(ref[:,1],[.025,.975])],'discovery_inside':bool(np.quantile(ref[:,0],.025)<=disc['r']<=np.quantile(ref[:,0],.975)),'validation_inside':bool(np.quantile(ref[:,1],.025)<=val['r']<=np.quantile(ref[:,1],.975))};value={'discovery':disc,'frozen':frozen,'validation':val,'epoch_effects':env,'stable_descriptive':stable,'uniform_reference':within_uniform};state['pairs'][id]={'value':value,'receipt':dg([CONTRACT,id,value])};atomic(ck,state)
 pairs={k:z['value'] for k,z in state['pairs'].items()};outputs={'01-entradas':{'protocol':SPECS,'eligible_source_sha256':h},'02-extracao':{k:{'discovery':z['discovery'],'frozen':z['frozen']} for k,z in pairs.items()},'03-cruzamento':{k:{'validation':z['validation'],'epochs':z['epoch_effects'],'stable_descriptive':z['stable_descriptive']} for k,z in pairs.items()},'04-controles':{k:z['uniform_reference'] for k,z in pairs.items()},'05-criterio':{'pairs_stable_descriptive':sum(z['stable_descriptive'] for z in pairs.values()),'stable_pairs_inside_uniform_both':sum(z['stable_descriptive'] and z['uniform_reference']['discovery_inside'] and z['uniform_reference']['validation_inside'] for z in pairs.values()),'causality_claim':False,'prediction_generated':False,'limitations':'aggregate association and marginal uniform reference only; permutation assumes exchangeability, block CI is descriptive; no real causal mechanism established'}};receipts=[]
 for i,id in enumerate(STAGES,1):
  st=next(x for x in q['stages'] if x['id']==id);name=f'stage-{i:02d}.json';atomic(root/name,{'recipe_id':q['id'],'recipe_sha256':shaft,'original_stage_description':st['description'],'stage_id':id,'native_completed':False,'status':'external_evidence_candidate','contract_sha256':CONTRACT,'output':outputs[id]});receipts.append({'stage_id':id,'artifact':name,'artifact_sha256':hashlib.sha256((root/name).read_bytes()).hexdigest()})
 proof={'recipe_id':q['id'],'recipe_sha256':shaft,'native_completed':False,'external_candidate_stages':5,'contract_sha256':CONTRACT,'receipts':receipts,'result_summary':outputs['05-criterio'],'reserve_not_used':True,'native_state_unchanged':True};atomic(root/'proof.json',proof);return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=pathlib.Path);p.add_argument('--recipe',required=True,type=pathlib.Path);p.add_argument('--source',required=True,type=pathlib.Path);a=p.parse_args();print(json.dumps(run(a.output,a.recipe,a.source),sort_keys=True))
