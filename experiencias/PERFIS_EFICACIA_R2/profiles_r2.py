"""Synthetic-only technical benchmark profile routing; no external input or predictions.
Fixed train/calibration/heldout family split and decision rules, before execution.
"""
import json
import platform
import time
import numpy as np

N=72
METHODS=("median5","mean5","linear","quadratic","mean11")
# Fixed transparent relative work proxy, NOT measured milliseconds.
WORK=np.array([5.,3.,2.,4.,7.])
TRAIN=("linear","quadratic","sin_low","sin_medium","step","ramp_step","pulse","exp","tanh","sawtooth","damped_sin","bump")
CAL=("rounded_triangle","cos_decay","two_plateaus")
HOLD=("chirp","asymmetric_step","double_bump","triangle")
NOVEL=("novel_fast","novel_coarse")
BASE_SEED=202612231
N_TRAIN=80
N_CAL=50
N_HOLD=80
N_NOVEL=80

def truth(f,x):
    if f=="linear":return x
    if f=="quadratic":return x*x-.35*x
    if f=="sin_low":return np.sin(np.pi*x)
    if f=="sin_medium":return np.sin(3*np.pi*x)
    if f=="step":return np.where(x<.1,-.7,.7)
    if f=="ramp_step":return np.clip(x/.30,-1,1)
    if f=="pulse":return np.where(abs(x)<.35,1.,0.)
    if f=="exp":return np.exp(x)-1.
    if f=="cubic":return x**3-.4*x
    if f=="sigmoid":return 2/(1+np.exp(-5*x))-1
    if f=="double_sin":return np.sin(2*np.pi*x)+.25*np.sin(4*np.pi*x)
    if f=="tanh":return np.tanh(2.7*x)
    if f=="sawtooth":return 2*((x+.2)%1.0)-1
    if f=="damped_sin":return np.exp(-.6*(x+1))*np.sin(4*np.pi*x)
    if f=="bump":return np.exp(-5*(x-.16)**2)
    if f=="rounded_triangle":return np.sqrt(x*x+.06)
    if f=="cos_decay":return np.cos(3*np.pi*x)*np.exp(-.7*(x+1))
    if f=="two_plateaus":return np.where(x<-.35,-.6,np.where(x<.3,.1,.8))
    if f=="chirp":return np.sin(2*np.pi*(x+1)**2)
    if f=="asymmetric_step":return np.where(x<.15,-.4,.8)+.2*x
    if f=="double_bump":return np.exp(-10*(x+.4)**2)-.8*np.exp(-8*(x-.4)**2)
    if f=="triangle":return 1-2*abs(x)
    if f=="novel_fast":return np.sin(18*np.pi*x)
    if f=="novel_coarse":return np.sin(np.pi*x)
    raise ValueError(f)

def methods(obs):
    x=np.linspace(-1,1,len(obs))
    def window(w,median=False):
        pad=np.pad(obs,(w//2,w//2),mode="edge")
        v=np.lib.stride_tricks.sliding_window_view(pad,w)
        return np.median(v,axis=1) if median else np.mean(v,axis=1)
    return np.stack((window(5,True), window(5), np.polyval(np.polyfit(x,obs,1),x),
                      np.polyval(np.polyfit(x,obs,2),x),window(11)))

def features(o,precision,budget):
    z=o-np.median(o); d=np.diff(z); dd=np.diff(d)
    spread=max(.01,float(np.std(z))); dz=np.median(np.abs(dd))
    return np.array([np.log1p(spread),np.log1p(10*dz),np.log1p(10*np.median(abs(d))),
                     np.mean(abs(d)>4*max(.01,np.median(abs(d)))),
                     np.mean(np.abs(d)<1e-9),
                     np.log1p(10*np.std(np.diff(np.mean(z.reshape(12,6),axis=1),n=2))),
                     precision,budget],dtype=float)

def sample(f,rng):
    x=np.linspace(-1,1,N)
    y=truth(f,x)*rng.uniform(.65,1.4)+rng.uniform(-.6,.6)
    if rng.random()<.5:y=y[::-1]
    sigma=rng.uniform(.02,.6); q=float(rng.choice([.005,.04,.12,.25]))
    budget=float(rng.choice([2.,4.,7.]))
    if f=="novel_coarse":q=1.5
    if f=="novel_fast":budget=.1
    obs=y+rng.normal(0,sigma,N)
    if rng.random()<.5:
        idx=rng.choice(N,4,replace=False);obs[idx]+=rng.normal(0,4*sigma,4)
    obs=np.round(obs/q)*q
    ftr=features(obs,q,budget)
    preds=methods(obs)
    scale=max(.2,float(np.std(y)))
    rmse=np.sqrt(np.mean((preds-y[None,:])**2,axis=1))/scale
    # Latency preference models a resource constraint, not actual time.
    cost=.025*WORK/max(.1,budget)+.1*np.maximum(0,WORK-budget)/max(.1,budget)
    loss=rmse+cost
    # Deterministic comparator: masked parity CV on observed logs, plus same work proxy.
    idx=np.arange(N); xp=idx[::2]; xv=idx[1::2]
    sub=methods(obs[::2]); interpolated=np.stack([np.interp(xv,xp,a) for a in sub])
    cv=np.sqrt(np.mean((interpolated-obs[1::2])**2,axis=1))/max(.2,float(np.std(obs)))
    base=int(np.argmin(cv+cost))
    return ftr,loss,base

def dataset(families,n,offset):
    rng=np.random.default_rng(BASE_SEED+offset)
    return [(f,*sample(f,rng)) for f in families for _ in range(n)]

def fit(X,Y):
    # Regression targets are expected regret reduction relative to the deterministic
    # method, not winner class. New calibration families independent from training.
    rng=np.random.default_rng(BASE_SEED+99)
    A=rng.normal(0,.2,(X.shape[1],24));a=np.zeros(24)
    B=rng.normal(0,.1,(24,len(METHODS)));b=np.zeros(len(METHODS))
    Y=np.clip(Y,-1,1)
    for _ in range(950):
        h=np.tanh(X@A+a);p=h@B+b
        d=(p-Y)/len(X)
        dB=h.T@d+.002*B; db=d.sum(0); dh=(d@B.T)*(1-h*h)
        A-=.045*(X.T@dh+.002*A);a-=.045*dh.sum(0)
        B-=.045*dB;b-=.045*db
    return lambda x: np.tanh(x@A+a)@B+b

def graph(X,Y,x):
    d=np.sqrt(np.mean((X-x)**2,axis=1))
    ids=np.argsort(d,kind="stable")[:15]
    w=1/(.10+d[ids]);pred=np.sum(Y[ids]*w[:,None],axis=0)/w.sum()
    return pred,float(d[ids[0]])

def evaluate_group(rows,X,Y,model,mu,sd,threshold,bound):
    result=[]
    for family,raw,loss,base in rows:
        x=(raw-mu)/sd
        neural=model(x)
        g,dist=graph(X,Y,x)
        mixed=(neural+g)/2
        best=int(np.argmax(mixed))
        novel=dist>threshold or raw[-2]<.005 or raw[-2]>.25 or raw[-1]<2 or raw[-1]>7
        # Require positive lower advantage with calibration at family level, no
        # promotion from agreement alone. A no-switch is an abstention.
        accepted=not novel and best!=base and neural[best]>0 and g[best]>0 and mixed[best]>bound+.01
        selected=best if accepted else base
        oracle=float(loss.min())
        result.append((family,base,int(np.argmax(neural)),int(np.argmax(g)),best,selected,bool(accepted),bool(novel),oracle,loss))
    return result

def stats(rows):
    i=np.arange(len(rows))
    losses=np.array([r[-1] for r in rows]);oracle=losses.min(axis=1)
    o={}
    for key,pos in [("deterministic",1),("neural",2),("graph",3),("mixed_ungated",4),("mixed_gated_fallback",5)]:
        decisions=np.array([r[pos] for r in rows]); chosen=losses[i,decisions]
        o[key]={"mean_loss":float(chosen.mean()),"mean_regret":float(np.mean(chosen-oracle)),
          "oracle_match":float(np.mean(decisions==losses.argmin(axis=1)))}
    o["n"]=len(rows);o["coverage"]=float(np.mean([r[6] for r in rows]));o["novel_rejected"]=float(np.mean([r[7] for r in rows]))
    return o

def run():
    assert set(TRAIN).isdisjoint(CAL) and set(TRAIN).isdisjoint(HOLD) and set(CAL).isdisjoint(HOLD)
    assert set(NOVEL).isdisjoint((*TRAIN,*CAL,*HOLD))
    train=dataset(TRAIN,N_TRAIN,1);cal=dataset(CAL,N_CAL,2);hold=dataset(HOLD,N_HOLD,3);nov=dataset(NOVEL,N_NOVEL,4)
    raw=np.stack([r[1] for r in train]);mu=raw.mean(0);sd=np.maximum(raw.std(0),1e-9);X=(raw-mu)/sd
    Y=np.stack([r[2][r[3]]-r[2] for r in train]);model=fit(X,Y)
    threshold=float(np.quantile([graph(X,Y,(r[1]-mu)/sd)[1] for r in cal],.95))
    # Calibrate the largest optimistic error across alternative choices; take the
    # worst 90th percentile across each distinct family, with no holdout access.
    errors={f:[] for f in CAL}
    for f,raw,loss,base in cal:
        x=(raw-mu)/sd;g,_=graph(X,Y,x)
        p=(model(x)+g)/2
        errors[f].append(float(np.max(p-(loss[base]-loss))))
    family_bounds={f:float(np.quantile(errors[f],.90)) for f in CAL}
    bound=max(0.0,max(family_bounds.values()))
    E=evaluate_group(hold,X,Y,model,mu,sd,threshold,bound); O=evaluate_group(nov,X,Y,model,mu,sd,threshold,bound)
    allstats=stats(E);novstats=stats(O);by={f:stats([r for r in E if r[0]==f]) for f in HOLD}
    b=allstats["deterministic"]["mean_regret"];p=allstats["mixed_gated_fallback"]["mean_regret"]
    gain=(b-p)/max(1e-12,b)
    # Gate fixed before execution. Non-inferiority margin 10% on each family regret.
    conditions={"relative_regret_improvement_ge_5pct":gain>=.05,
       "each_family_regret_no_more_than_10pct_worse":all(t["mixed_gated_fallback"]["mean_regret"]<=1.10*t["deterministic"]["mean_regret"]+1e-12 for t in by.values()),
       "coverage_ge_30pct":allstats["coverage"]>=.30,"novel_rejection_ge_90pct":novstats["novel_rejected"]>=.90,
       "novel_autoroutes_le_10pct":novstats["coverage"]<=.10}
    assert all(np.isfinite(r[2]).all() for r in (*train,*cal,*hold,*nov))
    assert all(not r[6] for r in O if r[7])
    assert len(E)==len(HOLD)*N_HOLD and len(O)==len(NOVEL)*N_NOVEL
    # Cost inference is per family; finite 4 families, no significance claim.
    return {"schema":"mrc.synthetic-profile-routing/1","scope":"synthetic civil device telemetry reconstruction only; no external input",
      "status":"candidate_shadow_only" if all(conditions.values()) else "contraprova_no_promotion",
      "seed":BASE_SEED,"python":platform.python_version(),"numpy":np.__version__,"methods":METHODS,"work_proxy":WORK.tolist(),
      "split":{"train":list(TRAIN),"calibration":list(CAL),"holdout":list(HOLD),"novel":list(NOVEL),
      "counts":[len(train),len(cal),len(hold),len(nov)]},
      "threshold_from_calibration":threshold,"advantage_bound_from_calibration":bound,"family_bounds":family_bounds,"gates":conditions,"relative_regret_gain":gain,
      "holdout":allstats,"holdout_families":by,"novelty":novstats,
      "limits":["No family identity as feature","R1 inspected holdout explicitly reused only as training in R2","R2 calibration and holdout fresh and disjoint","Truth synthetic only, not real measurements",
        "Work proxy not measured milliseconds","Graph nearest-neighbor edges, not neural graph learning",
        "Deterministic fallback on novelty/disagreement; no authority to approve hypotheses",
        "No activation or claimed generalization outside these four holdout families."]}

if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True,allow_nan=False))
