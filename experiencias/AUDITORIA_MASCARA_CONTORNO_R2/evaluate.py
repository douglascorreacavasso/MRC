import hashlib,json,time,zipfile
from pathlib import Path
import numpy as np
from fixtures import fields
from contour import POLICY,run,iou,cv2
from native.consultar_grafo_mimetismo import load,query
p=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def write(name,d):
 f=p/name
 with f.open('x',encoding='utf8')as h:json.dump(d,h,ensure_ascii=False,indent=2,allow_nan=False);h.write('\n')
 return sha(f.read_bytes())
locks=json.loads((p/'prereg-lock.json').read_bytes())
for k,v in locks.items():assert sha((p/k).read_bytes())==v,k
pre=json.loads((p/'prereg.json').read_bytes());start=time.perf_counter();cases=[]
for family in pre['holdout']:
 for i in range(family['n']):
  seed=family['seed_start']+pre['seed_step']*i;f=family['family'];g,masks,gt,amb=fields(seed,f)
  digest=sha(g.tobytes()+b''.join(m.tobytes() for m in masks)+gt.tobytes())
  overlaps=[iou(m,gt)for m in masks]
  assert amb or overlaps.count(1.)==1,(f,seed,overlaps)
  truth=None if amb else overlaps.index(1.)
  a,b,c=run(g,masks)
  assert digest==sha(g.tobytes()+b''.join(m.tobytes()for m in masks)+gt.tobytes())
  cases.append({'id':sha(f'mrc-mask-contour-r2:{seed}:{f}'.encode()),'seed':seed,'family':f,'truth':truth,'gt_iou':overlaps,'input_sha256':digest,'A':a,'B':b,'C':c})
assert len(cases)==68 and len(set(r['seed']for r in cases))==68
def stats(rows,k):
 valid=[r for r in rows if r['truth']is not None];amb=[r for r in rows if r['truth']is None]
 ac=sum(r[k]['choice']is not None for r in valid);co=sum(r[k]['choice']==r['truth']for r in valid)
 return {'valid':len(valid),'accepted':ac,'correct':co,'wrong':ac-co,'valid_abstain':len(valid)-ac,'ambiguity':len(amb),'ambiguity_accepted':sum(r[k]['choice']is not None for r in amb),'native_calls':sum(r[k].get('native_calls',0)for r in rows)}
groups={f['family']:{k:stats([r for r in cases if r['family']==f['family']],k)for k in 'ABC'}for f in pre['holdout']}
total={k:stats(cases,k)for k in 'ABC'};ood={k:stats([r for r in cases if r['family'].startswith('ood')],k)for k in 'ABC'}
net=lambda x:x['correct']-x['wrong']-x['ambiguity_accepted']
checks={'id_no_loss':groups['id_clean']['C']['correct']>=groups['id_clean']['B']['correct'],'ood_at_least_24':ood['C']['correct']>=24,'no_wrong_increase':total['C']['wrong']<=total['B']['wrong'],'no_ambiguity_accepted':total['C']['ambiguity_accepted']==0,'strict_gain':net(total['C'])>net(total['B']),'disjoint_new_seeds':True,'original_bytes_preserved':True}
decision='passes_synthetic_only' if all(checks.values())else'rejected'
proof={'schema':'mrc.mask-contour.proof/1','decision':decision,'checks':checks,'total':total,'ood':ood,'groups':groups,'net_utility':{k:net(total[k])for k in 'ABC'},'native_numpy_version':np.__version__,'opencv_present':cv2 is not None,'elapsed_seconds':time.perf_counter()-start,'locks':locks,'policy':POLICY,'scope':'Authorial numeric geometry and pre-supplied masks; no object/person recognition, no automatic segmentation or real image, no model or learned weights.'}
ps=write('proof.json',proof)
ind=write('experience-index.json',{'schema':'mrc.mask-contour.experience/1','decision':decision,'proof_sha256':ps,'source_commit':pre['native_commit'],'training_eligible':False,'cases':cases})
lesson='lesson:mask-contour-native-curvature-r2';nodes=[{'id':lesson,'tags':['mask-contour-r2'],'decision':decision,'proof_sha256':ps,'training_eligible':False}]
edges=[]
for r in cases:
 nodes.append({'id':r['id'],'seed':r['seed'],'family':r['family'],'C_decision':r['C']['choice'],'index_sha256':ind})
 edges.append({'from':r['id'],'to':lesson,'kind':'observed-synthetic-case'})
gs=write('experience-graph.json',{'schema':'mimicry-experience-graph/1','nodes':nodes,'edges':edges})
q=query(load(p/'experience-graph.json'),'mask-contour-r2');assert len(q['lessons'])==1 and len(q['evidence'])==68 and q['neural_training']is False
qs=write('graph-query-proof.json',{'schema':'mrc.mask-contour.graph-query/1','native_readonly_query':True,'lessons':1,'evidence':68,'graph_sha256':gs,'experience_index_sha256':ind,'neural_training':False,'database_imported':False})
names=['fixtures.py','contour.py','evaluate.py','prereg.json','prereg-lock.json','native/geometria_imagem.py','native/consultar_grafo_mimetismo.py','proof.json','experience-index.json','experience-graph.json','graph-query-proof.json']
zpath=p/'MRC-mask-contour-r2-checkpoint.zip'
with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for n in names:
  info=zipfile.ZipInfo(n,(2026,12,24,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,(p/n).read_bytes())
with zipfile.ZipFile(zpath)as z:assert z.testzip()is None and all(z.read(n)==(p/n).read_bytes()for n in names)
print(json.dumps({'decision':decision,'checks':checks,'total':total,'ood':ood,'groups':groups,'net':proof['net_utility'],'elapsed':proof['elapsed_seconds'],'proof_sha256':ps,'index_sha256':ind,'graph_sha256':gs,'query_sha256':qs,'zip_sha256':sha(zpath.read_bytes()),'zip_bytes':zpath.stat().st_size},ensure_ascii=False))
