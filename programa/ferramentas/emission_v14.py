"""MRC: background-relative light residual, with separate halo and spark evidence."""
import cv2
import numpy as np

def aura(rgb,background,solid,roi):
    f=np.asarray(rgb,np.float32);b=np.asarray(background,np.float32);m=np.asarray(solid,bool);r=np.asarray(roi,bool)
    if f.shape!=b.shape or f.shape[:2]!=m.shape or r.shape!=m.shape:raise ValueError('Invalid emission input')
    delta=np.maximum(f-b,0);lum=delta@np.array([.2126,.7152,.0722],np.float32)
    warm=np.clip((delta[:,:,0]-delta[:,:,2])/.12,0,1)
    peak=np.maximum.reduce([np.maximum(0,lum-cv2.GaussianBlur(lum,(0,0),s)) for s in (.7,1.5,3.)])
    # Soft gate: preserve weak warm glow as well as isolated bright spots.
    halo=np.clip((lum-.009)/.065,0,1)*np.maximum(warm,np.clip((lum-.055)/.13,0,1))
    sparks=np.clip((peak-.009)/.055,0,1)*np.clip((lum-.025)/.10,0,1)
    confidence=np.maximum(halo,sparks)*r*~m
    return dict(radiance=delta*confidence[...,None],halo=halo*r*~m,sparks=sparks*r*~m,confidence=confidence)
