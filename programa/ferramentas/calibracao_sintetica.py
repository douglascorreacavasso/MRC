"""Synthetic method-power calibration only. No real records, source I/O or forecast."""
import numpy as np,math,hashlib,json
from scipy.stats import norm,chi2,beta
from scipy.signal import lfilter
BATCH=64
CAL_METHODS={"serial_ar1","change_point","fair_aggregate_mean"}
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def seed(split,m,n,stream):return int.from_bytes(hashlib.sha256(f"039-synthetic-calibration-v1:{split}:{m}:{n}:{stream}".encode()).digest()[:8],"little")
FAMILIES={
"mean_normal":{"effects":[0,.03,.08,.15],"unit":"Cohen d (deslocamento de média em desvios-padrão)","null":"normal padrão, variância conhecida","coverage":"intervalo Z de 95% do deslocamento"},
"variance_normal":{"effects":[1,1.05,1.15,1.30],"unit":"razão de variâncias","null":"normal independente, variância 1","coverage":"intervalo qui-quadrado exato 95% da variância"},
"serial_ar1":{"effects":[0,.03,.08,.15],"unit":"correlação serial AR(1)","null":"ruído normal independente; correlação serial zero","coverage":"intervalo Fisher aproximado 95%; diagnóstico de cobertura, não garantia"},
"structural_corr":{"effects":[.5,.53,.58,.65],"unit":"correlação de Pearson (referência estrutural 0,50)","null":"bivariada normal com dependência estrutural de 0,50","coverage":"intervalo Fisher aproximado 95% de correlação"},
"change_point":{"effects":[0,.05,.15,.30],"unit":"deslocamento padronizado no segundo bloco","null":"normal independente sem ruptura; máximo em três cortes pré-fixados","coverage":"não aplicável: teste de mudança, sem estimativa de localização/efeito selecionado"},
"fair_aggregate_mean":{"effects":[0,.03,.08,.15],"unit":"deslocamento no agregado padronizado","null":"soma padronizada de 6 rótulos uniformes distintos em 1..60, média teórica 183 e variância 1647","coverage":"intervalo 95% via referência Monte Carlo independente; efeito injetado é apenas no agregado, não mecanismo físico"}
}
def rates(x):
 n=len(x);k=int(np.count_nonzero(x));return {"successes":k,"trials":n,"rate":k/n,"exact_binomial_ci_95":[0. if k==0 else float(beta.ppf(.025,k,n-k+1)),1. if k==n else float(beta.ppf(.975,k+1,n-k))]}
def corr(x,y):
 a=x-x.mean(axis=1,keepdims=True);b=y-y.mean(axis=1,keepdims=True)
 return np.sum(a*b,axis=1)/np.sqrt(np.sum(a*a,axis=1)*np.sum(b*b,axis=1))
def ar_stat(x):return corr(x[:,:-1],x[:,1:])
def generate_ar(rng,rep,n,rho):
 eps=rng.normal(size=(rep,n))*math.sqrt(1-rho*rho);eps[:,0]+=rho*rng.normal(size=rep);return lfilter([1],[1,-rho],eps,axis=1)
def change_stat(x):
 n=x.shape[1];vals=[]
 for k in (n//3,n//2,2*n//3):vals.append(np.abs(x[:,k:].mean(axis=1)-x[:,:k].mean(axis=1))*math.sqrt(k*(n-k)/n))
 return np.max(vals,axis=0)
def fair_sum(rng,rep,n):
 # Synthetic independent sets without replacement; no identities or candidate sets saved.
 count=rep*n;out=np.empty(count,dtype=float);pending=np.arange(count)
 while pending.size:
  a=rng.integers(1,61,size=(pending.size,6),dtype=np.int16);a.sort(axis=1);ok=np.all(np.diff(a,axis=1)>0,axis=1);out[pending[ok]]=a[ok].sum(axis=1);pending=pending[~ok]
 return ((out.reshape(rep,n)-183)/math.sqrt(1647)).mean(axis=1)
def calibrate(split,m,n,cal_trials,alphas,progress=None):
 rng=np.random.default_rng(seed(split,m,n,"calibration"));chunks=[]
 for start in range(0,cal_trials,BATCH):
  q=min(BATCH,cal_trials-start)
  if m=="serial_ar1":v=np.abs(ar_stat(rng.normal(size=(q,n))))
  elif m=="change_point":v=change_stat(rng.normal(size=(q,n)))
  elif m=="fair_aggregate_mean":v=np.abs(fair_sum(rng,q,n)*math.sqrt(n))
  else:raise ValueError(m)
  chunks.append(v)
  if progress and (start//BATCH)%4==0:progress(min(cal_trials,start+q))
 vals=np.sort(np.concatenate(chunks));thresholds=[float(vals[min(len(vals)-1,math.ceil((len(vals)+1)*(1-a))-1)]) for a in alphas]
 return thresholds,{"replicates":cal_trials,"seed":seed(split,m,n,"calibration"),"thresholds":thresholds,"calibration_sha256":digest(vals.tolist()),"rule":"Conservative order statistic of independent null simulation"}
def simulate(split,m,n,effects,eval_trials,cal_trials,alphas=(.05,.05/6),progress=None):
 f={**FAMILIES[m],"effects":list(effects)};thresholds=None;cal=None
 if m in CAL_METHODS:thresholds,cal=calibrate(split,m,n,cal_trials,alphas,progress)
 effect_results={str(x):{"stat":[],"coverage":[]} for x in f["effects"]}
 # Separate random stream from all calibration; common random variates may pair effects within a unit.
 rng=np.random.default_rng(seed(split,m,n,"evaluation"))
 for start in range(0,eval_trials,BATCH):
  q=min(BATCH,eval_trials-start)
  if m in ("mean_normal","variance_normal","change_point"):
   x=rng.normal(size=(q,n));means=x.mean(axis=1);var=x.var(axis=1,ddof=1)
   for ef in f["effects"]:
    if m=="mean_normal":obs=means+ef;st=np.abs(obs)*math.sqrt(n);cover=np.abs(obs-ef)<=norm.ppf(.975)/math.sqrt(n)
    elif m=="variance_normal":
     obs=var*ef;st=obs*(n-1);lo=(n-1)*obs/chi2.ppf(.975,n-1);hi=(n-1)*obs/chi2.ppf(.025,n-1);cover=(lo<=ef)&(ef<=hi)
    else:
     y=x.copy();y[:,n//2:]+=ef;st=change_stat(y);cover=None
    effect_results[str(ef)]["stat"].append(st)
    if cover is not None:effect_results[str(ef)]["coverage"].append(cover)
  elif m=="structural_corr":
   x=rng.normal(size=(q,n));eps=rng.normal(size=(q,n))
   for ef in f["effects"]:
    y=ef*x+math.sqrt(1-ef*ef)*eps;r=np.clip(corr(x,y),-.999999999,.999999999);z=np.arctanh(r);st=np.abs(z-np.arctanh(.5))*math.sqrt(n-3);cover=np.abs(z-np.arctanh(ef))<=norm.ppf(.975)/math.sqrt(n-3)
    effect_results[str(ef)]["stat"].append(st);effect_results[str(ef)]["coverage"].append(cover)
  elif m=="serial_ar1":
   for ef in f["effects"]:
    r=np.clip(ar_stat(generate_ar(rng,q,n,ef)),-.999999999,.999999999);st=np.abs(r);cover=np.abs(np.arctanh(r)-np.arctanh(ef))<=norm.ppf(.975)/math.sqrt(n-4)
    effect_results[str(ef)]["stat"].append(st);effect_results[str(ef)]["coverage"].append(cover)
  elif m=="fair_aggregate_mean":
   means=fair_sum(rng,q,n)
   for ef in f["effects"]:
    obs=means+ef;st=np.abs(obs)*math.sqrt(n);cover=np.abs(obs-ef)<=thresholds[0]/math.sqrt(n)
    effect_results[str(ef)]["stat"].append(st);effect_results[str(ef)]["coverage"].append(cover)
  if progress and (start//BATCH)%4==0:progress((cal_trials if m in CAL_METHODS else 0)+4*min(eval_trials,start+q))
 for ef,d in effect_results.items():
  effect=float(ef);st=np.concatenate(d["stat"]);coverage=np.concatenate(d["coverage"]) if d["coverage"] else None
  results=[]
  for j,alpha in enumerate(alphas):
   if m=="variance_normal":
    lo,hi=chi2.ppf([alpha/2,1-alpha/2],n-1);decision=(st<lo)|(st>hi);bounds=[float(lo),float(hi)]
   else:
    z=thresholds[j] if thresholds is not None else float(norm.ppf(1-alpha/2));decision=st>z;bounds=[float(z)]
   out={"alpha":alpha,"threshold":bounds,**rates(decision)}
   if m=="mean_normal":
    z=bounds[0];out["theoretical_power"]=float(norm.sf(z-effect*math.sqrt(n))+norm.cdf(-z-effect*math.sqrt(n)))
   if m=="variance_normal":out["theoretical_power"]=float(chi2.cdf(bounds[0]/effect,n-1)+chi2.sf(bounds[1]/effect,n-1))
   results.append(out)
  effect_results[ef]={"effect":effect,"rejection_rates":results,"coverage_95":rates(coverage) if coverage is not None else None,"stat_median":float(np.median(st)),"stat_summary_sha256":digest(st.tolist())}
 return {"family":m,"n":n,"effect_unit":f["unit"],"null":f["null"],"coverage_definition":f["coverage"],"calibration":cal,"evaluation_seed":seed(split,m,n,"evaluation"),"evaluation_replicates_per_effect":eval_trials,"effects":effect_results,"synthetic_only":True,"observed_real_data":False,"reserve_access":False,"forecast":False}
