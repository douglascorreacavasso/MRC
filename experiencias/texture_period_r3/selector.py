import numpy as np
from native.padroes_textura import patterns
def independent(patch):
    g=patch[:,:,0].astype(float)
    x=np.arange(g.shape[1],dtype=float);x-=x.mean()
    g-=g.mean(axis=1,keepdims=True)
    g-=((g@x)/(x@x))[:,None]*x
    if np.mean(g*g)<20:return None,None
    windows=[g[:48],g[48:],g[:,:64],g[:,64:]]
    def losses(k):
        return np.array([np.mean((w[:,k:]-w[:,:-k])**2)/max(np.mean(w*w)*2,1e-9) for w in windows])
    ls={k:losses(k) for k in range(5,34)}
    for k in range(6,33):
        l=float(np.median(ls[k]))
        if l<=.15 and max(ls[k])<=.22 and min(np.median(ls[k-1]),np.median(ls[k+1]))>=l+.015:
            return k,l
    return None,None

def decide(patch):
    a=patterns(patch)['horizontal']
    b,loss=independent(patch)
    ap=a['period_px']; c=None
    if b is not None and ap is not None and a['confidence']>=.12 and any(abs(ap-k*b)<=1 for k in range(1,5)):c=b
    return {'A':ap,'B':b,'C':c,'native_confidence':a['confidence'],'B_loss':loss}
