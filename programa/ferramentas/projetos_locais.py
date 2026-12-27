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

try:
    from . import midia_local as midia
except ImportError:
    import midia_local as midia
try:
    from . import pares_multimodais as pares
except ImportError:
    import pares_multimodais as pares

TYPES={"valores","textos","imagens","codigo","audios","videos"}
EXT={"csv","tsv","txt","json","xlsx","xlsm","png","jpg","jpeg","bmp","webp","py","js","ts","tsx","jsx","sql","java","cs","cpp","c","h","html","css","md","xml","yaml","yml","go","rs","php","rb","log"}
EXT |= midia.AUDIO | midia.VIDEO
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

def ordinary_sources(e,pid):
    # Documentary external audit sources are never input to generic numeric/text/media processing.
    from auditoria_externa import PREFIX
    return [x for x in sources(e,pid) if not x["name"].startswith(PREFIX)]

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
    items=ordinary_sources(e,pid)
    if not items: raise ValueError("Adicione fontes de cálculo; auditorias externas são consulta documental, não entrada de treinamento.")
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
    records=[x for x in ordinary_sources(e,pid) if x["digest"]==digest and x["ext"]==ext]
    if not records: raise ValueError("Fonte não pertence ao projeto")
    path=e.HOME/"fontes"/pid/(digest+"."+ext)
    raw=path.read_bytes()
    if len(raw)>MAX_FILE or hashlib.sha256(raw).hexdigest()!=digest: raise ValueError("Fonte alterada ou corrompida")
    out={"fonte":records[0]["name"],"sha256":digest,"resultados":{},"estado":"exploratorio"}
    kinds=t["tipos"]; result=out["resultados"]
    if ext in midia.AUDIO:
        if "audios" in kinds:result["audio"]=midia.audio(raw)
    elif ext in midia.VIDEO:
        if "videos" in kinds:result["video"]=midia.video(path)
    elif "imagens" in kinds and ext in {"png","jpg","jpeg","bmp","webp"}:
        from PIL import Image
        import numpy as np
        with Image.open(io.BytesIO(raw)) as im:
            if im.width*im.height>30_000_000: raise ValueError("Imagem acima de 30 milhões de pixels")
            big=im.convert("RGB"); big.thumbnail((1024,1024)); rgb=np.asarray(big,dtype=np.uint8)
            im.thumbnail((512,512)); a=np.asarray(im.convert("L"),dtype=float)
        def sim(b): return float(1-np.abs(a-b).mean()/255)
        result["imagem"]={"dimensao_amostra":list(a.shape),"simetria_horizontal":sim(np.fliplr(a)),"simetria_vertical":sim(np.flipud(a)),"contraste":float(a.std()),"status":"descritores exploratórios, não confirmação de padrão"}
        # 0.1.15: curvatura, retas, curva->reta, distorção focal, sombreamento, sombras, perspectiva, espectro
        try:
            try:
                from . import geometria_imagem as geo
            except ImportError:
                import geometria_imagem as geo
            g=geo.analisar(rgb);result["imagem"]["geometria_optica"]=g;d=g["descritores"]
            for nome,chave in (("curvatura_media","curvatura.s2.media"),("fracao_bordas_retas","curvatura.s2.fracao_reta_k<0.05"),
                               ("k1_distorcao","distorcao.k1_estimado"),("fracao_iluminacao","sombreamento.escala16.fracao_iluminacao"),
                               ("fracao_sombra","sombra.lim0.65.fracao_sombra"),("retidao_contornos","contornos.retidao_corda_arco.q50")):
                if isinstance(d.get(chave),(int,float)):result["imagem"][nome]=float(d[chave])
        except Exception as exc:
            result["imagem"]["geometria_optica"]={"erro":str(exc)[:300]}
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
            result["texto"]={"linhas":len(lines),"termos_distintos":len(words),"termos_total":sum(words.values()),"termos_frequentes":words.most_common(30),"linhas_repetidas":[[x[:200],n] for x,n in repeated.most_common(30) if n>1]}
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
            if j.get("kind")=="periodos_astrais" and j["finished"]:
                try:
                    from . import periodos_mega as periodos
                except ImportError:
                    import periodos_mega as periodos
                for row in db.execute("SELECT id,resultado FROM period_results WHERE id IN (SELECT id FROM seis_cases LIMIT 5) ORDER BY id"):
                    rid=jid+":"+str(row["id"])
                    nodes.append({"id":rid,"tipo":"evidencia","nome":"Fechamento retrospectivo de seis","resultado":{"calculo":periodos.recipe(row["id"]),"resultado":json.loads(row["resultado"])}})
                    edges.append({"de":jid,"para":rid,"tipo":"registrou caso de seis"})
            for row in db.execute("SELECT id,spec,result FROM tasks WHERE result IS NOT NULL ORDER BY id LIMIT 5"):
                spec=json.loads(row["spec"]); rid=jid+":"+str(row["id"])
                nodes.append({"id":rid,"tipo":"evidencia","nome":spec["operacao"],"resultado":json.loads(row["result"])})
                edges.append({"de":jid,"para":rid,"tipo":"produziu"})
    research=e.autoquest.report(e,pid)
    chosen=research["propostas"][:40]
    by_id={h["id"]:h for h in research["propostas"]}
    ids={h["id"] for h in chosen}
    for h in list(chosen):
        for key in h.get("contrapontos",[]):
            if key in by_id and key not in ids and len(chosen)<80:
                chosen.append(by_id[key]);ids.add(key)
    for h in chosen:
        hid="proposta:"+h["id"];nodes.append({"id":hid,"tipo":"hipotese_proposta","nome":h["hipotese"],"resultado":h});edges.append({"de":pid,"para":hid,"tipo":"propôs; não validada"})
    for rel in research["relacoes"]:
        if rel["de"] in ids and rel["para"] in ids:
            edges.append({"de":"proposta:"+rel["de"],"para":"proposta:"+rel["para"],"tipo":rel["tipo"]})
    learned=e.aprendizado.summary(e,pid)
    for m in learned["relacoes"]:
        method="metodo:"+m["method"]; metric="objetivo:"+m["metric"]
        if not any(n["id"]==method for n in nodes):
            nodes.append({"id":method,"tipo":"metodo","nome":m["method"]});edges.append({"de":pid,"para":method,"tipo":"aprendeu com"})
        if not any(n["id"]==metric for n in nodes): nodes.append({"id":metric,"tipo":"objetivo","nome":m["metric"]})
        edges.append({"de":method,"para":metric,"tipo":"medidas amostradas","n":m["n"],"positivas":m["positive"],"negativas":m["negative"]})
    return {"nos":nodes,"arestas":edges,"limites":"até 100 filas e 5 evidências por fila; relações amostradas de aprendizado; catálogo Mega legado permanece no histórico","modelo":"grafo local de proveniência e aprendizado incremental; não é rede neural Nerael"}

def prepare_cross(e,pid,key):
    pr=require(e,pid)
    if "valores" not in pr["types"]: raise ValueError("Projeto não selecionou valores")
    if not isinstance(key,str) or not 1<=len(key.strip())<=120: raise ValueError("Informe o nome exato da coluna chave em comum")
    files=[{"digest":s["digest"],"ext":s["ext"]} for s in ordinary_sources(e,pid) if s["ext"] in {"csv","tsv","txt","xlsx","xlsm","json"}]
    if len(files)<2: raise ValueError("Vincule pelo menos duas fontes tabulares")
    if len(files)>20: raise ValueError("Cruzamento limitado a 20 fontes por execução")
    return e.submit(pid,{"versao":1,"recursos":"cpu","calculos":[{"operacao":"cruzar_fontes","projeto":pid,"chave":key.strip(),"fontes":files}]})

def validate_cross(t):
    if set(t)-{"operacao","nome","projeto","chave","fontes"}: raise ValueError("Campos de cruzamento inválidos")
    if not isinstance(t.get("projeto"),str) or not re.fullmatch(r"[a-f0-9]{32}|mega",t["projeto"]): raise ValueError("Projeto inválido")
    if not isinstance(t.get("chave"),str) or not 1<=len(t["chave"].strip())<=120: raise ValueError("Coluna chave inválida")
    files=t.get("fontes")
    if not isinstance(files,list) or not 2<=len(files)<=20: raise ValueError("São necessárias 2 a 20 fontes")
    seen=set()
    for f in files:
        if not isinstance(f,dict) or set(f)!={"digest","ext"} or not isinstance(f["digest"],str) or not re.fullmatch(r"[a-f0-9]{64}",f["digest"]) or f["ext"] not in {"csv","tsv","txt","xlsx","xlsm","json"}: raise ValueError("Fonte de cruzamento inválida")
        k=(f["digest"],f["ext"])
        if k in seen: raise ValueError("Fonte repetida")
        seen.add(k)
    return t

def tabular_sources(raw,ext):
    if ext in {"xlsx","xlsm"}:
        import openpyxl
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist())>256*1024**2: raise ValueError("Planilha muito grande descompactada")
        wb=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
        try:
            for ws in wb.worksheets[:10]:
                yield ws.title,ws.iter_rows(max_col=MAX_COLS,max_row=MAX_ROWS+2,values_only=True)
        finally: wb.close()
    else:
        text=raw.decode("utf-8-sig",errors="strict")
        if ext=="json":
            obj=json.loads(text)
            if not isinstance(obj,list) or not obj or not all(isinstance(v,dict) for v in obj[:MAX_ROWS+1]):
                raise ValueError("JSON tabular precisa ser lista de objetos")
            keys=list(obj[0])[:MAX_COLS]
            import itertools
            yield "JSON",itertools.chain([keys],([r.get(k) for k in keys] for r in obj[:MAX_ROWS+1]))
        else:
            try: delim=csv.Sniffer().sniff(text[:8192],delimiters=",;\t").delimiter
            except csv.Error: delim="\t" if ext=="tsv" else ";"
            yield "Tabela",csv.reader(io.StringIO(text),delimiter=delim)

def keyed_table(rows,key):
    it=iter(rows); header=next(it,None)
    if header is None: raise ValueError("Sem cabeçalho")
    names=[str(x).strip() for x in list(header)[:MAX_COLS]]
    where=[i for i,x in enumerate(names) if x.casefold()==key.casefold()]
    if len(where)!=1: raise ValueError("Chave ausente ou ambígua")
    ki=where[0]; entries={}; duplicates=set(); missing=0; truncated=False
    for i,row in enumerate(it):
        if i>=MAX_ROWS: truncated=True;break
        if ki>=len(row) or row[ki] is None or not str(row[ki]).strip(): missing+=1;continue
        k=str(row[ki]).strip()
        if k in entries: duplicates.add(k);continue
        vals={}
        for j,n in enumerate(names):
            if j==ki or not n or names.count(n)>1 or j>=len(row) or isinstance(row[j],bool):continue
            try: v=float(str(row[j]).replace(",","."))
            except (TypeError,ValueError):continue
            if math.isfinite(v): vals[n]=v
        entries[k]=vals
    if duplicates: raise ValueError(f"Chaves duplicadas ({len(duplicates)}); agregue ou corrija antes de cruzar")
    if not entries: raise ValueError("Sem chaves válidas")
    return entries,{"chaves":len(entries),"sem_chave":missing,"truncado":truncated}

def cross(e,t):
    import numpy as np
    from scipy.stats import pearsonr
    validate_cross(t);pid=t["projeto"]
    if "valores" not in require(e,pid)["types"]: raise ValueError("Projeto não numérico")
    records={(s["digest"],s["ext"]):s for s in ordinary_sources(e,pid)}
    tables=[]; issues=[]; budget=2_000_000; cells=0
    for f in t["fontes"]:
        ident=(f["digest"],f["ext"]);rec=records.get(ident)
        if not rec: raise ValueError("Fonte fora do projeto")
        path=e.HOME/"fontes"/pid/(ident[0]+"."+ident[1])
        raw=path.read_bytes()
        if len(raw)>MAX_FILE or hashlib.sha256(raw).hexdigest()!=ident[0]: raise ValueError("Fonte corrompida")
        try:
            for sheet,rows in tabular_sources(raw,ident[1]):
                label=rec["name"]+" / "+sheet
                try:
                    data,meta=keyed_table(rows,t["chave"])
                    cells+=sum(len(v) for v in data.values())
                    if cells>budget: raise OverflowError("Cruzamento acima de 2 milhões de células numéricas; divida as fontes")
                    tables.append((ident,label,data,meta))
                except ValueError as exc:issues.append({"fonte":label,"erro":str(exc)})
        except (ValueError,UnicodeError,zipfile.BadZipFile) as exc:issues.append({"fonte":rec["name"],"erro":str(exc)})
    pairs=[]; tested=0; skipped=0; alignment=[]
    from itertools import combinations
    # Limite explícito; nenhuma inferência automática de correspondência por ordem.
    for (ida,la,a,ma),(idb,lb,b,mb) in combinations(tables,2):
        if ida==idb:continue
        common=sorted(a.keys()&b.keys())
        alignment.append({"a":la,"b":lb,"chaves_em_comum":len(common),"somente_a":len(a)-len(common),"somente_b":len(b)-len(common)})
        if len(common)<10:continue
        ca=sorted({k for row in a.values() for k in row});cb=sorted({k for row in b.values() for k in row})
        # Mantém NaN como ausência, sem preencher com valores futuros ou zeros.
        A=np.array([[a[k].get(x,np.nan) for x in ca] for k in common],dtype=float)
        B=np.array([[b[k].get(x,np.nan) for x in cb] for k in common],dtype=float)
        for i,x in enumerate(ca):
            for j,y in enumerate(cb):
                if tested>=20000: raise ValueError("Mais de 20 mil pares válidos; divida as fontes")
                ok=np.isfinite(A[:,i])&np.isfinite(B[:,j])
                if ok.sum()<10:skipped+=1;continue
                v,w=A[ok,i],B[ok,j]
                if np.std(v)==0 or np.std(w)==0:skipped+=1;continue
                r,p=pearsonr(v,w)
                if math.isfinite(r) and math.isfinite(p):
                    tested+=1;pairs.append({"fonte_a":la,"coluna_a":x,"fonte_b":lb,"coluna_b":y,"r":float(r),"p":float(p),"n":int(ok.sum())})
    pairs.sort(key=lambda x:x["p"])
    for x in pairs:x["p_bonferroni"]=min(1.,x["p"]*tested)
    return {"operacao":"cruzamento_por_chave","chave":t["chave"],"estado":"exploratorio" if tested else "sem_pares_validos","pares_testados":tested,"pares_descartados":skipped,"correlacoes":pairs[:50],"alinhamento":alignment,"fontes_validas":[{"fonte":x[1],**x[3]} for x in tables],"falhas":issues,"limitacao":"Chaves textuais exatas, pelo menos dez pares, sem imputação; p pressupõe independência; não é causalidade nem validação prospectiva."}


def validate_media_cross(t):
    if set(t)-{"operacao","nome","projeto","audio","video","offset_s"}:raise ValueError("Campos audiovisuais inválidos")
    if not isinstance(t.get("projeto"),str) or not re.fullmatch(r"[a-f0-9]{32}|mega",t["projeto"]):raise ValueError("Projeto inválido")
    for kind,allowed in (("audio",midia.AUDIO),("video",midia.VIDEO)):
        x=t.get(kind)
        if not isinstance(x,dict) or set(x)!={"digest","ext"} or not isinstance(x["digest"],str) or not re.fullmatch(r"[a-f0-9]{64}",x["digest"]) or x["ext"] not in allowed:raise ValueError("Fonte audiovisual inválida")
    off=t.get("offset_s")
    if off!="auto" and (type(off) not in (int,float) or not math.isfinite(off) or abs(off)>30):raise ValueError("Offset explícito de -30 a 30 segundos ou auto")
    return t

def prepare_media_cross(e,pid,audio,video,offset):
    t={"operacao":"cruzar_audiovisual","projeto":pid,"audio":audio,"video":video,"offset_s":offset}
    validate_media_cross(t)
    _media_records(e,t)
    return e.submit(pid,{"versao":1,"recursos":"cpu","calculos":[t]})

def _media_records(e,t):
    pid=t["projeto"];pr=require(e,pid)
    if not {"audios","videos"}<=set(pr["types"]):raise ValueError("Selecione áudio e vídeo no projeto")
    records={(x["digest"],x["ext"]):x for x in ordinary_sources(e,pid)}
    for kind in ("audio","video"):
        f=t[kind]
        if (f["digest"],f["ext"]) not in records:raise ValueError("Fonte não pertence ao projeto")
    return pr

def media_cross(e,t):
    validate_media_cross(t);pr=_media_records(e,t)
    def extract(kind):
        f=t[kind]
        out=analyze(e,{"operacao":"analise_fonte","projeto":t["projeto"],"digest":f["digest"],"ext":f["ext"],"tipos":pr["types"]})
        return out["resultados"][kind]
    audio,video=extract("audio"),extract("video")
    if t["offset_s"]=="auto":
        result={"operacao":"estimativa_alinhamento_audiovisual",**midia.estimate_offset(audio,video)}
    else:result=midia.cross_audio_video(audio,video,t["offset_s"])
    return {**result,"fontes":{"audio":t["audio"],"video":t["video"]}}


def validate_paired(t):
    if set(t)-{"operacao","nome","projeto","manifesto","lado_a","lado_b"}:raise ValueError("Campos inválidos")
    if not isinstance(t.get("projeto"),str) or not re.fullmatch(r"[a-f0-9]{32}|mega",t["projeto"]):raise ValueError("Projeto inválido")
    if not isinstance(t.get("manifesto"),str) or not re.fullmatch(r"[a-f0-9]{64}",t["manifesto"]):raise ValueError("Hash do manifesto inválido")
    for k in ("lado_a","lado_b"):
        v=t.get(k)
        if not isinstance(v,dict) or set(v)!={"tipo","metrica"} or v["tipo"] not in pares.METRICS or v["metrica"] not in pares.METRICS[v["tipo"]]:raise ValueError("Métrica inválida")
    if t["lado_a"]["tipo"]==t["lado_b"]["tipo"]:raise ValueError("Selecione modalidades distintas")
    return t

def prepare_paired(e,pid,manifest,a,b):
    t=validate_paired({"operacao":"cruzar_entidades","projeto":pid,"manifesto":manifest,"lado_a":a,"lado_b":b})
    require(e,pid)
    if not any(s["digest"]==manifest and s["ext"]=="json" for s in ordinary_sources(e,pid)):raise ValueError("Vincule o manifesto JSON ao projeto")
    return e.submit(pid,{"versao":1,"recursos":"cpu","calculos":[t]})

def cross_paired(e,t):
    validate_paired(t);pid=t["projeto"];pr=require(e,pid)
    kinds={"imagem":"imagens","texto":"textos","audio":"audios","video":"videos"}
    if any(kinds[t[k]["tipo"]] not in pr["types"] for k in ("lado_a","lado_b")):raise ValueError("Selecione ambas as modalidades no projeto")
    records=ordinary_sources(e,pid)
    manifest=next((s for s in records if s["digest"]==t["manifesto"] and s["ext"]=="json"),None)
    if not manifest or manifest["size"]>1024**2:raise ValueError("Manifesto ausente ou acima de 1 MiB")
    raw=(e.HOME/"fontes"/pid/(manifest["digest"]+".json")).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest["digest"]:raise ValueError("Manifesto alterado")
    items=json.loads(raw.decode("utf-8-sig"))
    if not isinstance(items,list) or not 20<=len(items)<=49:raise ValueError("Manifesto exige 20 a 49 entidades emparelhadas")
    byname={}
    for s in records:byname.setdefault(s["name"],[]).append(s)
    ids=set();used=set();pairspec=[]
    for item in items:
        if not isinstance(item,dict) or set(item)!={"id","a","b"} or any(not isinstance(v,str) or not 1<=len(v)<=240 for v in item.values()):raise ValueError("Cada entidade exige id, a e b (nomes exatos de arquivos)")
        if item["id"] in ids:raise ValueError("Entidade repetida")
        ids.add(item["id"]);pair=[]
        for side in ("a","b"):
            matches=byname.get(item[side],[])
            if len(matches)!=1:raise ValueError("Arquivo ausente ou ambíguo: "+item[side])
            rec=matches[0]
            if rec["digest"]==manifest["digest"] or rec["digest"] in used:raise ValueError("Fonte repetida ou manifesto usado como evidência")
            used.add(rec["digest"]);pair.append(rec)
        pairspec.append((item["id"],pair))
    rows=[]
    for ident,items in pairspec:
        row={"id":ident}
        for side,rec in zip(("a","b"),items):
            cfg=t["lado_"+side]
            # Text descriptors must originate from actual textual formats.
            if cfg["tipo"]=="texto" and rec["ext"] not in {"txt","md","log","csv","tsv","json","xml","yaml","yml"}|CODE:raise ValueError("Fonte textual inválida")
            out=analyze(e,{"operacao":"analise_fonte","projeto":pid,"digest":rec["digest"],"ext":rec["ext"],"tipos":pr["types"]})
            row[side]=pares.feature(out,cfg["tipo"],cfg["metrica"])
            row["sha256_"+side]=rec["digest"]
        rows.append(row)
    return {"operacao":"cruzamento_por_entidade","manifesto":manifest["digest"],"lado_a":t["lado_a"],"lado_b":t["lado_b"],"medidas":rows,**pares.compare(rows)}
