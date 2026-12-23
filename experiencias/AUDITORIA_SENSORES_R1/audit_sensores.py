"""Auditoria SINTETICA de sensores ciclicos (controle de falsos padroes).
Nao aceita series externas, nao produz previsoes, rankings ou recomendacoes.
"""
import argparse
import json
import math
import unittest
import numpy as np

N=128
M=12
WIDTH=9
ALPHA=.05
PERMUTATIONS=511
# Holdout independente, fixado antes da primeira execucao.
DEV_SEEDS=tuple(range(42100,42112))
HOLDOUT_SEEDS=tuple(range(42200,42280))
POWER_GATE=.40
NULL_GATE=.15

def ring_noise(rng, count):
    """Gaussian innovation smoothed on a ring: distribution shift invariant."""
    v=rng.normal(size=(count,N))
    return sum(np.roll(v,j,axis=1) for j in range(WIDTH))/math.sqrt(WIDTH)

def generate(seed, planted):
    rng=np.random.default_rng(seed)
    x=.8*ring_noise(rng,M)+.35*ring_noise(rng,1)
    noise=ring_noise(rng,1)[0]
    y=.75*x[0]+noise*.55 if planted else noise
    return x,y

def standardized(x,y):
    x=np.asarray(x,dtype=float); y=np.asarray(y,dtype=float)
    if x.shape!=(M,N) or y.shape!=(N,) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("shape/finite")
    x=x-x.mean(axis=1,keepdims=True); y=y-y.mean()
    sx=np.linalg.norm(x,axis=1); sy=np.linalg.norm(y)
    if min(float(sx.min()),float(sy))<=1e-12:
        raise ValueError("sem variacao")
    return x/sx[:,None],y/sy

def audit_generated(seed,planted):
    """Closed benchmarking function: only the local synthetic generator."""
    x,y=standardized(*generate(seed,planted))
    observed=float(np.max(np.abs(x@y)))
    shifts=np.array([np.roll(y,j) for j in range(N)])
    shiftmax=np.max(np.abs(shifts@x.T),axis=1)
    # Exact complete rotation orbit, include observed. Conservative ties.
    p_shift=float(np.count_nonzero(shiftmax>=observed-1e-12)/N)
    # Negative control: force IID permutation, even though known invalid.
    rng=np.random.default_rng(seed+123456)
    perm=np.array([rng.permutation(y) for _ in range(PERMUTATIONS)])
    iidmax=np.max(np.abs(perm@x.T),axis=1)
    p_iid=(int(np.count_nonzero(iidmax>=observed-1e-12))+1)/(PERMUTATIONS+1)
    return p_shift,p_iid

def wilson(k,n):
    z=1.959963984540054
    den=1+z*z/n; center=(k/n+z*z/(2*n))/den
    diff=z*math.sqrt(k/n*(1-k/n)/n+z*z/(4*n*n))/den
    return [max(0.,center-diff),min(1.,center+diff)]

def evaluate(seeds):
    ans={}
    for planted in (False,True):
        counts=[0,0]
        for seed in seeds:
            p_shift,p_iid=audit_generated(seed,planted)
            counts[0]+=p_shift<=ALPHA
            counts[1]+=p_iid<=ALPHA
        n=len(seeds)
        ans["planted" if planted else "null"]={"families":n,"shift_hits":counts[0],"iid_negative_control_hits":counts[1],
          "shift_rate":counts[0]/n,"iid_negative_control_rate":counts[1]/n,
          "shift_wilson95":wilson(counts[0],n),"iid_negative_control_wilson95":wilson(counts[1],n)}
    return ans

class Invariants(unittest.TestCase):
    def test_reproducible(self):
        self.assertEqual(audit_generated(42100,False),audit_generated(42100,False))
    def test_constant_rejected(self):
        with self.assertRaises(ValueError): standardized(np.ones((M,N)),np.ones(N))
    def test_shape_rejected(self):
        with self.assertRaises(ValueError): standardized(np.ones((M-1,N)),np.ones(N))
    def test_nonfinite_rejected(self):
        x,y=generate(42101,False); y[0]=float("nan")
        with self.assertRaises(ValueError): standardized(x,y)
    def test_circular_group_rank(self):
        # Every orbit member gets a p value on exact same null orbit; at most
        # floor(alpha*N) orbit members may pass (ties conservative).
        x,y=standardized(*generate(42102,False))
        r=np.max(np.abs(np.array([np.roll(y,j) for j in range(N)])@x.T),axis=1)
        p=[float(np.count_nonzero(r>=v-1e-12)/N) for v in r]
        self.assertLessEqual(sum(q<=ALPHA for q in p), math.floor(N*ALPHA))
        self.assertTrue(all(1/N<=q<=1 for q in p))
    def test_seeds_disjoint(self):
        self.assertFalse(set(DEV_SEEDS)&set(HOLDOUT_SEEDS))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--test",action="store_true")
    ap.add_argument("--dev",action="store_true")
    args=ap.parse_args()
    if args.test:
        return 0 if unittest.main(argv=["test"],exit=False).result.wasSuccessful() else 1
    ans=evaluate(DEV_SEEDS if args.dev else HOLDOUT_SEEDS)
    result={"schema":"mrc.synthetic-sensor-rotation-audit/1","mode":"development" if args.dev else "holdout",
          "n":N,"family_size":M,"width":WIDTH,"alpha":ALPHA,"iid_permutations":PERMUTATIONS,
          "predeclared_gates":{"null_upper_observed":NULL_GATE,"planted_lower_observed":POWER_GATE},
          "results":ans,"gate":bool(ans["null"]["shift_rate"]<=NULL_GATE and ans["planted"]["shift_rate"]>=POWER_GATE),
          "limitations":"Exact exchangeability only under synthetic circular stationary null. No real time series inference, external inputs, forecast, or causal conclusions. IID negative control deliberately invalid; proper MRC independence gate abstains."}
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0
if __name__=="__main__": raise SystemExit(main())

