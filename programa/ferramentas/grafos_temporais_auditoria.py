"""Originals 26 and 29: temporal graphs and conditional invariance.
Nodes are three aggregate characteristics, not individual lottery numbers.
Descriptive only; no future evaluation, predictions, or native queue mutation.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,json,hashlib,pathlib,math
import numpy as np
from universo_paralelo_mmd_auditoria import observe,uniform,features
PAIRS=((0,1),(0,2),(1,2));WINDOWS=(128,256);REPS=999;CHUNK=25;STAGES=('01-entradas','02-extracao','03-cruzamento','04-controles','05-criterio')
SPEC={'version':1,'nodes':['aggregate sum','aggregate parity count','aggregate range'],'events':'fixed three bins using thresholds -0.5,+0.5 standardized units','graph':'complete undirected three possible edges, normalized mutual information weights, fixed density','windows':list(WINDOWS),'temporal_graph_change':'maximum edge range across nonoverlapping windows','conditional_graph':'partial correlations after ordinal linear detrend; residual third feature via inverse covariance','epochs':'three fixed discovery epochs plus two fixed validation epochs','partial_stability':'same sign across phases and epochs, range <=.15','controls':['column permutation keeps marginal distributions and fixed graph density','uniform six-element sets transformed to aggregate characteristics'],'repetitions':REPS,'seeds':[5101,5102,6101,6102],'family_correction':'Bonferroni 2 partitions x 10 total fixed statistics; use worst p across controls','alpha':.05,'causal_metadata_absent':True,'historical_validation_previously_examined':True,'no_forecast':True,'reserve_not_used':True}
def cj(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True)
def dg(x):return hashlib.sha256(cj(x).encode()).hexdigest()
CONTRACT=dg(SPEC)
def atomic(p,x):
 t=p.with_name(p.name+'.pending');assert not t.exists();t.write_text(cj(x),encoding='utf-8');os.replace(t,p)
def nmi(a,b):
 n=np.bincount(3*a+b,minlength=9).reshape(3,3).astype(float);p=n/n.sum();x=p.sum(axis=1);y=p.sum(axis=0);expected=np.outer(x,y);use=p>0;return float(np.sum(p[use]*np.log(p[use]/expected[use]))/math.log(3))
def graph(x):
 g=np.digitize(x,[-.5,.5]);return np.array([nmi(g[:,i],g[:,j]) for i,j in PAIRS])
def pc(x):
 t=np.linspace(-1,1,len(x));t=t-t.mean();z=x-x.mean(axis=0);z=z-np.outer(t,(t@z)/(t@t));prec=np.linalg.pinv(np.cov(z,rowvar=False));return np.array([-prec[i,j]/math.sqrt(max(prec[i,i]*prec[j,j],1e-15)) for i,j in PAIRS])
def metrics(a):
 g=graph(a);ch=[]
 for w in WINDOWS:
  gs=np.stack([graph(a[i:i+w]) for i in range(0,len(a)-w+1,w)]);ch.append(float(np.max(np.ptp(gs,axis=0))) if len(gs)>1 else 0.)
 partial=pc(a);epochs=np.array_split(a,3 if len(a)>1000 else 2);ev=np.stack([pc(e) for e in epochs]);instab=float(np.max(np.ptp(ev,axis=0)));# 3 graph edge magnitudes + 2 temporal changes + 3 abs partials + 1 instability + 1 overall graph dynamic
 vals=np.r_[g,ch,np.abs(partial),instab,float(np.linalg.norm(g))];return vals,partial,ev

def batch(mode,seed,off,n,count,obs):
 g=np.random.default_rng(np.random.SeedSequence([seed,off]));out=[]
 for _ in range(count):
  a=np.column_stack([g.permutation(obs[:,j]) for j in range(3)]) if mode=='permute' else features(uniform(g,n));out.append(metrics(a)[0].tolist())
 return out

def run(root1,root2,r1,r2,data,max_chunks=None):
 recipes=[json.loads(x.read_text(encoding='utf-8-sig')) for x in (r1,r2)];assert [q['id'] for q in recipes]==['mega-sequencia-26','mega-sequencia-29'] and all(q['config']['holdout']['locked'] for q in recipes);obs,h=observe(data);root1.mkdir(parents=True,exist_ok=True);root2.mkdir(parents=True,exist_ok=True);p=root1/'checkpoint.json';state=json.loads(p.read_text()) if p.exists() else {'contract':CONTRACT,'recipe_hashes':[r['sha256'] for r in recipes],'eligible_source_sha256':h,'partitions':{}};assert state['contract']==CONTRACT and state['recipe_hashes']==[r['sha256'] for r in recipes] and state['eligible_source_sha256']==h;done=0
 for i,(label,ob) in enumerate(obs.items()):
  part=state['partitions'].setdefault(label,{})
  for j,mode in enumerate(('permute','uniform')):
   chunks=part.setdefault(mode,[]);off=0
   for c in chunks:assert c['offset']==off and c['receipt']==dg([CONTRACT,label,mode,off,c['values']]);off+=len(c['values'])
   while off<REPS:
    if max_chunks is not None and done>=max_chunks:return {'state':'running','completed_batches':sum(len(c) for p0 in state['partitions'].values() for c in p0.values())}
    v=batch(mode,SPEC['seeds'][2*i+j],off,len(ob),min(CHUNK,REPS-off),ob);chunks.append({'offset':off,'values':v,'receipt':dg([CONTRACT,label,mode,off,v])});off+=len(v);done+=1;atomic(p,state)
 results={}
 for label,ob in obs.items():
  vals,partial,epoch=metrics(ob);assert len(vals)==10;refs={mode:np.array([v for c in chunks for v in c['values']]) for mode,chunks in state['partitions'][label].items()};pvals={mode:(1+np.sum(v>=vals,axis=0))/(len(v)+1) for mode,v in refs.items()};p_family=np.minimum(1.,20*np.maximum(pvals['permute'],pvals['uniform']));results[label]={'p_family':p_family,'partial':partial,'epochs':epoch,'graph_passes':int(np.sum(p_family[[0,1,2,3,4,9]]<=.05)),'conditional_passes':int(np.sum(p_family[[5,6,7]]<=.05)),'instability_pass':bool(p_family[8]<=.05)}
 a,b=results['discovery'],results['validation'];graph_idx=[0,1,2,3,4,9];graph_both=[i for i in graph_idx if a['p_family'][i]<=.05 and b['p_family'][i]<=.05];stable=[];epoch=np.vstack([a['epochs'],b['epochs']]);
 for i in range(3):
  sign=1 if a['partial'][i]>=0 else -1
  if a['p_family'][5+i]<=.05 and b['p_family'][5+i]<=.05 and np.all(sign*epoch[:,i]>0) and np.ptp(epoch[:,i])<=.15:stable.append(i)
 gs={'graph_passes_discovery':a['graph_passes'],'graph_passes_validation':b['graph_passes'],'graph_replicates':len(graph_both),'fixed_density':3,'prediction_generated':False};cs={'conditional_passes_discovery':a['conditional_passes'],'conditional_passes_validation':b['conditional_passes'],'conditionally_stable_pairs':len(stable),'chronological_control':'ordinal detrend and third aggregate feature','causal_metadata_missing':True,'causal_claim':False,'prediction_generated':False};common={'protocol':SPEC,'eligible_source_sha256':h};controls={'reps_per_control_per_partition':REPS,'both_controls_required':True,'historical_validation_previously_examined':True};outs=[{'01-entradas':common,'02-extracao':{'fixed_aggregate_nodes':3,'possible_edges':3,'normalized_mutual_information':True},'03-cruzamento':gs,'04-controles':controls,'05-criterio':gs},{'01-entradas':common,'02-extracao':{'conditional_graph_edges':3,'chronological_detrend':True},'03-cruzamento':cs,'04-controles':controls,'05-criterio':cs}];proofs=[]
 for root,r,out in zip((root1,root2),recipes,outs):
  receipts=[]
  for i,id in enumerate(STAGES,1):
   st=next(x for x in r['stages'] if x['id']==id);name=f'stage-{i:02d}.json';atomic(root/name,{'recipe_id':r['id'],'recipe_sha256':r['sha256'],'stage_id':id,'original_stage_description':st['description'],'contract_sha256':CONTRACT,'status':'external_evidence_candidate','native_completed':False,'output':out[id]});receipts.append({'stage_id':id,'artifact':name,'artifact_sha256':hashlib.sha256((root/name).read_bytes()).hexdigest()})
  pr={'recipe_id':r['id'],'recipe_sha256':r['sha256'],'contract_sha256':CONTRACT,'native_completed':False,'external_candidate_stages':5,'receipts':receipts,'summary':out['05-criterio'],'shared_controls_not_independent_originals':True,'native_state_unchanged':True,'reserve_not_used':True};atomic(root/'proof.json',pr);proofs.append(pr)
 return {'proofs':proofs,'shared_checkpoints':sum(len(c) for a in state['partitions'].values() for c in a.values())}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output26',required=True,type=pathlib.Path);a.add_argument('--output29',required=True,type=pathlib.Path);a.add_argument('--recipe26',required=True,type=pathlib.Path);a.add_argument('--recipe29',required=True,type=pathlib.Path);a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--max-chunks',type=int);v=a.parse_args();print(json.dumps(run(v.output26,v.output29,v.recipe26,v.recipe29,v.source,v.max_chunks),sort_keys=True))
