"""Civil simulated instrument calibration ONLY; no input data, forecast, gambling or MRC imports."""
from pathlib import Path
from contextlib import closing
from statistics import mean,median
import argparse, hashlib, json, math, random, shutil, sqlite3, subprocess
ENGINE=Path(__file__).with_name("cain24")
KINDS=("mean","median","trimmed")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def fixture(case,seed):
    if case not in ("null","offset") or type(seed) is not int or not 0<=seed<=2**32-1:raise ValueError("synthetic only")
    r=random.Random(seed)
    # Twelve independent instrument units; eight correlated technical repeats per unit.
    def lot():
        data=[]
        for _ in range(12):
            bias=r.gauss(0,1)+(2.0 if case=="offset" else 0.0)
            data.append([bias+r.gauss(0,.15) for _ in range(8)])
        return data
    return lot(),lot()
def sign_p_num(x):
    signs=[v for v in x if v!=0];n=len(signs)
    if not n:return 1000000
    k=min(sum(v>0 for v in signs),sum(v<0 for v in signs))
    return round(min(1.0,2*sum(math.comb(n,i) for i in range(k+1))/2**n)*1000000)
def protocol(lot,kind):
    if kind=="naive":return sign_p_num([v for row in lot for v in row])
    if kind not in KINDS:raise ValueError("method")
    def agg(row):return mean(row) if kind=="mean" else median(row) if kind=="median" else mean(sorted(row)[1:-1])
    return sign_p_num([agg(row) for row in lot])
def test_pair(lots,kind):
    p=[protocol(a,kind) for a in lots]
    return p,int(all(x<=50000 for x in p))
def request():
    def a(id,req,assign):return {"id":id,"role":id,"requires":req,"delta":[],"assign":assign}
    return {"version":3,"id":"civil-instrument-calibration","goal":"plan",
      "context":{"domain":"civil-instrument-calibration","initial":[0,0,0],"limits":[1,3,1],"target":[[0,1,1],[1,1,3],[2,1,1]],
      "actions":[a("independent_unit",[],[[0,1]])]+[a("aggregate_"+k,[[0,1,1],[1,0,0]],[[1,i+1]]) for i,k in enumerate(KINDS)]+[a("independent_confirmation",[[0,1,1],[1,1,3]],[[2,1]])],"horizon":3},
      "constraints":{"budget":300,"alternatives":3}}
def bridge(file,payload):
    node=shutil.which("node")
    if not node:raise RuntimeError("unavailable")
    p=subprocess.run([node,str(ENGINE/file)],input=canon(payload),encoding="utf-8",text=True,capture_output=True,timeout=12,check=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    return json.loads(p.stdout)
def plans():
    o=bridge("bridge-r24.cjs",{"action":"request","request":request(),"memory":{}});r=o["result"]
    if o.get("ok") is not True or r["version"]!=3 or r["id"]!="civil-instrument-calibration" or not 0<=r["used"]<=300:raise ValueError("planner")
    found=[]
    for a in r["alternatives"]:
        unit,i,confirmed=a["state"]
        if unit!=1 or confirmed!=1 or i not in (1,2,3):raise ValueError("replay state")
        k=KINDS[i-1]
        if a["path"]!=["independent_unit","aggregate_"+k,"independent_confirmation"] or a["roles"]!=a["path"] or a["cost"]!=3 or k in found:raise ValueError("replay path")
        found.append(k)
    if set(found)!=set(KINDS):raise ValueError("coverage")
    return found
def evidence(case,seed,kind,cycle):
    lot=fixture(case,seed);p,decision=test_pair(lot,kind)
    d=dict(case=case,seed=seed,method=kind,cycle=cycle,p_millionths=p,decision=decision,
           truth=int(case=="offset"),label=int(decision==int(case=="offset")))
    return {**d,"receipt":digest(d)}
def calibrate(profile,case,seed,manual=False):
    if type(manual) is not bool:raise ValueError("manual")
    lot=fixture(case,seed);base=test_pair(lot,"naive")
    if not manual and base[1]==int(case=="offset"):
        return {"status":"reference_matches_fixture","baseline":base,"candidates":[]}
    try:methods=plans()
    except (OSError,ValueError,RuntimeError,KeyError,subprocess.SubprocessError):return {"status":"unavailable","baseline":base,"candidates":[]}
    path=Path(profile)/"cain-r24-civil-instrument-audit.sqlite"
    path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS receipts (receipt TEXT PRIMARY KEY, cycle INT,record TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS graph (id INT PRIMARY KEY,snapshot TEXT)")
        rows=[]
        for (raw,) in db.execute("SELECT record FROM receipts ORDER BY cycle,rowid"):
            r=json.loads(raw)
            if r!=evidence(r["case"],r["seed"],r["method"],r["cycle"]):raise ValueError("invalid stored receipt")
            rows.append(r)
        cycle=max((r["cycle"] for r in rows),default=0)+1
        for r in rows:
            if r["case"]==case and r["seed"]==seed:cycle=r["cycle"];break
        proposed=[evidence(case,seed,k,cycle) for k in methods]
        seen={r["receipt"] for r in rows};new=[r for r in proposed if r["receipt"] not in seen]
        if len(rows)+len(new)>100:raise RuntimeError("archive full")
        old=db.execute("SELECT snapshot FROM graph WHERE id=1").fetchone()
        g=bridge("civil-graph.cjs",{"graph":json.loads(old[0]) if old else None,"new":new})
        for r in new:db.execute("INSERT INTO receipts VALUES(?,?,?)",(r["receipt"],cycle,canon(r)))
        db.execute("INSERT OR REPLACE INTO graph VALUES(1,?)",(canon(g["graph"]),))
    return {"status":"civil_calibration_only","baseline":base,"candidates":proposed,"new_receipts":len(new),"graph":g["stats"],"ranking_previous":g["prior"],"neural":"not_used_in_abstract_calibration","prediction_enabled":False}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile",type=Path,required=True)
    p.add_argument("--case",choices=("null","offset"),default="null")
    p.add_argument("--seed",type=int,default=37)
    p.add_argument("--manual",action="store_true")
    args=p.parse_args();print(canon(calibrate(args.profile,args.case,args.seed,args.manual)))
if __name__=="__main__":main()

