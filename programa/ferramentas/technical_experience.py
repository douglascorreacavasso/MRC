"""Read-only evidence adapter for R14-R16. No experiments or weights are executed."""
import argparse,collections,contextlib,hashlib,json,math,os,pathlib,re,sqlite3,zipfile
PINS={
 "R14":("ca09db3a32ceb59e92c57a9cb5298f92c7cae4777b203c00c79d5832f794394b","fit_rejected",4672,{"output/fit.jsonl":4672}),
 "R15":("41d465dc47e79e0ebd6e318d90f4a4ee2e75ed27fdf3c007c0d24db5c3be6ea8","fit_identifiability_rejected",7552,{"output/calibration-rows.jsonl":640,"output/fit-designs.jsonl":3456}),
 "R16":("a57edcb10d76659c939bb8398b749636f57801c97522f16b5c726fcd90c500c8","fit_rejected",2976,{"output/calibration.jsonl":640,"output/fit.jsonl":2336})}
SCHEMA="mrc-mrcf.synthetic-negative-ledger/r14-r16-v1"
HEX=re.compile(r"^[0-9a-f]{64}$"); NAME=re.compile(r"^[A-Za-z0-9_./-]+$")
MAX_ZIP=10_000_000;MAX_MEMBER=8_000_000;MAX_TOTAL=32_000_000
def sha(data):return hashlib.sha256(data).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def strict(data):
 def pairs(xs):
  d={}
  for k,v in xs:
   if k in d:raise ValueError("duplicate JSON key")
   d[k]=v
  return d
 return json.loads(data,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("non-finite JSON")))
def issha(v):return isinstance(v,str) and bool(HEX.fullmatch(v))
def require(ok,text):
 if not ok:raise ValueError(text)
def finite_num(n):return isinstance(n,(int,float)) and not isinstance(n,bool) and math.isfinite(n)
def load_archive(path):
 p=pathlib.Path(path);require(p.is_file() and not p.is_symlink() and p.stat().st_size<=MAX_ZIP,"invalid archive path or size")
 raw=p.read_bytes();digest=sha(raw)
 round_id=next((k for k,v in PINS.items() if v[0]==digest),None);require(round_id is not None,"archive hash unapproved")
 expected=PINS[round_id]
 with zipfile.ZipFile(p) as z:
  items=z.infolist();names=[i.filename for i in items];require(len(names)==len(set(names)) and len(names)<=32 and "MANIFEST.json" in names,"invalid names")
  require(all(NAME.fullmatch(n) and not n.startswith("/") and all(x not in ("",".","..") for x in n.split("/")) for n in names),"unsafe archive path")
  require(all(i.file_size<=MAX_MEMBER and i.flag_bits&1==0 for i in items) and sum(i.file_size for i in items)<=MAX_TOTAL,"archive limit")
  require(z.testzip() is None,"CRC failure")
  mb=z.read("MANIFEST.json");m=strict(mb)
  require(isinstance(m,dict) and set(m)==set(names)-{"MANIFEST.json"} and all(issha(v) for v in m.values()),"manifest scope")
  for n,h in m.items():require(sha(z.read(n))==h,"member hash mismatch")
  sb=z.read("output/summary.json");summary=strict(sb);lock=sha(z.read("prereg-lock.json"))
  require(summary.get("stage")==expected[1] and summary.get("reserve_opened") is False and summary.get("dev_opened") is False and summary.get("prior_replay")==0,"stage or partition not closed")
  require(summary.get("gate_pass",False) is False and (summary.get("pin") or summary.get("prereg_sha"))==lock,"gate or prereg mismatch")
  records=[];lines=[];pairs=[]
  for member,n in expected[3].items():
   data=z.read(member);rows=data.splitlines();require(len(rows)==n,"row count mismatch")
   for line_no,line in enumerate(rows,1):
    r=strict(line);line_hash=sha(line)
    line_id=f"{round_id}/{member}/{line_no}"
    lines.append((line_id,round_id,member,line_no,line_hash,line.decode("utf8")))
    grouped=member.endswith("fit-designs.jsonl")
    rr=[("null",r["null"]),("alt",r["alt"])] if grouped else [("",r)]
    if grouped:
     require(rr[0][1]["truth_symmetric"] is True and rr[1][1]["truth_symmetric"] is False and r["seed"] is not None,"pair role")
     pid=f"{round_id}/pair/{r['seed']}";pairs.append((pid,line_id,str(rr[0][1]["id"]),str(rr[1][1]["id"])))
    else:pid=None
    for role,record in rr:
     require(isinstance(record,dict) and "id" in record and issha(record.get("input_sha256")) and type(record.get("truth_symmetric")) is bool,"observation identity")
     rid=str(record["id"]);require(re.fullmatch(r"\d{6}(?:-(?:alt|null))?",rid) is not None,"record id")
     src_partition=record.get("partition")
     partition="fit" if grouped or src_partition=="fit" else "calibration" if src_partition in ("cal","calibration") else None
     require(partition in ("fit","calibration"),"unexpected partition")
     require((not grouped and src_partition in ("fit","cal","calibration")) or (grouped and src_partition is None),"source partition")
     for k in ("mrc_calls","mrcf_calls"):require(type(record.get(k)) is int and record[k]>=0,"invalid calls")
     require(record.get("reason") in ("valid","missing","impulse_guard"),"invalid reason")
     require(isinstance(record.get("raw"),dict) or record.get("raw") is None,"invalid raw")
     rj=canonical(record);family=record.get("family",r.get("family"));noise=record.get("noise",r.get("noise"));rho=record.get("rho",r.get("rho"))
     require(all(isinstance(x,str) and len(x)<50 for x in (family,noise,rho)),"invalid context")
     records.append((rid,round_id,record["input_sha256"],line_id,role,pid,partition,src_partition,record["truth_symmetric"],record["reason"],family,noise,rho,record["mrc_calls"],record["mrcf_calls"],sha(rj),rj.decode("ascii")))
  require(len(records)==expected[2],"observation count")
  require(len({r[0] for r in records})==len(records)==len({r[2] for r in records}),"duplicate id/input")
  return dict(round=round_id,archive_sha=digest,manifest_sha=sha(mb),manifest=mb.decode(),summary=sb.decode(),summary_sha=sha(sb),lock=lock,stage=expected[1],files=sorted((round_id,n,h) for n,h in m.items()),lines=lines,records=records,pairs=pairs)
DDL="""
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rounds(id TEXT PRIMARY KEY,archive_sha TEXT NOT NULL UNIQUE,manifest_sha TEXT NOT NULL,manifest TEXT NOT NULL,summary_sha TEXT NOT NULL,summary TEXT NOT NULL,prereg_sha TEXT NOT NULL,stage TEXT NOT NULL,reserve_opened INTEGER NOT NULL CHECK(reserve_opened=0),dev_opened INTEGER NOT NULL CHECK(dev_opened=0),eligible_training INTEGER NOT NULL CHECK(eligible_training=0));
CREATE TABLE IF NOT EXISTS files(round TEXT NOT NULL REFERENCES rounds(id),member TEXT NOT NULL,sha256 TEXT NOT NULL,PRIMARY KEY(round,member));
CREATE TABLE IF NOT EXISTS source_lines(id TEXT PRIMARY KEY,round TEXT NOT NULL,member TEXT NOT NULL,line_no INTEGER NOT NULL,digest TEXT NOT NULL,original TEXT NOT NULL,FOREIGN KEY(round,member) REFERENCES files(round,member),UNIQUE(round,member,line_no));
CREATE TABLE IF NOT EXISTS observations(id TEXT PRIMARY KEY,round TEXT NOT NULL REFERENCES rounds(id),input_sha TEXT NOT NULL UNIQUE,line_id TEXT NOT NULL REFERENCES source_lines(id),role TEXT NOT NULL,pair_id TEXT,partition TEXT NOT NULL CHECK(partition IN ('fit','calibration')),source_partition TEXT,truth_symmetric INTEGER NOT NULL CHECK(truth_symmetric IN (0,1)),reason TEXT NOT NULL,family TEXT NOT NULL,noise TEXT NOT NULL,rho TEXT NOT NULL,mrc_calls INTEGER NOT NULL,mrcf_calls INTEGER NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL,eligible_training INTEGER NOT NULL DEFAULT 0 CHECK(eligible_training=0));
CREATE TABLE IF NOT EXISTS pairs(id TEXT PRIMARY KEY,line_id TEXT NOT NULL REFERENCES source_lines(id),null_id TEXT NOT NULL UNIQUE REFERENCES observations(id),alt_id TEXT NOT NULL UNIQUE REFERENCES observations(id),CHECK(null_id<>alt_id));
CREATE TABLE IF NOT EXISTS graph_nodes(id TEXT PRIMARY KEY,kind TEXT NOT NULL,label TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS graph_edges(origin TEXT NOT NULL REFERENCES graph_nodes(id),target TEXT NOT NULL REFERENCES graph_nodes(id),kind TEXT NOT NULL,PRIMARY KEY(origin,target,kind));
CREATE INDEX IF NOT EXISTS obs_round_partition ON observations(round,partition);
"""
def connect_new(dbpath):
 p=pathlib.Path(dbpath);require(p.name=="technical-r14-r16.sqlite3" and p.parent.is_dir() and not p.is_symlink(),"candidate DB path")
 existed=p.exists()
 c=sqlite3.connect(p,timeout=4,isolation_level=None)
 c.execute("PRAGMA foreign_keys=ON")
 try:
  if existed:
   z=c.execute("SELECT value FROM meta WHERE key='schema'").fetchone();require(z==(SCHEMA,),"unrelated database")
  else:
   c.executescript(DDL);c.execute("INSERT INTO meta VALUES('schema',?)",(SCHEMA,));c.execute("INSERT INTO meta VALUES('scope','synthetic-negative-technical-only')")
  return c
 except:c.close();raise
def strict_row(c,table,cols,row,key_count):
 # Existing row must be exactly same; no ignore on inconsistent rows.
 clause=" AND ".join(k+"=?" for k in cols[:key_count])
 old=c.execute(f"SELECT {','.join(cols)} FROM {table} WHERE {clause}",row[:key_count]).fetchone()
 if old is not None:
  require(old==tuple(row),"row conflict "+table)
  return False
 c.execute(f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?' for _ in row)})",row);return True
def import_bundles(dbpath,archives,inject_failure=None):
 bundles=[load_archive(a) for a in archives];require({b["round"] for b in bundles}==set(PINS) and len(bundles)==3,"expected exactly three authorized packages")
 c=connect_new(dbpath);added=0
 try:
  c.execute("BEGIN IMMEDIATE")
  node=lambda i,k,l:strict_row(c,"graph_nodes",["id","kind","label"],(i,k,l),1)
  edge=lambda u,v,k:strict_row(c,"graph_edges",["origin","target","kind"],(u,v,k),3)
  for i in ("MRC","MRCF"):node("engine:"+i,"engine",i)
  node("policy:no-training","policy","rejected; never train or predict")
  for b in bundles:
   rd=b["round"];rnode="round:"+rd
   strict_row(c,"rounds",["id","archive_sha","manifest_sha","manifest","summary_sha","summary","prereg_sha","stage","reserve_opened","dev_opened","eligible_training"],(rd,b["archive_sha"],b["manifest_sha"],b["manifest"],b["summary_sha"],b["summary"],b["lock"],b["stage"],0,0,0),1)
   node(rnode,"round",rd);edge(rnode,"policy:no-training","gated_by")
   for row in b["files"]:strict_row(c,"files",["round","member","sha256"],row,2)
   for row in b["lines"]:strict_row(c,"source_lines",["id","round","member","line_no","digest","original"],row,1)
   for row in b["records"]:
    id,version,h,lineid,role,pair,partition,source_part,truth,reason,family,noise,rho,mrc,mrcf,digest,payload=row
    added+=strict_row(c,"observations",["id","round","input_sha","line_id","role","pair_id","partition","source_partition","truth_symmetric","reason","family","noise","rho","mrc_calls","mrcf_calls","digest","payload","eligible_training"],row+(0,),1)
    i="observation:"+id;node(i,"observation",id);edge(i,rnode,"part_of")
    for kind,label in (("partition",partition),("truth","symmetric" if truth else "asymmetric"),("reason",reason),("family",family),("noise",noise),("rho",rho)):
     k=kind+":"+label;node(k,kind,label);edge(i,k,"observed_"+kind)
    if mrc:edge(i,"engine:MRC","native_call_receipt")
    if mrcf:edge(i,"engine:MRCF","native_call_receipt")
    if inject_failure is not None and added==inject_failure:raise RuntimeError("deliberate interrupted candidate import")
   for p,lin,nul,alt in b["pairs"]:
    strict_row(c,"pairs",["id","line_id","null_id","alt_id"],(p,lin,nul,alt),1)
    i="pair:"+p;node(i,"paired_design",p);edge("observation:"+nul,i,"null");edge("observation:"+alt,i,"alt")
  require(c.execute("PRAGMA foreign_key_check").fetchall()==[],"FK violation")
  require(c.execute("SELECT count(*) FROM observations").fetchone()==(15200,),"incomplete evidence")
  c.execute("COMMIT")
  return {"added":added,"duplicates":15200-added}
 except:
  c.execute("ROLLBACK");raise
 finally:c.close()
def read_summary(path):
 p=pathlib.Path(path);require(p.name=="technical-r14-r16.sqlite3" and p.is_file() and not p.is_symlink(),"no authorized evidence DB")
 with contextlib.closing(sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True,timeout=2)) as c:
  require(c.execute("SELECT value FROM meta WHERE key='schema'").fetchone()==(SCHEMA,),"unknown technical namespace")
  require(c.execute("PRAGMA quick_check").fetchone()==("ok",),"corrupt ledger")
  roundrows=c.execute("SELECT id,stage,archive_sha,manifest_sha,prereg_sha,reserve_opened,dev_opened,eligible_training FROM rounds ORDER BY id").fetchall()
  require(len(roundrows)==3 and all(PINS[x[0]][0]==x[2] and x[5:]==(0,0,0) for x in roundrows),"unexpected gate or source")
  parts=[dict(round=x[0],partition=x[1],count=x[2]) for x in c.execute("SELECT round,partition,count(*) FROM observations GROUP BY round,partition ORDER BY round,partition")]
  total=sum(x["count"] for x in parts);require(total==15200,"record count")
  require(c.execute("SELECT count(*) FROM observations WHERE eligible_training<>0").fetchone()==(0,),"ineligible training")
  return {"schema":SCHEMA,"mode":"read_only","storage_namespace":"synthetic-negative-technical-only","observations":total,"distinct_ids":c.execute("SELECT count(DISTINCT id) FROM observations").fetchone()[0],"distinct_inputs":c.execute("SELECT count(DISTINCT input_sha) FROM observations").fetchone()[0],"source_lines":c.execute("SELECT count(*) FROM source_lines").fetchone()[0],"paired_designs":c.execute("SELECT count(*) FROM pairs").fetchone()[0],"partitions":parts,"reasons":dict(c.execute("SELECT reason,count(*) FROM observations GROUP BY reason")),"truth":dict((str(k),v) for k,v in c.execute("SELECT truth_symmetric,count(*) FROM observations GROUP BY truth_symmetric")),"graph":{"nodes":c.execute("SELECT count(*) FROM graph_nodes").fetchone()[0],"edges":c.execute("SELECT count(*) FROM graph_edges").fetchone()[0],"node_types":dict(c.execute("SELECT kind,count(*) FROM graph_nodes GROUP BY kind")),"edge_types":dict(c.execute("SELECT kind,count(*) FROM graph_edges GROUP BY kind"))},"rounds":[dict(zip(["round","stage","archive_sha","manifest_sha","prereg_sha","reserve_opened","dev_opened","eligible_training"],x)) for x in roundrows],"training":False,"weights_changed":False,"recomputed":False,"operational_promotion":False,"mega_predictions":False}
def verify_payloads(path,archives):
 bundles=[load_archive(a) for a in archives]
 with contextlib.closing(sqlite3.connect(pathlib.Path(path).resolve().as_uri()+"?mode=ro",uri=True)) as c:
  for b in bundles:
   for l in b["lines"]:
    r=c.execute("SELECT digest,original FROM source_lines WHERE id=?",(l[0],)).fetchone();require(r==(l[4],l[5]) and sha(r[1].encode())==r[0],"line conflict")
   for q in b["records"]:
    r=c.execute("SELECT digest,payload,input_sha,partition,source_partition FROM observations WHERE id=?",(q[0],)).fetchone();require(r==(q[15],q[16],q[2],q[6],q[7]) and sha(r[1].encode())==r[0],"payload conflict")
  require(c.execute("PRAGMA foreign_key_check").fetchall()==[],"graph/DB FK")
 return True
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--db",required=True);ap.add_argument("--archive",action="append",default=[]);ap.add_argument("--apply",action="store_true");a=ap.parse_args()
 if a.apply:
  print(json.dumps(import_bundles(a.db,a.archive),indent=2));verify_payloads(a.db,a.archive)
 print(json.dumps(read_summary(a.db),indent=2))

def configured_summary():
 # Trusted operator config only, not accepted from HTTP, request body or UI.
 path=os.environ.get("MRCMRCF_TECHNICAL_DB")
 pin=os.environ.get("MRCMRCF_TECHNICAL_SHA")
 require(path and issha(pin),"technical ledger not configured")
 p=pathlib.Path(path);require(p.is_absolute() and p.is_file() and p.name=="technical-r14-r16.sqlite3" and not p.is_symlink() and p.stat().st_size<=100_000_000,"technical ledger unavailable")
 require(sha(p.read_bytes())==pin,"technical ledger integrity")
 return read_summary(p)
