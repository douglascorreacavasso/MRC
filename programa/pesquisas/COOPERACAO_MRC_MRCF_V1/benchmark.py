"""Synthetic, grouped and temporally held-out MRC technical series benchmark."""
import argparse, json, os, sys, sqlite3, math
from pathlib import Path
import numpy as np

FAMILIES=("linear","quadratic","cubic","sine","logistic","exponential","regime","randomwalk")
PREC=("alta","baixa")
KEYS=("baseline","linear","candidate")
HS=(1,3,6,12)

def truth(f,z):
    if f=="linear":return .3+1.2*z, np.full_like(z,1.2),np.zeros_like(z)
    if f=="quadratic":return .4*z+1.3*z*z,.4+2.6*z,np.full_like(z,2.6)
    if f=="cubic":return .4*z-.8*z*z+1.4*z**3,.4-1.6*z+4.2*z*z,-1.6+8.4*z
    if f=="sine":return np.sin(5.2*z+.4),5.2*np.cos(5.2*z+.4),-5.2**2*np.sin(5.2*z+.4)
    if f=="logistic":
        p=1/(1+np.exp(-7*(z-.55)));return p,7*p*(1-p),49*p*(1-p)*(1-2*p)
    if f=="exponential":
        p=np.exp(1.7*z);return p,1.7*p,1.7**2*p
    return None,None,None

def cases(split):
    offset=400000 if split=="train" else 500000
    for fi,f in enumerate(FAMILIES):
      for pi,prec in enumerate(PREC):
       for rep in range(3):
        rng=np.random.default_rng(20261223+offset+fi*100+pi*10+rep)
        z=np.r_[0.,np.arange(1,72)/60+rng.uniform(-.004,.004,71)]
        d,d1,d2=truth(f,z)
        if f=="regime": d=.3*z+np.where(z>1.,-1.2,0.)+.2*np.tanh(20*(z-.63))
        if f=="randomwalk": d=np.cumsum(rng.normal(0,.11,len(z)))
        amp=rng.uniform(.7,1.4);off=rng.uniform(-.2,.2);latent=off+amp*d
        low=prec=="baixa";sigma=.033 if low else .002
        spread=max(float(np.ptp(latent[:60])),.15)
        y=latent+rng.normal(0,sigma*spread,len(z))
        if low:y=np.round(y/(spread*.025))*spread*.025
        bad=rng.choice(np.arange(5,55),size=2 if low else 0,replace=False);y[bad]+=spread*rng.choice([-1,1],size=len(bad))*.9
        missing=set(rng.choice(np.arange(2,58),size=8 if low else 1,replace=False).tolist())
        group=f"coop-{split}-{f}-{prec}-{rep}"
        for scale in (.2,1.,5.):
          series={"id":f"{group}-{scale}","group":group,"unit_x":"m","unit_y":"m","split":split,"precision":prec,
                    "samples":[{"x":float(z[i]*scale),"y":None if i in missing else float(y[i]*scale)} for i in range(60)]}
          t={"operacao":"curvatura_series_v2","series":series,"future":[{"h":h,"x":float(z[59+h]*scale)} for h in HS]}
          yield dict(task=t,family=f,scale=scale,truth={h:float(y[59+h]*scale) for h in HS},d1=None if d1 is None else amp*d1,d2=None if d2 is None else amp*d2/scale,valid=[i for i in range(60) if i not in missing],bad=bad.tolist())

def native(e,tasks):
    doc={"versao":1,"recursos":"cpu","calculos":tasks}
    job=e.submit("curvatura-sintetica",doc);assert e.submit("curvatura-sintetica",doc)==job
    e.process(job);status=e.status(job)
    if status["state"]!="concluido":raise RuntimeError(str(status))
    with sqlite3.connect(e.job_path(job)/"job.sqlite") as db:
        res=[json.loads(r[0]) for r in db.execute("select result from tasks order by id")]
    assert len(res)==len(tasks)==status["finished"]
    return res,job

def calibrate(train,results,precision):
    groups=sorted({c["task"]["series"]["group"] for c in train if c["task"]["series"]["precision"]==precision})
    scores={k:{str(h):{"max_abs":[],"signed":[]} for h in HS} for k in KEYS}
    for g in groups:
      pairs=[(c,r) for c,r in zip(train,results) if c["task"]["series"]["group"]==g]
      for k in KEYS:
       for h in HS:
        errs=[(c["truth"][h]-next(v for v in r["forecast"] if v["h"]==h)["models"][k]["diagnostic_point"])/r["scale"] for c,r in pairs]
        row=scores[k][str(h)];row["max_abs"].append(max(map(abs,errs)));row["signed"].append(errs[0])
    return {"schema":"mrc.series.calibration/1","groups":groups,"scores":scores}


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--profile",type=Path,required=True);parser.add_argument("--out",type=Path,required=True);parser.add_argument("--micro",type=Path,required=True);a=parser.parse_args()
    assert a.profile.resolve()!=Path(os.environ.get("LOCALAPPDATA",".")).resolve()
    a.profile.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
    os.environ["LOCALAPPDATA"]=str(a.profile);os.environ["MRC_PROGRAM_ROOT"]=str(Path(__file__).resolve().parents[2]);os.environ["MRC_MEGA_DATA"]=str(a.profile/"unused")
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(a.micro))
    import coop_adapter as A
    A.verify_micro(a.micro)
    import micro_series
    from ferramentas import calculos_json as e
    e.HOME=a.profile/"calculos"
    train=list(cases("train"));hold=list(cases("holdout"))
    def tasks(cs,ver,cal=None):
        out=[]
        for c in cs:
            t={**c["task"],"operacao":"curvatura_series" if ver==1 else "curvatura_series_v2"}
            if cal:t["calibration"]=cal[t["series"]["precision"]]
            out.append(t)
        return out
    tr1,j1=native(e,tasks(train,1));tr2,j2=native(e,tasks(train,2))
    cal1={p:calibrate(train,tr1,p) for p in PREC};cal2={p:calibrate(train,tr2,p) for p in PREC}
    def records(cs,r1,r2):
        return [{"task":c["task"],"truth":c["truth"][1],"family":c["family"],"scale_factor":c["scale"],"micro":A.micro_result(micro_series,c["task"]),"m1":m1,"m2":m2} for c,m1,m2 in zip(cs,r1,r2)]
    tr=records(train,tr1,tr2)
    cal_micro={p:A.group_calibration(tr,"micro",p) for p in PREC}
    cal_hybrid={p:A.group_calibration(tr,"hybrid",p) for p in PREC}
    ht1,j3=native(e,tasks(hold,1,cal1));ht2,j4=native(e,tasks(hold,2,cal2))
    ht=records(hold,ht1,ht2)
    assert not {r["task"]["series"]["group"] for r in tr}&{r["task"]["series"]["group"] for r in ht}
    names=("baseline","linear","macro_v1","macro_v2","micro","hybrid")
    rows=[]
    def row(r,k,accepted,reason,point,interval,prob,native_interval=None):
        s=r["task"]["series"];sc=r["m1"]["scale"];y=r["truth"];lo,hi=r["m1"]["extreme_thresholds"];event=y<lo or y>hi
        return {"id":s["id"],"group":s["group"],"precision":s["precision"],"family":r["family"],"scale":r["scale_factor"],"model":k,"accepted":accepted,"reason":reason,
                "ae":None if point is None else abs(y-point)/sc,"cover":None if interval is None else int(interval[0]<=y<=interval[1]),"width":None if interval is None else (interval[1]-interval[0])/sc,"brier":None if prob is None else (prob-event)**2,
                "native_cover":None if native_interval is None else int(native_interval[0]<=y<=native_interval[1])}
    for r in ht:
        for k,m,v in (("baseline","baseline",r["m1"]),("linear","linear",r["m1"]),("macro_v1","candidate",r["m1"]),("macro_v2","candidate",r["m2"])):
            f=v["forecast"][0]["models"][m]
            rows.append(row(r,k,f["accepted"],f["reason"],f["diagnostic_point"],f["diagnostic_interval90"],f["diagnostic_prob_extreme"]))
        f=r["micro"];p=r["task"]["series"]["precision"];g=r["task"]["series"]["group"]
        if f.get("status")=="previsto":
            intr,prob,rad=A.external_interval(f["prediction"],r["m1"]["scale"],r["m1"]["extreme_thresholds"],cal_micro[p],g)
            rows.append(row(r,"micro",True,None,f["prediction"],intr,prob,[f["lower"],f["upper"]]))
        else:rows.append(row(r,"micro",False,f.get("reason"),None,None,None))
        h=A.hybrid(r["task"],f,r["m1"],r["m2"],cal_hybrid[p])
        rows.append(row(r,"hybrid",h["accepted"],h["reason"],h.get("point"),h.get("interval"),h.get("prob")))
    def metric(rs,k):
        vals=[r[k] for r in rs if r[k] is not None];return float(np.mean(vals)) if vals else None
    def summary(rs):
        out={}
        for k in names:
            sub=[r for r in rs if r["model"]==k];ac=[r for r in sub if r["accepted"]]
            out[k]={"n":len(sub),"accepted":len(ac),"point_n":sum(r["ae"] is not None for r in sub),"interval_n":sum(r["cover"] is not None for r in sub),"prob_n":sum(r["brier"] is not None for r in sub),
                    **{key:metric(sub,key) for key in ("ae","cover","width","brier","native_cover")},
                    "accepted_metrics":{key:metric(ac,key) for key in ("ae","cover","width","brier","native_cover")}}
        return out
    def matched(k):
        ids={r["id"] for r in rows if r["model"]==k and r["accepted"]}
        return summary([r for r in rows if r["id"] in ids])
    overall=summary(rows);match={k:matched(k) for k in ("micro","hybrid","macro_v2")}
    calibrated_match={k:summary([r for r in rows if r["id"] in {q["id"] for q in rows if q["model"]==k and q["accepted"] and q["brier"] is not None}]) for k in ("micro","hybrid","macro_v2")}
    h=overall["hybrid"];hm=match["hybrid"];gate=(h["accepted"]>=.7*len(hold) and h["cover"] is not None and h["cover"]>=.85 and all(hm["hybrid"][key] is not None and hm["hybrid"][key]<min(hm[k][key] for k in ("baseline","linear","macro_v1","macro_v2") if hm[k][key] is not None) and hm["micro"][key] is not None and hm["hybrid"][key]<=hm["micro"][key]+1e-12 for key in ("ae","brier")))
    # Same micro point implies equal MAE on matched cases; require noninferiority, not impossible strict gain.
    import collections
    report={"schema":"mrc-coop-series/v1","pins":{"MRC":A.MRC_PIN,"MRCF":A.MRCF_PIN},"seed_offsets":[400000,500000],"common_horizon":1,"train":len(train),"holdout":len(hold),"groups_train":len({c["task"]["series"]["group"] for c in train}),"groups_holdout":len({c["task"]["series"]["group"] for c in hold}),"native_jobs":[j1,j2,j3,j4],"native_tasks":len(train)*2+len(hold)*2,
            "calibration_groups":{"micro":{p:len(cal_micro[p]["groups"]) for p in PREC},"hybrid":{p:len(cal_hybrid[p]["groups"]) for p in PREC}},"overall":overall,"matched":match,"matched_calibrated":calibrated_match,"by_precision":{p:summary([r for r in rows if r["precision"]==p]) for p in PREC},
            "by_family":{f:summary([r for r in rows if r["family"]==f]) for f in FAMILIES},"rejections":{k:dict(collections.Counter(r["reason"] for r in rows if r["model"]==k and not r["accepted"])) for k in ("micro","hybrid","macro_v1","macro_v2")},
            "gate":{"accepted_ge70_coverage_ge85_matched_mae_brier_beats_baselines":gate,"promotion":False},
            "case_columns":list(rows[0]),"cases":[list(r.values()) for r in rows]}
    (a.out/"evidence.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps({k:report[k] for k in ("native_tasks","calibration_groups","overall","matched","rejections","gate")},indent=2))
if __name__=="__main__":main()
