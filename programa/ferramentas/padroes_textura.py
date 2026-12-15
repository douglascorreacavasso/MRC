"""Pattern measurements on deprojected visible texture patches, not semantic labels."""
import cv2
import numpy as np

def patterns(patch):
    if patch.dtype!=np.uint8 or patch.ndim!=3 or patch.shape[2]!=3 or min(patch.shape[:2])<32:
        raise ValueError("RGB uint8 patch required")
    g=cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY).astype(float)
    residual=g-cv2.GaussianBlur(g,(0,0),12)
    gy,gx=np.gradient(residual)
    hist=np.histogram(np.mod(np.arctan2(gy,gx),np.pi),bins=12,range=(0,np.pi),weights=np.hypot(gx,gy))[0]
    hist=hist/max(hist.sum(),1e-9)
    def axis_period(axis):
        a=np.moveaxis(residual,axis,0); n=len(a)
        ac=np.array([np.mean(a[:-k]*a[k:]) for k in range(1,n//2)])
        ac/=max(np.mean(a*a),1e-9)
        peaks=[i for i in range(4,len(ac)-1) if ac[i]>ac[i-1] and ac[i]>=ac[i+1] and ac[i]>.12]
        if not peaks:return dict(period_px=None,confidence=0.)
        i=max(peaks,key=lambda k:ac[k]-.001*k)
        return dict(period_px=i+1,confidence=float(ac[i]))
    return dict(horizontal=axis_period(1),vertical=axis_period(0),orientation=hist.tolist(),
                residual_std=float(residual.std()),scope="exploratory visible pattern")
