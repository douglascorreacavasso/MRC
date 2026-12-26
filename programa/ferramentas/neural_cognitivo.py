"""MRC cognitive neural memory: verified operational latency only.

A deterministic group split never trains on its holdout. No draw data, results,
formulas, or future/reserve sets are read, stored, or inferred. Native execution
remains authoritative; eligibility is advisory, never automatic promotion.
"""
import contextlib
import hashlib
import json
import math
import random
import re
import sqlite3
from pathlib import Path

_DB = "neural_cognitivo_v1.sqlite"
_OPS = frozenset(("binomial", "hipergeometrica", "frequencia"))
_WIDTH = 6
_HIDDEN = 8
_MIN_TRAIN_GROUPS = 128
_MIN_EVAL = 40
_WARMUP = 16
_LOG_SCALE = 12.0
_SCOPE = "operational"
_SHA = re.compile(r"^[a-f0-9]{64}$")


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)


def _sig(operator, features):
    # Semantic signature includes operator and the exact feature representation.
    # Equivalent feature vectors (including -0 and +0) always share a split.
    return hashlib.sha256(_json([operator, features]).encode("utf8")).hexdigest()


def _split(signature):
    return "holdout" if int(signature[:8], 16) % 5 == 0 else "train"


def _finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def _log_size(n):
    return min(1.0, math.log1p(max(0, n)) / math.log1p(1000000))


def features_for_task(task):
    """Cost descriptors only; the values/results of the calculations are ignored."""
    op = task.get("operacao")
    if op == "binomial":
        n, k, p = task["n"], task["minimo"], task["p"]
        return [_log_size(n), k/max(1,n), _log_size(n-k+1), p,
                float(p in (0,1) or k == 0), 0.0]
    if op == "hipergeometrica":
        n, k, N, K = task["n"], task["minimo"], task["populacao"], task["favoraveis"]
        lo, hi = max(k, n-(N-K), 0), min(n,K)
        return [_log_size(n), k/max(1,n), _log_size(N), K/max(1,N),
                _log_size(max(0,hi-lo+1)), n/max(1,N)]
    if op == "frequencia":
        return [_log_size(len(task["valores"])), 0, 0, 0, 0, 0]
    return None


def _new(op):
    rng = random.Random(int(hashlib.sha256(("mrc-latency-v1:"+op).encode()).hexdigest()[:16], 16))
    return {"w": [[rng.uniform(-.15,.15) for _ in range(_WIDTH)] for _ in range(_HIDDEN)],
            "b": [0.0]*_HIDDEN, "v": [rng.uniform(-.15,.15) for _ in range(_HIDDEN)],
            "c": 0.0, "training": 0, "train_groups": 0, "total_target": 0.0,
            "gram": [[0.0]*7 for _ in range(7)], "rhs": [0.0]*7,
            "holdout_seen": 0, "holdout_warmup": 0, "holdout_repeats": 0,
            "evaluation": 0, "error": {"neural":0.0, "mean":0.0, "ridge":0.0},
            "wins": {"mean":0,"ridge":0}, "losses":{"mean":0,"ridge":0}}


def _predict(m,x):
    layers = [math.tanh(sum(a*b for a,b in zip(row,x))+bias)
              for row,bias in zip(m["w"],m["b"])]
    s = max(-20., min(20., sum(a*b for a,b in zip(m["v"],layers))+m["c"]))
    return 1./(1.+math.exp(-s)), layers


def _ridge(m,x):
    # Online sufficient statistics; ridge baseline refit on train only.
    mat = [row[:] + [rhs] for row, rhs in zip(m["gram"],m["rhs"])]
    for i in range(7):
        mat[i][i] += .01 if i==6 else .1
    for i in range(7):
        p = max(range(i,7), key=lambda j: abs(mat[j][i]))
        mat[i],mat[p]=mat[p],mat[i]
        pivot=mat[i][i]
        mat[i]=[v/pivot for v in mat[i]]
        for j in range(7):
            if j != i:
                factor=mat[j][i]
                mat[j]=[a-factor*b for a,b in zip(mat[j],mat[i])]
    coef=[row[-1] for row in mat]
    return max(0., min(1., sum(a*b for a,b in zip(coef,x+[1.]))))


def _train(m,x,y,new_group):
    p,h=_predict(m,x)
    # SGD on squared error. The target is log10(elapsed_ns)/12, not a result.
    g=2*(p-y)*p*(1-p)
    rate=.20/math.sqrt(1+m["training"]/1000)
    prev=m["v"][:]
    for i in range(_HIDDEN):
        m["v"][i]-=rate*g*h[i]
        gh=g*prev[i]*(1-h[i]*h[i])
        m["b"][i]-=rate*gh
        for j in range(_WIDTH):
            m["w"][i][j]-=rate*gh*x[j]
    m["c"]-=rate*g
    z=x+[1.]
    for i in range(7):
        m["rhs"][i]+=z[i]*y
        for j in range(7):
            m["gram"][i][j]+=z[i]*z[j]
    m["training"]+=1
    m["train_groups"]+=int(new_group)
    m["total_target"]+=y


def _assess(m,x,y):
    p,_=_predict(m,x)
    mean=m["total_target"]/m["training"]
    preds={"neural":p,"mean":mean,"ridge":_ridge(m,x)}
    err={key:(value-y)**2 for key,value in preds.items()}
    for key,loss in err.items():
        m["error"][key]+=loss
    for baseline in ("mean","ridge"):
        d=err[baseline]-err["neural"]
        m["wins"][baseline]+=int(d>1e-15)
        m["losses"][baseline]+=int(d< -1e-15)
    m["evaluation"]+=1


def _schema(db):
    db.execute("CREATE TABLE IF NOT EXISTS model(operator TEXT PRIMARY KEY, state TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS groups(signature TEXT PRIMARY KEY, operator TEXT NOT NULL, split TEXT NOT NULL CHECK(split IN ('train','holdout')))")
    db.execute("CREATE TABLE IF NOT EXISTS seen(id TEXT PRIMARY KEY, signature TEXT NOT NULL, split TEXT NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS seen_signature ON seen(signature)")


def _exclude(reason):
    return {"accepted":False,"status":"excluded","reason":reason}


def _prepare(record):
    if not isinstance(record,dict):
        return _exclude("record")
    if record.get("verified") is not True or record.get("scope")!=_SCOPE:
        return _exclude("unverified_or_wrong_scope")
    if record.get("kind")!="calculated":
        return _exclude("not_fresh_calculation")
    rid, op=record.get("id"),record.get("operator")
    x,elapsed=record.get("features"),record.get("elapsed_ns")
    if not isinstance(rid,str) or not _SHA.fullmatch(rid) or not isinstance(op,str) or op not in _OPS:
        return _exclude("identity_or_operator")
    if not isinstance(x,(list,tuple)) or len(x)!=_WIDTH or any(not _finite(v) or not -1<=v<=1 for v in x):
        return _exclude("features")
    if type(elapsed) is not int or not 1<=elapsed<=10**12:
        return _exclude("elapsed_ns")
    x=[0.0 if float(v)==0 else float(v) for v in x]
    sig=_sig(op,x)
    return rid,op,x,sig,_split(sig),math.log10(elapsed)/_LOG_SCALE


def _ingest(db, prepared):
    rid,op,x,sig,split,y=prepared
    if db.execute("SELECT 1 FROM seen WHERE id=?",(rid,)).fetchone():
        return {"accepted":False,"status":"duplicate"}
    group=db.execute("SELECT operator,split FROM groups WHERE signature=?",(sig,)).fetchone()
    if group and group!=(op,split):
        raise ValueError("semantic split integrity mismatch")
    new_group=group is None
    saved=db.execute("SELECT state FROM model WHERE operator=?",(op,)).fetchone()
    m=json.loads(saved[0]) if saved else _new(op)
    if split=="train":
        _train(m,x,y,new_group)
        status="trained"
    else:
        if not new_group:
            m["holdout_repeats"]+=1
            status="holdout_repeat_excluded_from_metrics"
        else:
            m["holdout_seen"]+=1
            if m["train_groups"]>=_WARMUP:
                _assess(m,x,y)
                status="evaluated"
            else:
                m["holdout_warmup"]+=1
                status="holdout_warmup_no_training"
    if new_group:
        db.execute("INSERT INTO groups VALUES(?,?,?)",(sig,op,split))
    db.execute("INSERT INTO seen VALUES(?,?,?)",(rid,sig,split))
    db.execute("INSERT OR REPLACE INTO model VALUES(?,?)",(op,_json(m)))
    return {"accepted":True,"status":status,"split":split,"signature":sig,
            "training":m["training"],"evaluation":m["evaluation"]}


def observe_many(project_dir, records):
    """Atomic, bounded per-receipt batch; avoids one disk commit per calculation."""
    if not isinstance(records,(list,tuple)) or len(records)>512:
        raise ValueError("operational batch must be list/tuple with at most 512 records")
    prepared=[_prepare(r) for r in records]
    if not any(isinstance(r,tuple) for r in prepared):
        return prepared
    path=Path(project_dir)/_DB
    path.parent.mkdir(parents=True,exist_ok=True)
    with contextlib.closing(sqlite3.connect(path,timeout=5)) as db:
        with db:
            _schema(db)
            db.execute("BEGIN IMMEDIATE")
            return [_ingest(db,r) if isinstance(r,tuple) else r for r in prepared]


def observe(project_dir, record):
    """Caller verifies receipt first; excludes reuse, unverified inputs and duplicates."""
    return observe_many(project_dir,[record])[0]


def _bound(w,l):
    # Conservative one-sided Hoeffding bound for paired signs, ignoring ties.
    n=w+l
    return math.exp(-2*n*(w/n-.5)**2) if n and w>l else 1.


def _view(op,m):
    n=m["evaluation"]
    mse={key:(val/n if n else None) for key,val in m["error"].items()}
    improve={key:(1-mse["neural"]/mse[key] if n and mse[key]>0 else None)
             for key in ("mean","ridge")}
    bounds={key:_bound(m["wins"][key],m["losses"][key]) for key in ("mean","ridge")}
    enough=m["train_groups"]>=_MIN_TRAIN_GROUPS and n>=_MIN_EVAL
    eligible=enough and all(improve[k] is not None and improve[k]>=.10 and bounds[k]<=.025
                            for k in ("mean","ridge"))
    status="eligible_advisory_not_promoted" if eligible else ("abstain_no_independent_gain" if enough else "abstain_insufficient_evidence")
    return {"operator":op,"architecture":[6,8,1],"parameter_count":65,
            "training":m["training"],"train_groups":m["train_groups"],
            "evaluation":n,"holdout_seen":m["holdout_seen"],"holdout_warmup":m["holdout_warmup"],
            "holdout_repeats":m["holdout_repeats"],"metrics":{"mse_log10_ns_scaled":mse,
            "relative_gain":improve,"paired_sign_bound":bounds,"wins":m["wins"],"losses":m["losses"]},
            "weights":{key:m[key] for key in ("w","b","v","c")},
            "eligible":eligible,"promoted":False,"status":status}


def summary(project_dir):
    """Read-only JSON snapshot; creates no database when no evidence exists."""
    path=Path(project_dir)/_DB
    models=[]
    if path.is_file():
        with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=5)) as db:
            models=[_view(op,json.loads(state)) for op,state in db.execute("SELECT operator,state FROM model ORDER BY operator")]
    train=sum(m["training"] for m in models)
    evaluation=sum(m["evaluation"] for m in models)
    return {"scope":_SCOPE,"target":"log10 elapsed_ns / 12 (latency of fresh native calculations only)",
            "status":"advisory_only" if models else "awaiting_verified_calculations",
            "training":train,"evaluation":evaluation,"models":models,"promoted":False,
            "gate":{"train_unique_groups":_MIN_TRAIN_GROUPS,"holdout_unique_groups":_MIN_EVAL,
                    "warmup_train_groups":_WARMUP,"relative_mse_gain":.10,"paired_sign_bound_max":.025},
            "split":"fixed hash(operator, six normalized features), 20% holdout; unique group assessed prequentially once, never trained",
            "baseline":"online train-only mean and ridge; compare against both",
            "native_authoritative":True,"predictions_of_results":False}
