"""Read-only retrospective experiment CLI. No future prediction/report by number."""
import hashlib,importlib.util,json,sys,tempfile
from pathlib import Path
import numpy as np
from historical_math import load,simulate,design,train,score
PIN='523d6145dbc00cb94c5466cf68c60fd37093d3a7e0e4d182e6e1cc89e88ee8f4'
MASKS={'short-memory':(1,1,0,0),'trailing-residual':(0,0,1,1),'combined':(1,1,1,1)}
SEED=5013;N_NULL=19
def native(path):
 p=Path(path)
 if hashlib.sha256(p.read_bytes()).hexdigest()!=PIN:raise ValueError('unrecognized MRC observer hash')
 spec=importlib.util.spec_from_file_location('mrc_reviewed_observer',p)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m._bh
def summarize(x,y,mask):
 n=len(x);folds=[]
 for i,j in ((n*4//10,n*5//10),(n*5//10,n*6//10),(n*6//10,n*7//10)):
  folds.append(score(x[i:j],y[i:j],train(x[:i],y[:i]))['nll_delta'])
 return float(np.mean(folds))
def pipeline(a):
 x,y=design(a);split=len(x)*75//100
 vals={k:summarize(x*np.array(m),y,m) for k,m in MASKS.items()}
 selected=min(vals,key=vals.__getitem__)
 out={}
 for key,m in MASKS.items():
  z=x*np.array(m); out[key]=score(z[split:],y[split:],train(z[:split],y[:split]))
 return vals,selected,out
def commit(directory,name,weights,previous=None):
 body=dict(schema='mrc.synthetic-checkpoint.v1',origin='injected-control-only',revision=name,previous=previous,weights=[w.tolist() for w in weights])
 raw=json.dumps(body,sort_keys=True).encode()
 p=Path(directory)/(name+'.json')
 with p.open('xb') as f:f.write(raw)
 return hashlib.sha256(raw).hexdigest()
def rollback(directory,expected):
 raw=(Path(directory)/'before.json').read_bytes()
 if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('rollback hash')
 z=json.loads(raw)
 return tuple(np.array(w) for w in z['weights'])
def graph_out(selected,per_variant):
 edges=[]
 for k,mask in MASKS.items():
  edges.extend([[f'hypothesis:{k}','uses','feature:past-only-lags-residuals'],
                [f'hypothesis:{k}','audited-by',f'result:{k}'],
                [f'result:{k}','compared-to','control:uniform-without-replacement']])
 edges.append(['study','chronological-selection',f'hypothesis:{selected}'])
 return dict(edges=edges,results=per_variant)
def run(a,bh):
 rng=np.random.default_rng(SEED)
 val,h,obs=pipeline(a)
 null=[pipeline(simulate(rng,len(a)))[2] for _ in range(N_NULL)]
 worst=np.array([min(t[k]['nll_delta'] for k in MASKS) for t in null])
 raw=[(1+sum(z[k]['nll_delta']<=obs[k]['nll_delta'] for z in null))/(N_NULL+1) for k in MASKS]
 q=bh(raw).tolist()
 results={k:{'validation_delta':val[k],'test':obs[k],'raw_mc_p':raw[i],'bh_exploratory_q':q[i],
             'minT_adjusted_p':float((1+(worst<=obs[k]['nll_delta']).sum())/(N_NULL+1))} for i,k in enumerate(MASKS)}
 injected=simulate(rng,len(a))
 for i in range(1,len(injected)):
  if rng.random()<.42:injected[i]=injected[i-1]
 x,y=design(injected);first=train(x[:len(x)//2],y[:len(x)//2]);now=train(x[:len(x)*3//4],y[:len(x)*3//4])
 with tempfile.TemporaryDirectory() as d:
  b=commit(d,'before',first);c=commit(d,'after',now,b);r=rollback(d,b)
  assert all(np.array_equal(v,w) for v,w in zip(r,first))
 return dict(status='shadow-abstain',action=None,selected=h,seed=SEED,null_retrained=N_NULL,
    native_bh_sha256=PIN,graph=graph_out(h,results),synthetic_control=score(x[len(x)*3//4:],y[len(x)*3//4:],now),
    synthetic_checkpoint=dict(before=b,after=c,rollback=True))
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('usage: research.py public-MRC-CSV verified-padroes_auto.py')
 a,sha=load(sys.argv[1])
 print(json.dumps(dict(source_sha256=sha,**run(a,native(sys.argv[2]))),indent=2))
