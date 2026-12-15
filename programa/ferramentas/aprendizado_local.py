"""Memória de aprendizado incremental. Não modifica fórmulas nem resultados originais.
Modelos locais e globais por objetivo compatível. Holdout de receitas, não de eventos futuros.
"""
import contextlib
import hashlib
import json
import math
import random
import sqlite3
import threading
import time
from pathlib import Path

WIDTH=6
HIDDEN=4
LIMIT=128

def connect(e):
    e.HOME.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(e.HOME/"aprendizado.sqlite",timeout=3)
    db.row_factory=sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS cursor(job TEXT PRIMARY KEY,last INTEGER NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS model(scope TEXT NOT NULL,metric TEXT NOT NULL,state TEXT NOT NULL,PRIMARY KEY(scope,metric))")
    db.execute("CREATE TABLE IF NOT EXISTS links(project TEXT NOT NULL,method TEXT NOT NULL,metric TEXT NOT NULL,n INTEGER NOT NULL,positive INTEGER NOT NULL,negative INTEGER NOT NULL,PRIMARY KEY(project,method,metric))")
    return db

def fresh(metric):
    rng=random.Random(int(hashlib.sha256(metric.encode()).hexdigest()[:12],16))
    return {"w":[[rng.uniform(-.08,.08) for _ in range(WIDTH)] for _ in range(HIDDEN)],"b":[0.]*HIDDEN,"v":[rng.uniform(-.08,.08) for _ in range(HIDDEN)],"c":0.,"n":0,"sum":0.,"hold":0,"err":0.,"baseline_err":0.}

def update(m,x,y,hold):
    h=[math.tanh(sum(w*f for w,f in zip(row,x))+bias) for row,bias in zip(m["w"],m["b"])]
    pred=math.tanh(sum(v*z for v,z in zip(m["v"],h))+m["c"])
    base=m["sum"]/m["n"] if m["n"] else 0.
    if hold:
        m["hold"]+=1;m["err"]+=(pred-y)**2;m["baseline_err"]+=(base-y)**2
        return
    rate=.025/math.sqrt(1+m["n"]/1000);g=(pred-y)*(1-pred*pred);old=m["v"][:]
    for i in range(HIDDEN):
        m["v"][i]-=rate*g*h[i]
        gh=g*old[i]*(1-h[i]*h[i])
        for k in range(WIDTH):m["w"][i][k]-=rate*gh*x[k]
        m["b"][i]-=rate*gh
    m["c"]-=rate*g;m["n"]+=1;m["sum"]+=y

def extract(spec,result):
    op=spec.get("operacao")
    if op=="periodos_astrais_mega":
        n=result.get("n",0)
        if not n:return None
        x=[spec["perfil_base"]/100000,["sol","lua","mer","ven","mar","jup","sat","ura","net","plu"].index(spec["astro"])/9,spec["periodo"]/300,spec["microperiodo"]/40,spec["intensidade"]/10,spec["grupo"]/60]
        return "mega:ganho_fechamentos_contexto",op,x,(result["fechamentos"]-result["fechamentos_controle"])/n
    if op=="perfis_mega":
        n=result.get("n",0)
        if not n or "acertos_controle" not in result:return None
        x=[spec["ausencia"]/12,spec["curta"]/64,spec["longa"]/320,spec["regularizacao"]/55,spec["peso"]/60,spec["grupo"]/60]
        y=(result["acertos"]-result["acertos_controle"])/(6*n)
        return "mega:ganho_acertos_por_dezena",op,x,y
    if op=="padrao_condicional":
        y=result.get("teste",{}).get("ganho_brier")
        if y is None:return None
        n=len(spec["serie"]);x=[spec["ordem"]/8,spec["janela"]/n,math.log1p(spec["regularizacao"])/math.log(10001),spec["corte"]/n,0.,0.]
        return "condicional:ganho_brier",op,x,y
    if op=="auditoria_temporal":
        t=result.get("teste",{});n=t.get("n",0)
        if not n:return None
        x=[spec["corte"]/len(spec["candidato"]),spec["bloco"]/n,math.log1p(spec["hipoteses"])/math.log(1000000001),0.,0.,0.]
        return "auditoria:saldo_pareado",op,x,t["saldo"]/n
    return None

def read_batch(e,j,last):
    if j.get("kind")=="periodos_astrais":
        try:
            from . import periodos_mega as periodos
        except ImportError:
            import periodos_mega as periodos
        return periodos.sample(e,j,last,LIMIT)
    if j.get("kind")=="ideias":return []
    if j.get("kind")=="perfis":
        lea=int(j["leva"]);path=e.MEGA_DATA/f"fila_ideias_leva{lea}.sqlite"
        if not path.is_file():return []
        with contextlib.closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=1)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='catalogo'").fetchone():return []
            # Amostragem determinística rotativa de 1/100 das receitas, por bloco de IDs. Não muda a fila.
            lo=max(last,500000 if lea==2 else 1500000)
            upper=min(1500000 if lea==2 else 6500000,(500000 if lea==2 else 1500000)+int(j["finished"]))
            if upper<=lo:return []
            rows=db.execute("SELECT id,ausencia,janela_curta,janela_longa,regularizacao,peso,grupo,resultado FROM catalogo WHERE id>? AND id<=? AND id%100=((id/100)*37+17)%100 AND resultado IS NOT NULL ORDER BY id LIMIT ?",(lo,upper,LIMIT)).fetchall()
        return [(r[0],dict(zip(("ausencia","curta","longa","regularizacao","peso","grupo"),r[1:7]),operacao="perfis_mega"),json.loads(r[7])) for r in rows]
    with contextlib.closing(sqlite3.connect((e.job_path(j["id"])/"job.sqlite").as_uri()+"?mode=ro",uri=True,timeout=1)) as db:
        rows=db.execute("SELECT id,spec,result FROM tasks WHERE id>? AND result IS NOT NULL ORDER BY id LIMIT ?",(last,LIMIT)).fetchall()
    return [(i,json.loads(spec),json.loads(result)) for i,spec,result in rows]

def train_pass(e,job):
    j=e.status(job); pid=j["project"]
    with contextlib.closing(connect(e)) as db,db:
        db.execute("BEGIN IMMEDIATE")
        old=db.execute("SELECT last FROM cursor WHERE job=?",(job,)).fetchone()
        rows=read_batch(e,j,old[0] if old else 0)
        if not rows:return 0
        models={}
        for i,spec,result in rows:
            sample=extract(spec,result)
            if sample is None:continue
            metric,method,x,y=sample
            if not math.isfinite(y) or abs(y)>1 or not all(math.isfinite(v) for v in x):continue
            hold=int(hashlib.sha256((job+":"+str(i)).encode()).hexdigest()[:8],16)%5==0
            for scope in ("project:"+pid,"global"):
                key=(scope,metric)
                if key not in models:
                    saved=db.execute("SELECT state FROM model WHERE scope=? AND metric=?",key).fetchone()
                    models[key]=json.loads(saved[0]) if saved else fresh(metric)
                update(models[key],x,y,hold)
            for scope in (pid,"@global"):
                db.execute("INSERT INTO links VALUES (?,?,?,?,?,?) ON CONFLICT(project,method,metric) DO UPDATE SET n=n+1,positive=positive+excluded.positive,negative=negative+excluded.negative",(scope,method,metric,1,int(y>0),int(y<0)))
        for (scope,metric),m in models.items():
            db.execute("INSERT OR REPLACE INTO model VALUES (?,?,?)",(scope,metric,json.dumps(m,allow_nan=False)))
        db.execute("INSERT OR REPLACE INTO cursor VALUES (?,?)",(job,rows[-1][0]))
        return len(rows)

def refresh_project(e,project):
    # Manual backfill with bounded work; can repeat to read additional persisted results.
    n=0
    for j in e.jobs(project)[:20]:n+=train_pass(e,j["id"])
    return n

def summary(e,project):
    with contextlib.closing(connect(e)) as db:
        models=[]
        for row in db.execute("SELECT metric,state FROM model WHERE scope=?",("project:"+project,)):
            m=json.loads(row["state"]);models.append({"objetivo":row["metric"],"treino":m["n"],"avaliacao_receitas":m["hold"],"mse_modelo":m["err"]/m["hold"] if m["hold"] else None,"mse_referencia":m["baseline_err"]/m["hold"] if m["hold"] else None,"promovido":False})
        links=[dict(r) for r in db.execute("SELECT method,metric,n,positive,negative FROM links WHERE project=?",(project,))]
    return {"modelos":models,"relacoes":links,"limites":"Rede pequena incremental por objetivo, amostra de receitas Mega 1/100; holdout de receitas não equivale a sorteios futuros. Sem promoção automática, sem alterar os motores. Grafo global interno não exposto."}

@contextlib.contextmanager
def observe(e,job):
    stop=threading.Event()
    def log(exc):
            # A aprendizagem é auxiliar e não deve interromper o cálculo principal.
            try:
                with (e.HOME/"aprendizado-erros.log").open("a",encoding="utf8") as f:f.write(f"{time.time()} {job[:12]} {type(exc).__name__}: {exc}\n")
            except OSError:pass
    def step():
        for fn in (train_pass,e.autoquest.observe_pass):
            try:fn(e,job)
            except Exception as exc:log(exc)
    def loop():
        try:e.autoquest.plan(e,e.status(job)["project"])
        except ValueError:pass # legacy/test jobs without registered project
        except Exception as exc:log(exc)
        while not stop.wait(2):step()
    thread=threading.Thread(target=loop,name="mrc-aprendizado",daemon=True);thread.start()
    try:yield
    finally:
        stop.set();thread.join();step()
