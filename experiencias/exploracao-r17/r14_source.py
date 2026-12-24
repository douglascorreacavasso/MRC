import os, sys, pathlib, time, math, itertools, json, hashlib, platform
import numpy as np
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P/'r13'))
import run_r13 as old
F=('atan_plateau','log_hump','poly_skew','sinc')
N={'alto':(.0043,.010),'baixo':(.0011,.0038),'quase_limpo':(.0002,.0005)}
R={'alto':(.50,.65),'baixo':(0,.15),'medio':(.25,.40)}
S={'fit':(410000,16),'dev':(420000,12),'reserve':(430000,20)}
CL=('noisy','local','broad','impulse','missing','clean')
PS=(.90,.925,.95,.975,.99); QS=(.95,.975,.99)
BASE=('B0','B1','B2')
def units(part):
 start,reps=S[part]
 for cl in CL:
  for f,n,r,sub,mag,rep in itertools.product(F, sorted(N) if cl!='clean' else ['none'], sorted(R) if cl!='clean' else ['none'], ['bipolar','unilateral'] if cl=='local' else ['none'], ['grande','pequena'] if cl=='local' else ['none'], range(reps)):
   yield start,cl,f,n,r,sub,mag,rep
   start+=1
def gen(seed,cl,f,n,r,sub,mag):
 rng=np.random.Generator(np.random.PCG64(seed))
 t=np.cumsum(np.r_[0,rng.uniform(.58,1.42,56)]);t=2*t/t[-1]-1
 a=rng.uniform(.31,.43);b=rng.uniform(.25,.44)
 if f=='sinc':w=a+b*np.sinc(.9*t)
 elif f=='poly_skew':w=a+b*(1-.42*t*t-.40*t**4+.10*t**3)
 elif f=='atan_plateau':
  k=rng.uniform(2,3.5);w=a+b*(np.arctan(k*(.8-t))+np.arctan(k*(.8+t)))/math.pi
 else:w=a+b*np.log1p(rng.uniform(1.5,3.5)*(1-t*t))
 xy=np.c_[-w,w]
 if cl!='clean':
  sigma=rng.uniform(*N[n],size=2);rho=rng.uniform(*R[r],size=2);e=rng.normal(size=(57,2))
  for j in range(1,57):e[j]=rho*e[j-1]+np.sqrt(1-rho*rho)*e[j]
  xy+=e*sigma*(1+.65*t*t)[:,None]
 if cl=='local':
  i=int(rng.integers(10,47));width=rng.uniform(.055,.12)
  def bump(center):
   d=(t-center)/width;return np.where(abs(d)<1,.5*(1+np.cos(math.pi*d)),0.)
  b=bump(t[i]);b=b-bump(t[i]+.115) if sub=='bipolar' else b
  xy[:,int(rng.integers(0,2))]+=rng.choice([-1,1])*rng.uniform(*((.050,.075) if mag=='grande' else (.020,.035)))*b
 elif cl=='broad':
  center=rng.uniform(-.28,.28);width=rng.uniform(.16,.34)
  xy[:,int(rng.integers(0,2))]+=rng.choice([-1,1])*rng.uniform(.018,.035)*np.exp(-.5*((t-center)/width)**2)
 elif cl=='impulse':
  xy[int(rng.integers(7,50)),int(rng.integers(0,2))]+=rng.choice([-1,1])*rng.uniform(.12,.20)
 elif cl=='missing':
  xy=xy.tolist();xy[int(rng.integers(7,50))][int(rng.integers(0,2))]=None
 return t,xy.tolist() if isinstance(xy,np.ndarray) else xy
def static():
 out=[]
 for k in (2,3,4):
  u=np.linspace(-1,1,2*k+1);span=4*k+1;W=[]
  for v in (np.ones_like(u),1-abs(u),np.exp(-.5*(u/.55)**2)):
   W.append(np.r_[np.full(k,-1/(2*k)),v/v.sum(),np.full(k,-1/(2*k))])
  bi=np.sin(math.pi*u);bi-=bi.mean();bi/=abs(bi).sum();W.append(np.r_[np.zeros(k),bi,np.zeros(k)])
  W=np.array(W);row=np.arange(58-span)[:,None];j=np.arange(57)[None,:]
  outmask=(j<row-1)|(j>row+span);pair=outmask[:,:-1]&outmask[:,1:]
  assert np.min(pair.sum(axis=1))>=24
  dist=abs(np.arange(span)[:,None]-np.arange(span)[None,:])
  # precompute template autocorrelations by distance for faster exact w'Rw
  coeff=np.array([[np.sum((w[:,None]*w[None,:])[dist==d]) for d in range(span)] for w in W])
  out.append((k,span,W,outmask,pair,coeff))
 return out
def new_score(t,xy,curv,cache):
 a=np.array(xy);res=a.sum(axis=1);d=np.diff(res);best=-1.;winner=None
 for k,span,W,om,pm,coeff in cache:
  ext=np.where(om,res,np.nan);median=np.nanmedian(ext,axis=1)
  dev=ext-median[:,None];clip=3*np.nanmedian(abs(dev),axis=1);dev=np.nan_to_num(np.clip(dev,-clip[:,None],clip[:,None]),nan=0.)
  x=np.where(pm,dev[:,:-1],0);y=np.where(pm,dev[:,1:],0)
  den=np.sqrt((x*x).sum(axis=1)*(y*y).sum(axis=1));rho=np.clip(np.divide((x*y).sum(axis=1),den,out=np.zeros_like(den),where=den>1e-14),-.6,.8)
  ds=np.where(pm,d,np.nan);dm=np.nanmedian(ds,axis=1);mad=np.nanmedian(abs(ds-dm[:,None]),axis=1)
  sigma=np.maximum(.0005,1.4826*mad/np.sqrt(2)/np.sqrt(1-rho))
  norm=np.sqrt(np.maximum(1e-9,(rho[:,None]**np.arange(span))@coeff.T))*sigma[:,None]
  mat=abs(np.lib.stride_tricks.sliding_window_view(res,span)@W.T)/norm
  col,row=np.unravel_index(np.argmax(mat.T),mat.T.shape);v=float(mat[row,col])
  if v>best:best=v;winner=(int(row+2*k),float(sigma[row]),k,int(col),int(row))
 center,sigma,k,col,row=winner
 c=[]
 for shift in (-3,0,3):
  i=max(4,min(52,center+shift));u=curv.estimate(t.tolist(),(-a[:,0]).tolist(),t.tolist(),i,True);v=curv.estimate(t.tolist(),a[:,1].tolist(),t.tolist(),i,True)
  c.append(None if u is None or v is None else abs(u-v))
 return {'local':best,'curv':None if None in c else float(max(c)/sigma),'window':winner,'calls':6}
def summarize(rows, keys=('A','B0','B1','B2','C')):
 return {key:{'n':len(rows),'cert':sum(z['decisions'][key] for z in rows),'rate':sum(z['decisions'][key] for z in rows)/len(rows) if rows else None,'wilson':old.wilson(sum(z['decisions'][key] for z in rows),len(rows))} for key in keys}
def fit_new(rows,cal):
 raw=[z for z in rows if z['truth_symmetric'] and z['reason']=='valid' and z['raw']['curv_score'] is not None and z['new']['curv'] is not None]
 out={}
 for group in cal['strata']:
  def member(z):
   if group=='pooled':return True
   q=z['raw'];base=old.scale_group(q,cal['scale_cut'])
   if group==base:return True
   return group.startswith(base+'_') and group.endswith('_lo' if q['resid_rho']<=cal['rho_cuts'][base] else '_hi')
  selected=[z['new'] for z in raw if member(z)]
  if len(selected)>=40:out[group]={'n':len(selected),'local':{str(p):old.qtile([z['local'] for z in selected],p) for p in PS},'curv':{str(q):old.qtile([z['curv'] for z in selected],q) for q in QS}}
 assert 'pooled' in out
 return out
def apply(rows,cal,lim,p,q):
 for z in rows:
  d=old.decide(z,cal);new=z['new'];d['C']=False
  if d['B2'] and d['A'] and new and new['curv'] is not None:
   group=old.observed_group(z['raw'],cal);th=lim.get(group,lim.get(group.split('_')[0],lim['pooled']))
   v=new['local'];d['C']=not(v>th['local'][str(p)] or (v>th['local'][str(.90)] and new['curv']>th['curv'][str(q)]))
  z['decisions']=d
def assess(rows,part,ref):
 pos=[z for z in rows if z['truth_symmetric']];local=[z for z in rows if z['class']=='local'];defects=[z for z in rows if z['class'] in ('local','broad')]
 po=summarize(pos);lo=summarize(local);de=summarize(defects);checks={};groups={};margin={};cells={}
 rec=.88 if part=='fit' else .85;loss=.08 if part=='fit' else .10;fpr=.08 if part=='fit' else .10
 for field,values in [('family',F),('rho',sorted(R))]:
  for a,b in itertools.product(values,sorted(N)):
   subset=[z for z in pos if z[field]==a and z['noise']==b];name=f'{field}:{a}/noise:{b}';m=summarize(subset);groups[name]=m
   checks[name+'/coverage']=m['C']['rate']>=rec;checks[name+'/loss']=max(m[k]['rate'] for k in BASE)-m['C']['rate']<=loss+1e-12
 for f in F:
  name='clean/'+f;m=summarize([z for z in pos if z['class']=='clean' and z['family']==f]);groups[name]=m
  checks[name+'/coverage']=m['C']['rate']>=rec;checks[name+'/loss']=max(m[k]['rate'] for k in BASE)-m['C']['rate']<=loss+1e-12
 checks['local_fpr']=lo['C']['rate']<=fpr;checks['aggregate_fpr']=de['C']['rate']<=fpr
 checks['subset']=all(not z['decisions']['C'] or z['decisions']['B2'] for z in rows)
 for cl in ('impulse','missing'):checks[cl+'_zero']=not any(z['decisions']['C'] for z in rows if z['class']==cl)
 if part!='fit':
  checks['overall_positive']=po['C']['rate']>=.85
  checks['defect_gain']=de[ref]['cert']>0 and de['C']['cert']<=.75*de[ref]['cert']
  for field,vs in [('family',F),('noise',sorted(N)),('rho',sorted(R)),('class',('local','broad')),('subtype',('bipolar','unilateral')),('magnitude',('grande','pequena'))]:
   for v in vs:
    name=f'{field}/{v}';m=summarize([z for z in defects if z[field]==v]);margin[name]=m;checks[name+'/no_increase']=m['C']['cert']<=m[ref]['cert']
  if part=='reserve':
   checks['wilson_pos']=po['C']['wilson'][0]>=.85;checks['wilson_local']=lo['C']['wilson'][1]<=.10;checks['wilson_aggregate']=de['C']['wilson'][1]<=.10
  by={}
  for z in rows:
   key='/'.join(str(z[k]) for k in ('class','family','noise','rho','subtype','magnitude'));by.setdefault(key,[]).append(z)
  cells={k:summarize(v) for k,v in by.items()}
 return {'pass':all(checks.values()),'checks':checks,'positives':po,'local':lo,'defects':de,'positive_groups':groups,'defect_margins':margin,'cells':cells}
def run():
 start=time.monotonic();lock=json.loads((P/'prereg-lock.json').read_text());assert lock['runner_sha']==old.filehash(P/'run_r14.py');assert lock['protocol_sha']==old.filehash(P/'MRC_MRCF_R14_PROPOSTA_PREREG_NAO_APROVADA.md');assert lock['old_runner_sha']==old.filehash(P/'r13/run_r13.py')
 o=P/'output';o.mkdir();cache=static()
 mrc=old.mod('mrc_native',old.MRC,old.NATIVE['mrc']);curv=old.mod('mrcf_native',old.CURV,old.NATIVE['mrcf'])
 records=[];seen=set();pin=old.filehash(P/'prereg-lock.json')
 def receipt(stage,**kw):old.put(o/'summary.json',{'stage':stage,'pin':pin,'elapsed_seconds':time.monotonic()-start,'generated':len(records),'prior_replay':0,**kw})
 def batch(part):
  rows=[]
  receipt(part+'_started',reserve_opened=part=='reserve')
  with (o/(part+'.jsonl')).open('xb') as f:
   for seed,cl,fam,n,r,sub,mag,rep in units(part):
    if time.monotonic()-start>=235:receipt(part+'_timeout',reserve_opened=part=='reserve');raise TimeoutError('fixed budget')
    t,xy=gen(seed,cl,fam,n,r,sub,mag);digest=old.sha(old.enc([t.tolist(),xy]));assert seed not in seen;seen.add(seed)
    z=old.measure(t,xy,mrc,curv);new=new_score(t,xy,curv,cache) if z['raw'] is not None else None
    row={'id':seed,'class':cl,'family':fam,'noise':n,'rho':r,'subtype':sub,'magnitude':mag,'rep':rep,'truth_symmetric':cl in ('noisy','clean'),'input_sha256':digest,'partition':part,'new':new,**z}
    rows.append(row);records.append(row);f.write(old.enc(row)+b'\n')
    if len(rows)%100==0:f.flush();receipt(part+'_running',current_cases=len(rows),reserve_opened=part=='reserve')
  assert len(rows)==292*S[part][1];return rows
 fit=batch('fit');cal=old.calibrate([z for z in fit if z['truth_symmetric']]);lim=fit_new(fit,cal)
 old.put(o/'calibration.json',{'B':cal,'C':lim});results=[];survivors=[]
 for p,q in itertools.product(PS,QS):
  apply(fit,cal,lim,p,q);ref=max(BASE,key=lambda k:(sum(z['decisions'][k] for z in fit if z['truth_symmetric']),k))
  a=assess(fit,'fit',ref);a.update(p=p,q=q);results.append(a)
  if a['pass']:survivors.append(a)
 old.put(o/'fit-grid.json',results)
 calls=lambda:{'mrc':sum(z['mrc_calls'] for z in records),'mrcf_old':sum(z['mrcf_calls'] for z in records),'mrcf_new':sum(z['new']['calls'] for z in records if z['new'])}
 if not survivors:receipt('fit_rejected',reserve_opened=False,dev_opened=False,fit_rules=15,survivors=0,reference=ref,native_calls=calls());return
 best=min(survivors,key=lambda a:(a['local']['C']['rate'],a['defects']['C']['rate'],-a['positives']['C']['rate'],a['p'],a['q']))
 p,q=best['p'],best['q'];old.put(o/'numeric-lock.json',{'pin':pin,'calibration_sha':old.filehash(o/'calibration.json'),'p':p,'q':q,'reference':ref,'splits':S});frozen=old.filehash(o/'numeric-lock.json')
 for part in ('dev','reserve'):
  rows=batch(part);apply(rows,cal,lim,p,q);assert frozen==old.filehash(o/'numeric-lock.json') and old.filehash(P/'prereg-lock.json')==pin
  assert old.filehash(o/'calibration.json')==json.loads((o/'numeric-lock.json').read_text())['calibration_sha']
  a=assess(rows,part,ref);old.put(o/(part+'-gate.json'),a);old.put(o/(part+'-decisions.json'),[{k:z[k] for k in ('id','input_sha256','decisions')} for z in rows])
  receipt(part+'_pass' if a['pass'] else part+'_rejected',reserve_opened=part=='reserve',dev_opened=True,reference=ref,native_calls=calls(),selected={'p':p,'q':q},checks=a['checks'])
  if not a['pass']:return
if __name__=='__main__':run()
