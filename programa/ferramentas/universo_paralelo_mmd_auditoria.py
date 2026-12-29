"""Original 24: comparação de distribuições agregadas com universo justo.
Utiliza apenas recortes históricos autorizados anteriores à reserva. Não produz,
seleciona ou classifica combinações para apostas. Não altera a fila nativa.
"""
from __future__ import annotations
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
import argparse,csv,hashlib,json,math,pathlib
import numpy as np

STAGES=('01-entradas','02-extracao','03-cruzamento','04-controles','05-criterio'); REPS=999; CHUNK=15; A=.05/2; N=60; K=6
SPEC={'version':1,'features':['soma centrada pela média teórica 183 e escala finita','contagem de pares centrada em 3 e escala finita','amplitude centrada 5*61/7 e escala fixa 12'],'feature_output':'only_aggregate_features_no_individual_number_results','uniform':'unordered six-element sets without replacement','kernel':'RBF sigma=1 in three pre-specified standardized aggregate features','statistic':'linear-time unbiased MMD with disjoint pairs','synthetic_shift':'add 1 to standardized first feature only; no physical claim','replicates':REPS,'alpha_per_partition':A,'partitions':[['discovery',1,2019,2018],['validation',2020,2559,540]],'seeds':{'calibration':[1101,1102],'holdout_null':[2101,2102],'known_shift':[3101,3102],'real_reference':[4101,4102]},'criterion':'independent null Wilson95 upper <= .05 and positive-shift detection >= .80 in each partition; report historical marginal tests separately; no forecast','reserve_not_read':True}

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
CONTRACT=digest(SPEC)
def atomic(p,x):
 t=p.with_name(p.name+'.pending');assert not t.exists();t.write_text(canonical(x),encoding='utf-8');os.replace(t,p)
def rng(seed,offset=0):return np.random.default_rng(np.random.SeedSequence([seed,offset]))

def uniform(g,count):
 x=np.sort(g.integers(1,61,size=(count,6),dtype=np.int16),axis=1);bad=np.any(np.diff(x,axis=1)==0,axis=1)
 while bad.any():
  x[bad]=np.sort(g.integers(1,61,size=(int(bad.sum()),6),dtype=np.int16),axis=1);bad=np.any(np.diff(x,axis=1)==0,axis=1)
 return x

def features(a):
 assert a.ndim==2 and a.shape[1]==6; v=6*(60-6)/(60-1)*(60**2-1)/12; vp=6*.25*(60-6)/(60-1)
 return np.column_stack(((a.sum(axis=1)-183)/math.sqrt(v),((a%2==0).sum(axis=1)-3)/math.sqrt(vp),(a.max(axis=1)-a.min(axis=1)-5*61/7)/12))

def k(a,b):return np.exp(-np.sum((a-b)**2,axis=1)/2)
def mmd(x,y):
 assert len(x)==len(y) and len(x)%2==0;return float(np.mean(k(x[::2],x[1::2])+k(y[::2],y[1::2])-k(x[::2],y[1::2])-k(x[1::2],y[::2])))

def scores(n,seed,offset,count,shift):
 g=rng(seed,offset);out=[]
 for _ in range(count):
  a=features(uniform(g,n));b=features(uniform(g,n));b[:,0]+=shift;out.append(mmd(a,b))
 return out

def pval(null,value):return (1+sum(x>=value for x in null))/(len(null)+1)
def wilson(k,n):
 z=1.959963984540054;p=k/n;den=1+z*z/n;c=(p+z*z/(2*n))/den;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den;return [max(0.,c-h),min(1.,c+h)]

def observe(file):
 # Read only records <=2559; no reserved values or row-level output.
 out={'discovery':[],'validation':[]};h=hashlib.sha256();expected=1
 with file.open('r',encoding='utf-8-sig',newline='') as f:
  header=f.readline();sep=';' if header.count(';')>header.count(',') else ',';assert next(csv.reader([header],delimiter=sep))==['concurso','d1','d2','d3','d4','d5','d6'];h.update(header.encode())
  for _ in range(2559):
   line=f.readline();assert line
   first=line.split(sep,1)[0];id=int(first)
   assert id==expected;expected+=1;row=next(csv.reader([line],delimiter=sep));a=[int(x) for x in row[1:]];assert len(a)==6 and len(set(a))==6 and all(1<=x<=60 for x in a);out['discovery' if id<=2019 else 'validation'].append(a);h.update(line.encode())
 assert expected==2560
 return {name:features(np.asarray(rows[:len(rows)//2*2],dtype=np.int16)) for name,rows in out.items()},h.hexdigest()

def run(root,recipe,data,max_chunks=None):
 r=json.loads(recipe.read_text(encoding='utf-8-sig'));assert r['id']=='mega-sequencia-24' and [r['config']['holdout'][x] for x in ('discovery','validation')] == [[1,2019],[2020,2559]] and r['config']['holdout']['locked'];assert all(x in {s['id'] for s in r['stages']} for x in STAGES);rsha=r['sha256'];obs,source_read_sha=observe(data);root.mkdir(parents=True,exist_ok=True);p=root/'checkpoint.json';state=json.loads(p.read_text()) if p.exists() else {'contract':CONTRACT,'recipe_sha256':rsha,'source_read_sha256':source_read_sha,'partition_results':{}};assert state['contract']==CONTRACT and state['recipe_sha256']==rsha and state['source_read_sha256']==source_read_sha;done=0
 for idx,(name,_,__,n) in enumerate(SPEC['partitions']):
  cur=state['partition_results'].setdefault(name,{});assert len(obs[name])==n
  for label,shift in [('calibration',0.),('holdout_null',0.),('known_shift',1.)]:
   chunks=cur.setdefault(label,[]);off=0
   for c in chunks:assert c['offset']==off and c['receipt']==digest([CONTRACT,name,label,off,c['scores']]);off+=len(c['scores'])
   while off<REPS:
    if max_chunks is not None and done>=max_chunks:return {'status':'running','completed_batches':sum(len(c) for a in state['partition_results'].values() for c in a.values() if isinstance(c,list))}
    s=scores(n,SPEC['seeds'][label][idx],off,min(CHUNK,REPS-off),shift);chunks.append({'offset':off,'scores':s,'receipt':digest([CONTRACT,name,label,off,s])});off+=len(s);done+=1;atomic(p,state)
 results={}
 for idx,(name,_,__,n) in enumerate(SPEC['partitions']):
  cur=state['partition_results'][name];null=[v for c in cur['calibration'] for v in c['scores']];hold=[v for c in cur['holdout_null'] for v in c['scores']];pos=[v for c in cur['known_shift'] for v in c['scores']];stat=mmd(obs[name],features(uniform(rng(SPEC['seeds']['real_reference'][idx]),n)));fp=sum(pval(null,x)<=A for x in hold);hit=sum(pval(null,x)<=A for x in pos);results[name]={'n':n,'calibration_n':len(null),'holdout_null_n':len(hold),'null_rejection_rate':fp/len(hold),'null_wilson95':wilson(fp,len(hold)),'artificial_shift_detection':hit/len(pos),'real_marginal_mmd':stat,'real_marginal_mc_p':pval(null,stat),'real_family_adjusted_p':min(1.,2*pval(null,stat)),'real_reject_at_family_alpha_05':pval(null,stat)<=A}
 controls={name:{'null_calibration_pass':v['null_wilson95'][1]<=.05,'known_shift_power_pass':v['artificial_shift_detection']>=.8} for name,v in results.items()};out={'01-entradas':{'protocol':SPEC,'contract_sha256':CONTRACT,'eligible_source_sha256':source_read_sha},'02-extracao':{'simulation_receipts':sum(len(c) for a in state['partition_results'].values() for c in a.values()),'repetitions_each':REPS,'known_shift_is_synthetic_not_physical':True},'03-cruzamento':results,'04-controles':controls,'05-criterio':{'calibration_pass':all(all(v.values()) for v in controls.values()),'interpretation':'Comparison of aggregate marginal distributions under stated null only. No physical attribution, no number selection or prediction. If control fails, abstain.'}};receipts=[]
 for i,id in enumerate(STAGES,1):
  stage=next(s for s in r['stages'] if s['id']==id);name=f'stage-{i:02d}.json';a={'recipe_id':r['id'],'recipe_sha256':rsha,'stage_id':id,'original_stage_description':stage['description'],'status':'external_evidence_candidate','native_completed':False,'output':out[id]};atomic(root/name,a);receipts.append({'stage_id':id,'artifact':name,'artifact_sha256':hashlib.sha256((root/name).read_bytes()).hexdigest()})
 proof={'recipe_id':r['id'],'recipe_sha256':rsha,'native_completed':False,'contract_sha256':CONTRACT,'external_candidate_stages':5,'controls':controls,'receipts':receipts,'results':results,'reserve_not_read':True,'prediction_generated':False,'native_state_unchanged':True};atomic(root/'proof.json',proof);return proof
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=pathlib.Path);p.add_argument('--recipe',required=True,type=pathlib.Path);p.add_argument('--source',required=True,type=pathlib.Path);p.add_argument('--max-chunks',type=int);a=p.parse_args();print(json.dumps(run(a.output,a.recipe,a.source,a.max_chunks),sort_keys=True))
