"""R3: closed synthetic domain-support experiment, no external data or decisions."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import time
import unittest
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
R2_PATH = ROOT.parent / "AUDITORIA_SENSORES_R2" / "audit_regimes.py"
R2_EXPECTED_SHA256 = "f264b53b0768482ab8f6cf1e463757f02006209591256e78115a34b2b9484d1d"
if hashlib.sha256(R2_PATH.read_bytes()).hexdigest() != R2_EXPECTED_SHA256:
    raise RuntimeError("R2b source mismatch")
spec = importlib.util.spec_from_file_location("r2_frozen", R2_PATH)
r2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r2)
M, T, REFERENCE, START, EVAL = r2.M, r2.T, r2.REFERENCE, r2.START, r2.EVAL
SUPPORT_CAL = tuple(range(61000, 61400))
DRIFT_CAL = tuple(range(62000, 62400))
SCORE_CAL = tuple(range(63000, 63600))
DEV = tuple(range(64000, 64020))
HOLDOUT = tuple(range(70000, 70250))
ALPHA = .05
OOD_NULL = ("ood_low_null", "ood_high_null")
RUPTURES = ("level", "scale", "trend", "late")
REGIMES = {
    "stable_null": (.78, "null"), "stable_planted": (.78, "planted"),
    "boundary_low_null": (.72, "null"), "boundary_low_planted": (.72, "planted"),
    "boundary_high_null": (.84, "null"), "boundary_high_planted": (.84, "planted"),
    "ood_low_null": (.50, "null"), "ood_low_planted": (.50, "planted"),
    "ood_high_null": (.92, "null"), "ood_high_planted": (.92, "planted"),
    "level": (.78, "level"), "scale": (.78, "scale"),
    "trend": (.78, "trend"), "late": (.78, "late"),
}
METHODS = ("B_calibrated", "R2b_calibrated_drift", "R3_support_drift")
GATES = {"stable_coverage_min": .85, "stable_plant_recall_min": .85,
         "recall_drop_max": .10, "stable_null_alert_max": .10,
         "stable_null_conditional_max": .10,
         "ood_abstain_min": .90, "ood_alert_max": .05,
         "rupture_abstain_min": .70}


def generate(seed, regime):
    if regime not in REGIMES:
        raise ValueError("unknown closed regime")
    rho, condition = REGIMES[regime]
    if rho == .78:
        return r2.generate(seed, condition)
    rng = np.random.default_rng(seed)
    x = np.sqrt(.85)*r2._ar(rng, M, rho) + np.sqrt(.15)*r2._ar(rng, 1, rho)
    y = r2._ar(rng, 1, rho)[0]
    if condition == "planted":
        y[START:] = r2.PLANTED*x[0, START:] + np.sqrt(1-r2.PLANTED**2)*y[START:]
    return np.vstack((x, y))


def support_feature(family):
    """A single marginal domain estimate using strictly pre-association samples."""
    r2._validate(family)
    _, _, lag = r2._summary(family[:, :START])
    return float(np.median(lag))


def support_interval(values):
    values = np.asarray(values, dtype=float)
    if not np.isfinite(values).all() or values.size == 0:
        raise ValueError("bad support calibration")
    lo = -r2._quantile(-values, ALPHA/2)
    hi = r2._quantile(values, ALPHA/2)
    if lo >= hi:
        raise ValueError("degenerate support bounds")
    return lo, hi


def support_accept(value, interval):
    return bool(np.isfinite(value) and interval[0] <= value <= interval[1])


def calibrate():
    bounds = support_interval([support_feature(generate(s, "stable_null")) for s in SUPPORT_CAL])
    features = np.array([r2.drift_features(generate(s, "stable_null")) for s in DRIFT_CAL])
    drift_threshold = np.array([r2._quantile(features[:, j], ALPHA/3) for j in range(3)])
    scores = {key: [] for key in METHODS}
    for seed in SCORE_CAL:
        f = generate(seed, "stable_null")
        score = r2.association_score(f)
        drift_pass = r2._guard_accept(f, drift_threshold)
        scores[METHODS[0]].append(score)
        if drift_pass:
            scores[METHODS[1]].append(score)
            if support_accept(support_feature(f), bounds):
                scores[METHODS[2]].append(score)
    if min(map(len, scores.values())) < 100:
        raise RuntimeError("insufficient calibration")
    return bounds, drift_threshold, {k: np.array(v) for k, v in scores.items()}


def audit_generated(seed, regime, cal):
    bounds, drift_threshold, scores = cal
    f = generate(seed, regime)
    support_value = support_feature(f)
    ok_support = support_accept(support_value, bounds)
    ok_drift = r2._guard_accept(f, drift_threshold)
    def label(stat, method):
        return "alert" if r2._pvalue(scores[method], stat) <= ALPHA else "no_alert"
    # Compute score for comparison methods only; R3 never uses it to decide
    # when either guard fails. Guard computation precedes association.
    stat = r2.association_score(f)
    out = {METHODS[0]: (label(stat, METHODS[0]), None)}
    out[METHODS[1]] = (label(stat, METHODS[1]), None) if ok_drift else ("abstain", "temporal_drift")
    out[METHODS[2]] = (("abstain", "outside_prefix_support") if not ok_support else
                       ("abstain", "temporal_drift") if not ok_drift else
                       (label(stat, METHODS[2]), None))
    return support_value, out


def evaluate(seeds, cal):
    n = len(seeds)
    result = {}
    for regime in REGIMES:
        counts = {name: dict(alert=0, abstain=0, no_alert=0,
                            reasons={"outside_prefix_support":0, "temporal_drift":0}) for name in METHODS}
        support = []
        for seed in seeds:
            value, labels = audit_generated(seed, regime, cal)
            support.append(value)
            for method, (status, reason) in labels.items():
                counts[method][status] += 1
                if reason:
                    counts[method]["reasons"][reason] += 1
        for c in counts.values():
            decided = n-c["abstain"]
            c.update(n=n, decided=decided, coverage=decided/n, alert_rate=c["alert"]/n,
                     abstain_rate=c["abstain"]/n,
                     conditional_alert_rate=c["alert"]/decided if decided else None,
                     coverage_wilson95=r2.wilson(decided, n),
                     alert_wilson95=r2.wilson(c["alert"], n),
                     conditional_alert_wilson95=r2.wilson(c["alert"], decided))
        result[regime] = {"methods": counts, "rho_declared_generator":REGIMES[regime][0],
                          "prefix_lag1_median_quantiles_05_50_95": np.quantile(support,[.05,.5,.95]).tolist()}
    return result


def gate(results):
    c = {k:v["methods"][METHODS[2]] for k,v in results.items()}
    prev = results["stable_planted"]["methods"][METHODS[1]]
    cn = c["stable_null"]["conditional_alert_rate"]
    checks = {
        "stable_null_coverage": c["stable_null"]["coverage"] >= GATES["stable_coverage_min"],
        "stable_planted_coverage": c["stable_planted"]["coverage"] >= GATES["stable_coverage_min"],
        "stable_planted_recall": c["stable_planted"]["alert_rate"] >= GATES["stable_plant_recall_min"],
        "stable_recall_tradeoff": prev["alert_rate"]-c["stable_planted"]["alert_rate"] <= GATES["recall_drop_max"]+1e-12,
        "stable_null_alert": c["stable_null"]["alert_rate"] <= GATES["stable_null_alert_max"],
        "stable_null_conditional": cn is not None and cn <= GATES["stable_null_conditional_max"],
        **{k+"_abstain": c[k]["abstain_rate"] >= GATES["ood_abstain_min"] for k in OOD_NULL},
        **{k+"_alert": c[k]["alert_rate"] <= GATES["ood_alert_max"] for k in OOD_NULL},
        **{k+"_abstain": c[k]["abstain_rate"] >= GATES["rupture_abstain_min"] for k in RUPTURES},
    }
    return {"checks": checks, "passed": all(checks.values())}


class Invariants(unittest.TestCase):
    def test_seed_isolation(self):
        parts = [set(x) for x in (SUPPORT_CAL, DRIFT_CAL, SCORE_CAL, DEV, HOLDOUT,
                                  r2.DEV, r2.GUARD_CAL, r2.SCORE_CAL, r2.HOLDOUT)]
        self.assertEqual(sum(map(len,parts)),len(set.union(*parts)))
    def test_exact_r2_generator(self):
        self.assertTrue(np.array_equal(generate(DEV[0],"stable_null"),r2.generate(DEV[0],"null")))
    def test_no_evaluation_support_leak(self):
        f=generate(DEV[1],"stable_null")
        a=support_feature(f)
        f[:,START:]=np.arange(EVAL)[None,:]
        self.assertEqual(a,support_feature(f))
    def test_plant_prefix_unchanged(self):
        for rho in ("stable","boundary_low","boundary_high","ood_low","ood_high"):
            a,b=generate(DEV[2],rho+"_null"),generate(DEV[2],rho+"_planted")
            self.assertTrue(np.array_equal(a[:,:START],b[:,:START]))
            self.assertEqual(support_feature(a),support_feature(b))
    def test_late_shock_prefix_unchanged(self):
        a,b=generate(DEV[3],"stable_null"),generate(DEV[3],"late")
        self.assertEqual(support_feature(a),support_feature(b))
    def test_support_boundaries(self):
        lo,hi=support_interval(np.arange(99))
        self.assertTrue(support_accept(lo,(lo,hi)))
        self.assertTrue(support_accept(hi,(lo,hi)))
        self.assertFalse(support_accept(lo-1,(lo,hi)))
        self.assertFalse(support_accept(float("nan"),(lo,hi)))
    def test_r2_and_r3_distinct_abstain_reason(self):
        cal=((2.,3.),np.full(3,1000.),{k:np.ones(101) for k in METHODS})
        _,labels=audit_generated(DEV[0],"stable_null",cal)
        self.assertEqual(labels[METHODS[1]],("no_alert",None))
        self.assertEqual(labels[METHODS[2]],("abstain","outside_prefix_support"))
    def test_unknown_regime_invalid(self):
        with self.assertRaises(ValueError):
            generate(DEV[0],"external")
    def test_all_abstain_conditional_undefined(self):
        cal=((2.,3.),np.full(3,1000.),{k:np.ones(101) for k in METHODS})
        out=evaluate(DEV[:1],cal)
        for scenario in out.values():
            c=scenario["methods"][METHODS[2]]
            self.assertEqual(c["coverage"],0)
            self.assertIsNone(c["conditional_alert_rate"])
            self.assertEqual(sum(c["reasons"].values()),c["abstain"])
        self.assertFalse(gate(out)["passed"])
    def test_invalid_family(self):
        with self.assertRaises(ValueError):
            support_feature(np.ones((M+1,T)))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--test",action="store_true")
    group.add_argument("--dev",action="store_true")
    group.add_argument("--holdout",action="store_true")
    args=ap.parse_args()
    if args.test:
        return 0 if unittest.main(argv=["test"],exit=False).result.wasSuccessful() else 1
    start=time.perf_counter()
    cal=calibrate()
    cal_time=time.perf_counter()-start
    result=evaluate(DEV if args.dev else HOLDOUT,cal)
    digest=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
    print(json.dumps({
        "schema":"mrc.synthetic-domain-support/3","mode":"dev" if args.dev else "holdout",
        "prereg_sha256":digest(ROOT/"PREREG.md"),"source_sha256":digest(Path(__file__)),
        "r2_source_sha256":R2_EXPECTED_SHA256,"python":platform.python_version(),"numpy":np.__version__,
        "seed_partitions":{name:[part[0],part[-1]] for name,part in
          (("support_cal",SUPPORT_CAL),("drift_cal",DRIFT_CAL),("score_cal",SCORE_CAL),("dev",DEV),("holdout",HOLDOUT))},
        "reference":REFERENCE,"monitor":r2.MONITOR,"evaluation":EVAL,"support_interval":cal[0],
        "drift_thresholds":cal[1].tolist(),"score_calibration_counts":{k:len(v) for k,v in cal[2].items()},
        "calibration_seconds":cal_time,"elapsed_seconds":time.perf_counter()-start,
        "results":result,"gate_criteria":GATES,"gate":gate(result) if args.holdout else None,
        "limitations":"Closed synthetic domain rho=.78; coverage and conditional rates outside nominal regime are exploratory only. No external data, forecasts, decisions or guarantees."},indent=2,allow_nan=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
