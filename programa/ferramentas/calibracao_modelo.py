"""Separate neural calibration adviser. Predicts synthetic METHOD reliability, never real outcomes."""
from __future__ import annotations
import math,hashlib,json
import numpy as np
from scipy.stats import norm,chi2,multivariate_normal
REVISION="mrc.synthetic-research-calibration-mlp-v1"
HIDDEN=12
EPOCHS=250
LEARNING_RATE=.008
L2=.002
SEED=39401
FAMILIES=("mean_normal","variance_normal","serial_ar1","structural_corr","change_point","fair_aggregate_mean")
FEATURES=("log_sample_size","noncentrality","alpha_log","baseline_power_logit","variance_test","correlation_test","change_point_test","empirical_control","structural_reference","has_coverage")
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def clip(p):return np.clip(p,1e-5,1-1e-5)
def logit(p):p=clip(p);return np.log(p/(1-p))
def sigmoid(x):return 1/(1+np.exp(-np.clip(x,-35,35)))
def normal_power(z,lam):return float(norm.sf(z-lam)+norm.cdf(-z-lam))
def strength(f,n,e):
 if f=="variance_normal":return abs(math.log(e))*math.sqrt((n-1)/2)
 if f=="structural_corr":return abs(math.atanh(e)-math.atanh(.5))*math.sqrt(n-3)
 if f=="serial_ar1":return abs(e)*math.sqrt(n-4)
 if f=="change_point":return abs(e)*math.sqrt(n/4)
 return abs(e)*math.sqrt(n)
def baseline(f,n,e,alpha,threshold):
 lam=strength(f,n,e);z=norm.ppf(1-alpha/2);ctrl=threshold
 if f=="mean_normal":return normal_power(z,lam)
 if f=="variance_normal":return float(chi2.cdf(ctrl[0]/e,n-1)+chi2.sf(ctrl[1]/e,n-1))
 if f=="serial_ar1":return normal_power(ctrl[0]*math.sqrt(n-4),lam)
 if f=="structural_corr":return normal_power(z,lam)
 if f=="fair_aggregate_mean":return normal_power(ctrl[0],lam)
 if f=="change_point":
  cuts=(n//3,n//2,2*n//3);coef=[]
  for k in cuts:
   sc=math.sqrt(k*(n-k)/n);coef.append(np.r_[np.full(k,-sc/k),np.full(n-k,sc/(n-k))])
  C=np.stack(coef);vec=np.r_[np.zeros(n//2),np.full(n-n//2,e)];means=C@vec;cov=C@C.T;t=float(ctrl[0])
  seed=int.from_bytes(hashlib.sha256(f"{f}:{n}:{e}:{alpha}".encode()).digest()[:8],"little")
  try:
   inside=multivariate_normal.cdf(np.full(3,t),mean=means,cov=cov,lower_limit=np.full(3,-t),rng=np.random.default_rng(seed),maxpts=30000,abseps=1e-5,releps=1e-5)
  except TypeError:
   # SciPy 1.15 (the Windows package) has no per-call rng. Deterministic
   # Gauss-Legendre conditional integral for the 3-dimensional rectangle.
   nodes,w=np.polynomial.legendre.leggauss(48);x=nodes*t;w=w*t;L=np.linalg.cholesky(cov)
   z1=(x[:,None]-means[0])/L[0,0];z2=(x[None,:]-means[1]-L[1,0]*z1)/L[1,1]
   mu3=means[2]+L[2,0]*z1+L[2,1]*z2
   p3=norm.cdf((t-mu3)/L[2,2])-norm.cdf((-t-mu3)/L[2,2])
   inside=float(np.sum(w[:,None]*w[None,:]*norm.pdf(z1)*norm.pdf(z2)*p3/(L[0,0]*L[1,1])))
  return float(np.clip(1-inside,0,1))
 raise ValueError("Unknown scientific calibration family")
def input_features(row):
 f,n,e,a=row["family"],row["n"],row["effect"],row["alpha"];base=row["baseline_power"]
 x=[(math.log2(n)-10)/4,min(2.,strength(f,n,e)/5),math.log10(a)/3,float(logit(base))/10,float(f=="variance_normal"),float(f in ("serial_ar1","structural_corr")),float(f=="change_point"),float(f in ("serial_ar1","change_point","fair_aggregate_mean")),float(f=="structural_corr"),float(row["coverage_target"] is not None)]
 return np.asarray(x,dtype=float)
def make_rows(sim,split):
 f=sim["family"];n=sim["n"];rows=[]
 for item in sim["effects"].values():
  e=item["effect"];null=e==(1 if f=="variance_normal" else .5 if f=="structural_corr" else 0)
  for z in item["rejection_rates"]:
   row={"split":split,"family":f,"n":n,"effect":e,"alpha":z["alpha"],"null":null,"trials":z["trials"],"rejections":z["successes"],"power_target":z["rate"],"power_interval":z["exact_binomial_ci_95"],"coverage_target":item["coverage_95"]["rate"] if item["coverage_95"] else None,"coverage_interval":item["coverage_95"]["exact_binomial_ci_95"] if item["coverage_95"] else None,"baseline_power":baseline(f,n,e,z["alpha"],z["threshold"]),"baseline_coverage":.95,"source_evaluation_seed":sim["evaluation_seed"],"source_calibration_seed":sim["calibration"]["seed"] if sim["calibration"] else None}
   row["id"]=digest([split,f,n,e,z["alpha"],sim["evaluation_seed"]]);rows.append(row)
 return rows
def init():
 rng=np.random.default_rng(SEED);return {"w":rng.normal(0,.12,size=(len(FEATURES),HIDDEN)),"b":np.zeros(HIDDEN),"v":np.zeros((HIDDEN,2)),"c":np.zeros(2)}
def weights_hash(p):return digest({k:v.tolist() for k,v in p.items()})
def arrays(rows):
 X=np.stack([input_features(r) for r in rows]);base=np.asarray([[r["baseline_power"],r["baseline_coverage"]] for r in rows]);Y=np.asarray([[r["power_target"],.95 if r["coverage_target"] is None else r["coverage_target"]] for r in rows]);M=np.asarray([[1.,0. if r["coverage_target"] is None else 1.] for r in rows]);return X,base,Y,M
def forward(p,X,base):
 H=np.tanh(X@p["w"]+p["b"]);logits=logit(base)+H@p["v"]+p["c"];return sigmoid(logits),H
def loss(p,X,base,Y,M):
 z,_=forward(p,X,base);z=clip(z)
 return float(-np.sum((Y*np.log(z)+(1-Y)*np.log(1-z))*M)/M.sum()+L2*(np.sum(p["w"]**2)+np.sum(p["v"]**2))/2)
def train(rows):
 X,base,Y,M=arrays(rows);p=init();before=weights_hash(p);initial=loss(p,X,base,Y,M);mom={k:np.zeros_like(v) for k,v in p.items()};var={k:np.zeros_like(v) for k,v in p.items()};trace=[]
 for epoch in range(1,EPOCHS+1):
  pred,H=forward(p,X,base);d=(pred-Y)*M/M.sum();dh=(d@p["v"].T)*(1-H*H);g={"v":H.T@d+L2*p["v"],"c":d.sum(0),"w":X.T@dh+L2*p["w"],"b":dh.sum(0)}
  for k in p:
   mom[k]=.9*mom[k]+.1*g[k];var[k]=.999*var[k]+.001*g[k]*g[k];p[k]-=LEARNING_RATE*(mom[k]/(1-.9**epoch))/(np.sqrt(var[k]/(1-.999**epoch))+1e-8)
  if epoch in (1,10,50,100,150,200,EPOCHS):trace.append({"epoch":epoch,"loss":loss(p,X,base,Y,M)})
 return p,{"weights_before_sha256":before,"weights_after_sha256":weights_hash(p),"parameters":sum(v.size for v in p.values()),"epochs":EPOCHS,"initial_loss":initial,"final_loss":loss(p,X,base,Y,M),"optimization_trace":trace,"weight_arrays":{k:v.tolist() for k,v in p.items()}}
def metrics(rows,p):
 X,base,Y,M=arrays(rows);pred,_=forward(p,X,base)
 def calc(q):
  a=q[:,0];target=Y[:,0];null=np.asarray([r["null"] for r in rows]);cov=M[:,1]>0
  return {"power_mae":float(np.abs(a-target).mean()),"power_rmse":float(np.sqrt(np.mean((a-target)**2))),"rejection_brier":float(np.mean(a*a-2*a*target+target)),"false_positive_mae":float(np.abs(a[null]-target[null]).mean()),"coverage_mae":float(np.abs(q[cov,1]-Y[cov,1]).mean()) if cov.any() else None,"null_rows":int(null.sum()),"coverage_rows":int(cov.sum()),"rows":len(rows)}
 return {"baseline":calc(base),"candidate":calc(pred),"candidate_predictions_sha256":digest(pred.tolist()),"baseline_predictions_sha256":digest(base.tolist())}
def gate(train_info,metrics_by_split):
 criteria={}
 for split in ("in_family_holdout","unseen_family_holdout"):
  b=metrics_by_split[split]["baseline"];c=metrics_by_split[split]["candidate"]
  criteria[split+"_mae_improves_2pct"]=c["power_mae"]<=.98*b["power_mae"]
  criteria[split+"_rmse_improves_2pct"]=c["power_rmse"]<=.98*b["power_rmse"]
  criteria[split+"_false_positive_not_worse_0p2pp"]=c["false_positive_mae"]<=b["false_positive_mae"]+.002
  criteria[split+"_coverage_not_worse_0p3pp"]=c["coverage_mae"]<=b["coverage_mae"]+.003
 criteria["train_loss_reduced"]=train_info["final_loss"]<train_info["initial_loss"]
 criteria["actual_weights_changed"]=train_info["weights_before_sha256"]!=train_info["weights_after_sha256"]
 return {"promoted":all(criteria.values()),"criteria":criteria,"scope":"Synthetic method power/reliability only; never predicts lottery outcomes or changes operational neural weights.","if_rejected":"Preserve model checkpoint and negative assessment; analytical baseline remains active."}

