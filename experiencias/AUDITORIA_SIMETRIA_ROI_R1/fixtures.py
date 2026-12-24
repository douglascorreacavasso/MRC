"""Generated numerical geometric fields, not images of people or external media."""
import numpy as np
W,H=128,112
def sample(seed,family,label):
 rng=np.random.default_rng(seed);Y,X=np.indices((H,W));base=rng.uniform(78,176);ax=rng.uniform(-34,34);ay=rng.uniform(-28,28)
 background=base+ax*(X-W/2)/W+ay*(Y-H/2)/H
 noise=1.8 if family=='id-rect' else rng.uniform(1.5,3.2)
 if family in ('ood-gradient','ood-low','clip','double'):background+=rng.uniform(4,9)*np.sin(X/17+Y/24)
 g=background+rng.normal(0,noise,(H,W));truth=np.zeros((H,W),dtype=bool)
 sign=-1 if seed%2 else 1;contrast=rng.uniform(40,72) if family in ('id-rect','ood-curved','ood-stair') else rng.uniform(25,45) if family in ('ood-gradient','clip','double') else rng.uniform(15,29)
 def shape(w,h,l):
  yy,xx=np.indices((h,w));x=(xx-(w-1)/2)/(w/2);y=(yy-(h-1)/2)/(h/2)
  if family in ('ood-curved','ood-gradient','ood-low'):
   m=(x*x+(1.04*y)**2)<.84
  elif family=='ood-stair':
   m=((np.abs(x)<.60)&(np.abs(y)<.88))|((np.abs(x)<.90)&(np.abs(y)<.40))
  else:
   m=(np.abs(x)<.84)&(np.abs(y)<.82);m&=~((np.abs(x)>.53)&(y<-.55))
  if l=='asymmetric':
   # Remove a one-sided middle notch without changing extrema, connected main shape.
   m&=~((x>.05)&(y>-.48)&(y<.50))
  return m
 def place(m,x,y):
  h,w=m.shape
  for yy in range(h):
   for xx in range(w):
    if m[yy,xx] and 0<=x+xx<W and 0<=y+yy<H:truth[y+yy,x+xx]=True
 if family=='blank':pass
 elif family=='double':
  m=shape(39,35,'symmetric');place(m,8,27);place(m,76,42)
 elif family=='clip':
  m=shape(55,49,'symmetric');place(m,-16,30)
 else:
  w=int(rng.integers(39,58))|1;h=int(rng.integers(35,52))|1;m=shape(w,h,label)
  # Check the independent authored geometric truth before acquisition.
  assert bool(np.array_equal(m,np.fliplr(m)))==(label=='symmetric')
  x=int(rng.integers(7,W-w-6));y=int(rng.integers(7,H-h-6));place(m,x,y)
 g=g+sign*contrast*truth;return g.astype(np.float32),truth
