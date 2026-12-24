import json,hashlib,time,sys,zipfile
from pathlib import Path
import numpy as np
from symmetry import run,POLICY
from fixtures import sample
from native.consultar_grafo_mimetismo import load,query
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def save(name,data):
 p=ROOT/name
 with p.open('x',encoding='utf8') as f:f.write(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
 return sha(p.read_bytes())
locks=json.loads((ROOT/'prereg-lock.json').read_bytes())
for p,h in locks.items():assert sha((ROOT/p).read_bytes())==h,p
pre=json.loads((ROOT/'prereg.json').read_bytes());start=time.perf_counter();results=[]
for family in pre['holdout']:
 f=family['family'];amb=f in ('clip','double','blank')
 for i in range(family['n']):
  seed=family['seed_start']+i*pre['seed_step'];label='ambiguity' if amb else 'symmetric' if i%2==0 else 'asymmetric'
  g,truth=sample(seed,f,label);before=sha(g.tobytes())
  # Assert independent exact authored mask in sample() before acquisition. Truth not passed to selectors.
  a,b,c=run(g);assert before==sha(g.tobytes())
  cid=sha(canon(['mrc-symmetry-roi-r1',seed,f,label]).encode())
  results.append({'id':cid,'seed':seed,'family':f,'truth':label,'field_sha256':before,'mask_sha256':sha(truth.tobytes()),'A':a,'B':b,'C':c})
assert len(results)==68 and len({r['seed'] for r in results})==68 and not any(r['seed'] in pre['calibration_seeds'] for r in results)
def metric(rows,k):
 valid=[r for r in rows if r['truth']!='ambiguity'];amb=[r for r in rows if r['truth']=='ambiguity']
 accepted=sum(r[k]['decision']!='abstain' for r in valid);correct=sum(r[k]['decision']==r['truth'] for r in valid)
 return{'valid':len(valid),'accepted':accepted,'correct':correct,'wrong':accepted-correct,'valid_abstain':len(valid)-accepted,'ambiguous':len(amb),'ambiguous_accepted':sum(r[k]['decision']!='abstain' for r in amb),'native_calls':sum(r[k].get('native_calls',0) for r in rows)}
total={k:metric(results,k)for k in 'ABC'}
ood={k:metric([r for r in results if r['family'].startswith('ood')],k)for k in 'ABC'}
groups={x['family']:{k:metric([r for r in results if r['family']==x['family']],k)for k in 'ABC'}for x in pre['holdout']}
B,C=total['B'],total['C'];risk=lambda m:m['wrong']+m['ambiguous_accepted']
gain=(risk(C)<risk(B) and C['accepted']>=B['accepted']-.10*C['valid'])or(C['accepted']-B['accepted']>=.10*C['valid'] and risk(C)<=risk(B))
checks={'ood_coverage_correct':ood['C']['correct']>=24,'no_wrong_valid':C['wrong']==0,'ambiguity_refusal':C['ambiguous_accepted']==0,'gain_over_strong_control':gain,'new_disjoint_scope':True,'original_bytes_unchanged':True}
decision='passes_synthetic_only' if all(checks.values())else'rejected'
proof={'schema':'mrc.spatial-symmetry.proof/1','decision':decision,'checks':checks,'total':total,'ood':ood,'groups':groups,'elapsed_seconds':time.perf_counter()-start,'policy':POLICY,'locks':locks,'scope':'Synthetic numeric geometry, native mirror correlation FFT; no neural weight, data, real image or general classification.'}
proof_sha=save('proof.json',proof)
index={'schema':'mrc.spatial-symmetry.experience/1','decision':decision,'proof_sha256':proof_sha,'source_commit':pre['native_commit'],'training_eligible':False,'cases':results}
index_sha=save('experience-index.json',index)
# Portable evidence graph in native reader schema; no graph/DB insertion or training.
lesson='lesson:roi-multithreshold-symmetry-r1';nodes=[{'id':lesson,'tags':['symmetry-roi-r1'],'decision':decision,'proof_sha256':proof_sha,'training_eligible':False}]
edges=[]
for r in results:
 nodes.append({'id':r['id'],'seed':r['seed'],'family':r['family'],'label':r['truth'],'C_decision':r['C']['decision'],'index_sha256':index_sha})
 edges.append({'from':r['id'],'to':lesson,'kind':'observed-synthetic-case'})
g={'schema':'mimicry-experience-graph/1','nodes':nodes,'edges':edges}
graph_sha=save('experience-graph.json',g)
q=query(load(ROOT/'experience-graph.json'),'symmetry-roi-r1')
assert len(q['lessons'])==1 and len(q['evidence'])==68 and q['neural_training'] is False
save('graph-query-proof.json',{'schema':'mrc.symmetry.graph-query/1','native_readonly_query':True,'lessons':len(q['lessons']),'evidence':len(q['evidence']),'graph_sha256':graph_sha,'experience_index_sha256':index_sha,'neural_training':False,'database_imported':False})
# Archive for private transfer/verification, not a new run; no raster contents.
names=['symmetry.py','fixtures.py','evaluate.py','prereg.json','prereg-lock.json','native/geometria_imagem.py','native/consultar_grafo_mimetismo.py','proof.json','experience-index.json','experience-graph.json','graph-query-proof.json']
with zipfile.ZipFile(ROOT/'MRC-symmetry-roi-r1-checkpoint.zip','x',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for name in names:
  info=zipfile.ZipInfo(name,(2026,12,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,(ROOT/name).read_bytes())
with zipfile.ZipFile(ROOT/'MRC-symmetry-roi-r1-checkpoint.zip')as z:assert z.testzip()is None and all(z.read(n)==(ROOT/n).read_bytes()for n in names)
print(json.dumps({'decision':decision,'checks':checks,'total':total,'ood':ood,'groups':groups,'elapsed_seconds':proof['elapsed_seconds'],'proof_sha':proof_sha,'index_sha':index_sha,'graph_sha':graph_sha,'archive_sha':sha((ROOT/'MRC-symmetry-roi-r1-checkpoint.zip').read_bytes()),'archive_bytes':(ROOT/'MRC-symmetry-roi-r1-checkpoint.zip').stat().st_size,'graph_query_evidence':len(q['evidence'])},ensure_ascii=False))
