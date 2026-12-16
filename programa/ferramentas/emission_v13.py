"""MRC: multiscale luminous evidence outside a supplied opaque mask."""
import cv2
import numpy as np

def detect(rgb,solid,roi):
    a=rgb.astype(np.float32)/255;m=np.asarray(solid,bool);roi=np.asarray(roi,bool)
    if a.shape[:2]!=m.shape or roi.shape!=m.shape:raise ValueError('Invalid masks')
    r,g,b=np.moveaxis(a,-1,0);lum=.2126*r+.7152*g+.0722*b
    # Positive local contrast at three scales plus warm chromatic excess.
    peaks=np.maximum.reduce([np.maximum(0,lum-cv2.GaussianBlur(lum,(0,0),s)) for s in (.8,1.6,3.2)])
    warm=np.clip((r-b-.12)/.48,0,1)
    base=np.clip((lum-.22)/.55,0,1)*warm
    particles=np.clip((peaks-.018)/.18,0,1)*np.clip((lum-.30)/.45,0,1)*np.maximum(warm,.35)
    alpha=np.clip(np.maximum(base,particles)*roi*~m,0,1)
    return dict(alpha=alpha,particles=particles*roi*~m,thermal=base*roi*~m,peak=peaks,scope='emission candidates, not measured radiance or fire classification')

def strokes(rgb,mask):
    """Structure tensor: oriented detail confidence, not a physical height label."""
    m=np.asarray(mask,bool);g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    den=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.1)
    smooth=cv2.GaussianBlur(g*m,(0,0),1.1)/np.maximum(den,1e-6)
    dy,dx=np.gradient(smooth);a,b,c=[cv2.GaussianBlur(v,(0,0),1.4) for v in (dx*dx,dx*dy,dy*dy)]
    coherence=np.sqrt((a-c)**2+4*b*b)/(a+c+1e-8);angle=.5*np.arctan2(2*b,a-c)
    detail=(g-smooth)*m;return dict(detail=detail,coherence=coherence*m,angle=angle,tensor=np.stack([a,b,b,c],-1).reshape(*m.shape,2,2))
