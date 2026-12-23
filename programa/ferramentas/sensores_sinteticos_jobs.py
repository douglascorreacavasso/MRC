"""MRC standalone technical queue; only bundled synthetic fixtures, no legacy imports."""
import argparse, hashlib, json, math, random, sqlite3, statistics, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "experiencias"
SPECS = {
    "R2b": ("AUDITORIA_SENSORES_R2/holdout_r2b.json", "a20080862ed8de33ceeffbd613ed41c9a21dfe529efe9262ea56571830932991"),
    "R3": ("AUDITORIA_SENSORES_R3/holdout.json", "d1ecb461aaa94d9aa25d3d9517fd99ca17638438f58103cd3e16d8513b4f0b05"),
}
JOB = {"schema":"synthetic_job_v1","operation":"auditoria_sensores_sinteticos_v1",
       "generator":"heterogeneous-missingness-v1","partitions":{"cal":[81000,81007],"dev":[81100,81107],"reserve":[81200,81219]}}
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()
def read_pinned(relative, sha):
    raw=(BASE / relative).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError("evidence hash mismatch")
    return json.loads(raw)
def connect():
    folder=BASE/"AUDITORIA_SENSORES_R4"/".local_queue"
    folder.mkdir(exist_ok=True)
    db=sqlite3.connect(folder/"isolated.sqlite",timeout=2,isolation_level=None)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""CREATE TABLE IF NOT EXISTS experience(id TEXT PRIMARY KEY, record TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, spec TEXT NOT NULL, status TEXT NOT NULL, receipt TEXT);
    CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, kind TEXT, job TEXT);""")
    return db
def emit_record(version, evidence_sha, scenario, aggregate):
    record={"schema":"experience_import_v1","version":version,"evidence_sha256":evidence_sha,
       "scenario":scenario,"aggregate":aggregate,"training_eligible":False,"execution_required":False}
    return digest([evidence_sha,scenario]), canonical(record)
def import_evidence(db):
    records=[]
    for version,(relative,sha) in SPECS.items():
        result=read_pinned(relative,sha)
        if result["mode"]!="holdout":
            raise ValueError("not reserved evidence")
        records += [emit_record(version,sha,s,a) for s,a in result["results"].items()]
    db.execute("BEGIN IMMEDIATE")
    try:
        before=db.total_changes
        for key,record in records:
            db.execute("INSERT OR IGNORE INTO experience VALUES (?,?)",(key,record))
            if db.execute("SELECT record FROM experience WHERE id=?",(key,)).fetchone()[0]!=record:
                raise ValueError("experience conflict")
        n=db.total_changes-before
        db.commit()
    except BaseException:
        db.rollback(); raise
    return {"schema":"experience_import_v1","added":n,"total":len(records),"reexecuted":0,
       "case_ids":[k for k,_ in records],"training_eligible":False}
def validate(job):
    if canonical(job)!=canonical(JOB):
        raise ValueError("unrecognized or modified job")
    spans=[]
    for lo,hi in job["partitions"].values():
        if type(lo)!=int or type(hi)!=int or not(81000<=lo<=hi<=81219) or hi-lo>19:
            raise ValueError("seed bounds")
        spans+=range(lo,hi+1)
    if len(spans)!=len(set(spans)): raise ValueError("overlapping seeds")
    return digest(job)
def enqueue(db):
    key=validate(JOB)
    db.execute("INSERT OR IGNORE INTO jobs VALUES (?,?,'queued',NULL)",(key,canonical(JOB)))
    return {"job_id":key,"state":db.execute("SELECT status FROM jobs WHERE id=?",(key,)).fetchone()[0]}
def sample(seed, planted):
    rng=random.Random(seed)
    scores=[]; low=False
    for c,(rho,missing) in enumerate(zip((.30,.50,.70,.85),(0,.10,.25,.40))):
        x=0.; halves=[[],[]]
        for t in range(96):
            x=rho*x+math.sqrt(1-rho*rho)*rng.gauss(0,1)
            y=x+(2 if planted and c==0 and t>=48 else 0)
            if rng.random()>=missing: halves[t//48].append(y)
        if min(map(len,halves))<28:low=True
        if min(map(len,halves))<2: return None,True
        a,b=halves
        scale=math.sqrt((statistics.variance(a)+statistics.variance(b))/2)
        scores.append(abs(statistics.mean(b)-statistics.mean(a))/max(scale,1e-9))
    return max(scores),low
def calculate(spec):
    key=validate(spec); start=time.monotonic(); result={}
    for partition,(lo,hi) in spec["partitions"].items():
        result[partition]={}
        for planted in (False,True):
            counts={name:dict(alert=0,abstain=0,no_alert=0) for name in ("unguarded","guarded")}
            for seed in range(lo,hi+1):
                if time.monotonic()-start>10: raise TimeoutError("bounded deadline")
                score,low=sample(seed,planted)
                for name,tally in counts.items():
                    state="abstain" if score is None or (name=="guarded" and low) else "alert" if score>=1.0 else "no_alert"
                    tally[state]+=1
            for tally in counts.values():
                decided=tally["alert"]+tally["no_alert"]
                tally["coverage"]=decided/(hi-lo+1)
                tally["conditional_alert_rate"]=tally["alert"]/decided if decided else None
            result[partition]["planted" if planted else "null"]=counts
    evidence={"schema":"mrc.synthetic-job-receipt/1","job_id":key,"spec":spec,"results":result,
      "training_eligible":False,"scope":"small synthetic plumbing demonstration, no scientific performance claim"}
    return {"evidence":evidence,"sha256":digest(evidence)}
def work(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        row=db.execute("SELECT id,spec FROM jobs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
        if not row:
            db.commit(); return {"executed":0}
        key,spec=row; spec=json.loads(spec)
        if key!=validate(spec): raise ValueError("job integrity")
        receipt=calculate(spec)
        db.execute("UPDATE jobs SET status='complete',receipt=? WHERE id=?",(canonical(receipt),key))
        db.execute("INSERT INTO events(kind,job) VALUES ('calculated',?)",(key,))
        db.commit()
        return {"executed":1,"receipt":receipt}
    except BaseException:
        db.rollback(); raise
def status(db):
    return {"experience_cases":db.execute("SELECT count(*) FROM experience").fetchone()[0],
       "calculated_events":db.execute("SELECT count(*) FROM events WHERE kind='calculated'").fetchone()[0],
       "jobs":[{"id":k,"state":s,"receipt":json.loads(r) if r else None} for k,s,r in db.execute("SELECT id,status,receipt FROM jobs")]}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=("import-experience","enqueue","work-once","status"))
    args=parser.parse_args()
    db=connect()
    try:
        result={"import-experience":import_evidence,"enqueue":enqueue,"work-once":work,"status":status}[args.command](db)
        print(json.dumps(result,sort_keys=True,allow_nan=False))
    finally: db.close()
if __name__=="__main__":main()
