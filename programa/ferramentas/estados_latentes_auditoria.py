"""Original 08: two-state latent aggregate density audit, not a prediction model.
Fits only discovery aggregate properties; no number ranking, reserve, or forecast.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,json,hashlib,math,pathlib
import numpy as np
from universo_paralelo_mmd_auditoria import observe
STAGES=('01-entradas','02-extracao','03-cruzamento','04-controles','05-criterio');REPS=499;CHUNK=25
SPEC={'version':1,'observables':['aggregate sum','aggregate parity','aggregate range'],'states_max':2,'model':'two-state diagonal Gaussian HMM as density model only','init':'fixed median split of first aggregate feature; symmetric transition .7/.3','em_iterations':25,'variance_floor':.05,'marginal_reference':'one state Gaussian and equal-emission independent-state mixture','controls':'499 permutations of held-out aggregate rows, parameters frozen; synthetic positive with known states','criterion':'held-out sequence log-density gain over i.i.d. mixture >.01 nat/row, corrected permutation p<=.05, state share difference <=.15, positive control succeeds','no_future_prediction':True,'reserve_not_used':True,'historical_validation_previously_examined':True}
def cj(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def dg(x):return hashlib.sha256(cj(x).encode()).hexdigest()
CONTRACT=dg(SPEC)
def atomic(p,x):
 t=p.with_name(p.name+'.pending');assert not t.exists();t.write_text(cj(x),encoding='utf-8');os.replace(t,p)
def emissions(x,means,var):
 log=-.5*np.sum(np.log(2*np.pi*var[None,:,:])+(x[:,None,:]-means[None,:,:])**2/var[None,:,:],axis=2);m=log.max(axis=1);return np.exp(log-m[:,None]),m

def forward(x,model,posterior=False):
 b,m=emissions(x,model['means'],model['var']);T=model['trans'];pi=model['pi'];n=len(x);a=np.empty((n,2));c=np.empty(n);z=pi*b[0];c[0]=max(z.sum(),1e-300);a[0]=z/c[0]
 for i in range(1,n):
  z=(a[i-1]@T)*b[i];c[i]=max(z.sum(),1e-300);a[i]=z/c[i]
 ll=float(np.sum(np.log(c)+m));
 if not posterior:return ll
 beta=np.ones((n,2));xi=np.zeros((2,2))
 for i in range(n-2,-1,-1):
  beta[i]=T@(b[i+1]*beta[i+1])/c[i+1];v=a[i,:,None]*T*(b[i+1]*beta[i+1])[None,:];xi+=v/max(v.sum(),1e-300)
 g=a*beta;g/=np.maximum(g.sum(axis=1,keepdims=True),1e-300);return ll,g,xi

def fit(x):
 mask=x[:,0]>np.median(x[:,0]);m={'means':np.vstack([x[~mask].mean(0),x[mask].mean(0)]),'var':np.vstack([x[~mask].var(0),x[mask].var(0)])+.05,'trans':np.array([[.7,.3],[.3,.7]]),'pi':np.array([.5,.5])};last=None;steps=0
 for _ in range(SPEC['em_iterations']):
  ll,g,xi=forward(x,m,True);w=np.maximum(g.sum(axis=0),1e-10);means=(g.T@x)/w[:,None];var=np.maximum((g.T@(x*x))/w[:,None]-means*means,.05);trans=(xi+1e-5);trans/=trans.sum(axis=1,keepdims=True);m={'means':means,'var':var,'trans':trans,'pi':np.maximum(g[0],1e-8)};m['pi']/=m['pi'].sum();steps+=1
  if last is not None and abs(ll-last)<1e-5:break
  last=ll
 # Canonical order by aggregate centroid; state identifiers never refer to actual numbers.
 order=np.argsort(m['means'][:,0]);m={k:(v[np.ix_(order,order)] if k=='trans' else v[order]) for k,v in m.items()};ll,g,xi=forward(x,m,True);return m,ll,g,steps

def iid_ll(x,m,w):
 b,z=emissions(x,m['means'],m['var']);return float(np.sum(np.log(np.maximum(b@w,1e-300))+z))
def gaussian_ll(x,mean,var):return float(-.5*np.sum(np.log(2*np.pi*var)+(x-mean)**2/var))
def serial(m):return {k:v.tolist() for k,v in m.items()}
def run(root,recipe,data,max_chunks=None):
 q=json.loads(recipe.read_text(encoding='utf-8-sig'));assert q['id']=='mega-sequencia-08' and q['config']['holdout']['locked'];obs,h=observe(data);d,v=obs['discovery'],obs['validation'];root.mkdir(parents=True,exist_ok=True);p=root/'checkpoint.json';state=json.loads(p.read_text()) if p.exists() else {'contract':CONTRACT,'recipe_sha256':q['sha256'],'source_eligible_sha256':h,'chunks':[]};assert state['contract']==CONTRACT and state['recipe_sha256']==q['sha256'] and state['source_eligible_sha256']==h
 m,ld,gd,steps=fit(d);w=gd.mean(axis=0);frozen=dg(serial(m));ifstate=state.get('frozen_model_hash');assert ifstate is None or ifstate==frozen;state['frozen_model_hash']=frozen;lv,gv,_=forward(v,m,True);iidl=iid_ll(v,m,w);gain=(lv-iidl)/len(v);share_dp=gd.mean(0);share_v=gv.mean(0);off=0
 for c in state['chunks']:assert c['offset']==off and c['receipt']==dg([CONTRACT,frozen,off,c['gains']]);off+=len(c['gains'])
 done=0
 while off<REPS:
  if max_chunks is not None and done>=max_chunks:return {'state':'running','permutations':off}
  g=np.random.default_rng(np.random.SeedSequence([1801,off]));n=min(CHUNK,REPS-off);out=[(forward(v[g.permutation(len(v))],m)-iidl)/len(v) for _ in range(n)];state['chunks'].append({'offset':off,'gains':out,'receipt':dg([CONTRACT,frozen,off,out])});off+=n;done+=1;atomic(p,state)
 perm=[x for c in state['chunks'] for x in c['gains']];pval=(1+sum(x>=gain for x in perm))/(len(perm)+1);g0=gaussian_ll(v,d.mean(0),np.maximum(d.var(0),.05));rng=np.random.default_rng(8191);states=np.zeros(1000,dtype=int)
 for i in range(1,len(states)):states[i]=states[i-1] if rng.random()<.94 else 1-states[i-1]
 syn=rng.normal(0,1,(1000,3));syn[:,0]+=3*states;sm,sl,sg,_=fit(syn[:500]);sw=sg.mean(0);positive=(forward(syn[500:],sm)-iid_ll(syn[500:],sm,sw))/500;share_diff=float(np.max(np.abs(share_dp-share_v)));criteria={'gain_over_iid_gt_001':gain>.01,'permutation_p_corrected_le_005':min(1.,2*pval)<=.05,'state_share_stable':share_diff<=.15,'synthetic_positive_detected':positive>.01};summary={'criterion_pass':all(criteria.values()),'criteria':criteria,'validation_gain_over_same_emission_iid_nats_per_row':gain,'validation_permutation_p_corrected':min(1.,2*pval),'gain_over_one_state_nats_per_row':(lv-g0)/len(v),'discovery_validation_state_share_max_diff':share_diff,'synthetic_positive_gain_nats_per_row':positive,'discovery_em_iterations':steps,'validation_posterior_entropy_mean':float(-np.mean(np.sum(gv*np.log(np.maximum(gv,1e-15)),axis=1))),'historical_validation_previously_examined':True,'prediction_generated':False};outputs={'01-entradas':{'protocol':SPEC,'source_eligible_sha256':h},'02-extracao':{'states':2,'diagonal_emission_model':True,'frozen_model_hash':frozen,'free_parameters':15,'iterations':steps,'validation_posterior_entropy_mean':summary['validation_posterior_entropy_mean']},'03-cruzamento':{'aggregate_state_share_max_diff':share_diff,'frozen_before_validation':True},'04-controles':{'permutations':len(perm),'gain_over_same_emission_iid':gain,'p_family':summary['validation_permutation_p_corrected'],'gain_over_one_state':summary['gain_over_one_state_nats_per_row'],'positive_synthetic_gain':positive},'05-criterio':summary};rec=[]
 for i,id in enumerate(STAGES,1):
  s=next(z for z in q['stages'] if z['id']==id);name=f'stage-{i:02d}.json';atomic(root/name,{'recipe_id':q['id'],'recipe_sha256':q['sha256'],'stage_id':id,'original_stage_description':s['description'],'contract_sha256':CONTRACT,'status':'external_evidence_candidate','native_completed':False,'output':outputs[id]});rec.append({'stage_id':id,'artifact':name,'artifact_sha256':hashlib.sha256((root/name).read_bytes()).hexdigest()})
 proof={'recipe_id':q['id'],'recipe_sha256':q['sha256'],'contract_sha256':CONTRACT,'native_completed':False,'external_candidate_stages':5,'receipts':rec,'checkpoints':len(state['chunks']),'summary':summary,'reserve_not_used':True,'native_state_unchanged':True};atomic(root/'proof.json',proof);return proof
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=pathlib.Path);a.add_argument('--recipe',required=True,type=pathlib.Path);a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--max-chunks',type=int);v=a.parse_args();print(json.dumps(run(v.output,v.recipe,v.source,v.max_chunks),sort_keys=True))
