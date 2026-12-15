"""MRC: directional multiscale evidence; measurements are appearance only."""
import cv2
import numpy as np

def detail(gray,mask):
    gray=np.asarray(gray,np.float32);mask=np.asarray(mask,bool)
    if gray.ndim!=2 or mask.shape!=gray.shape or mask.sum()<16:raise ValueError('Invalid image mask')
    fine=gray-cv2.GaussianBlur(gray,(0,0),1.2)
    middle=cv2.GaussianBlur(gray,(0,0),1.2)-cv2.GaussianBlur(gray,(0,0),4)
    gx=cv2.Sobel(gray,cv2.CV_32F,1,0);gy=cv2.Sobel(gray,cv2.CV_32F,0,1)
    hist=np.histogram(np.mod(np.arctan2(gy,gx),np.pi)[mask],12,(0,np.pi),weights=np.hypot(gx,gy)[mask])[0]
    hist=hist/max(float(hist.sum()),1e-8)
    return dict(fine=fine,middle=middle,orientation=hist.tolist(),fine_std=float(fine[mask].std()),middle_std=float(middle[mask].std()))
