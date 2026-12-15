"""MRC: separate apparent luminance transitions from chromatic changes."""
import cv2
import numpy as np

def pattern(rgb,mask,curve):
    rgb=np.asarray(rgb,np.float32)/255; mask=np.asarray(mask,bool)
    lum=rgb@np.array([.2126,.7152,.0722],np.float32)
    log=np.log(np.maximum(lum,.035)); chrom=np.log(np.maximum(rgb,.035))-log[...,None]
    def blur(x,s):
        den=cv2.GaussianBlur(mask.astype(np.float32),(0,0),s)
        return cv2.GaussianBlur(x*mask,(0,0),s)/np.maximum(den,1e-5)
    low=blur(log,6); middle=blur(log,1.2)-low; fine=log-blur(log,1.2)
    chrom_edge=np.sqrt(sum(sum(d*d for d in np.gradient(chrom[...,k])) for k in range(3)))
    lum_edge=np.hypot(*np.gradient(log)); neutral=np.clip(1-chrom_edge/(lum_edge+.04),0,1)
    # Darkening hypothesis only; dark paint and cast shadow can be ambiguous.
    dark=np.clip(-middle,0,.8)*neutral*mask
    return dict(luminance=lum,shadow_cue=dark,neutral=neutral,middle=middle,fine=fine,curve_weight=curve['ridge'],low=low,scope='appearance cues, not verified shadow labels')
