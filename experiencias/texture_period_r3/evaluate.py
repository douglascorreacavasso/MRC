import hashlib,json,time,zipfile,os
from pathlib import Path
import numpy as np,cv2
from fixtures import fixture
from selector import decide
from native.consultar_grafo_mimetismo import load,query
p=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def exclusive(path,d):
    with path.open('x',encoding='utf8') as h:json.dump(d,h,indent=2,ensure_ascii=False,allow_nan=False);h.write('\n');h.flush();os.fsync(h.fileno())
    return sha(path.read_bytes())
locks=json.loads((p/'prereg-lock.json').read_bytes())
for k,v in locks.items():assert sha((p/k).read_bytes())==v,k
pre=json.loads((p/'prereg.json').read_bytes())
cv2.setNumThreads(1);assert cv2.__version__=='4.13.0' and np.__version__=='2.3.5'
checkpoint=p/'checkpoints';checkpoint.mkdir(exist_ok=True)
cases=[];newcalls=0;started=time.perf_counter()
for s in range(710000,710060):
    fn=checkpoint/f'{s}.json'
    if fn.exists(): rows=json.loads(fn.read_bytes());assert len(rows)==6
    else:
        rows=[]
        for f in pre['families']:
            g,t,intent=fixture(s,f);h=sha(g.tobytes())
            choices=decide(g);newcalls+=1
            assert h==sha(g.tobytes())
            rows.append({'id':sha(f'mrc-texture-period-r3:{s}:{f}'.encode()),'seed_group':s,'family':f,'input_sha256':h,'observed_truth_px':t,'generator_hidden_design_px':intent if f=='doubled_observed' else None,**choices})
        tmp=checkpoint/f'{s}.tmp'
        exclusive(tmp,rows);os.replace(tmp,fn)
    assert all(r['seed_group']==s for r in rows) and [r['family']for r in rows]==pre['families']
    cases+=rows
assert len(cases)==360 and len({r['id']for r in cases})==360
def metrics(rows,k):
    v=[r for r in rows if r['observed_truth_px'] is not None];a=[r for r in rows if r['observed_truth_px'] is None]
    acc=sum(r[k] is not None for r in v);cor=sum(r[k] is not None and abs(r[k]-r['observed_truth_px'])<=1 for r in v)
    return {'valid':len(v),'accepted':acc,'correct':cor,'wrong':acc-cor,'abstained':len(v)-acc,'coverage':acc/len(v)if v else None,'precision':cor/acc if acc else None,'aperiodic':len(a),'false_accept':sum(r[k] is not None for r in a)}
groups={f:{k:metrics([r for r in cases if r['family']==f],k)for k in 'ABC'}for f in pre['families']}
total={k:metrics(cases,k)for k in 'ABC'};b,c=total['B'],total['C']
bad=lambda x:x['wrong']+x['false_accept']
gates={f+'>=51':groups[f]['C']['correct']>=51 for f in pre['families'][:-1]}
gates.update({'wrong<=3':c['wrong']<=3,'aperiodic_zero':c['false_accept']==0,'strict_B_gain':(bad(c)<bad(b)and c['correct']>=b['correct']-6)or(c['correct']>=b['correct']+6 and bad(c)<=bad(b))})
decision='passes_synthetic_only'if all(gates.values())else'rejected'
proof={'schema':'mrc.texture-period-r3.proof/1','decision':decision,'gates':gates,'total':total,'groups':groups,'actual_native_calls_new':newcalls,'seed_checkpoints':60,'elapsed_s':time.perf_counter()-started,'versions':{'opencv':cv2.__version__,'numpy':np.__version__},'locks':locks,'scope':'Authorial numeric 8-bit patches only; no texture quality/mining, no original design intent recovery, no model training or installed changes.'}
ps=exclusive(p/'proof.json',proof)
ix=exclusive(p/'experience-index.json',{'schema':'mrc.texture-period-r3.experience/1','partition':'holdout_only','training_eligible':False,'decision':decision,'proof_sha256':ps,'cases':cases})
lesson='lesson:texture-period-r3';nodes=[{'id':lesson,'tags':['texture-period-r3'],'decision':decision,'proof_sha256':ps,'training_eligible':False}]
nodes += [{'id':r['id'],'family':r['family'],'seed_group':r['seed_group'],'observed_truth_px':r['observed_truth_px'],'C':r['C'],'index_sha256':ix}for r in cases]
edges=[{'from':r['id'],'to':lesson,'kind':'observed-synthetic-case'}for r in cases]
gs=exclusive(p/'experience-graph.json',{'schema':'mimicry-experience-graph/1','nodes':nodes,'edges':edges})
q=query(load(p/'experience-graph.json'),'texture-period-r3');assert len(q['lessons'])==1 and len(q['evidence'])==360 and q['neural_training']is False
exclusive(p/'graph-query-proof.json',{'schema':'mrc.texture-period-r3.graph-query/1','native_readonly_query':True,'lessons':1,'evidence':360,'graph_sha256':gs,'experience_sha256':ix,'neural_training':False,'database_imported':False})
names=['fixtures.py','selector.py','evaluate.py','prereg.json','prereg-lock.json','native/padroes_textura.py','native/consultar_grafo_mimetismo.py','proof.json','experience-index.json','experience-graph.json','graph-query-proof.json']
names += [f'checkpoints/{s}.json' for s in range(710000,710060)]
zpath=p/'MRC-texture-period-r3-checkpoint.zip'
with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for n in names:
        info=zipfile.ZipInfo(n,(2026,12,24,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,(p/n).read_bytes())
with zipfile.ZipFile(zpath)as z:assert z.testzip()is None and all(z.read(n)==(p/n).read_bytes()for n in names)
print(json.dumps({'proof':proof,'proof_sha256':ps,'experience_sha256':ix,'graph_sha256':gs,'zip_sha256':sha(zpath.read_bytes()),'zip_bytes':zpath.stat().st_size},ensure_ascii=False))
