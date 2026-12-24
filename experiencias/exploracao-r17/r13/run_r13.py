"""R13 prospective synthetic contour experiment, no real data, no production edits."""
import hashlib, json, math, pathlib, os, time, importlib.util
import numpy as np
P=pathlib.Path(__file__).resolve().parent
MRC=P.parent/"mrc"/"programa/ferramentas/geometria_imagem.py"
CURV=P.parent/"mrcf"/"BANCADA_TECNICA/cloud_r7/robust_curvature.py"
NATIVE={"mrc":"f90de76e2a4e88a4699ea3400324907b18a657bf8914149a644f7817db0e17fe","mrcf":"2823d6f2d63f74743d7cfa9eaf3b2b9c7037501928e973ef698666450862a5cd"}
REG=("clean","low_noise","high_noise","local_defect","broad_defect","impulse","missing")
POS=set(REG[:3])
METHODS=("A","B0","B1","B2","C")
def enc(x): return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def sha(x): return hashlib.sha256(x).hexdigest()
def filehash(p): return sha(p.read_bytes())
def put(p,x):
    tmp=p.with_suffix(p.suffix+".tmp");tmp.write_bytes(enc(x));os.replace(tmp,p)
def mod(name,path,expected):
    assert filehash(path)==expected,(name,filehash(path))
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m
def gen(seed,cal):
    rng=np.random.default_rng(seed); t=np.cumsum(np.r_[0,rng.uniform(.58,1.42,56)]);t=2*t/t[-1]-1
    a=rng.uniform(.31,.43); b=rng.uniform(.25,.44)
    if cal:
        if seed%2: w=a+b*np.sinc(.9*t);shape="sinc"
        else: w=a+b*(1-.42*t*t-.40*t**4+.10*t**3);shape="poly_skew"
    else:
        if seed%2:
            k=rng.uniform(2.,3.5);w=a+b*(np.arctan(k*(.8-t))+np.arctan(k*(.8+t)))/math.pi;shape="atan_plateau"
        else:
            w=a+b*np.log1p(rng.uniform(1.5,3.5)*(1-t*t));shape="log_hump"
    clean=np.c_[-w,w]
    def jitter(low,high):
        sigma=rng.uniform(low,high)*(1+.65*t*t)
        e=rng.normal(size=(len(t),2));rho=rng.uniform(0,.65,size=2)
        for j in range(1,len(t)):e[j]=rho*e[j-1]+np.sqrt(1-rho*rho)*e[j]
        return clean+e*sigma[:,None]
    lo=jitter(.0011,.0038);hi=jitter(.0043,.010)
    i=int(rng.integers(10,len(t)-10));width=rng.uniform(.055,.12);loc=hi.copy()
    def compact(center):
        d=(t-center)/width
        return np.where(abs(d)<1,.5*(1+np.cos(math.pi*d)),0.)
    bump=compact(t[i]);sgn=rng.choice([-1,1]);amp=rng.uniform(.025,.075)
    if seed%2: bump=bump-compact(t[i]+.115)
    loc[:,1]+=sgn*amp*bump
    broad=lo.copy();center=rng.uniform(-.28,.28)
    broad[:,1]+=rng.choice([-1,1])*rng.uniform(.018,.035)*np.exp(-.5*((t-center)/rng.uniform(.16,.34))**2)
    impulse=hi.copy();impulse[rng.integers(7,len(t)-7),1]+=rng.choice([-1,1])*rng.uniform(.12,.2)
    missing=hi.copy().tolist();missing[int(rng.integers(7,len(t)-7))][seed%2]=None
    return t,shape,{"clean":clean.tolist(),"low_noise":lo.tolist(),"high_noise":hi.tolist(),"local_defect":loc.tolist(),"broad_defect":broad.tolist(),"impulse":impulse.tolist(),"missing":missing}
def measure(t,xy,mrc,curv):
    if any(a is None or b is None for a,b in xy):return {"reason":"missing","raw":None,"mrc_calls":0,"mrcf_calls":0}
    arr=np.asarray(xy);t=np.asarray(t)
    if not np.all(np.isfinite(arr)) or not np.all(np.isfinite(t)) or np.any(arr[:,0]>=arr[:,1]) or np.any(np.diff(t)<=0):return {"reason":"invalid","raw":None,"mrc_calls":0,"mrcf_calls":0}
    resid=arr.sum(axis=1);diff=np.diff(resid);mad=np.median(np.abs(diff-np.median(diff)))
    scale=max(.0005,float(1.4826*mad/math.sqrt(2)))
    peak=float(np.max(np.abs(resid)));impulse=peak>.06 or (peak>.05 and peak>9*scale)
    grid=(np.arange(96)+.5)/96*2.4-1.2; yy,xx=np.meshgrid(grid,grid,indexing="ij")
    l=np.interp(grid,t,arr[:,0]);r=np.interp(grid,t,arr[:,1]);mask=((xx>=l[:,None])&(xx<=r[:,None])&(abs(yy)<=1)).astype(np.float32)
    corr=float(mrc.simetrias_espectro(mask)["simetria.espelho_horizontal"])
    mask=mask.astype(bool);mirror=np.fliplr(mask);iou=float((mask&mirror).sum()/(mask|mirror).sum())
    ar=np.abs(resid);q90=float(np.quantile(ar,.9));medmax=max(float(np.median(ar[i:i+5])) for i in range(len(ar)-4))
    rb=max([q90/scale]+[float(np.max(np.abs(np.convolve(resid,np.ones(k)/k,"valid"))))*math.sqrt(k)/scale for k in (3,5,9,13)])
    # Observed winsorized lag-one, robust differenced scale; no regime label.
    d=resid-np.median(resid);clip=max(.0005,float(1.4826*np.median(abs(d))))*3
    d=np.clip(d,-clip,clip);den=float(np.linalg.norm(d[:-1])*np.linalg.norm(d[1:]))
    rho=0. if den<=1e-14 else float(np.clip(np.dot(d[:-1],d[1:])/den,-.6,.8))
    sigma=max(.0005,scale/math.sqrt(1-rho))
    local=-1.;center=len(resid)//2
    for k in (2,3,4):
        u=np.linspace(-1,1,2*k+1);span=4*k+1
        templates=[]
        for v in (np.ones_like(u),1-np.abs(u),np.exp(-.5*(u/.55)**2)):
            v=v/v.sum();templates.append(np.r_[np.full(k,-1/(2*k)),v,np.full(k,-1/(2*k))])
        bi=np.sin(math.pi*u);bi=bi-bi.mean();bi=bi/np.abs(bi).sum()
        templates.append(np.r_[np.zeros(k),bi,np.zeros(k)])
        W=np.asarray(templates);distance=abs(np.arange(span)[:,None]-np.arange(span)[None,:])
        R=rho**distance;norm=np.sqrt(np.maximum(1e-9,np.einsum("ij,jk,ik->i",W,R,W)))*sigma
        w=np.lib.stride_tricks.sliding_window_view(resid,span)
        mat=abs(w@W.T)/norm
        row,col=np.unravel_index(np.argmax(mat),mat.shape);score=float(mat[row,col])
        if score>local:local=score;center=int(row+2*k)
    discrepancies=[]
    for i in sorted(set(max(4,min(len(resid)-5,center+shift)) for shift in (-3,0,3))):
        u=curv.estimate(t.tolist(),(-arr[:,0]).tolist(),t.tolist(),i,True);v=curv.estimate(t.tolist(),arr[:,1].tolist(),t.tolist(),i,True)
        discrepancies.append(None if u is None or v is None else abs(u-v))
    kscore=None if any(q is None for q in discrepancies) else float(max(discrepancies)/scale)
    return {"reason":"impulse_guard" if impulse else "valid","raw":{"corr":corr,"iou":iou,"q90":q90,"medmax":medmax,"peak":peak,"resid_scale":scale,"resid_rho":rho,"resid_sigma":sigma,"resid_score":rb,"curv_score":kscore,"local_score":local,"local_center":center},"mrc_calls":1,"mrcf_calls":len(discrepancies)*2}
def rows_for(seed,cal,mrc,curv):
    t,shape,data=gen(seed,cal);regimes=REG[:3] if cal else REG
    return [{"id":f"micro-r13-{seed}-{reg}","partition":"calibration" if cal else "holdout","seed":seed,"family":shape,"regime":reg,"truth_symmetric":reg in POS,"input_sha256":sha(enc([t.tolist(),data[reg]])),**measure(t,data[reg],mrc,curv)} for reg in regimes]
def qtile(vals,p):return float(np.quantile(vals,p,method="higher"))
def scale_group(q,cut):
    return "clean" if q["resid_scale"]<=.0006 else ("low" if q["resid_scale"]<=cut else "high")
def thresholds(usable):
    return {"n":len(usable),"resid95":qtile([z["resid_score"] for z in usable],.95),
       "local90":qtile([z["local_score"] for z in usable],.90),
       "local975":qtile([z["local_score"] for z in usable],.975),
       "curv975":qtile([z["curv_score"] for z in usable],.975)}
def calibrate(rows):
    usable=[z["raw"] for z in rows if z["reason"]=="valid" and z["raw"]["curv_score"] is not None]
    assert len(usable)>=.90*len(rows),"guard coverage failed during calibration"
    cut=float(np.median([z["resid_scale"] for z in usable if z["resid_scale"]>.0006]))
    strata={"pooled":thresholds(usable)};rho_cuts={}
    for name in ("clean","low","high"):
        sub=[q for q in usable if scale_group(q,cut)==name]
        if len(sub)<40:continue
        strata[name]=thresholds(sub)
        if name!="clean":
            rho_cuts[name]=float(np.median([q["resid_rho"] for q in sub]))
            for tag in ("lo","hi"):
                subset=[q for q in sub if ("lo" if q["resid_rho"]<=rho_cuts[name] else "hi")==tag]
                if len(subset)>=40:strata[f"{name}_{tag}"]=thresholds(subset)
    return {"accepted_for_fit":len(usable),"n":len(rows),"scale_cut":cut,"rho_cuts":rho_cuts,"strata":strata}
def observed_group(q,cal):
    name=scale_group(q,cal["scale_cut"]);base=name if name in cal["strata"] else "pooled"
    if name in cal["rho_cuts"]:
        tag="lo" if q["resid_rho"]<=cal["rho_cuts"][name] else "hi";candidate=f"{name}_{tag}"
        if candidate in cal["strata"]:return candidate
    return base
def decide(row,cal):
    q=row["raw"]; valid=q is not None
    if not valid: return dict.fromkeys(METHODS,False)
    a=q["corr"]>=.8
    b0=q["q90"]<=.018 and q["medmax"]<=.025 and q["peak"]<=.065 and q["iou"]>=.90
    guard=row["reason"]=="valid"
    b1=guard and q["resid_score"]<=cal["strata"]["pooled"]["resid95"]
    group=observed_group(q,cal);lim=cal["strata"][group]
    b2=guard and q["resid_score"]<=lim["resid95"]
    local=q["local_score"];curv=q["curv_score"]
    focal=local>lim["local975"] or (curv is not None and local>lim["local90"] and curv>lim["curv975"])
    c=b2 and a and curv is not None and not focal
    return {"A":bool(a),"B0":bool(b0),"B1":bool(b1),"B2":bool(b2),"C":bool(c)}
def wilson(k,n):
    if not n:return None
    p=k/n;z=1.95996398454;den=1+z*z/n;cen=(p+z*z/(2*n))/den;rad=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,cen-rad),min(1,cen+rad)]
def scores(rows):
    out={};n=len(rows);pos=sum(r["truth_symmetric"] for r in rows);neg=n-pos
    for m in METHODS:
        tp=sum(r["decisions"][m] and r["truth_symmetric"] for r in rows);fp=sum(r["decisions"][m] and not r["truth_symmetric"] for r in rows);acc=tp+fp
        out[m]={"n":n,"positive":pos,"negative":neg,"true_cert":tp,"false_cert":fp,"recall":tp/pos if pos else None,"fpr":fp/neg if neg else None,"coverage":acc/n,"precision":tp/acc if acc else None,"recall_wilson95":wilson(tp,pos),"fpr_wilson95":wilson(fp,neg)}
    return out
def run():
    start=time.monotonic();mrc=mod("mrc_native",MRC,NATIVE["mrc"]);curv=mod("mrcf_native",CURV,NATIVE["mrcf"])
    o=P/"output";o.mkdir(exist_ok=True);cp=o/"checkpoints";cp.mkdir(exist_ok=True)
    lock={"schema":"mrc-mrcf-r13-conditional-template/v1","prereg_sha":filehash(P/"PREREG.md"),"runner_sha":filehash(P/"run_r13.py"),"native_shas":NATIVE,"calibration_seeds":[350000,350239],"holdout_seeds":[351000,351239]}
    assert json.loads((P/"prereg-lock.json").read_bytes())==lock
    pin=sha(enc(lock));fresh=reused=0;new_calls=[0,0]
    def batch(seeds,is_cal,calibration=None):
        nonlocal fresh,reused
        rows=[]
        for seed in seeds:
            f=cp/f"{seed}.json"
            if f.exists():
                pay=json.loads(f.read_bytes());assert pay["pin"]==pin and pay["digest"]==sha(enc(pay["rows"]));rec=pay["rows"];reused+=1
            else:
                rec=rows_for(seed,is_cal,mrc,curv);put(f,{"pin":pin,"digest":sha(enc(rec)),"rows":rec});fresh+=1;new_calls[0]+=sum(r["mrc_calls"] for r in rec);new_calls[1]+=sum(r["mrcf_calls"] for r in rec)
            if calibration:
                rec=[dict(r,decisions=decide(r,calibration)) for r in rec]
            rows.extend(rec)
        return rows
    calrows=batch(range(350000,350240),True);cal=calibrate(calrows);put(o/"calibration.json",cal)
    calsha=filehash(o/"calibration.json")
    records=batch(range(351000,351240),False,cal)
    assert calsha==filehash(o/"calibration.json")
    assert len(records)==1680 and len(calrows)==720 and len({r["id"] for r in records+calrows})==2400
    results={reg:{sh:scores([r for r in records if r["regime"]==reg and (sh=="all" or r["family"]==sh)]) for sh in ("all","log_hump","atan_plateau")} for reg in REG}
    positives=scores([r for r in records if r["truth_symmetric"]]);defects=scores([r for r in records if r["regime"] in ("local_defect","broad_defect")])
    ref=max(("B0","B1","B2"),key=lambda m:(positives[m]["recall"],m))
    gate={}
    for regime in REG[:3]:
        for family in ("all","log_hump","atan_plateau"):
            m=results[regime][family];gate[f"{regime}_{family}_coverage"]=m["C"]["recall"]>=.85
            gate[f"{regime}_{family}_loss"]=max(m[x]["recall"] for x in ("B0","B1","B2"))-m["C"]["recall"]<=.1+1e-12
    gate["defect_gain"]=defects[ref]["false_cert"]>0 and defects["C"]["false_cert"]<=.75*defects[ref]["false_cert"]
    gate["defect_absolute"]=defects["C"]["fpr"]<=.10
    for regime in ("local_defect","broad_defect"):
        for family in ("log_hump","atan_plateau"):
            m=results[regime][family];gate[f"{regime}_{family}_no_increase"]=m["C"]["false_cert"]<=m[ref]["false_cert"]
    for regime in ("impulse","missing"):gate[regime+"_no_certificate"]=results[regime]["all"]["C"]["false_cert"]==0
    gate["structural_no_relaxation"]=all(not r["decisions"]["C"] or r["decisions"]["B2"] for r in records)
    observed={group:scores([r for r in records if r["raw"] is not None and observed_group(r["raw"],cal)==group]) for group in cal["strata"] if any(r["raw"] is not None and observed_group(r["raw"],cal)==group for r in records)}
    result={"observed_strata":observed,"schema":lock["schema"],"pin":pin,"native":NATIVE,"calibration_sha":calsha,"calibration_count":len(calrows),"holdout_count":len(records),"fresh_checkpoint_count":fresh,"reused_checkpoint_count":reused,"prior_replay":0,"native_calls_new":{"mrc":new_calls[0],"mrcf":new_calls[1]},"calibration":cal,"comparison_reference":ref,"gate":{"checks":gate,"pass":all(gate.values())},"positives":positives,"defects":defects,"groups":results,"elapsed_seconds":time.monotonic()-start}
    put(o/"summary.json",result)
    # No raw contours, only input hashes and synthetic aggregate metrics; calibration separate partition.
    (o/"experience.jsonl").write_bytes(b"".join(enc({"record":r,"digest":sha(enc(r))})+b"\n" for r in calrows+records))
    print(json.dumps({k:result[k] for k in ("calibration_count","holdout_count","comparison_reference","gate","positives","defects","native_calls_new","elapsed_seconds")},indent=2))
if __name__=="__main__": run()
