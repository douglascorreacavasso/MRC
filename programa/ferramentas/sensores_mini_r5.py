"""MRC static mini-executors, closed synthetic infrastructure only."""
import argparse, hashlib, importlib.util, json, os, sqlite3, subprocess, sys, time, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
EXP=ROOT/"experiencias"/"AUDITORIA_SENSORES_R5"
R4=ROOT/"programa"/"ferramentas"/"sensores_sinteticos_jobs.py"
R4_RECEIPT=ROOT/"experiencias"/"AUDITORIA_SENSORES_R4"/"work-once.json"
R4_IMPORT=ROOT/"experiencias"/"AUDITORIA_SENSORES_R4"/"import-first.json"
R4SHA="428b122eff706b82350ef9b0f392314325267db63c475d904bc4a8dd50bde1f9"; RECEIPTSHA="1925191d0ded5874db202c16de9067c2ca444cf29084601929d5ce78458165a4"; IMPORTSHA="9ca388d09d233d50474e6c95770c4eac8eeba509f8143d51c10b93f8bc433f5b"
JOBS={"A":(82000,82031),"B":(83000,83031)}
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x).encode())
def pinned(p,s):
    b=p.read_bytes()
    if sha(b)!=s:raise ValueError("pinned hash mismatch")
    return b
def spec(job,source_sha):
    a,b=JOBS[job]
    return {"schema":"mrc.synthetic-mini/1","job":job,"seeds":[a,b],"generator":"R4-static-heterogeneous-missingness-v1","source_sha256":source_sha,"prior_receipt_file_sha256":RECEIPTSHA,"training_eligible":False}
def meta(job):
    v=spec(job,R4SHA)
    return {**v,"job_id":digest(v)}
def dbopen(path):
    db=sqlite3.connect(path,isolation_level=None,timeout=2)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("CREATE TABLE IF NOT EXISTS cases(seed INTEGER PRIMARY KEY, id TEXT UNIQUE, record TEXT, sha TEXT);CREATE TABLE IF NOT EXISTS journal(kind TEXT,seed INTEGER,ts REAL,pid INTEGER);CREATE TABLE IF NOT EXISTS control(state TEXT);INSERT INTO control SELECT 'ready' WHERE NOT EXISTS(SELECT 1 FROM control);")
    return db
def event(db,k,s=None): db.execute("INSERT INTO journal VALUES(?,?,?,?)",(k,s,time.time(),os.getpid()))
def state(db):return db.execute("SELECT state FROM control").fetchone()[0]
def setstate(db,s):db.execute("UPDATE control SET state=?",(s,))
def result(module,manifest,seed):
    out={"seed":seed,"job_id":manifest["job_id"],"null":module.sample(seed,False),"planted":module.sample(seed,True)}
    out["case_id"]=digest([manifest["job_id"],seed]);return out
WORKER = '''
import hashlib, json, os, sqlite3, sys, time, zipfile
from pathlib import Path
from generator import sample
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(x): return hashlib.sha256(canon(x).encode()).hexdigest()
p=Path(sys.argv[0]).resolve()
with zipfile.ZipFile(p) as z:
 m=json.loads(z.read("manifest.json"))
 assert hashlib.sha256(z.read("generator.py")).hexdigest()==m["source_sha256"]
assert len(sys.argv)==1 or (sys.argv[1:]==["--fixture-crash"] and m["job"]=="A")
crash=len(sys.argv)==2
db=sqlite3.connect(p.with_suffix(".sqlite"),isolation_level=None,timeout=2)
def event(k,s=None):db.execute("INSERT INTO journal VALUES(?,?,?,?)",(k,s,time.time(),os.getpid()))
def state():return db.execute("SELECT state FROM control").fetchone()[0]
start=time.monotonic()
if state()!="ready":sys.exit(3)
event("worker_start")
for seed in range(m["seeds"][0],m["seeds"][1]+1):
 if time.monotonic()-start>10: event("deadline");sys.exit(4)
 db.execute("BEGIN IMMEDIATE")
 if state()!="ready":db.rollback();event("paused_or_cancelled");sys.exit(3)
 if db.execute("SELECT 1 FROM cases WHERE seed=?",(seed,)).fetchone():db.rollback();continue
 if crash and db.execute("SELECT count(*) FROM cases").fetchone()[0]==3:
  event("uncommitted_crash",seed);os._exit(71)
 out={"seed":seed,"job_id":m["job_id"],"null":sample(seed,False),"planted":sample(seed,True)}
 out["case_id"]=digest([m["job_id"],seed])
 db.execute("INSERT INTO cases VALUES(?,?,?,?)",(seed,out["case_id"],canon(out),digest(out)))
 event("commit",seed);db.commit()
event("worker_end")
'''
def build(job,folder):
    m=meta(job); path=folder/(job+".pyz")
    entries={"__main__.py":WORKER.encode(),"manifest.json":canon(m).encode(),"generator.py":pinned(R4,R4SHA)}
    with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_STORED) as z:
        for k,v in sorted(entries.items()):
            i=zipfile.ZipInfo(k,(2026,1,1,0,0,0));i.external_attr=0o644<<16;z.writestr(i,v)
    return path,sha(path.read_bytes()),m
def launch(path, expected,fixture=False):
    if sha(path.read_bytes())!=expected:raise ValueError("artifact changed")
    return subprocess.Popen([sys.executable,str(path)]+(["--fixture-crash"] if fixture else []),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def validate(db,m):
    rows=[]
    for seed,case,r,h in db.execute("SELECT seed,id,record,sha FROM cases ORDER BY seed"):
        rec=json.loads(r)
        if seed!=rec["seed"] or rec["job_id"]!=m["job_id"] or case!=digest([m["job_id"],seed]) or rec["case_id"]!=case or digest(rec)!=h:raise ValueError("case integrity")
        rows.append({"seed":seed,"case_id":case,"sha256":h,"observation":rec})
    return rows
def run():
    folder=EXP/".local_r5"
    folder.mkdir(exist_ok=False)
    prior=json.loads(pinned(R4_IMPORT,IMPORTSHA)); old=json.loads(pinned(R4_RECEIPT,RECEIPTSHA))
    assert len(set(prior["case_ids"]))==21 and prior["reexecuted"]==0 and old["executed"]==1
    assert all(80000<min(a,b) and a<=b and not(81000<=a<=81219) for a,b in JOBS.values())
    assert JOBS["A"][1]<JOBS["B"][0]
    paths={}; manifests={}; hashes={}; dbs={}
    for job in JOBS:
        p,h,m=build(job,folder);paths[job]=p;hashes[job]=h;manifests[job]=m;dbs[job]=dbopen(p.with_suffix(".sqlite"))
    # Pause B before launch, no cases permitted. A is interrupted after three commits.
    setstate(dbs["B"],"paused"); paused=launch(paths["B"],hashes["B"]); assert paused.wait(timeout=10)==3
    assert dbs["B"].execute("SELECT count(*) FROM cases").fetchone()[0]==0
    setstate(dbs["B"],"ready")
    # Cancellation is terminal for an empty control fixture, no scientific case.
    fixture=dbopen(folder/"cancel-fixture.sqlite");setstate(fixture,"cancelled")
    assert state(fixture)=="cancelled" and fixture.execute("SELECT count(*) FROM cases").fetchone()[0]==0;fixture.close()
    crashed=launch(paths["A"],hashes["A"],True);assert crashed.wait(timeout=10)==71
    before=validate(dbs["A"],manifests["A"]);assert len(before)==3
    assert dbs["A"].execute("SELECT count(*) FROM journal WHERE kind='uncommitted_crash'").fetchone()[0]==0
    # two active workers only; hard supervisor deadline.
    t=time.monotonic();procs={j:launch(paths[j],hashes[j]) for j in JOBS}
    try:
        for j,p in procs.items():assert p.wait(timeout=max(.01,10-(time.monotonic()-t)))==0,p.stderr.read()
    finally:
        for p in procs.values():
            if p.poll() is None:p.kill();p.wait()
    elapsed=time.monotonic()-t
    rows={j:validate(dbs[j],manifests[j]) for j in JOBS}
    assert rows["A"][:3]==before
    assert all(len(rows[j])==32 and [r["seed"] for r in rows[j]]==list(range(JOBS[j][0],JOBS[j][1]+1)) for j in JOBS)
    journals={j:dbs[j].execute("SELECT kind,seed,ts,pid FROM journal ORDER BY rowid").fetchall() for j in JOBS}
    windows={j:([r[2] for r in journals[j] if r[0]=="worker_start"][-1],[r[2] for r in journals[j] if r[0]=="worker_end"][-1]) for j in JOBS}
    overlap=max(0,min(v[1] for v in windows.values())-max(v[0] for v in windows.values()))
    assert overlap>0
    assert all(sum(r[0]=="commit" for r in journals[j])==32 for j in JOBS)
    # manager refuses a modified artifact without launch.
    bad=folder/"bad.pyz";bad.write_bytes(paths["A"].read_bytes()+b"x")
    try:launch(bad,hashes["A"]);raise AssertionError("bad artifact")
    except ValueError:pass
    # Direct baseline fixture distinct seeds, no old or new jobs repeated.
    specmod=importlib.util.spec_from_file_location("r4_static",R4);mod=importlib.util.module_from_spec(specmod);specmod.loader.exec_module(mod)
    t=time.monotonic()
    for s in range(84000,84004):mod.sample(s,False);mod.sample(s,True)
    baseline=time.monotonic()-t
    report={"schema":"mrc.mini-executors-receipt/1","llm_calls":0,"runtime_llm_tokens":0,"prior_import_case_ids":prior["case_ids"],"prior_r4_receipt_sha":old["receipt"]["sha256"],"manifests":manifests,"artifacts_sha256":hashes,"cases":rows,"journals":journals,"overlap_seconds":overlap,"parallel_wall_seconds":elapsed,"direct_fixture_seconds":baseline,"direct_fixture_seeds":[84000,84003],"checks":{"prior_no_rerun":True,"pause_no_cases":True,"cancel_empty_fixture":True,"crash_resume":True,"no_duplicate_commit":True,"hash_validation":True,"real_overlap":True,"tamper_refused":True},"scope":"infrastructure only; no statistical validation or installed compatibility"}
    for d in dbs.values():d.close()
    (EXP/"run-receipt.json").write_text(json.dumps({"evidence":report,"sha256":digest(report)},indent=2)+"\n")
    print(canon({"cases":sum(map(len,rows.values())),"overlap_seconds":overlap,"artifact_sha":hashes,"receipt_sha":digest(report),"checks":report["checks"]}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("command",choices=["prove-once"]);p.parse_args();run()
