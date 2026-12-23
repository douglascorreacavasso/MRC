"""MRC numerical-series lab, declarative operations on authorized technical data.
No I/O, randomness, eval, network or automatic promotion in the motor.
"""
import math
import re
import numpy as np

HORIZONS = (1, 3, 6, 12)
MODELS = (("pol1",1,0),("pol2",2,0),("pol3",3,0)) + tuple(("sin",v,0) for v in (1.5,2.25,3,4,5,6)) + tuple(("exp",v,0) for v in (-2,-1,-.5,.5,1,2)) + tuple(("log",v,c) for v in (1.5,3,5) for c in (-.5,0,.5))
KEYS = ("baseline","linear","candidate")
IDENT = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

def fail(msg):
    raise ValueError(msg)

def num(v, bound=1e12):
    if type(v) not in (float,int) or not math.isfinite(v) or abs(v)>bound:fail("Número não finito ou fora do limite.")
    return float(v)

def _samples(s):
    if not isinstance(s,dict) or set(s)-{"id","group","unit_x","unit_y","samples","split","precision"}:fail("Campos da série incompatíveis.")
    for k in ("id","group","unit_x","unit_y"):
        if not isinstance(s.get(k),str) or not IDENT.fullmatch(s[k]):fail("Identificador ou unidade inválida.")
    if s.get("split") not in ("train","holdout"):fail("Declare partição de grupos.")
    if s.get("precision","alta") not in ("alta","baixa"):fail("Precisão inválida.")
    rows=s.get("samples")
    if not isinstance(rows,list) or not 16<=len(rows)<=400:fail("Série entre 16 e 400 amostras.")
    xx,yy=[],[]
    for r in rows:
        if not isinstance(r,dict) or set(r)!={"x","y"}:fail("Amostra: x e y.")
        xx.append(num(r["x"]));yy.append(float("nan") if r["y"] is None else num(r["y"]))
    x=np.array(xx);y=np.array(yy);span=float(x[-1]-x[0])
    if span<=0 or np.any(np.diff(x)<=max(1e-12,span*1e-10)):fail("x deve crescer com espaçamento numericamente resolvível.")
    return x,y

def _future(f,x):
    if not isinstance(f,list) or not 1<=len(f)<=4:fail("Horizontes: 1 a 4.")
    out={}
    for item in f:
        if not isinstance(item,dict) or set(item)!={"h","x"} or type(item["h"]) is not int or item["h"] not in HORIZONS or item["h"] in out:fail("Horizonte inválido.")
        q=num(item["x"])
        if q<=x[-1] or q>x[-1]+100*(x[-1]-x[0]):fail("Consulta futura inválida.")
        out[item["h"]]=q
    if any(out[k]>=out[l] for k,l in zip(sorted(out),sorted(out)[1:])):fail("Horizontes e x precisam crescer juntos.")
    return out

def _cal(cal):
    if cal is None:return None
    if not isinstance(cal,dict) or set(cal)!={"schema","groups","scores"} or cal["schema"]!="mrc.series.calibration/1":fail("Calibração incompatível.")
    groups=cal["groups"]
    if not isinstance(groups,list) or not 9<=len(groups)<=96 or not all(isinstance(g,str) and IDENT.fullmatch(g) for g in groups) or len(set(groups))!=len(groups):fail("Grupos de calibração inválidos.")
    scores=cal["scores"]
    if not isinstance(scores,dict) or set(scores)!=set(KEYS):fail("Modelos de calibração incompatíveis.")
    for m in scores:
        if not isinstance(scores[m],dict) or set(scores[m])!={str(h) for h in HORIZONS}:fail("Horizontes de calibração incompatíveis.")
        for h in scores[m]:
            item=scores[m][h]
            if not isinstance(item,dict) or set(item)!={"max_abs","signed"} or any(not isinstance(item[k],list) or len(item[k])!=len(groups) for k in item):fail("Resíduos e grupos incompatíveis.")
            for a,b in zip(item["max_abs"],item["signed"]):
                aa,bb=num(a,1e6),num(b,1e6)
                if aa<0 or abs(bb)>aa+1e-12:fail("Calibração inconsistente.")
    return cal

def validar(t):
    if not isinstance(t,dict) or set(t)-{"operacao","nome","series","future","calibration"} or t.get("operacao")!="curvatura_series":fail("Operação inválida.")
    x,y=_samples(t.get("series"));_future(t.get("future"),x)
    cal=_cal(t.get("calibration"))
    if cal is not None and (t["series"]["split"]!="holdout" or t["series"]["group"] in cal["groups"]):fail("Calibração não pode reutilizar o grupo alvo.")
    return t

def scale(y):
    return max(float(np.quantile(y,.95)-np.quantile(y,.05)), float(np.max(np.abs(y)))*1e-10, 1e-9)

def robust_fit(A,y,robust=True):
    w=np.ones(len(y));coef=None
    for _ in range(3 if robust else 1):
        w0=np.sqrt(w);coef,_,rank,_=np.linalg.lstsq(A*w0[:,None],y*w0,rcond=1e-11)
        if rank<A.shape[1] or not np.isfinite(coef).all():return None
        res=y-A@coef;mad=max(float(np.median(np.abs(res-np.median(res))))*1.4826,1e-10)
        w=np.minimum(1.,1.5*mad/np.maximum(np.abs(res),1e-12))
    return coef

def _basis(z,spec):
    typ,v,c=spec
    if typ.startswith("pol"):return np.stack([z**i for i in range(v+1)],axis=1)
    if typ=="sin":return np.stack([np.ones_like(z),np.sin(v*z),np.cos(v*z)],axis=1)
    if typ=="exp":return np.stack([np.ones_like(z),np.exp(np.clip(v*z,-30,30))],axis=1)
    return np.stack([np.ones_like(z),1/(1+np.exp(np.clip(-v*(z-c),-30,30)))],axis=1)

def _fit(x,y,spec,robust=True):
    center=float((x[0]+x[-1])/2);half=float((x[-1]-x[0])/2)
    if half<=0:return None
    ys=scale(y);ym=float(np.median(y))
    A=_basis((x-center)/half,spec);c=robust_fit(A,(y-ym)/ys,robust)
    if c is None:return None
    def predict(q):
        return ym+ys*(_basis((np.asarray(q)-center)/half,spec)@c)
    return predict

def _candidate(x,y):
    cut=max(10,int(len(x)*.75));xt,yt=x[:cut],y[:cut];xv,yv=x[cut:],y[cut:];sc=scale(yt)
    baseline=float(np.median(np.abs(yv-yt[-1]))/sc)
    best=None
    for s in MODELS:
        fit=_fit(xt,yt,s)
        if fit is None:continue
        val=fit(xv)
        if not np.isfinite(val).all():continue
        err=float(np.median(np.abs(yv-val))/sc)
        complexity=(s[1]+1) if s[0].startswith("pol") else (4 if s[0] in ("sin","log") else 3)
        score=err+0.005*complexity
        if best is None or score<best[0]:best=(score,err,s)
    if best is None or best[1]>baseline*1.03+0.015:
        return lambda q:np.full(len(q),y[-1]),"persistencia",baseline,baseline
    fit=_fit(x,y,best[2])
    if fit is None:return lambda q:np.full(len(q),y[-1]),"persistencia",baseline,baseline
    name=f"{best[2][0]}:{best[2][1]}:{best[2][2]}"
    return fit,name,best[1],baseline

def local_derivatives(t,v,width):
    # Polynomial in centered local coordinate; smoothing does not fill observed missing values.
    out=np.zeros((len(t),2))
    for i,xi in enumerate(t):
        idx=np.argsort(np.abs(t-xi),kind="stable")[:min(width,len(t))]
        d=t[idx]-xi;radius=float(np.max(np.abs(d)));z=d/radius
        vv=v[idx];shift=float(np.median(vv));sc=scale(vv)
        c=robust_fit(np.stack([np.ones_like(z),z,z*z,z*z*z],axis=1),(vv-shift)/sc)
        if c is None:fail("Janela geometricamente degenerada.")
        out[i]=[sc*c[1]/radius,2*sc*c[2]/radius**2]
    return out

def geometry(x,y,precision,unit_x,unit_y):
    width=9 if precision=="alta" else 21
    d1=np.gradient(y,x,edge_order=2);d2=np.gradient(d1,x,edge_order=2)
    D=local_derivatives(x,y,width);slope,acc=D[:,0],D[:,1]
    # Curvature y=f(x) only physical if commensurate units (same declared units).
    k0=d2/np.power(1+d1*d1,1.5);k=acc/np.power(1+slope*slope,1.5)
    good=unit_x==unit_y
    xx=(x-x[0])/(x[-1]-x[0]);ys=scale(y)
    # Explicit dimensionless comparison, not physical curvature where units differ.
    sd=slope*(x[-1]-x[0])/ys;ad=acc*(x[-1]-x[0])**2/ys
    kd=ad/np.power(1+sd*sd,1.5)
    if not np.isfinite(D).all() or not np.isfinite(kd).all():fail("Geometria instável.")
    return {"x":x.tolist(),"d1":slope.tolist(),"d2":acc.tolist(),"baseline_d1":d1.tolist(),"baseline_d2":d2.tolist(),
            "curvature":k.tolist() if good else None,"baseline_curvature":k0.tolist() if good else None,"curvature_normalized":kd.tolist(),
            "curvature_unit":("1/"+unit_x) if good else None,"window":width,
            "curvature_quantiles":[float(np.quantile(np.abs(kd),p)) for p in (.5,.9,.99)]}

def parametric_curvature(t,x,y,width=9):
    t,x,y=map(lambda z:np.asarray(z,dtype=float),(t,x,y))
    if t.ndim!=1 or not 9<=len(t)<=400 or x.shape!=t.shape or y.shape!=t.shape or not all(np.isfinite(z).all() for z in (t,x,y)) or np.any(np.diff(t)<=0):fail("Trajetória inválida.")
    dx=local_derivatives(t,x,width);dy=local_derivatives(t,y,width)
    speed2=dx[:,0]**2+dy[:,0]**2
    k=np.divide(dx[:,0]*dy[:,1]-dy[:,0]*dx[:,1],speed2**1.5,out=np.full(len(t),np.nan),where=speed2>1e-16)
    return [float(a) if math.isfinite(float(a)) else None for a in k]

def quant90(a):
    n=len(a);r=math.ceil((n+1)*.9)
    if r>n:return None
    return float(sorted(a)[r-1])

def _interval(point,sc,lo,hi,row):
    if row is None:return None,None,None
    q=quant90(row["max_abs"])
    if q is None:return None,None,None
    signed=np.asarray(row["signed"]);event=((point+sc*signed)<lo)|((point+sc*signed)>hi)
    prob=(int(np.sum(event))+.5)/(len(signed)+1)
    return [point-q*sc,point+q*sc],float(prob),q

def avaliar(t):
    validar(t)
    s=t["series"];x,y=_samples(s);f=_future(t["future"],x);cal=t.get("calibration")
    valid=np.isfinite(y);missing=1-float(valid.mean())
    if valid.sum()<12 or missing>.4:
        return {"schema":"mrc.series.result/1","id":s["id"],"state":"abstencao","reason":"amostras insuficientes","forecast":[]}
    xx,yy=x[valid],y[valid];sc=scale(yy);precision=s.get("precision","alta")
    geo=geometry(xx,yy,precision,s["unit_x"],s["unit_y"])
    predictor,model,cv,base_cv=_candidate(xx,yy)
    lin=_fit(xx[-min(12,len(xx)):],yy[-min(12,len(yy)):],("pol1",1,0),False)
    q05,q95=map(float,np.quantile(yy,[.05,.95]))
    med=float(np.median(yy));mad=max(float(np.median(np.abs(yy-med))*1.4826),sc*1e-6)
    trend=np.diff(yy)/np.diff(xx);tmed=float(np.median(trend));tmad=max(float(np.median(np.abs(trend-tmed))*1.4826),1e-9)
    extrema=[int(i) for i in np.where(np.abs(yy-med)>6*mad)[0]]
    variations=[int(i) for i in np.where(np.abs(trend-tmed)>6*tmad)[0]]
    # Drift flag is descriptive; deliberately not a change-point certification.
    dif=float(abs(np.median(trend[-max(3,len(trend)//4):])-np.median(trend[:max(3,len(trend)//4)]))/(tmad+1e-12))
    result=[]
    for h,q in sorted(f.items()):
        points={"baseline":float(yy[-1]),"linear":float(lin([q])[0]) if lin else float(yy[-1]),"candidate":float(predictor([q])[0])}
        far=(q-x[-1])/(x[-1]-x[0])>.30 or (x[-1]-xx[-1])>(x[-1]-x[0])*.15
        row={"h":h,"x":q,"models":{}}
        for k,p in points.items():
            if not math.isfinite(p) or abs(p)>1e15:fail("Previsão instável.")
            intr,prob,radius=_interval(p,sc,q05,q95,None if cal is None else cal["scores"][k][str(h)])
            why=("fora do domínio suportado" if far else "calibração ausente" if intr is None else "intervalo largo" if radius>2.5 else None)
            row["models"][k]={"diagnostic_point":p,"point":None if why else p,"interval90":None if why else intr,
                               "diagnostic_interval90":intr,"prob_extreme":None if why else prob,"diagnostic_prob_extreme":prob,
                               "accepted":why is None,"reason":why}
        result.append(row)
    return {"schema":"mrc.series.result/1","id":s["id"],"state":"exploratorio","model":model,"inner_cv_mae_norm":cv,
            "inner_baseline_mae_norm":base_cv,"scale":sc,"precision":precision,"missing_fraction":missing,
            "geometry":geo,"extreme_thresholds":[q05,q95],"level_outlier_indices_observed":extrema,
            "slope_variation_indices_observed":variations,"drift_score_descriptive":dif,"forecast":result,
            "limits":"Curvatura local robusta; previsão fora do domínio é recusada. Intervalos/probabilidades empíricos dependem de calibração por grupos; não garantias em mudança de regime. Sem aprendizado ou promoção automática."}
