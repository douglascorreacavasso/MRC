"""Experimental V2: rolling origin model selection, predeclared before new holdout."""
import numpy as np
try:
    from . import curvatura_series as C
except ImportError:
    import curvatura_series as C

OP="curvatura_series_v2"
SPECS=(("persist",0,0),("local",1,0))+C.MODELS

def validar(t):
    if not isinstance(t,dict) or t.get("operacao")!=OP:C.fail("Operação inválida.")
    C.validar({**t,"operacao":"curvatura_series"})
    return t

def predict(x,y,spec):
    if spec[0]=="persist":return lambda q:np.full(len(q),y[-1])
    if spec[0]=="local":return C._fit(x[-min(12,len(x)):],y[-min(12,len(y)):],("pol1",1,0),False)
    return C._fit(x,y,spec)

def select(x,y):
    n=len(x); origins=sorted(set(max(10,int(n*f)) for f in (.5,.65,.8)))
    scored=[]
    for spec in SPECS:
        errors=[]
        for cut in origins:
            fn=predict(x[:cut],y[:cut],spec)
            if fn is None:break
            ix=np.unique([min(n-1,cut+h-1) for h in (1,3,6,12)])
            p=fn(x[ix]);den=C.scale(y[:cut])
            if not np.isfinite(p).all():break
            errors.extend((np.abs(y[ix]-p)/den).tolist())
        if len(errors)<3*len(origins):continue
        complexity={"persist":0,"local":1,"pol1":1,"pol2":2,"pol3":3,"sin":3,"log":3,"exp":2}[spec[0]]
        # Winsorize at 3 to limit isolated training spikes, penalize complexity.
        score=float(np.mean(np.minimum(errors,3)))+.008*complexity
        scored.append((score,spec))
    scored.sort(key=lambda v:v[0])
    if not scored: return predict(x,y,SPECS[0]),SPECS[0],float(3),[]
    score,spec=scored[0]
    fn=predict(x,y,spec) or predict(x,y,SPECS[0])
    alternatives=[f for _,s in scored[:3] if (f:=predict(x,y,s)) is not None]
    return fn,spec,score,alternatives

def avaliar(t):
    validar(t);source={**t,"operacao":"curvatura_series"}
    r=C.avaliar(source)
    if r["state"]=="abstencao":return r
    x,y=C._samples(t["series"]);good=np.isfinite(y);xx,yy=x[good],y[good]
    sc=r["scale"];fn,spec,score,alternatives=select(xx,yy)
    cal=t.get("calibration");q05,q95=r["extreme_thresholds"]
    # Stability condition uses only observed prefix. Fixed thresholds before new holdout.
    split=max(3,len(yy)//5);last=yy[-split:];prev=yy[-2*split:-split]
    diffs=np.diff(yy);vol=max(float(np.median(np.abs(diffs-np.median(diffs))))*1.4826,sc*.005)
    rough=float(np.median(np.abs(np.diff(last))))/max(float(np.median(np.abs(np.diff(prev)))),vol*.25,1e-12)
    high_drift=r["drift_score_descriptive"]>8 and rough>3
    for row in r["forecast"]:
        q=row["x"];h=row["h"];p=float(fn([q])[0]);alts=[float(f([q])[0]) for f in alternatives]
        disagreement=(max(alts)-min(alts))/sc if alts else 0
        intr,prob,radius=C._interval(p,sc,q05,q95,None if cal is None else cal["scores"]["candidate"][str(h)])
        if not np.isfinite(p) or abs(p)>1e15:C.fail("Previsão instável.")
        far=(q-x[-1])/(x[-1]-x[0])>.30 or (x[-1]-xx[-1])>(x[-1]-x[0])*.15
        why=("fora do domínio suportado" if far else "calibração ausente" if intr is None else "regime instável" if high_drift else "discordância entre modelos" if disagreement>.40 else "validação rolling instável" if score>.55 else "intervalo largo" if radius>1.5 else None)
        row["models"]["candidate"]={"diagnostic_point":p,"point":None if why else p,"interval90":None if why else intr,"diagnostic_interval90":intr,"prob_extreme":None if why else prob,"diagnostic_prob_extreme":prob,"accepted":why is None,"reason":why,"rolling_disagreement_norm":disagreement}
    r.update(model=f"{spec[0]}:{spec[1]}:{spec[2]}",rolling_score=score,rolling_regime_flag=bool(high_drift),schema="mrc.series.result/2",limits="V2 exploratória. Seleção rolling-origin, intervalos empíricos por grupos e abstenção por instabilidade. Não promovida automaticamente.")
    return r
