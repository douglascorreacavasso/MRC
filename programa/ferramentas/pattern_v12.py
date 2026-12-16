import cv2
import numpy as np

def details(rgb,mask):
    g=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    m=mask.astype(np.float32)
    def blur(s):return cv2.GaussianBlur(g*m,(0,0),s)/np.maximum(cv2.GaussianBlur(m,(0,0),s),1e-5)
    fine=(g-blur(.85))*m; middle=(blur(.85)-blur(2.4))*m
    # Keep narrow original strokes, do not inflate them into broad ridges.
    edge=np.hypot(*np.gradient(g))*m
    return fine,middle,edge

def emission(rgb,solid,roi):
    a=rgb.astype(np.float32)/255; r,g,b=np.moveaxis(a,-1,0)
    warm=np.clip((r-b-.09)/.45,0,1)*np.clip((r-.27)/.50,0,1)
    bright=np.clip((np.max(a,axis=-1)-.56)/.34,0,1)
    local=np.clip((r-cv2.GaussianBlur(r,(0,0),2))/.17,0,1)
    alpha=np.maximum(warm*.85,bright*local)*roi*(~solid)
    # Preserve isolated luminous specks; no connected-component pruning.
    return alpha.astype(np.float32)
