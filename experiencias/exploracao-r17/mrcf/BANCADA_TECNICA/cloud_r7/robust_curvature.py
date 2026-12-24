"""Fixed local cubic parametric curvature, optional robust residual weighting."""
import math
import numpy as np

def estimate(t,x,y,i,robust):
    if type(i) is not int or i<4 or i+4>=len(t) or len(t)!=len(x) or len(t)!=len(y):
        return None
    q=t[i-4:i+5]; p=list(zip(x[i-4:i+5],y[i-4:i+5]))
    if any(a is None or b is None for a,b in p):return None
    q=np.asarray(q,dtype=float);p=np.asarray(p,dtype=float)
    if not np.all(np.isfinite(q)) or not np.all(np.isfinite(p)):return None
    step=np.diff(q)
    if np.min(step)<=0 or np.max(step)/np.min(step)>8:return None
    st=float(max(abs(q-q[4])));p=p-p[4]
    sy=float(np.max(np.linalg.norm(p,axis=1)))
    if not math.isfinite(sy) or sy<=1e-100:return None
    u=(q-q[4])/st; z=p/sy
    X=np.vander(u,4,increasing=True);w=np.ones(9)
    try:
        if np.linalg.cond(X)>1e7:return None
        c=np.linalg.lstsq(X,z,rcond=None)[0]
        if robust:
            for _ in range(6):
                resid=np.linalg.norm(z-X@c,axis=1)
                cutoff=max(1e-9,1.5*float(np.median(resid))/math.sqrt(math.log(4)))
                w=np.minimum(1.,cutoff/np.maximum(resid,1e-100))
                mat=X*np.sqrt(w[:,None])
                if np.linalg.cond(mat)>1e7:return None
                c=np.linalg.lstsq(mat,z*np.sqrt(w[:,None]),rcond=None)[0]
        d1=c[1];d2=2*c[2];speed=float(np.linalg.norm(d1))
        if speed<=1e-8 or not math.isfinite(speed):return None
        k=float((d1[0]*d2[1]-d1[1]*d2[0])/speed**3/sy)
        return k if math.isfinite(k) else None
    except np.linalg.LinAlgError:return None
