"""Read-only experimental bridge MRC macro / MRCF micro (pinned source).
No data persistence, network, learning/promotion or user model modifications here.
"""
import hashlib,math,copy
from pathlib import Path
import numpy as np

MRC_PIN="d47088ce824acfc5915441f9a73ed01666e4fcf0"
MRCF_PIN="11a22e5546e295db703a8400938fd9ba28b00967"
MICRO_BLOBS={"micro_series.py":"ea53e5beb374af62fdea7790c6568b6743a6a107","motor_tecnico.py":"559ceec3d48a54a1e0d6101be30076602004a352"}

def verify_micro(path):
    for name,sha in MICRO_BLOBS.items():
        b=(Path(path)/name).read_bytes()
        if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=sha:raise ValueError("MRCF fonte divergente: "+name)

def envelope_task(task,h=1):
    if h!=1:raise ValueError("MRCF V1 possui calibração somente de um passo.")
    series=copy.deepcopy(task["series"]);xs=[r["x"] for r in series["samples"]]
    q=next((p["x"] for p in task["future"] if p["h"]==h),None)
    if q is None or not xs[-1]<q<=xs[-1]+1.5*float(np.median(np.diff(xs))):raise ValueError("Consulta fora do passo micro suportado.")
    series["samples"].append({"x":q,"y":None})
    return {"schema":"series-experience/v1","series":[series]}

def micro_result(micro,task):
    try:d=envelope_task(task)
    except ValueError as ex:return {"status":"abster","reason":str(ex)}
    r=micro.analisar_micro(d)["series"][0];f=r["forecast"]
    if r["id"]!=task["series"]["id"] or r["group"]!=task["series"]["group"] or r["precision"]!=task["series"]["precision"]:raise ValueError("Resposta de outra série.")
    return f

def macro_point(r):
    if r["state"]!="exploratorio":return None
    f=next(v for v in r["forecast"] if v["h"]==1)["models"]["candidate"]
    return f["diagnostic_point"]

def eligible(task,micro,m1,m2):
    # Independent of group calibration and future observations; fixed before new holdout.
    if micro.get("status")!="previsto" or micro.get("calibration_n",0)<9:return False,"micro_absteve"
    p=micro["prediction"];sc=m1.get("scale")
    if not sc or not all(math.isfinite(v) for v in (p,sc,micro["lower"],micro["upper"],micro["radius"])) or not micro["lower"]<=p<=micro["upper"] or micro["radius"]>micro["tolerance"]:return False,"micro_invalido"
    a,b=macro_point(m1),macro_point(m2)
    if a is None or b is None or not math.isfinite(a) or not math.isfinite(b):return False,"macro_indisponivel"
    if m2.get("rolling_regime_flag"):return False,"regime_instavel"
    if max(abs(a-p),abs(b-p),abs(a-b))/sc>.12:return False,"discordancia_macro_micro"
    geo=m1.get("geometry",{})
    if not geo.get("curvature") or task["series"]["unit_x"]!=task["series"]["unit_y"]:return False,"geometria_incompativel"
    return True,None

def group_calibration(records,kind,precision):
    """Group-level maxima and fixed representative signed errors, from train only."""
    if kind not in ("micro","hybrid"):raise ValueError("modo inválido")
    groups={}
    for r in records:
        s=r["task"]["series"]
        if s["split"]!="train":raise ValueError("calibração não pode inspecionar holdout")
        if s["precision"]!=precision:continue
        f=r["micro"];ok=f.get("status")=="previsto"
        if kind=="hybrid":ok=ok and eligible(r["task"],f,r["m1"],r["m2"])[0]
        if ok:
            err=(r["truth"]-f["prediction"])/r["m1"]["scale"]
            groups.setdefault(s["group"],[]).append((s["id"],err))
    signed=[];ma=[]
    for g in sorted(groups):
        errs=sorted(groups[g]);signed.append(errs[0][1]);ma.append(max(abs(e) for _,e in errs))
    return {"groups":sorted(groups),"signed":signed,"max_abs":ma}

def external_interval(point,scale,thresholds,cal,group):
    if group in cal["groups"]:raise ValueError("Grupo de teste na calibração")
    n=len(cal["groups"])
    if n<9:return None,None,None
    rank=math.ceil((n+1)*.9)
    if rank>n:return None,None,None
    radius=sorted(cal["max_abs"])[rank-1]
    lo,hi=thresholds
    p=(sum(point+scale*z<lo or point+scale*z>hi for z in cal["signed"])+.5)/(n+1)
    return [point-radius*scale,point+radius*scale],p,radius

def hybrid(task,micro,m1,m2,cal):
    ok,why=eligible(task,micro,m1,m2)
    if not ok:return {"accepted":False,"reason":why}
    p=micro["prediction"];sc=m1["scale"];g=task["series"]["group"]
    intr,prob,rad=external_interval(p,sc,m1["extreme_thresholds"],cal,g)
    if intr is None:return {"accepted":False,"reason":"grupos_calibracao_insuficientes"}
    if rad>.25:return {"accepted":False,"reason":"faixa_externa_larga"}
    return {"accepted":True,"reason":None,"point":p,"interval":intr,"prob":prob}
