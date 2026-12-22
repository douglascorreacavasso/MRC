"""Scientific retrospective only: never emits per-draw probabilities or numbers."""
import numpy as np
import csv,sys,math,json,hashlib
from pathlib import Path
BASE=math.log(math.comb(60,6))
def load(path):
 raw=Path(path).read_bytes()
 rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines(),delimiter=';'))
 assert [int(r['concurso']) for r in rows]==list(range(1,3098))
 a=np.zeros((len(rows),60),bool)
 for t,r in enumerate(rows):
  k=[int(r[f'd{i}']) for i in range(1,7)]
  assert len(set(k))==6 and min(k)>=1 and max(k)<=60
  a[t,np.array(k)-1]=True
 return a,hashlib.sha256(raw).hexdigest()
def simulate(r,n):
 a=np.zeros((n,60),bool);np.put_along_axis(a,np.argpartition(r.random(a.shape),5,axis=1)[:,:6],True,axis=1);return a
def design(a):
 t=np.arange(32,len(a)); c=np.vstack([np.zeros((1,60)),np.cumsum(a,axis=0)])
 s=(c[t]-c[t-8])/8;l=(c[t]-c[t-32])/32
 return np.stack([a[t-1],a[t-2],s-l,l-.1],axis=-1),a[t]
def train(x,y):
 r=np.random.default_rng(724);w=r.normal(0,.24,(4,5));v=r.normal(0,.18,5)
 for _ in range(4):
  for g in np.array_split(r.permutation(len(x)),18):
   z=np.tanh(x[g]@w);p=1/(1+np.exp(2.1972246-z@v));e=(p-y[g])/(60*len(g))
   dw=np.einsum('ntj,nti->ji',x[g],e[...,None]*v*(1-z*z));dv=np.einsum('nti,nt->i',z,e)
   w-=4*(dw+.0001*w);v-=4*(dv+.0001*v)
 return w,v
def score(x,y,p):
 w,v=p;s=np.tanh(x@w)@v;s-=s.mean(axis=1,keepdims=True);u=np.exp(s)
 c=np.zeros((len(u),7));c[:,0]=1
 for j in range(60):c[:,1:]+=u[:,j,None]*c[:,:-1].copy()
 q=np.ones_like(u)
 for k in range(1,6):q=c[:,k,None]-u*q
 predicted=u*q/c[:,6,None]
 assert np.max(np.abs(predicted.sum(1)-6))<1e-8
 nll=float(np.mean(np.log(c[:,6])-(s*y).sum(1)))
 brier=float(np.mean((predicted-y)**2))
 bins=[]
 for lo,hi in [(0,.09),(.09,.11),(.11,1.01)]:
  mask=(predicted>=lo)&(predicted<hi)
  if mask.any():bins.append(dict(n=int(mask.sum()),pred=float(predicted[mask].mean()),obs=float(y[mask].mean())))
 return dict(n=len(y),nll=nll,nll_delta=nll-BASE,brier=brier,calibration=bins)
def run(a):
 x,y=design(a);i=len(x)*6//10;j=len(x)*8//10;p=train(x[:i],y[:i])
 return score(x[i:j],y[i:j],p),score(x[j:],y[j:],p),p
if __name__=='__main__':
 a,sha=load(sys.argv[1]);v,t,_=run(a);r=np.random.default_rng(148)
 null=[run(simulate(r,len(a)))[1]['nll_delta'] for _ in range(19)]
 x=simulate(r,len(a))
 for i in range(1,len(x)):
  if r.random()<.42:x[i]=x[i-1]
 _,s,p=run(x)
 cp=dict(schema='synthetic-mlp-control-v1',weights=[z.tolist() for z in p])
 raw=json.dumps(cp,sort_keys=True).encode()
 Path('synthetic-checkpoint.json').write_bytes(raw)
 assert all(np.array_equal(y,z) for y,z in zip(p,json.loads(raw)['weights']))
 out=dict(source_sha256=sha,baseline=dict(nll=BASE,brier=.09),fit_n=(len(a)-32)*6//10,validation=v,test=t,
          mc_null_retrained=len(null),mc_p=(1+sum(z<=t['nll_delta'] for z in null))/(1+len(null)),injected_control=s,
          synthetic_checkpoint_sha256=hashlib.sha256(raw).hexdigest(),promoted=False)
 print(json.dumps(out,indent=2))
