"""Original 07: auditoria descritiva de ondas multiescala em características agregadas.
Não prevê séries futuras nem produz combinações; a reserva permanece excluída.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,json,hashlib,pathlib,math
import numpy as np
from universo_paralelo_mmd_auditoria import observe,uniform,features

BANDS=((4,8),(8,16),(16,32),(32,64));PAIRS=((0,1),(0,2),(1,2));REPS=999;CHUNK=25;NAMES=('soma','paridade','amplitude');STAGES=('01-entradas','02-extracao','03-cruzamento','04-controles','05-criterio')
SPECS={'version':1,'features':list(NAMES),'period_bands':[list(b) for b in BANDS],'partitions':['discovery','validation'],'transform':'center, standardize, Hann window, real FFT','power':'band energy fraction; fixed bands','synchronization':'absolute normalized complex cross spectrum, phase angle of complex cross spectrum','phase_agreement':'absolute wrapped phase difference <= pi/4','test_family_size':24,'alpha':.05,'control_reps':REPS,'control_types':['independent column shuffle preserves marginal distribution','uniform draws without replacement with only aggregate features'],'seeds':[11201,11202,21201,21202],'criterion':'both controls and both partitions corrected p <=.05 plus phase agreement for coherence; no forecast or causal claim','historical_partitions_already_examined':True,'reserve_not_used':True}
def cj(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def dg(x):return hashlib.sha256(cj(x).encode()).hexdigest()
CONTRACT=dg(SPECS)
def atomic(p,x):
 t=p.with_name(p.name+'.pending');assert not t.exists();t.write_text(cj(x),encoding='utf-8');os.replace(t,p)
def metrics(a):
 n=len(a);a=(a-a.mean(axis=0))/np.maximum(a.std(axis=0),1e-9);X=np.fft.rfft(a*np.hanning(n)[:,None],axis=0);freq=np.fft.rfftfreq(n);total=np.sum(np.abs(X[1:])**2,axis=0);out=[];ph=[]
 for lo,hi in BANDS:
  z=X[(freq>=1/hi)&(freq<1/lo)];energy=np.sum(np.abs(z)**2,axis=0);out.extend((energy/np.maximum(total,1e-12)).tolist());ph.extend([None]*3)
  for i,j in PAIRS:
   cross=np.sum(z[:,i]*np.conj(z[:,j]));den=math.sqrt(float(energy[i]*energy[j]));out.append(float(abs(cross)/den) if den else 0.);ph.append(float(np.angle(cross)) if den else 0.)
 return np.asarray(out),ph

def batch(mode,seed,off,n,amount,obs):
 g=np.random.default_rng(np.random.SeedSequence([seed,off]));out=[]
 for _ in range(amount):
  x=np.column_stack([g.permutation(obs[:,j]) for j in range(3)]) if mode=='shuffle' else features(uniform(g,n));out.append(metrics(x)[0].tolist())
 return out

def pvals(ref,observed):return ((1+np.sum(np.asarray(ref)>=observed,axis=0))/(len(ref)+1)).tolist()
def run(root,recipe,data,max_chunks=None):
 r=json.loads(recipe.read_text(encoding='utf-8-sig'));assert r['id']=='mega-sequencia-07' and r['config']['holdout']['locked'];obs,h=observe(data);root.mkdir(parents=True,exist_ok=True);p=root/'checkpoint.json';state=json.loads(p.read_text()) if p.exists() else {'contract':CONTRACT,'recipe_sha256':r['sha256'],'eligible_source_sha256':h,'partitions':{}};assert state['contract']==CONTRACT and state['recipe_sha256']==r['sha256'] and state['eligible_source_sha256']==h;done=0
 for i,(label,ob) in enumerate(obs.items()):
  part=state['partitions'].setdefault(label,{})
  for j,mode in enumerate(('shuffle','uniform')):
   chunks=part.setdefault(mode,[]);off=0
   for c in chunks:assert c['offset']==off and c['receipt']==dg([CONTRACT,label,mode,off,c['values']]);off+=len(c['values'])
   while off<REPS:
    if max_chunks is not None and done>=max_chunks:return {'state':'running','completed_batches':sum(len(c) for a in state['partitions'].values() for c in a.values())}
    v=batch(mode,SPECS['seeds'][i*2+j],off,len(ob),min(CHUNK,REPS-off),ob);chunks.append({'offset':off,'values':v,'receipt':dg([CONTRACT,label,mode,off,v])});off+=len(v);done+=1;atomic(p,state)
 result={}
 for label,ob in obs.items():
  v,phase=metrics(ob);part=state['partitions'][label];ps={mode:pvals([x for c in part[mode] for x in c['values']],v) for mode in ('shuffle','uniform')};joint=[min(1.,24*max(a,b)) for a,b in zip(ps['shuffle'],ps['uniform'])];result[label]={'observations':len(ob),'observed_metrics':v.tolist(),'phase_angles':phase,'p_family':joint,'passes':sum(p<=.05 for p in joint)}
 a,b=result['discovery'],result['validation'];overlap=[i for i,(x,y) in enumerate(zip(a['p_family'],b['p_family'])) if x<=.05 and y<=.05];passing=[]
 for i in overlap:
  p1,p2=a['phase_angles'][i],b['phase_angles'][i];phase_ok=p1 is None or abs(math.atan2(math.sin(p1-p2),math.cos(p1-p2)))<=math.pi/4
  if phase_ok:passing.append(i)
 summary={'family_corrected_discovery_passes':a['passes'],'family_corrected_validation_passes':b['passes'],'overlap_before_phase':len(overlap),'persistent_after_phase_check':len(passing),'reserve_not_used':True,'historical_validation_previously_examined':True,'prediction_generated':False,'interpretation':'Descriptive spectral audit, all bands fixed; not a fresh prospective validation or causal explanation.'};out={'01-entradas':{'protocol':SPECS,'source_eligible_sha256':h},'02-extracao':{k:{'observations':v['observations'],'metrics_count':len(v['observed_metrics'])} for k,v in result.items()},'03-cruzamento':{'coherence_and_band_metrics_per_partition':24,'phase_agreement_required':True},'04-controles':{k:{'family_corrected_passes':v['passes'],'control_replicates_per_type':REPS} for k,v in result.items()},'05-criterio':summary};receipts=[]
 for i,id in enumerate(STAGES,1):
  st=next(s for s in r['stages'] if s['id']==id);name=f'stage-{i:02d}.json';atomic(root/name,{'recipe_id':r['id'],'recipe_sha256':r['sha256'],'stage_id':id,'original_stage_description':st['description'],'contract_sha256':CONTRACT,'native_completed':False,'status':'external_evidence_candidate','output':out[id]});receipts.append({'stage_id':id,'artifact':name,'artifact_sha256':hashlib.sha256((root/name).read_bytes()).hexdigest()})
 proof={'recipe_id':r['id'],'recipe_sha256':r['sha256'],'contract_sha256':CONTRACT,'native_completed':False,'external_candidate_stages':5,'receipts':receipts,'summary':summary,'checkpoints':sum(len(c) for a in state['partitions'].values() for c in a.values()),'native_state_unchanged':True};atomic(root/'proof.json',proof);return proof
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=pathlib.Path);a.add_argument('--recipe',required=True,type=pathlib.Path);a.add_argument('--source',required=True,type=pathlib.Path);a.add_argument('--max-chunks',type=int);v=a.parse_args();print(json.dumps(run(v.output,v.recipe,v.source,v.max_chunks),sort_keys=True))
