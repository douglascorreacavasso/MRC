"""Projetos locais e fontes imutáveis. Nunca executa código importado."""
import contextlib
import csv
import hashlib
import io
import json
import math
import re
import sqlite3
import time
import uuid
import zipfile
from collections import Counter
from pathlib import Path

TYPES={"valores","textos","imagens","codigo"}
EXT={"csv","tsv","txt","json","xlsx","xlsm","png","jpg","jpeg","bmp","webp","py","js","ts","tsx","jsx","sql","java","cs","cpp","c","h","html","css","md","xml","yaml","yml","go","rs","php","rb","log"}
MAX_FILE=64*1024**2
MAX_ROWS=20000
MAX_COLS=100
MAX_SOURCES=100
CODE={"py","js","ts","tsx","jsx","sql","java","cs","cpp","c","h","html","css","go","rs","php","rb"}

def connect(e):
    e.HOME.mkdir(parents=True,exist_ok=True)
    db=e.connect(e.HOME/"projetos.sqlite")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,name TEXT,types TEXT,objective TEXT,created REAL)")
    db.execute("CREATE TABLE IF NOT EXISTS sources(project TEXT,digest TEXT,name TEXT,ext TEXT,size INTEGER,PRIMARY KEY(project,digest,ext))")
    return db

def list_projects(e):
    with contextlib.closing(connect(e)) as db:
        rows=db.execute("SELECT * FROM projects ORDER BY created").fetchall()
    return [{"id":"mega","name":"Mega — pesquisa de valores","types":["valores"],"objective":"Histórico de pesquisa numérica existente","historico":True}]+[{"id":r["id"],"name":r["name"],"types":json.loads(r["types"]),"objective":r["objective"]} for r in rows]

def create(e,obj):
    name=obj.get("name"); types=obj.get("types"); objective=obj.get("objective","")
    if not isinstance(name,str) or not 1<=len(name.strip())<=120: raise ValueError("Nome obrigatório, até 120 caracteres")
    if not isinstance(types,list) or not types or any(not isinstance(t,str) or t not in TYPES for t in types): raise ValueError("Selecione tipos de dados válidos")
    if not isinstance(objective,str) or len(objective)>2000: raise ValueError("Objetivo inválido")
    pid=uuid.uuid4().hex
    with contextlib.closing(connect(e)) as db,db:
        db.execute("INSERT INTO projects VALUES (?,?,?,?,?)",(pid,name.strip(),json.dumps(sorted(set(types))),objective.strip(),time.time()))
    return pid

def require(e,pid):
    if not isinstance(pid,str) or not re.fullmatch(r"[a-f0-9]{32}|mega",pid): raise ValueError("Projeto inválido")
    for x in list_projects(e):
        if x["id"]==pid: return x
    raise ValueError("Projeto inexistente")

def sources(e,pid):
    require(e,pid)
    with contextlib.closing(connect(e)) as db:
        return [dict(r) for r in db.execute("SELECT digest,name,ext,size FROM sources WHERE project=? ORDER BY rowid",(pid,))]

def add_source(e,pid,name,path):
    require(e,pid)
    if not isinstance(name,str) or not 1<=len(name)<=240 or "/" in name or "\\" in name: raise ValueError("Nome de arquivo inválido")
    ext=name.rsplit(".",1)[-1].lower()
    if ext not in EXT: raise ValueError("Formato ainda não suportado")
    size=path.stat().st_size
    if not 0<size<=MAX_FILE: raise ValueError("Fonte vazia ou acima de 64 MiB")
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    folder=e.HOME/"fontes"/pid
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(digest+"."+ext)
    with contextlib.closing(connect(e)) as db,db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM sources WHERE project=? AND digest=? AND ext=?",(pid,digest,ext)).fetchone(): return digest
        if db.execute("SELECT COUNT(*) FROM sources WHERE project=?",(pid,)).fetchone()[0]>=MAX_SOURCES: raise ValueError("Limite de 100 fontes por projeto")
        if not dest.exists(): path.replace(dest)
        elif hashlib.sha256(dest.read_bytes()).hexdigest()!=digest: raise ValueError("Fonte local corrompida")
        db.execute("INSERT INTO sources VALUES (?,?,?,?,?)",(pid,digest,name,ext,size))
    return digest

def prepare(e,pid):
    project=require(e,pid)
    items=sources(e,pid)
    if not items: raise ValueError("Adicione arquivos de dados primeiro")
    tasks=[{"operacao":"analise_fonte","projeto":pid,"digest":x["digest"],"ext":x["ext"],"tipos":project["types"]} for x in items]
    return e.submit(pid,{"versao":1,"recursos":"cpu","calculos":tasks})

def validate(t):
    if set(t)-{"operacao","nome","projeto","digest","ext","tipos"}: raise ValueError("Campos de fonte inválidos")
    if not isinstance(t.get("projeto"),str) or not re.fullmatch(r"[a-f0-9]{32}|mega",t["projeto"]): raise ValueError("Projeto inválido")
    if not isinstance(t.get("digest"),str) or not re.fullmatch(r"[a-f0-9]{64}",t["digest"]): raise ValueError("Hash inválido")
    if t.get("ext") not in EXT or not isinstance(t.get("tipos"),list) or not t["tipos"] or any(not isinstance(v,str) or v not in TYPES for v in t["tipos"]): raise ValueError("Tipo de fonte inválido")
    return t

def numeric(rows):
    import numpy as np
    from scipy.stats import pearsonr
    it=iter(rows); header=next(it,None)
    if header is None: return {"estado":"sem linhas"}
    names=[str(v)[:120] for v in list(header)[:MAX_COLS]]
    data=[]
    for row in it:
        if len(data)>=MAX_ROWS: break
        vals=[]
        for i in range(len(names)):
            v=row[i] if i<len(row) else None
            try: f=float(str(v).replace(",",".")) if v is not None and not isinstance(v,bool) else math.nan
            except (ValueError,TypeError): f=math.nan
            vals.append(f if math.isfinite(f) else math.nan)
        data.append(vals)
    if not data: return {"estado":"sem dados após cabeçalho"}
    X=np.asarray(data); good=[]
    for j in range(len(names)):
        col=X[:,j]; ok=np.isfinite(col)
        if ok.sum()>=10 and np.std(col[ok])>0:
            good.append(j)
    pairs=[]
    for k,i in enumerate(good):
        for j in good[k+1:]:
            ok=np.isfinite(X[:,i])&np.isfinite(X[:,j])
            if ok.sum()<10: continue
            a,b=X[ok,i],X[ok,j]
            if np.std(a)==0 or np.std(b)==0: continue
            r,p=pearsonr(a,b)
            if math.isfinite(r) and math.isfinite(p): pairs.append({"a":names[i],"b":names[j],"r":float(r),"p":float(p),"n":int(ok.sum())})
    total=len(pairs)
    pairs.sort(key=lambda q:q["p"])
    for q in pairs: q["p_bonferroni"]=min(1,q["p"]*total)
    return {"linhas":len(data),"colunas_analisadas":len(good),"pares_testados":total,"correlacoes":pairs[:30],"limite_linhas":MAX_ROWS,"limite_colunas":MAX_COLS,"status":"exploratório; correlação não prova causalidade; p pressupõe observações independentes"}

def analyze(e,t):
    validate(t); pid=t["projeto"]
    project=require(e,pid)
    if set(t["tipos"])!=set(project["types"]): raise ValueError("Tipos não correspondem ao projeto")
    ext=t["ext"]; digest=t["digest"]
    records=[x for x in sources(e,pid) if x["digest"]==digest and x["ext"]==ext]
    if not records: raise ValueError("Fonte não pertence ao projeto")
    path=e.HOME/"fontes"/pid/(digest+"."+ext)
    raw=path.read_bytes()
    if len(raw)>MAX_FILE or hashlib.sha256(raw).hexdigest()!=digest: raise ValueError("Fonte alterada ou corrompida")
    out={"fonte":records[0]["name"],"sha256":digest,"resultados":{},"estado":"exploratorio"}
    kinds=t["tipos"]; result=out["resultados"]
    if "imagens" in kinds and ext in {"png","jpg","jpeg","bmp","webp"}:
        from PIL import Image
        import numpy as np
        with Image.open(io.BytesIO(raw)) as im:
            if im.width*im.height>30_000_000: raise ValueError("Imagem acima de 30 milhões de pixels")
            im.thumbnail((512,512)); a=np.asarray(im.convert("L"),dtype=float)
        def sim(b): return float(1-np.abs(a-b).mean()/255)
        result["imagem"]={"dimensao_amostra":list(a.shape),"simetria_horizontal":sim(np.fliplr(a)),"simetria_vertical":sim(np.flipud(a)),"contraste":float(a.std()),"status":"descritores exploratórios, não confirmação de padrão"}
    elif ext in {"xlsx","xlsm"}:
        if "valores" in kinds:
            import openpyxl
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if sum(x.file_size for x in z.infolist())>256*1024**2: raise ValueError("Planilha excede limite descompactado")
            wb=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
            try: result["planilhas"]={ws.title:numeric(ws.iter_rows(max_col=MAX_COLS,max_row=MAX_ROWS+1,values_only=True)) for ws in wb.worksheets[:10]}
            finally: wb.close()
    elif ext not in {"png","jpg","jpeg","bmp","webp"}:
        txt=raw.decode("utf-8-sig",errors="replace")
        if "valores" in kinds:
            if ext=="json":
                obj=json.loads(txt)
                if isinstance(obj,list) and obj and isinstance(obj[0],dict):
                    keys=list(obj[0])[:MAX_COLS]
                    result["valores"]=numeric([keys]+[[v.get(k) for k in keys] for v in obj[:MAX_ROWS] if isinstance(v,dict)])
                elif isinstance(obj,list) and all(isinstance(v,(int,float)) and not isinstance(v,bool) for v in obj[:MAX_ROWS]):
                    result["valores"]=numeric([["valor"]]+[[v] for v in obj[:MAX_ROWS]])
                else: result["valores"]={"estado":"JSON não tabular; use lista de objetos ou números"}
            else:
                sample=txt[:8192]
                try: delim=csv.Sniffer().sniff(sample,delimiters=",;\t").delimiter
                except csv.Error: delim=";"
                result["valores"]=numeric(csv.reader(io.StringIO(txt),delimiter=delim))
        if "textos" in kinds or ("codigo" in kinds and ext in CODE):
            words=Counter(w.casefold() for w in re.findall(r"\b[\w]{2,}\b",txt))
            lines=txt.splitlines()
            repeated=Counter(x.strip() for x in lines if len(x.strip())>=12)
            result["texto"]={"linhas":len(lines),"termos_frequentes":words.most_common(30),"linhas_repetidas":[[x[:200],n] for x,n in repeated.most_common(30) if n>1]}
        if "codigo" in kinds and ext=="py":
            import ast
            try: ast.parse(txt); result["sintaxe_python"]={"estado":"sem erro sintático encontrado"}
            except SyntaxError as exc: result["sintaxe_python"]={"estado":"erro sintático","linha":exc.lineno,"mensagem":exc.msg}
    if not result: out["estado"]="tipo_nao_analisado"
    return out

def evidence(e,pid):
    require(e,pid)
    jobs=e.jobs(pid); nodes=[{"id":pid,"tipo":"projeto","nome":require(e,pid)["name"]}]; edges=[]
    for j in jobs[:100]:
        jid=j["id"]
        nodes.append({"id":jid,"tipo":"experimento","nome":j["state"],"concluidos":j["finished"],"total":j["total"]})
        edges.append({"de":pid,"para":jid,"tipo":"contém"})
        with contextlib.closing(e.connect(e.job_path(jid)/"job.sqlite")) as db:
            for row in db.execute("SELECT id,spec,result FROM tasks WHERE result IS NOT NULL ORDER BY id LIMIT 5"):
                spec=json.loads(row["spec"]); rid=jid+":"+str(row["id"])
                nodes.append({"id":rid,"tipo":"evidencia","nome":spec["operacao"],"resultado":json.loads(row["result"])})
                edges.append({"de":jid,"para":rid,"tipo":"produziu"})
    return {"nos":nodes,"arestas":edges,"limites":"até 100 filas e 5 evidências por fila; catálogo Mega legado permanece no histórico","modelo":"grafo local de proveniência; não é rede neural Nerael"}
