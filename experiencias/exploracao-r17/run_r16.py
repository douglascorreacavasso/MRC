import pathlib,sys,json,math,itertools,time,os
import numpy as np
P=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P/'r13'))
import run_r13 as old
import r14_source as g14
F=g14.F;N=g14.N;R=g14.R;BASE=('B0','B1','B2')
def gen(seed,cl,f,n,r,sub,mag):
 # R14 exact family/noise design; amplitudes fixed for fit challenge.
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
  v=bump(t[i]);v=v-bump(t[i]+.115) if sub=='bipolar' else v
  xy[:,int(rng.integers(0,2))]+=rng.choice([-1,1])*(.065 if mag=='grande' else .020)*v
 elif cl=='broad':
  center=rng.uniform(-.28,.28);width=rng.uniform(.16,.34)
  xy[:,int(rng.integers(0,2))]+=rng.choice([-1,1])*.018*np.exp(-.5*((t-center)/width)**2)
 elif cl=='impulse':
  xy[int(rng.integers(7,50)),int(rng.integers(0,2))]+=rng.choice([-1,1])*rng.uniform(.12,.20)
 elif cl=='missing':
  xy=xy.tolist();xy[int(rng.integers(7,50))][int(rng.integers(0,2))]=None
 return t,xy.tolist() if isinstance(xy,np.ndarray) else xy
def bank(t):
 templates=[];tols=[];names=[]
 def compact(c,width):
  d=(t-c)/width;return np.where(abs(d)<1,.5*(1+np.cos(math.pi*d)),0.)
 for subtype in ('unilateral','bipolar'):
  for i in range(10,47):
   for width in (.055,.0875,.12):
    v=compact(t[i],width)
    if subtype=='bipolar':v=v-compact(t[i]+.115,width)
    templates.append(v);tols.append(.020);names.append((subtype,i,width))
 for c in np.linspace(-.28,.28,9):
  for width in (.16,.25,.34):
   templates.append(np.exp(-.5*((t-c)/width)**2));tols.append(.018);names.append(('broad',float(c),width))
 T=np.array(templates);tol=np.array(tols)
 core=abs(T)>np.where(tol==.020,.05,.50)[:,None]
 blocked=core.copy();blocked[:,1:]|=core[:,:-1];blocked[:,:-1]|=core[:,1:]
 exterior=~blocked;pair=exterior[:,:-1]&exterior[:,1:]
 W=np.where(core,T,0);norm=np.sum(W*W,axis=1)
 if np.min(pair.sum(axis=1))<24 or np.min(norm)<1e-8:return None
 W=W/norm[:,None]
 return W,tol,exterior,pair,names
def model(t,xy,k=None):
 b=bank(np.array(t))
 if b is None:return {'available':False,'reason':'support'}
 W,tol,ext,pair,names=b
 try:
  arr=np.asarray(xy);y=arr*np.array([-1,1])
  B=np.polynomial.legendre.legvander(t,5)
  M=np.einsum('wi,ij,ik->wjk',ext,B,B)+np.diag([0]+[.01]*5)[None,:,:]
  rhs=(ext*y.mean(axis=1)[None,:])@B
  beta=np.linalg.solve(M,rhs[:,:,None])[:,:,0]
  shape=beta@B.T
  resid=y[None,:,:]-shape[:,:,None]
  # pair mask is strictly within contiguous exterior segments.
  dif=np.diff(resid,axis=1);ds=np.where(pair[:,:,None],dif,np.nan)
  md=np.nanmedian(ds,axis=1);mad=np.nanmedian(abs(ds-md[:,None,:]),axis=1)
  extres=np.where(ext[:,:,None],resid,np.nan)
  center=np.nanmedian(extres,axis=1)
  dev=extres-center[:,None,:];clip=3*np.nanmedian(abs(dev),axis=1)
  dev=np.nan_to_num(np.clip(dev,-clip[:,None,:],clip[:,None,:]),nan=0)
  x=np.where(pair[:,:,None],dev[:,:-1,:],0);z=np.where(pair[:,:,None],dev[:,1:,:],0)
  den=np.sqrt((x*x).sum(axis=1)*(z*z).sum(axis=1))
  rho=np.clip(np.divide((x*z).sum(axis=1),den,out=np.zeros_like(den),where=den>1e-14),-.6,.8)
  sigma=np.maximum(.0005,1.4826*mad/np.sqrt(2)/np.sqrt(1-rho))
  # stationary AR covariance quadratic from auto-correlations of w
  q=np.sum(W*W,axis=1)[:,None]*np.ones((1,2))
  rp=rho.copy()
  for lag in range(1,57):
   q+=2*np.sum(W[:,:-lag]*W[:,lag:],axis=1)[:,None]*rp;rp*=rho
  noise_se=sigma*np.sqrt(np.maximum(q,1e-9))
  p=B.T@W.T;v=np.linalg.solve(M,p.T[:,:,None])[:,:,0]
  vf=v@B.T
  shape_var=np.sum(np.where(ext,vf*vf,0),axis=1)*np.sum(sigma*sigma*(1+abs(rho))/(1-abs(rho)),axis=1)/4
  se=np.maximum(.0005,noise_se+np.sqrt(np.maximum(0,shape_var))[:,None])
  amp=np.einsum('wi,wij->wj',W,resid)
  if not np.all(np.isfinite(se)) or not np.all(np.isfinite(amp)):return {'available':False,'reason':'numeric'}
  zscore=abs(amp)/se;im,jm=np.unravel_index(np.argmax(zscore),zscore.shape)
  out={'available':True,'maxz':float(zscore[im,jm]),'maxz_template':names[im],'maxz_side':int(jm),'n_templates':len(W)}
  if k is not None:
   upper=(abs(amp)+k*se)/tol[:,None];i,j=np.unravel_index(np.argmax(upper),upper.shape)
   out.update(max_ratio=float(upper[i,j]),limit_template=names[i],limit_side=int(j),amplitude=float(amp[i,j]),se=float(se[i,j]),tolerance=float(tol[i]),equivalence=bool(np.max(upper)<1))
  return out
 except (ValueError,ArithmeticError,np.linalg.LinAlgError):return {'available':False,'reason':'numeric'}
def groups(rows):
 pos=[z for z in rows if z['truth_symmetric']];local=[z for z in rows if z['class']=='local'];d=[z for z in rows if z['class'] in ('local','broad')]
 for field,vs in [('family',F),('rho',sorted(R))]:
  for v,n in itertools.product(vs,sorted(N)):yield 'p',f'{field}:{v}/noise:{n}',[z for z in pos if z[field]==v and z['noise']==n]
 for f in F:yield 'p','clean/'+f,[z for z in pos if z['class']=='clean' and z['family']==f]
 yield 'p','positive_all',pos;yield 'd','local',local;yield 'd','aggregate_defects',d
 for sub,n in itertools.product(('bipolar','unilateral'),sorted(N)):
  yield 'minimum',f'min_local/{sub}/{n}',[z for z in local if z['magnitude']=='pequena' and z['subtype']==sub and z['noise']==n]
 for n in sorted(N):yield 'minimum','min_broad/'+n,[z for z in d if z['class']=='broad' and z['noise']==n]
 for cl in ('impulse','missing'):yield 'guard',cl,[z for z in rows if z['class']==cl]
def scores(rows):
 return {m:{'n':len(rows),'cert':sum(z['decisions'][m] for z in rows),'rate':sum(z['decisions'][m] for z in rows)/len(rows),'wilson95':old.wilson(sum(z['decisions'][m] for z in rows),len(rows))} for m in ('A','B0','B1','B2','C')}
def run():
 start=time.monotonic();lock=json.loads((P/'prereg-lock.json').read_text());pin=old.filehash(P/'prereg-lock.json')
 for f,d in lock['sources'].items():assert old.filehash(P/f)==d
 o=P/'output';o.mkdir();mrc=old.mod('mrc_native',old.MRC,old.NATIVE['mrc']);curv=old.mod('mrcf_native',old.CURV,old.NATIVE['mrcf'])
 calrows=[];fit=[];seen=set();ids=set();calls=[0,0]
 def receipt(stage,**kw):old.put(o/'summary.json',{'stage':stage,'pin':pin,'elapsed_seconds':time.monotonic()-start,'calibration_cases':len(calrows),'fit_cases':len(fit),'native_calls':{'mrc':calls[0],'mrcf':calls[1]},'prior_replay':0,'dev_opened':False,'reserve_opened':False,**kw})
 def check_time(stage):
  if time.monotonic()-start>235:receipt(stage+'_timeout');raise TimeoutError('fixed budget')
 def measure(seed,cl,f,n,r,sub,mag,rep,partition,k=None):
  t,xy=(g14.gen(seed,cl,f,n,r,sub,mag) if partition=='cal' else gen(seed,cl,f,n,r,sub,mag));h=old.sha(old.enc([t.tolist(),xy]));assert seed not in ids and h not in seen;seen.add(h);ids.add(seed)
  z=old.measure(t,xy,mrc,curv);calls[0]+=z['mrc_calls'];calls[1]+=z['mrcf_calls']
  new=model(t,xy,k) if z['reason']=='valid' and z['raw']['curv_score'] is not None else {'available':False,'reason':'native_guard'}
  return {'id':seed,'partition':partition,'input_sha256':h,'truth_symmetric':cl in ('noisy','clean'),'class':cl,'family':f,'noise':n,'rho':r,'subtype':sub,'magnitude':mag,'rep':rep,'new':new,**z}
 receipt('calibration_started');seed=460000
 with (o/'calibration.jsonl').open('xb') as fp:
  for cl in ('noisy','clean'):
   for f,n,r,rep in itertools.product(F,sorted(N) if cl=='noisy' else ['none'],sorted(R) if cl=='noisy' else ['none'],range(16)):
    check_time('calibration');z=measure(seed,cl,f,n,r,'none','none',rep,'cal');calrows.append(z);fp.write(old.enc(z)+b'\n');seed+=1
    if len(calrows)%100==0:fp.flush();receipt('calibration_running')
 assert len(calrows)==640 and seed==460640
 usable=[z['new']['maxz'] for z in calrows if z['new']['available']]
 if len(usable)<.90*len(calrows):receipt('calibration_rejected',available=len(usable));return
 cal=old.calibrate(calrows);k=old.qtile(usable,.95)
 ref=max(BASE,key=lambda m:(sum(old.decide(z,cal)[m] for z in calrows),m))
 old.put(o/'calibration-lock.json',{'B2':cal,'k':k,'available':len(usable),'ref':ref,'cal_sha':old.filehash(o/'calibration.jsonl')});calsha=old.filehash(o/'calibration-lock.json')
 receipt('fit_started',calibration_sha=calsha,k=k,baseline=ref);seed=470000
 with (o/'fit.jsonl').open('xb') as fp:
  for cl in g14.CL:
   for f,n,r,sub,mag,rep in itertools.product(F,sorted(N) if cl!='clean' else ['none'],sorted(R) if cl!='clean' else ['none'],['bipolar','unilateral'] if cl=='local' else ['none'],['grande','pequena'] if cl=='local' else ['none'],range(8)):
    check_time('fit');z=measure(seed,cl,f,n,r,sub,mag,rep,'fit',k);d=old.decide(z,cal);d['C']=bool(d['A'] and d['B2'] and z['new'].get('available') and z['new'].get('equivalence'));z['decisions']=d
    fit.append(z);fp.write(old.enc(z)+b'\n');seed+=1
    if len(fit)%100==0:fp.flush();receipt('fit_running',calibration_sha=calsha,k=k,baseline=ref)
 assert len(fit)==2336 and seed==472336 and len(ids)==len(seen)==2976
 assert pin==old.filehash(P/'prereg-lock.json') and calsha==old.filehash(o/'calibration-lock.json')
 for f,d in lock['sources'].items():assert old.filehash(P/f)==d
 report={};checks={}
 for typ,name,rows in groups(fit):
  m=scores(rows);report[name]=m
  if typ=='p':
   checks[name+'/coverage']=m['C']['rate']>=.88;checks[name+'/loss']=max(m[x]['rate'] for x in BASE)-m['C']['rate']<=.08+1e-12
  if typ=='d':checks[name+'/fpr']=m['C']['rate']<=.08
  if typ=='minimum':checks[name+'/fpr']=m['C']['rate']<=.10
  if typ=='guard':checks[name+'/zero']=m['C']['cert']==0
 checks['subset']=all(not z['decisions']['C'] or z['decisions']['B2'] for z in fit)
 f=report['aggregate_defects'];checks['gain']=f[ref]['cert']>0 and f['C']['cert']<=.75*f[ref]['cert']
 old.put(o/'fit-gates.json',{'checks':checks,'groups':report,'pass':all(checks.values())})
 receipt('fit_pass_only' if all(checks.values()) else 'fit_rejected',calibration_sha=calsha,k=k,baseline=ref,unique_inputs=len(seen),available_cal=len(usable),available_fit=sum(z['new']['available'] for z in fit),overall=report['positive_all'],defects=report['aggregate_defects'],local=report['local'],gate_pass=all(checks.values()),failed=[x for x,v in checks.items() if not v])
 print((o/'summary.json').read_text())
if __name__=='__main__':run()
