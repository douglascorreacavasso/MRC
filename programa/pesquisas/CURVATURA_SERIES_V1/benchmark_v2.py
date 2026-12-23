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
    offset=200000 if split=="train" else 300000
    for fi,f in enumerate(FAMILIES):
      for pi,prec in enumerate(PREC):
       for rep in range(2):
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
        group=f"v2-{split}-{f}-{prec}-{rep}"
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

def summarize(rows):
    def metric(r,key):
        vals=[a[key] for a in r if a[key] is not None];return round(float(np.mean(vals)),6) if vals else None
    out={}
    for k in KEYS:
      subset=[r for r in rows if r["model"]==k]; ac=[r for r in subset if r["accepted"]]
      out[k]={"n":len(subset),"accepted_rate":len(ac)/len(subset),"mae_norm":metric(subset,"ae"),"coverage90":metric(subset,"cover"),"width_norm":metric(subset,"width"),"brier":metric(subset,"brier"),"accepted_mae":metric(ac,"ae"),"accepted_coverage90":metric(ac,"cover")}
    return out

def assess(c,r):
    rows=[]
    for p in r["forecast"]:
      h=p["h"];actual=c["truth"][h];thresholds=r["extreme_thresholds"];event=actual<thresholds[0] or actual>thresholds[1]
      for k,v in p["models"].items():
        intr=v["diagnostic_interval90"];prob=v["diagnostic_prob_extreme"]
        rows.append({"id":r["id"],"group":c["task"]["series"]["group"],"family":c["family"],"precision":r["precision"],"scale":c["scale"],"h":h,"model":k,"accepted":v["accepted"],"reason":v["reason"],"ae":abs(v["diagnostic_point"]-actual)/r["scale"],"cover":int(intr[0]<=actual<=intr[1]) if intr else None,"width":(intr[1]-intr[0])/r["scale"] if intr else None,"brier":(prob-event)**2 if prob is not None else None})
    return rows

def geom(c,r):
    if c["d1"] is None:return None
    ix=c["valid"];d1=c["d1"][ix];d2=c["d2"][ix];k=d2/(1+d1*d1)**1.5
    g=r["geometry"];sel=slice(5,-5);out={}
    for name,d in (("d1",d1),("d2",d2),("curvature",k)):
      fac=1 if name=="d1" else c["scale"]
      out[name]={p:float(np.mean(np.abs(np.array(g[prefix+name])[sel]-d[sel]))*fac) for p,prefix in (("candidate",""),("baseline","baseline_"))}
    return out

def main():
    a=argparse.ArgumentParser();a.add_argument("--profile",type=Path,required=True);a.add_argument("--out",type=Path,required=True);a=a.parse_args()
    assert a.profile.resolve()!=Path(os.environ.get("LOCALAPPDATA",".")).resolve()
    a.profile.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
    os.environ["LOCALAPPDATA"]=str(a.profile);os.environ["MRC_PROGRAM_ROOT"]=str(Path(__file__).resolve().parents[2]);os.environ["MRC_MEGA_DATA"]=str(a.profile/"unused")
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
    from ferramentas import calculos_json as e,curvatura_series as C
    e.HOME=a.profile/"calculos"
    train=list(cases("train"));hold=list(cases("holdout"))
    rtrain,j1=native(e,[c["task"] for c in train])
    cal={p:calibrate(train,rtrain,p) for p in PREC}
    assert not set().union(*(set(x["groups"]) for x in cal.values()))&{c["task"]["series"]["group"] for c in hold}
    for c in hold:c["task"]["calibration"]=cal[c["task"]["series"]["precision"]]
    rhold,j2=native(e,[c["task"] for c in hold])
    rows=[row for c,r in zip(hold,rhold) for row in assess(c,r)]
    geometry=[]
    for c,r in zip(hold,rhold):
        gg=geom(c,r)
        if gg:geometry.append({"family":c["family"],"precision":r["precision"],"scale":c["scale"],"errors":gg})
    overall=summarize(rows)
    selected={(r["id"],r["h"]) for r in rows if r["model"]=="candidate" and r["accepted"]};matched=summarize([r for r in rows if (r["id"],r["h"]) in selected]) if selected else None
    co=overall["candidate"]
    gate=co["mae_norm"]<min(overall[k]["mae_norm"] for k in ("baseline","linear")) and co["brier"]<=min(overall[k]["brier"] for k in ("baseline","linear")) and co["accepted_rate"]>=.7 and (co["accepted_coverage90"] or 0)>=.85 and matched is not None and matched["candidate"]["mae_norm"]<min(matched[k]["mae_norm"] for k in ("baseline","linear"))
    # Separate native abstention and existing frequency operation regression.
    import copy
    far=copy.deepcopy(hold[0]["task"]);far["future"]=[{"h":1,"x":far["series"]["samples"][-1]["x"]+10*far["series"]["samples"][-1]["x"]}]
    sparse=copy.deepcopy(hold[1]["task"]);sparse["series"]["samples"]=[{"x":r["x"],"y":r["y"] if i<5 else None} for i,r in enumerate(sparse["series"]["samples"])]
    rr,j3=native(e,[far,sparse,{"operacao":"frequencia","valores":[1,2,3],"limiar":2}])
    assert all(not x["accepted"] for x in rr[0]["forecast"][0]["models"].values());assert rr[1]["state"]=="abstencao"
    assert rr[2]==e.exact({"operacao":"frequencia","valores":[1,2,3],"limiar":2})
    assert rhold[0]==e.exact(hold[0]["task"])
    t=np.linspace(0,2*np.pi,81);k=np.array(C.parametric_curvature(t,2*np.cos(t),2*np.sin(t)));circle=float(np.median(np.abs(k[4:-4]-.5)));assert circle<.015
    diagnostics=[]
    for c,r in zip(hold,rhold):
        flagged={c["valid"][i] for i in r["level_outlier_indices_observed"]}; actual=set(c["bad"]);diagnostics.append({"precision":r["precision"],"family":c["family"],"tp":len(flagged&actual),"fp":len(flagged-actual),"fn":len(actual-flagged),"drift_score":r["drift_score_descriptive"],"variation_count":len(r["slope_variation_indices_observed"])})
    anomaly={p:{k:sum(r[k] for r in diagnostics if r["precision"]==p) for k in ("tp","fp","fn","variation_count")} for p in PREC}
    regret=[]
    for i in range(0,len(rows),3):
        a0,a1,a2=rows[i:i+3]
        if a2["ae"]>min(a0["ae"],a1["ae"]):regret.append([a2["id"],a2["h"],round(a2["ae"],6),round(min(a0["ae"],a1["ae"]),6)])
    report={"schema":"mrc.series.experiment/1","dataset":"V2 new independent groups, seed offsets 200000/300000; fixed rolling selection before evaluation","train":len(train),"holdout":len(hold),"independent_groups_train":len({c["task"]["series"]["group"] for c in train}),"independent_groups_holdout":len({c["task"]["series"]["group"] for c in hold}),"native_jobs":[j1,j2,j3],"native_tasks":len(train)+len(hold)+3,"overall":overall,"matched_accepted_subset":matched,"by_precision":{p:summarize([r for r in rows if r["precision"]==p]) for p in PREC},"by_scale":{str(s):summarize([r for r in rows if r["scale"]==s]) for s in (.2,1.,5.)},"by_family":{f:summarize([r for r in rows if r["family"]==f]) for f in FAMILIES},"by_horizon":{str(h):summarize([r for r in rows if r["h"]==h]) for h in HS},"geometry":{p:{m:{k:float(np.mean([g["errors"][m][k] for g in geometry if g["precision"]==p])) for k in ("candidate","baseline")} for m in ("d1","d2","curvature")} for p in PREC},"circle_median_abs_error":circle,"anomaly_descriptive":anomaly,"drift_mean_by_family":{f:float(np.mean([d["drift_score"] for d in diagnostics if d["family"]==f])) for f in FAMILIES},"forecast_regrets":{"columns":["id","h","candidate_ae","best_baseline_ae"],"rows":regret},"gate":{"mae_brier_beats_both_matched_mae_coverage_ge85_accept_ge70":gate,"promotion":False},"rejected_cases":[r for r in rows if r["model"]=="candidate" and (not r["accepted"] or r["cover"]==0)],"checks":{"out_of_domain":True,"sparse_abstention":True,"existing_operation":True,"native_direct_equivalence":True,"duplicate_submit":True}}
    (a.out/"evidence.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    (a.out/"fixture.json").write_text(json.dumps({"schema":"series-experience/v1","series":[train[0]["task"]["series"]]},indent=2),encoding="utf-8")
    print(json.dumps({k:report[k] for k in ("native_tasks","overall","geometry","gate","checks")},indent=2))
if __name__=="__main__":main()
