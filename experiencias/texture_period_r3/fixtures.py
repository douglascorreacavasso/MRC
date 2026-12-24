import numpy as np

def fixture(seed,family):
    r=np.random.default_rng(seed)
    p=2*int(r.integers(8,15)); phase=float(r.uniform(0,2*np.pi))
    y,x=np.indices((96,128),dtype=float)
    q=2*np.pi*x/p+phase
    truth=p
    if family=='clean': g=128+60*np.sin(q)+12*np.sin(2*q+.3)
    elif family=='harmonic':g=128+25*np.sin(q)+65*np.sin(2*q+.3)
    elif family=='illumination':g=100+45*np.sin(q)+10*np.cos(2*q)+.65*x+.10*y
    elif family=='noise':g=128+48*np.sin(q)+12*np.cos(2*q)+r.normal(0,9,x.shape)
    elif family=='doubled_observed':
        g=128+60*np.sin(2*q+.3);truth=p//2
    elif family=='aperiodic':
        truth=None
        if seed%2:g=128+60*np.sin(.12*x+.0028*x*x+phase)
        else:g=128+r.normal(0,35,x.shape)
    else:raise ValueError(family)
    # Distinct authorial numeric fixture, 8 bit so native exact API can consume it.
    return np.repeat(np.clip(np.rint(g),0,255).astype(np.uint8)[:,:,None],3,axis=2),truth,p

