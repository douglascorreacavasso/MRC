"""Closed synthetic sensor benchmark, not a forecasting or decision engine."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import statistics
import time
import unittest
from pathlib import Path
import numpy as np

M, WARMUP, REFERENCE, MONITOR, EVAL = 8, 64, 160, 80, 128
START = REFERENCE + MONITOR
T = START + EVAL
RHO, ALPHA, GUARD_ALPHA, PLANTED = .78, .05, .05, .65
DEV = tuple(range(1000, 1012))
GUARD_CAL = tuple(range(20000, 20400))
SCORE_CAL = tuple(range(24000, 24600))
HOLDOUT = tuple(range(50000, 50200))
REGIMES = ("null", "planted", "level", "scale", "trend", "late", "ood_rho")
RUPTURES = ("level", "scale", "trend", "late")
GATES = {"null_alert_max": .10, "null_conditional_alert_max": .10,
         "planted_alert_min": .50, "stable_abstain_max": .15,
         "each_rupture_abstain_min": .70}


def _ar(rng, count, rho):
    innovations = rng.standard_t(6, size=(count, T + WARMUP)) * math.sqrt(4 / 6)
    values = np.empty_like(innovations)
    values[:, 0] = innovations[:, 0]
    factor = math.sqrt(1 - rho*rho)
    for t in range(1, T + WARMUP):
        values[:, t] = rho*values[:, t-1] + factor*innovations[:, t]
    return values[:, WARMUP:]


def generate(seed, regime):
    if regime not in REGIMES:
        raise ValueError("unknown synthetic regime")
    rng = np.random.default_rng(seed)
    rho = .92 if regime == "ood_rho" else RHO
    x = math.sqrt(.85)*_ar(rng, M, rho) + math.sqrt(.15)*_ar(rng, 1, rho)
    y = _ar(rng, 1, rho)[0]
    if regime == "planted":
        y[START:] = PLANTED*x[0, START:] + math.sqrt(1-PLANTED**2)*y[START:]
    elif regime == "level":
        y[REFERENCE:] += 3.5
    elif regime == "scale":
        x[2, REFERENCE:] *= 3
    elif regime == "trend":
        y[REFERENCE:] += np.linspace(0, 6, T-REFERENCE)
    elif regime == "late":
        y[START + EVAL//2:] += 4.5
    return np.vstack((x, y))


def _validate(family):
    if family.shape != (M+1, T) or not np.isfinite(family).all():
        raise ValueError("shape or nonfinite")
    if float(np.min(np.ptp(family, axis=1))) <= 1e-12:
        raise ValueError("constant sensor")


def _summary(block):
    med = np.median(block, axis=1)
    p25, p75 = np.quantile(block, [.25, .75], axis=1)
    scale = (p75-p25)/1.349
    if np.any(scale <= 1e-12):
        raise ValueError("degenerate robust scale")
    centered = block-block.mean(axis=1, keepdims=True)
    left, right = centered[:, :-1], centered[:, 1:]
    den = np.linalg.norm(left, axis=1)*np.linalg.norm(right, axis=1)
    if np.any(den <= 1e-12):
        raise ValueError("degenerate autocorrelation")
    lag = (left*right).sum(axis=1)/den
    return med, scale, lag


def drift_features(family):
    """Family-wide maxima per marginal feature; avoid mixing different units."""
    _validate(family)
    med, scale, lag = _summary(family[:, :REFERENCE])
    maxima = np.array([0., 0., float(np.max(np.abs(lag-RHO)))])
    for a, b in ((REFERENCE, START), (START, START+EVAL//2), (START+EVAL//2, T)):
        med2, scale2, lag2 = _summary(family[:, a:b])
        maxima = np.maximum(maxima, [float(np.max(np.abs(med2-med)/scale)),
                                     float(np.max(np.abs(np.log(scale2/scale)))),
                                     float(np.max(np.abs(lag2-lag)))])
    return maxima


def _guard_accept(family, threshold):
    return bool(np.all(drift_features(family) <= threshold))


def association_score(family):
    _validate(family)
    block = family[:, START:]
    centered = block-block.mean(axis=1, keepdims=True)
    norms = np.linalg.norm(centered, axis=1)
    if np.any(norms <= 1e-12):
        raise ValueError("constant evaluation block")
    z = centered/norms[:, None]
    return float(np.clip(np.max(np.abs(z[:-1]@z[-1])), 0, 1))


def _iid_alarm(score):
    z = math.atanh(min(score, 1-1e-12))*math.sqrt(EVAL-3)
    return z >= statistics.NormalDist().inv_cdf(1-ALPHA/(2*M))


def _quantile(scores, alpha):
    n = len(scores)
    k = math.ceil((n+1)*(1-alpha))
    if not 1 <= k <= n:
        raise ValueError("calibration too small")
    return float(np.sort(scores)[k-1])


def _pvalue(scores, observed):
    if len(scores) == 0:
        raise ValueError("empty calibration")
    return (1 + int(np.count_nonzero(scores >= observed-1e-12)))/(1+len(scores))


def calibrate():
    features = np.array([drift_features(generate(s, "null")) for s in GUARD_CAL])
    # Bonferroni over 3 distinct marginal features; each already uses max
    # across all sensors/windows. Empirical quantiles avoid unit mismatch.
    guard_threshold = np.array([_quantile(features[:, j], GUARD_ALPHA/3) for j in range(3)])
    unguarded, guarded = [], []
    for seed in SCORE_CAL:
        f = generate(seed, "null")
        score = association_score(f)
        unguarded.append(score)
        if _guard_accept(f, guard_threshold):
            guarded.append(score)
    if len(guarded) < 100:
        raise RuntimeError("insufficient calibration after guard")
    return guard_threshold, np.array(unguarded), np.array(guarded)


def audit_generated(seed, regime, calibration):
    threshold, all_scores, pass_scores = calibration
    f = generate(seed, regime)
    stat = association_score(f)
    guard_pass = _guard_accept(f, threshold)
    return ("alert" if _iid_alarm(stat) else "no_alert",
            "alert" if _pvalue(all_scores, stat) <= ALPHA else "no_alert",
            "abstain" if not guard_pass else
            ("alert" if _pvalue(pass_scores, stat) <= ALPHA else "no_alert"))


def wilson(k, n):
    if n == 0:
        return None
    z = 1.959963984540054
    den = 1+z*z/n
    center = (k/n+z*z/(2*n))/den
    delta = z*math.sqrt(k/n*(1-k/n)/n+z*z/(4*n*n))/den
    return [max(0., center-delta), min(1., center+delta)]


def evaluate(seeds, cal):
    result = {}
    for regime in REGIMES:
        names = ("A_iid_negative_control", "B_calibrated", "C_calibrated_guard")
        counts = {name: dict(alert=0, abstain=0, no_alert=0) for name in names}
        n = len(seeds)
        for seed in seeds:
            for name, status in zip(names, audit_generated(seed, regime, cal)):
                counts[name][status] += 1
        for c in counts.values():
            decided = n-c["abstain"]
            c.update(n=n, decided=decided, alert_rate=c["alert"]/n,
                     abstain_rate=c["abstain"]/n,
                     conditional_alert_rate=c["alert"]/decided if decided else None,
                     alert_wilson95=wilson(c["alert"], n),
                     abstain_wilson95=wilson(c["abstain"], n),
                     conditional_alert_wilson95=wilson(c["alert"], decided))
        result[regime] = counts
    return result


def gate(results):
    c = {key: value["C_calibrated_guard"] for key, value in results.items()}
    checks = {
        "null_alert": c["null"]["alert_rate"] <= GATES["null_alert_max"],
        "null_conditional": c["null"]["conditional_alert_rate"] is not None and c["null"]["conditional_alert_rate"] <= GATES["null_conditional_alert_max"],
        "planted_alert": c["planted"]["alert_rate"] >= GATES["planted_alert_min"],
        "stable_abstain": all(c[key]["abstain_rate"] <= GATES["stable_abstain_max"] for key in ("null", "planted")),
        **{f"{key}_abstain": c[key]["abstain_rate"] >= GATES["each_rupture_abstain_min"] for key in RUPTURES},
    }
    return {"checks": checks, "passed": all(checks.values())}


class Invariants(unittest.TestCase):
    def test_partitions(self):
        parts = [set(x) for x in (DEV, GUARD_CAL, SCORE_CAL, HOLDOUT)]
        self.assertEqual(sum(map(len, parts)), len(set.union(*parts)))
        self.assertEqual(START, REFERENCE+MONITOR)
        self.assertEqual(T, START+EVAL)

    def test_reproducibility(self):
        a, b = generate(DEV[0], "null"), generate(DEV[0], "null")
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, generate(DEV[1], "null")))

    def test_plant_no_prefix_leak(self):
        a, b = generate(DEV[1], "null"), generate(DEV[1], "planted")
        self.assertTrue(np.array_equal(a[:, :START], b[:, :START]))
        self.assertTrue(np.array_equal(a[:-1], b[:-1]))

    def test_late_shock_no_early_leak(self):
        a, b = generate(DEV[1], "null"), generate(DEV[1], "late")
        self.assertTrue(np.array_equal(a[:, :START+EVAL//2], b[:, :START+EVAL//2]))

    def test_ties(self):
        self.assertEqual(_pvalue(np.array([.2, .3, .3]), .3), .75)

    def test_calibration_quantile(self):
        self.assertEqual(_quantile(np.arange(99), .05), 94.)

    def test_sign_invariance(self):
        f = generate(DEV[2], "null")
        self.assertAlmostEqual(association_score(f), association_score(-f))

    def test_invalid_inputs(self):
        for f in (np.ones((M+1, T)), np.ones((M, T)), np.full((M+1, T), np.nan)):
            with self.assertRaises(ValueError):
                association_score(f)
            with self.assertRaises(ValueError):
                drift_features(f)

    def test_guard_abstains_synthetic(self):
        f = generate(DEV[2], "level")
        self.assertGreater(drift_features(f)[0], 1)
        status = audit_generated(DEV[2], "level", (np.full(3, .1), np.arange(100), np.arange(100)))[-1]
        self.assertEqual(status, "abstain")

    def test_no_alert_abstention_distinct(self):
        result = evaluate(DEV[:2], (np.full(3, 1000.), np.ones(101), np.ones(101)))
        for scenario in result.values():
            for row in scenario.values():
                self.assertEqual(row["alert"]+row["abstain"]+row["no_alert"], row["n"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--test", action="store_true")
    group.add_argument("--dev", action="store_true")
    group.add_argument("--holdout", action="store_true")
    args = ap.parse_args()
    if args.test:
        return 0 if unittest.main(argv=["test"], exit=False).result.wasSuccessful() else 1
    start = time.perf_counter()
    cal = calibrate()
    cal_time = time.perf_counter()-start
    result = evaluate(DEV if args.dev else HOLDOUT, cal)
    digest = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
    report = {"schema": "mrc.synthetic-sensor-regime-audit/2", "mode": "dev" if args.dev else "holdout",
              "prereg_sha256": digest(Path(__file__).with_name("PREREG.md")),
              "source_sha256": digest(Path(__file__)),
              "python": platform.python_version(), "numpy": np.__version__,
              "seed_partitions": {"development": [DEV[0], DEV[-1]], "guard_cal": [GUARD_CAL[0], GUARD_CAL[-1]], "score_cal": [SCORE_CAL[0], SCORE_CAL[-1]], "holdout": [HOLDOUT[0], HOLDOUT[-1]]},
              "configuration": {"channels": M, "reference": REFERENCE, "monitor": MONITOR, "evaluation": EVAL, "rho": RHO, "alpha": ALPHA, "guard_alpha": GUARD_ALPHA},
              "guard_thresholds_median_logscale_lag1": cal[0].tolist(), "score_calibration_total": len(cal[1]), "after_guard": len(cal[2]),
              "calibration_seconds": cal_time, "elapsed_seconds": time.perf_counter()-start,
              "results": result, "experimental_gate_criteria": GATES,
              "gate": gate(result) if args.holdout else None,
              "limitations": "Synthetic families only. Empirical rank calibration depends on exchangeability after guard; OOD rho is exploratory. No forecasts, real inputs, decisions or causal inference."}
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
