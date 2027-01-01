"""Read-only metadata of explicitly configured campaign checkpoints. No calculations/control."""
import ast,hashlib,json,math,os,re,stat,struct,threading,time
from pathlib import Path
SCHEMA="campanha-observada/1"
MAX_CONFIG=65536
def regular(p, directory=False):
    for a in (p,*p.parents):
        s=a.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&0x400:
            raise ValueError("link/reparse point refused")
    if directory and not stat.S_ISDIR(s0(p).st_mode):raise ValueError("directory required")
    if not directory and not stat.S_ISREG(s0(p).st_mode):raise ValueError("regular file required")
def s0(p):return p.stat()
def safe_read(p,n):
    regular(p); before=p.stat()
    if not 0<before.st_size<=n:raise ValueError("size limit")
    with p.open("rb") as f: data=f.read(n+1)
    after=p.stat()
    if (before.st_size,before.st_mtime_ns,before.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino) or len(data)!=before.st_size:raise ValueError("changed during read")
    return data
def canonical(d):return json.dumps(d,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()
def strict(pairs):
    d=dict(pairs)
    if len(pairs)!=len(d):raise ValueError("duplicate field")
    return d
def validate(d):
    if type(d)!=dict or set(d)!={"schema","campaigns"} or d["schema"]!=SCHEMA or type(d["campaigns"])!=list or not 1<=len(d["campaigns"])<=4:raise ValueError("descriptor")
    ids=set(); paths=set()
    for c in d["campaigns"]:
        if type(c)!=dict or set(c)!={"id","directory","manifest_sha256","engines"} or not re.fullmatch("[A-Za-z0-9_-]{1,40}",c["id"]) or c["id"] in ids:raise ValueError("campaign identity")
        ids.add(c["id"]);p=Path(c["directory"])
        if not p.is_absolute() or ".." in p.parts or str(p) in paths or not re.fullmatch("[0-9a-f]{64}",c["manifest_sha256"]):raise ValueError("path or manifest")
        paths.add(str(p))
        if type(c["engines"])!=dict or not c["engines"] or set(c["engines"])-{"MRC","MRCF"}:raise ValueError("engine")
        for e in c["engines"].values():
            if type(e)!=dict or set(e)!={"lots","evaluations_per_lot","shape","descr","file_size"}:raise ValueError("engine fields")
            if type(e["lots"])!=int or not 1<=e["lots"]<=100000 or type(e["evaluations_per_lot"])!=int or not 1<=e["evaluations_per_lot"]<=1000000:raise ValueError("counts")
            if type(e["shape"])!=list or not 1<=len(e["shape"])<=4 or any(type(n)!=int or not 1<=n<=1000000 for n in e["shape"]):raise ValueError("shape")
            if not re.fullmatch(r"[<|>][ui][1248]",e["descr"]):raise ValueError("primitive integer dtype")
            payload=math.prod(e["shape"])*int(e["descr"][-1])
            if type(e["file_size"])!=int or not payload+10<=e["file_size"]<=payload+65536 or e["file_size"]>64*1024*1024:raise ValueError("size")
    return d
def npy_header(f,e):
    magic=f.read(8)
    if magic[:6]!=b"\x93NUMPY" or magic[6:] not in (b"\x01\x00",b"\x02\x00",b"\x03\x00"):raise ValueError("NPY version")
    n=2 if magic[6]==1 else 4
    raw=f.read(n)
    if len(raw)!=n:raise ValueError("cut header")
    length=int.from_bytes(raw,"little")
    if not 0<length<=65536:raise ValueError("header length")
    header=f.read(length)
    if len(header)!=length or not header.endswith(b"\n"):raise ValueError("incomplete header")
    h=ast.literal_eval(header.decode("utf-8" if magic[6]==3 else "latin-1"))
    if type(h)!=dict or set(h)!={"descr","shape","fortran_order"} or h["descr"]!=e["descr"] or type(h["shape"])!=tuple or any(type(i)!=int for i in h["shape"]) or list(h["shape"])!=e["shape"] or h["fortran_order"] is not False:raise ValueError("header contract")
    if f.tell()+math.prod(e["shape"])*int(e["descr"][-1])!=e["file_size"]:raise ValueError("NPY size")
    return hashlib.sha256(magic+raw+header).hexdigest()
def inspect_file(p,e,cache):
    # Parent directory validated once by caller. Reject symlinks/reparse entries.
    before=p.lstat()
    if not stat.S_ISREG(before.st_mode) or getattr(before,"st_file_attributes",0)&0x400:raise ValueError("non-regular checkpoint")
    ident=(before.st_size,before.st_mtime_ns,before.st_ctime_ns,before.st_ino)
    key=(str(p),hashlib.sha256(canonical(e)).hexdigest())
    saved=cache.get(key)
    if saved and saved[0]==ident:return before.st_mtime_ns,saved[1]
    if before.st_size!=e["file_size"]:raise ValueError("file size")
    with p.open("rb") as f:
        inside=os.fstat(f.fileno())
        if (inside.st_size,inside.st_mtime_ns,inside.st_ino)!=(before.st_size,before.st_mtime_ns,before.st_ino):raise ValueError("file replaced")
        sha=npy_header(f,e)
    after=p.stat()
    if (after.st_size,after.st_mtime_ns,after.st_ino)!=(before.st_size,before.st_mtime_ns,before.st_ino):raise ValueError("file changed")
    cache[key]=(ident,sha)
    return before.st_mtime_ns,sha
class Observer:
    """Explicit local descriptor. Cached read-only scan shared across both native views."""
    def __init__(self,descriptor,ttl=30,clock=time.time):
        self.descriptor=Path(descriptor) if descriptor else None
        self.clock=clock;self.ttl=ttl;self.lock=threading.Lock();self.cached=None;self.last=None;self.prev={};self.headers={};self.alerts=set()
    def status(self,which):
        if which not in ("MRC","MRCF"):raise ValueError("unknown engine")
        with self.lock:
            now=self.clock()
            if self.cached is None or self.last is None or now-self.last>=self.ttl or now<self.last:
                self.cached=self.scan(now);self.last=now
            rows=[r.copy() for r in self.cached["rows"] if r["engine"]==which]
            return {"schema":SCHEMA,"configured":self.cached["configured"],"status":self.cached["status"],"observed_at":self.last,"rows":rows,
                    "control_available":False,"training_claim":False,"note":"Metadados e cabeçalho; não prova processo vivo, resultado, ganho, nem validação final."}
    def scan(self,now):
        if self.descriptor is None:return {"configured":False,"status":"not_configured","rows":[]}
        try:
            if not self.descriptor.is_absolute():raise ValueError("absolute config")
            raw=safe_read(self.descriptor,MAX_CONFIG);d=validate(json.loads(raw,object_pairs_hook=strict))
        except (OSError,ValueError,TypeError,RecursionError):return {"configured":False,"status":"descriptor_invalid","rows":[]}
        rows=[];config_sha=hashlib.sha256(raw).hexdigest()
        for c in d["campaigns"]:
            p=Path(c["directory"])
            try:
                regular(p,True);sha=hashlib.sha256(safe_read(p/"fontes.csv",MAX_CONFIG)).hexdigest()
                if sha!=c["manifest_sha256"]:raise ValueError("manifest digest changed")
                pause=p/"PAUSA"
                paused=False
                if pause.exists() or pause.is_symlink():regular(pause);paused=True
                manifest_ok=True
            except (OSError,ValueError):manifest_ok=False;paused=False
            for engine,e in c["engines"].items():
                key=(config_sha,c["id"],engine);row={"id":c["id"],"engine":engine,"total_lots":e["lots"],"total_evaluations":e["lots"]*e["evaluations_per_lot"],"manifest_sha_valid":manifest_ok,"accepted_lots":None,"accepted_evaluations":None,"rejected_files":None,"checkpoint_latest":None,"status":"manifest_or_path_hold","pause_requested":paused,"fingerprint":None,"progress_observed":False}
                if not manifest_ok: self.prev.pop(key,None);rows.append(row);continue
                try:
                    root=p/engine;regular(root,True)
                    accepted={};bad=0
                    entries=list(root.iterdir())
                    if len(entries)>e["lots"]+1000:raise ValueError("directory limit")
                    for f in entries:
                        if not f.name.endswith(".npy"):continue
                        m=re.fullmatch(r"(\d{4,6})\.npy",f.name)
                        if not m:bad+=1;continue
                        i=int(m[1])
                        if not 0<=i<e["lots"] or f.name!=f"{i:04d}.npy" or i in accepted:bad+=1;continue
                        try:accepted[i]=inspect_file(f,e,self.headers)
                        except (OSError,ValueError,TypeError,RecursionError,SyntaxError):bad+=1
                    count=len(accepted);latest=max((x[0]/1e9 for x in accepted.values()),default=None)
                    fingerprint=hashlib.sha256(canonical(sorted((i,t,h) for i,(t,h) in accepted.items()))).hexdigest()
                    prev=self.prev.get(key); advanced=prev is not None and count>prev[0]
                    regressed=prev is not None and (count<prev[0] or any(i not in accepted or accepted[i]!=t for i,t in prev[2].items()))
                    if regressed:self.alerts.add(key)
                    self.prev[key]=(count,fingerprint,accepted.copy())
                    status=("checkpoint_conflict" if bad or key in self.alerts else "checkpoints_complete" if count==e["lots"] else "pause_requested" if paused else "progress_observed" if advanced else "recent_checkpoint" if latest is not None and -5<=now-latest<=120 else "no_recent_progress" if count else "awaiting_checkpoint")
                    row.update(accepted_lots=count,accepted_evaluations=count*e["evaluations_per_lot"],rejected_files=bad,checkpoint_latest=latest,status=status,fingerprint=fingerprint,progress_observed=advanced and not bad and key not in self.alerts)
                except (OSError,ValueError):row["status"]="directory_hold"
                rows.append(row)
        current={(config_sha,c["id"],e) for c in d["campaigns"] for e in c["engines"]}
        self.prev={k:v for k,v in self.prev.items() if k in current}
        self.alerts.intersection_update(current)
        if len(self.headers)>100000:self.headers.clear()
        return {"configured":True,"status":"observed","rows":rows}
