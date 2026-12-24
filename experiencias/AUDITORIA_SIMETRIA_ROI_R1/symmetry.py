"""Authorial measurement-array symmetry audit; no image identity or neural training."""
from collections import deque
import math,numpy as np
from native.geometria_imagem import simetrias_espectro
SCORE_KEY='simetria.espelho_horizontal'
POLICY={'raw_hi':.8,'raw_lo':.55,'iou_hi':.9,'iou_lo':.78,'native_roi_hi':.77,'native_roi_lo':.68,'threshold_factors':[.72,1.,1.28],'second_ratio':.25,'bbox_agreement':.85,'min_area':120,'max_pixels':16384}
def decision(v,hi,lo):return 'symmetric' if v>=hi else 'asymmetric' if v<=lo else 'abstain'
def native(g):return float(simetrias_espectro(g)[SCORE_KEY])
def raw(g):
 r=native(g);return {'decision':decision(r,POLICY['raw_hi'],POLICY['raw_lo']),'mirror_correlation':r,'native_calls':1}
def residual(g):
 h,w=g.shape;Y,X=np.indices(g.shape);m=(Y<2)|(Y>=h-2)|(X<2)|(X>=w-2);xs=(X-w/2)/w;ys=(Y-h/2)/h
 A=np.stack([xs[m],ys[m],np.ones(m.sum())],1);b=g[m];keep=np.ones(len(b),dtype=bool)
 for _ in range(3):
  fit=np.linalg.lstsq(A[keep],b[keep],rcond=None)[0];r=b-A@fit;mad=max(.5,1.4826*np.median(np.abs(r-np.median(r))));keep=np.abs(r-np.median(r))<=3*mad
  if keep.sum()<20:raise ValueError('border support')
 plane=fit[0]*xs+fit[1]*ys+fit[2];r=g-plane
 noise=max(.5,1.4826*np.median(np.abs(r[m]-np.median(r[m]))))
 # Robust, adaptive strong control threshold on same input.
 threshold=max(8.,4*noise,.43*float(np.percentile(np.abs(r),95)))
 return r,threshold
def components(mask):
 h,w=mask.shape;q=deque();seen=np.zeros(mask.shape,dtype=np.uint8);result=[]
 for yy,xx in zip(*np.nonzero(mask)):
  if seen[yy,xx]:continue
  seen[yy,xx]=1;q.append((int(yy),int(xx)));pix=[]
  while q:
   y,x=q.popleft();pix.append((y,x))
   for a,b in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
    if 0<=a<h and 0<=b<w and mask[a,b] and not seen[a,b]:seen[a,b]=1;q.append((a,b))
  if len(pix)>=8:result.append(pix)
 return sorted(result,key=len,reverse=True)
def crop(r,t):
 parts=components(np.abs(r)>=t)
 if not parts or len(parts[0])<POLICY['min_area']:return {'reason':'low-signal'}
 a=parts[0]
 if len(parts)>1 and len(parts[1])>=len(a)*POLICY['second_ratio']:return {'reason':'multiple-plausible-components'}
 ys,xs=zip(*a);x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
 if x0<2 or y0<2 or x1>=r.shape[1]-2 or y1>=r.shape[0]-2:return {'reason':'frame-edge-contact'}
 if x1-x0<8 or y1-y0<8:return {'reason':'small-roi'}
 if len(a)>.72*r.size:return {'reason':'overlarge-region'}
 m=np.zeros((y1-y0+1,x1-x0+1),dtype=np.uint8)
 m[np.array(ys)-y0,np.array(xs)-x0]=1
 return {'mask':m,'box':[x0,y0,x1-x0+1,y1-y0+1],'area':len(a)}
def iou(a,b):
 n=np.logical_or(a,b).sum();return float(np.logical_and(a,b).sum()/n) if n else 0.
def boxiou(a,b):
 s=max(0,min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0]))*max(0,min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1]))
 return s/(a[2]*a[3]+b[2]*b[3]-s)
def control(r,t):
 a=crop(r,t)
 if 'mask' not in a:return {'decision':'abstain','reason':a['reason']}
 v=iou(a['mask'],np.fliplr(a['mask']))
 return {'decision':decision(v,POLICY['iou_hi'],POLICY['iou_lo']),'iou':v,'box':a['box'],'threshold':t}
def candidate(r,t):
 rows=[];calls=0
 for k in POLICY['threshold_factors']:
  a=crop(r,t*k)
  if 'mask' not in a:rows.append({'decision':'abstain','reason':a['reason'],'factor':k});continue
  m=a['mask'];v=iou(m,np.fliplr(m));corr=native(m.astype(np.float32));calls+=1
  direct=decision(v,POLICY['iou_hi'],POLICY['iou_lo']);n=decision(corr,POLICY['native_roi_hi'],POLICY['native_roi_lo'])
  rows.append({'decision':direct if direct==n else 'abstain','iou':v,'correlation':corr,'box':a['box'],'factor':k})
 if any('reason'in a for a in rows):return {'decision':'abstain','reason':'threshold-validity-disagreement','native_calls':calls,'rows':rows}
 if any(boxiou(a['box'],b['box'])<POLICY['bbox_agreement'] for i,a in enumerate(rows) for b in rows[i+1:]):return {'decision':'abstain','reason':'unstable-roi','native_calls':calls,'rows':rows}
 labels=[a['decision'] for a in rows if a['decision']!='abstain']
 if len(labels)<2 or len(set(labels))!=1:return {'decision':'abstain','reason':'mirror-metric-disagreement','native_calls':calls,'rows':rows}
 return {'decision':labels[0],'reason':'stable-multithreshold-native-and-iou','native_calls':calls,'rows':rows}
def run(g):
 if not isinstance(g,np.ndarray) or g.ndim!=2 or min(g.shape)<16 or g.size>POLICY['max_pixels'] or not np.isfinite(g).all():raise ValueError('bounded synthetic measurement array only')
 a=raw(g);r,t=residual(g);b=control(r,t);c=candidate(r,t)
 return a,b,c
