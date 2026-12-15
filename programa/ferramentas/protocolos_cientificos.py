"""Protocolos refutáveis sobre resultados congelados. Não altera evidências de origem."""
import contextlib
import hashlib
import json
import math
import re
import sqlite3
import numpy as np

def validate(t):
    if set(t)-{"operacao","nome","projeto","origem","tarefa","sha256","permutacoes","semente","familia","independencia_declarada"}:raise ValueError("Campos de protocolo inválidos")
    if not isinstance(t.get("projeto"),str) or not re.fullmatch(r"[a-f0-9]{32}|mega",t["projeto"]):raise ValueError("Projeto inválido")
    for key in ("origem","sha256"):
        if not isinstance(t.get(key),str) or not re.fullmatch(r"[a-f0-9]{64}",t[key]):raise ValueError("Referência inválida")
    for k,lo,hi in (("tarefa",1,10_000_000),("permutacoes",999,19999),("semente",0,2**32-1),("familia",1,1000000)):
        if type(t.get(k)) is not int or not lo<=t[k]<=hi:raise ValueError("Parâmetro inválido: "+k)
    if type(t.get("independencia_declarada")) is not bool:raise ValueError("Declare a hipótese de independência")
    return t

def read(e,project,job,task):
    if e.status(job)["project"]!=project:raise ValueError("Evidência de outro projeto")
    path=e.job_path(job)/"job.sqlite"
    with contextlib.closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=3)) as db:
        row=db.execute("SELECT spec,result FROM tasks WHERE id=? AND result IS NOT NULL",(task,)).fetchone()
    if not row or json.loads(row[0]).get("operacao")!="cruzar_entidades":raise ValueError("Protocolo requer cruzamento por entidade concluído")
    return json.loads(row[1]),hashlib.sha256(row[1].encode()).hexdigest()

def calculate(result,permutations,seed,family,declared):
    rows=result["medidas"];train=result["entidades_descoberta"];test=result["entidades_reserva"]
    by_id={x["id"]:x for x in rows}
    if len(by_id)!=len(rows) or len(set(train))!=len(train) or len(set(test))!=len(test) or set(train)&set(test) or set(train)|set(test)!=set(by_id):raise ValueError("Partições inválidas")
    def vectors(ids):
        x=np.asarray([by_id[k]["a"] for k in ids],dtype=float);y=np.asarray([by_id[k]["b"] for k in ids],dtype=float)
        if len(x)<10 or not np.isfinite(x).all() or not np.isfinite(y).all():return None
        # Scale before centering, avoiding overflow on finite extreme values.
        x=x/max(float(np.max(np.abs(x))),1e-300);y=y/max(float(np.max(np.abs(y))),1e-300)
        x-=x.mean();y-=y.mean()
        nx=np.linalg.norm(x);ny=np.linalg.norm(y)
        return None if min(nx,ny)<1e-12 else (x/nx,y/ny)
    a,b=vectors(train),vectors(test)
    out={"estado":"inconclusivo","n_descoberta":len(train),"n_reserva":len(test),"permutacoes":permutations,"familia":family,"independencia_declarada":declared,"p_permutacao":None,"p_ajustado":None,
         "limite":"Reteste de reserva já observada, exploratório; permutação pressupõe entidades intercambiáveis e independentes. Declaração não é prova. Bonferroni depende de família completa; sem confirmação prospectiva."}
    if a is None or b is None:return out
    direction=1 if float(a[0]@a[1])>=0 else -1
    observed=float(np.clip(b[0]@b[1],-1,1))
    out.update(r_descoberta=float(np.clip(a[0]@a[1],-1,1)),r_reserva=observed,direcao=direction)
    if not declared:
        out["estado"]="bloqueado_pressuposto";return out
    rng=np.random.default_rng(seed);extreme=0
    for _ in range(permutations):
        if direction*float(b[0]@rng.permutation(b[1]))>=direction*observed-1e-12:extreme+=1
    q=(extreme+1)/(permutations+1);adjusted=min(1.,q*family)
    out.update(p_permutacao=q,p_ajustado=adjusted,estado="sinal_exploratorio" if adjusted<=.05 and direction*observed>0 else "sem_sinal_no_reteste")
    return out

def run(e,t):
    validate(t);e.projetos.require(e,t["projeto"])
    result,digest=read(e,t["projeto"],t["origem"],t["tarefa"])
    if digest!=t["sha256"]:raise ValueError("Evidência de origem alterada")
    return {"operacao":"protocolo_permutacao", "origem":t["origem"],"tarefa":t["tarefa"],"sha256":digest,**calculate(result,t["permutacoes"],t["semente"],t["familia"],t["independencia_declarada"])}

def prepare(e,project,declared,family):
    e.projetos.require(e,project)
    if type(declared) is not bool or type(family) is not int or not 1<=family<=1000000:raise ValueError("Pressuposto e família inválidos")
    specs=[]
    for j in e.jobs(project):
        if j["state"]!="concluido" or j.get("kind") in ("perfis","ideias"):continue
        path=e.job_path(j["id"])/"job.sqlite"
        with contextlib.closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=3)) as db:
            rows=db.execute("SELECT id,result FROM tasks WHERE result IS NOT NULL AND json_extract(spec,'$.operacao')='cruzar_entidades' ORDER BY id LIMIT 101").fetchall()
        for task,result in rows:
            specs.append({"operacao":"protocolo_permutacao","projeto":project,"origem":j["id"],"tarefa":task,"sha256":hashlib.sha256(result.encode()).hexdigest(),"permutacoes":4999,"semente":20261215,"familia":family,"independencia_declarada":declared})
            if len(specs)>100:raise ValueError("Mais de 100 evidências elegíveis; divida a pesquisa")
    if not specs:raise ValueError("Nenhum cruzamento por entidade concluído neste projeto")
    if family<len(specs):raise ValueError("Família deve incluir ao menos "+str(len(specs))+" testes elegíveis")
    # Stable order ensures the same protocol document is reused rather than multiplied.
    specs.sort(key=lambda t:(t["origem"],t["tarefa"]))
    job=e.submit(project,{"versao":1,"recursos":"cpu","calculos":specs});e.queue_add(project,job)
    return {"id":job,"protocolos":len(specs),"familia":family}
