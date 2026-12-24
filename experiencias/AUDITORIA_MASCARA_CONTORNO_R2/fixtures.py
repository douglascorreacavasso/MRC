import numpy as np
def blur(g,s):
 if s<=0:return g.copy()
 r=int(np.ceil(3*s));x=np.arange(-r,r+1);k=np.exp(-x*x/(2*s*s));k/=k.sum()
 a=np.apply_along_axis(lambda v:np.convolve(np.pad(v,(r,r),mode='edge'),k,mode='valid'),0,g)
 return np.apply_along_axis(lambda v:np.convolve(np.pad(v,(r,r),mode='edge'),k,mode='valid'),1,a)
def fields(seed,family):
 r=np.random.default_rng(seed); n=112 if family!='ood_scale' else int(r.choice([76,148]));y,x=np.indices((n,n),dtype=float)
 x=(x+.5)/n;y=(y+.5)/n
 cx,cy=r.uniform(.42,.58,2);a,b=r.uniform(.17,.28,2);theta=r.uniform(-.8,.8);ct,st=np.cos(theta),np.sin(theta)
 def shape(dx=0,dy=0,scale=1,distort=0):
  X=((x-cx-dx)*ct+(y-cy-dy)*st)/(a*scale);Y=(-(x-cx-dx)*st+(y-cy-dy)*ct)/(b*scale)
  # independent analytic authored geometry; p=2 ellipse, p=1 diamond, p=5 rounded rectangle, notched polygon.
  p=[1.,2.,5.,3.][seed%4]
  m=(abs(X)**p+abs(Y)**p<=1)
  if seed%4==3:m &= ~((X>.25)&(Y>.25))
  if distort:m &= ~((X>-.2)&(X<.7)&(Y>-.15)&(Y<.8))
  return m
 truth=shape()
 cand=[truth.copy(),shape(dx=r.choice([-1,1])*r.uniform(.027,.065),dy=r.uniform(-.035,.035)),shape(scale=r.choice([.84,1.16]))]
 if seed%3==0:cand[2]=shape(distort=1)
 base=65+r.uniform(-12,12); contrast=r.uniform(60,105); sigma=.6; noise=1.5
 gradient=(x-.5)*r.uniform(-12,12)+(y-.5)*r.uniform(-12,12)
 g=base+gradient+truth*contrast
 if family=='ood_blur':sigma=r.uniform(2.2,3.6);noise=2.5
 if family=='ood_texture':
  contrast=r.uniform(10,25);g=base+truth*contrast+13*np.sin(x*r.uniform(30,75)+y*r.uniform(15,50))+gradient*2;noise=3
 if family=='ood_occlusion':
  strip=(x>cx-r.uniform(.04,.08))&(x<cx+r.uniform(.06,.09));g=np.where(strip,base+gradient,g);cand[2]=truth&~strip
 if family=='amb_blank':g=np.full_like(g,base);noise=.1
 if family=='amb_duplicate':
  # exact duplicate proposals; no unique proposal by construction
  cand=[truth.copy(),truth.copy(),shape(scale=1.16)]
 if family=='amb_twins':
  # two equally plausible separate visible targets, no cue to ownership.
  def disk(mid):return ((x-mid)/.13)**2+((y-.50)/.20)**2<=1
  left,right=disk(.30),disk(.70);truth=left;g=base+(left|right)*contrast;noise=0;sigma=.7;cand=[left,right,left|right]
 g=blur(g,sigma)+r.normal(0,noise,g.shape)
 order=r.permutation(3);masks=[cand[i].astype(bool) for i in order]
 return g.astype(np.float32),masks,truth.astype(bool),family.startswith('amb')
