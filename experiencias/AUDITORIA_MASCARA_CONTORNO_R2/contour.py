import numpy as np
from fixtures import blur
from native.geometria_imagem import curvatura_isofotas,cv2
POLICY={'border':4,'strong_gradient_quantile':.90,'near_radii':[1,2,3],'minimum_score':.42,'margin_B':.04,'margin_C':.055,'curvature_weight':.18,'curvature_min_native_features':9,'minimum_dynamic_range':6.0,'candidate_min_fraction':.02,'candidate_max_fraction':.65,'max_signature_distance':2.5}
def expand(m,k=1):
 a=m.copy()
 for _ in range(k):
  b=np.pad(a,1);a=np.logical_or.reduce([b[i:i+m.shape[0],j:j+m.shape[1]] for i in range(3) for j in range(3)])
 return a
def boundary(m):return expand(m)&expand(~m)
def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
def signature(g):
 # Same scale and zero-centred exterior for both image & candidate.
 out=curvatura_isofotas(g.astype(np.float32))
 keys=[f'curvatura.s{s:g}.{key}' for s in (1.,2.,4.) for key in ('q50','q90','fracao_reta_k<0.05','fracao_reta_k<0.2')]
 return np.asarray([out[k] if out.get(k) is not None else np.nan for k in keys],dtype=float)
def choose(scores,margin,min_score):
 order=np.argsort(scores)[::-1];gap=float(scores[order[0]]-scores[order[1]])
 return {'choice':int(order[0]) if scores[order[0]]>=min_score and gap>=margin else None,'gap':gap,'scores':[float(x) for x in scores]}
def run(g,masks):
 dynamic=float(np.quantile(g,.97)-np.quantile(g,.03));background=np.median(np.concatenate((g[:4].ravel(),g[-4:].ravel(),g[:,:4].ravel(),g[:,-4:].ravel())))
 a=blur(g,.8);gy,gx=np.gradient(a);grad=np.hypot(gx,gy)
 border=np.ones(g.shape,bool);border[4:-4,4:-4]=False;grad[border]=0
 strong=grad>=max(float(np.quantile(grad[~border],.90)),1.0);strong[border]=False
 # Fixed threshold comparator, not native classifier.
 cut=float((np.quantile(g,.10)+np.quantile(g,.90))/2);th=(g>cut) if np.median(g)>background else g<cut
 A=choose([iou(th,m) for m in masks],.02,.25)
 B=[];valid=[]
 for m in masks:
  frac=m.mean();z=boundary(m);good=(.02<=frac<=.65 and not np.any(m[border]) and z.any());valid.append(good)
  if not good:B.append(0.);continue
  # symmetric multi-distance boundary support (precision + recall); strong B.
  p=np.mean([float(expand(strong,k)[z].mean()) for k in (1,2,3)])
  rec=np.mean([float(grad[expand(z,k)&strong].sum()/max(1e-9,grad[strong].sum())) for k in (1,2,3)])
  inside=m&~expand(~m,3);outside=expand(m,5)&~expand(m,2)
  local=abs(float(np.median(g[inside])-np.median(g[outside]))) if inside.any() and outside.any() else 0.
  contrast=min(1.,local/max(dynamic*.5,6.))
  B.append(.45*p+.45*rec+.10*contrast)
 b=choose(B,POLICY['margin_B'],POLICY['minimum_score'])
 if dynamic<POLICY['minimum_dynamic_range']:b['choice']=None
 native_calls=1;sg=signature(g-background);C=[];dist=[]
 for score,good,m in zip(B,valid,masks):
  if not good:C.append(0.);dist.append(None);continue
  sm=signature(m.astype(np.float32)*max(dynamic,1));native_calls+=1
  goodv=np.isfinite(sg)&np.isfinite(sm)
  d=float(np.mean(np.abs(np.log1p(10*sg[goodv])-np.log1p(10*sm[goodv])))) if int(goodv.sum())>=9 else None
  dist.append(d)
  if d is None or d>POLICY['max_signature_distance']:C.append(0.)
  else:C.append((1-POLICY['curvature_weight'])*score+POLICY['curvature_weight']*np.exp(-d))
 c=choose(C,POLICY['margin_C'],POLICY['minimum_score'])
 if dynamic<POLICY['minimum_dynamic_range'] or c['choice'] is not None and B[c['choice']]<.42:c['choice']=None
 c['native_calls']=native_calls;c['native_signature_distance']=dist
 return A,b,c
