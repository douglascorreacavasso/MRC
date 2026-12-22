"""Catálogos declarativos de pesquisa e adaptador das levas históricas Mega."""
import contextlib
import hashlib
import itertools
import json
import os
import re
import sqlite3
import time
import unicodedata
from pathlib import Path

AXES = {"ausencia":list(range(2,12)), "janela_curta":list(range(24,64,4)),
        "janela_longa":list(range(120,320,20)), "regularizacao":list(range(5,55,5)),
        "peso":list(range(1,11)), "grupo":[6,12,16,20,24,28,32,36,40,44]}
FAMILIAS = ["pertinencia","complemento","intermediario","pertinencia_quadratica","complemento_quadratico"]
MAX_TEXT = 3 * 1024**3
MAX_LINES = 6500000

def manifest(lea):
    if type(lea) is not int or lea not in (2,3):
        raise ValueError("leva deve ser 2 ou 3")
    axes = dict(AXES)
    if lea == 3:
        axes["peso"] = list(range(11,61))
    return {"versao":2,"tipo":"catalogo_perfis","leva":lea,
            "inicio":500001 if lea==2 else 1500001,
            "total":1000000 if lea==2 else 5000000,
            "eixos":axes,"recursos":"cpu"}

def recipes(lea):
    d=manifest(lea)
    return enumerate(itertools.product(*d["eixos"].values()),d["inicio"])

def text_line(lea,i,a,c,l,r,p,g):
    if lea==2:
        s=f"Usar incidência após ausência de pelo menos {a} concursos. Tratamento — janela curta {c}, longa {l}, regularização {r}, peso fixo {p}/11."
    else:
        f,k=divmod(p-11,10)
        s=f"Usar incidência após ausência de pelo menos {a} concursos com perfil misto {FAMILIAS[f]}. Tratamento — janela curta {c}, longa {l}, regularização {r}, força {k+1}/11 (peso codificado {p})."
    return f"{i:07d}. {s} Aplicação — selecionar grupo de {g}. Comparar com frequência histórica do mesmo tamanho. Testar por recorrência de perfil com informação anterior ao evento. Medir acertos, fechamentos e ganhos/perdas por perfil."

def project_name(project):
    if not isinstance(project,str) or not 1<=len(project.strip())<=160:
        raise ValueError("projeto inválido")
    return project.strip()

def init_job(e,project,doc,total,kind,extra=None):
    project=project_name(project)
    job=hashlib.sha256(e.canonical([project,doc]).encode()).hexdigest()
    folder=e.job_path(job)
    folder.mkdir(parents=True,exist_ok=True)
    with contextlib.closing(e.connect(folder/"job.sqlite")) as db:
        db.execute("PRAGMA journal_mode=WAL")
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,spec TEXT NOT NULL,done INTEGER DEFAULT 0,hits INTEGER DEFAULT 0,result TEXT)")
            db.execute("BEGIN IMMEDIATE")
            if not e.meta(db):
                e.put(db,project=project,kind=kind,total=total,finished=0,samples=0,pause=0,
                      state="pronto",backend="não iniciado",updated=time.time(),**(extra or {}))
    return job

def submit_manifest(e,project,doc):
    # MRC-PATCH-0121-ROTA-LIVRE: a importação recebe estratégias NOVAS. Formatos com validador próprio (cobertura,
    # períodos astrais, levas 2/3 oficiais) passam por ele; se não baterem, ou se o tipo for novo, o adaptador
    # livre transforma os eixos em leva de cobertura e registra cada ajuste no manifesto. Só recusa o que não dá
    # para calcular de jeito nenhum (sem eixo reconhecível).
    try:
        from . import cobertura_mega as cobertura
    except ImportError:
        import cobertura_mega as cobertura
    tipo=doc.get('tipo')
    if tipo=='catalogo_massas_quantico':          # 0.1.22
        try:
            from . import massas_quantico as mq
        except ImportError:
            import massas_quantico as mq
        return mq.submit(e,project_name(project),doc)
    oficial=doc.get('leva') in (2,3) and tipo=='catalogo_perfis' and doc==manifest(doc['leva'])
    if not oficial:
        erro_estrito=None
        try:
            if tipo=='catalogo_cobertura':
                return cobertura.submit(e,project_name(project),doc)
            if tipo=='catalogo_periodos_astrais':
                try:
                    from . import periodos_mega as periodos
                except ImportError:
                    import periodos_mega as periodos
                return periodos.submit(e,project,doc)
        except ValueError as exc:
            erro_estrito=exc
        project=project_name(project)
        if project.casefold()!="mega":
            raise ValueError("este catálogo usa a fonte histórica Mega; selecione o projeto mega")
        try:
            convertido=cobertura.converter_livre(e,doc)
        except ValueError as exc:
            raise ValueError(f"{exc}" + (f" (validador do tipo: {erro_estrito})" if erro_estrito else "")) from None
        return cobertura.submit(e,"mega",convertido)
    lea=doc.get("leva")
    if doc != manifest(lea):
        raise ValueError("manifesto incompatível com o catálogo oficial; confira eixos e IDs")
    project=project_name(project)
    if project.casefold()!="mega":
        raise ValueError("este catálogo usa a fonte histórica Mega; selecione o projeto mega")
    return init_job(e,"mega",doc,doc["total"],"perfis",{"leva":lea})

def normalize(s):
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())

def parse_line(line):
    m=re.match(r"^\s*(\d+)[.)]\s+(.+)$",line)
    original_id=int(m.group(1)) if m else None
    text=(m.group(2) if m else line).strip()
    if not text:
        raise ValueError("linha sem hipótese")
    fields={}
    for phrase in text.split(". "):
        for key,prefix in (("sinal","Usar "),("tratamento","Tratamento — "),
                           ("aplicacao","Aplicação — "),("controle","Comparar com "),
                           ("teste","Testar "),("metrica","Medir ")):
            if phrase.startswith(prefix):
                fields[key]=phrase[len(prefix):].rstrip(".")
    return original_id,text,fields

def library_path(e,project):
    p=e.HOME/"bibliotecas"
    p.mkdir(parents=True,exist_ok=True)
    return p/(hashlib.sha256(project.encode()).hexdigest()+".sqlite")

def open_library(e,project):
    db=e.connect(library_path(e,project))
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS ideias(chave TEXT PRIMARY KEY, origem TEXT, id_original INTEGER, descricao TEXT NOT NULL, campos TEXT NOT NULL, estado TEXT NOT NULL DEFAULT 'aguarda_formalizacao')")
    db.execute("CREATE TABLE IF NOT EXISTS importacoes(digest TEXT PRIMARY KEY, total INTEGER, novas INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS formalizacoes(chave TEXT NOT NULL,job TEXT NOT NULL,criado REAL NOT NULL,PRIMARY KEY(chave,job))")
    db.execute("CREATE TABLE IF NOT EXISTS formalizacao_tarefas(chave TEXT NOT NULL,job TEXT NOT NULL,task INTEGER NOT NULL,PRIMARY KEY(chave,job))")
    db.execute("CREATE TABLE IF NOT EXISTS receitas_explicitas(assinatura TEXT PRIMARY KEY,job TEXT NOT NULL,task INTEGER NOT NULL)")
    return db

def submit_text(e,project,path):
    project=project_name(project)
    with path.open(encoding="utf-8-sig") as f:
        first=f.readline(16385).strip()
    # Uma lista oficial só é aceita se TODOS os itens e a ordem corresponderem.
    if re.match(r"^(0500001|1500001)\. Usar incidência após ausência de pelo menos ",first):
        lea=2 if first.startswith("0500001") else 3
        with path.open(encoding="utf-8-sig") as f:
            for i,params in recipes(lea):
                if f.readline(16385).rstrip("\r\n")!=text_line(lea,i,*params):
                    raise ValueError(f"lista oficial divergente no ID {i}")
            if f.read(1):
                raise ValueError("lista oficial com linhas adicionais")
        return submit_manifest(e,project,manifest(lea))
    digest=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            digest.update(block)
    d=digest.hexdigest()
    with contextlib.closing(open_library(e,project)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        prior=db.execute("SELECT total,novas FROM importacoes WHERE digest=?",(d,)).fetchone()
        if prior:
            total,novas=prior
        else:
            total=novas=0
            with path.open(encoding="utf-8-sig") as f:
                while True:
                    line=f.readline(16385)
                    if not line: break
                    if len(line)>16384: raise ValueError("linha acima de 16 mil caracteres")
                    if not line.strip(): continue
                    total+=1
                    if total>MAX_LINES: raise ValueError("catálogo excede limite de itens")
                    i,desc,fields=parse_line(line)
                    key=hashlib.sha256(normalize(desc).encode()).hexdigest()
                    cur=db.execute("INSERT OR IGNORE INTO ideias(chave,origem,id_original,descricao,campos) VALUES (?,?,?,?,?)",
                                   (key,d,i,desc,e.canonical(fields)))
                    novas+=cur.rowcount
            if not total: raise ValueError("lista vazia")
            db.execute("INSERT INTO importacoes VALUES (?,?,?)",(d,total,novas))
    job=init_job(e,project,{"texto_sha256":d},total,"ideias",{"novas":novas,"duplicadas":total-novas,"digest":d})
    with contextlib.closing(e.connect(e.job_path(job)/"job.sqlite")) as db,db:
        e.put(db,state="aguarda_formalizacao",backend="biblioteca de hipóteses",updated=time.time())
    return job

def diagnostico_textual(e,job):
    j=e.status(job)
    if j.get("kind")!="ideias":raise ValueError("A fila não é uma biblioteca textual")
    project=j["project"];e.projetos.require(e,project)
    dims=("sinal","tratamento","aplicacao","controle","teste","metrica")
    with contextlib.closing(open_library(e,project)) as db:
        total,formais=db.execute("SELECT COUNT(*),COALESCE(SUM(estado='formalizada'),0) FROM ideias WHERE origem=?",(j["digest"],)).fetchone()
        counts={}
        for dim in dims:
            rows=db.execute("SELECT json_extract(campos,?),COUNT(*) FROM ideias WHERE origem=? GROUP BY 1 ORDER BY 2 DESC LIMIT 101",("$."+dim,j["digest"])).fetchall()
            counts[dim]=[{"valor":v,"quantidade":n} for v,n in rows]
    return {"arquivo":j.get("filename",job[:12]),"importadas":j["total"],"unicas_desta_origem":total,"formalizadas":formais,"dimensoes":counts,
            "estado":"requer_formalizacao","explicacao":"TXT contém propostas, não receitas executáveis. As contagens acima não são cálculos realizados.",
            "requisitos":["Ranking por motor/versão/concurso e dezena, antes do sorteio","Grupos originais e regras de desempate, com linhagem","Datas de disponibilidade, janelas, famílias e métricas formalizadas","Controles e dados congelados para validação independente"]}

def list_ideas(e,project,limit=20):
    project=project_name(project)
    with contextlib.closing(open_library(e,project)) as db:
        rows=db.execute("SELECT chave,id_original,descricao,campos,estado FROM ideias ORDER BY rowid LIMIT ?",(min(100,max(1,limit)),))
        return [{"chave":r["chave"],"id":r["id_original"],"descricao":r["descricao"],"campos":json.loads(r["campos"]),"estado":r["estado"]} for r in rows]

def legacy_db(e,lea):
    return e.MEGA_DATA/f"fila_ideias_leva{lea}.sqlite"

def count_done(path):
    if not path.is_file(): return 0
    with contextlib.closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=30)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='catalogo'").fetchone(): return 0
        return db.execute("SELECT count(resultado) FROM catalogo").fetchone()[0]

@contextlib.contextmanager
def pipeline_lock(e):
    # A MESMA trava usada pelo supervisor antigo; não disputa o banco.
    with (e.MEGA_DATA/"duas_levas.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError("executor antigo ou outra leva está ativo; não iniciaremos uma cópia")
        try:
            yield
        finally:
            lock.seek(0)
            if os.name=="nt":
                msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
            else:
                fcntl.flock(lock.fileno(),fcntl.LOCK_UN)

def process_profiles(e,job):
    folder=e.job_path(job)
    with e.worker_lock(folder) as owned:
        if not owned: return
        with contextlib.closing(e.connect(folder/"job.sqlite")) as db:
            m=e.meta(db); lea=int(m["leva"]); total=int(m["total"])
            if m["state"]=="concluido": return
            try:
                try:
                    from . import mrc_duas_levas as legacy
                except ImportError:
                    import mrc_duas_levas as legacy
                with pipeline_lock(e):
                    if lea==3:
                        prior=legacy_db(e,2)
                        if count_done(prior)!=1000000:
                            raise RuntimeError("conclua primeiro a leva de 1 milhão")
                        digest=hashlib.sha256(legacy.DRAWS.read_bytes()).hexdigest()
                        with contextlib.closing(sqlite3.connect(prior.as_uri()+"?mode=ro",uri=True)) as prev:
                            exists=prev.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fonte'").fetchone()
                            source=prev.execute("SELECT sha256 FROM fonte").fetchall() if exists else []
                            if source!=[(digest,)]:
                                raise RuntimeError("a terceira leva exige a mesma base congelada da segunda; preserve o histórico original")
                    path=legacy_db(e,lea)
                    with contextlib.closing(sqlite3.connect(path,timeout=30)) as target:
                        with db: e.put(db,state="executando",backend="CPU NumPy",fase="preparando catálogo",updated=time.time(),pid=os.getpid(),error="")
                        legacy.create_catalog(target,third=lea==3)
                        # Verifica catálogo existente: IDs e parâmetros devem corresponder à grade.
                        # Não reescreve resultados anteriores.
                        for row,(i,params) in zip(target.execute("SELECT id,ausencia,janela_curta,janela_longa,regularizacao,peso,grupo FROM catalogo ORDER BY id"),recipes(lea)):
                            if tuple(row)!=(i,*params):
                                raise RuntimeError(f"catálogo anterior incompatível no ID {i}")
                        if target.execute("SELECT count(*) FROM catalogo").fetchone()[0]!=total:
                            raise RuntimeError("quantidade de receitas incompatível")
                        n=target.execute("SELECT count(resultado) FROM catalogo").fetchone()[0]
                        with db: e.put(db,state="executando",backend="CPU NumPy",pid=os.getpid(),finished=n,updated=time.time(),fase="calculando",error="")
                        last=0.
                        def monitor(feitas):
                            nonlocal last
                            stop=e.meta(db)["pause"]=="1"
                            now=time.time()
                            if stop or now-last>=2 or feitas==total:
                                with db: e.put(db,finished=feitas,updated=now,state="pausado" if stop else "executando")
                                last=now
                            return not stop
                        n=legacy.rodar_segunda(target,third=lea==3,monitor=monitor)
                        with db: e.put(db,finished=n,state="concluido" if n==total else "pausado",fase="concluído" if n==total else "pausado",updated=time.time())
            except Exception as exc:
                with db: e.put(db,state="erro",error=str(exc),updated=time.time())
                raise

def results(e,lea):
    path=legacy_db(e,lea)
    with contextlib.closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=30)) as db:
        for row in db.execute("SELECT id,ausencia,janela_curta,janela_longa,regularizacao,peso,grupo,resultado FROM catalogo WHERE resultado IS NOT NULL ORDER BY id"):
            yield {"id":row[0],"calculo":dict(zip(AXES,row[1:7])),"resultado":json.loads(row[7]),"status_cientifico":"retrospectivo; não validado prospectivamente"}

def formalizar(e,project,chave,doc):
    """Vinculação explícita, sem supor que linguagem natural seja uma fórmula."""
    project=project_name(project)
    if not isinstance(doc,dict) or doc.get("versao")!=1:
        raise ValueError("use um JSON executável versão 1 para formalizar")
    with contextlib.closing(open_library(e,project)) as db:
        if not db.execute("SELECT 1 FROM ideias WHERE chave=?",(chave,)).fetchone():
            raise ValueError("hipótese não encontrada neste projeto")
    job=e.submit(project,doc)
    with contextlib.closing(open_library(e,project)) as db,db:
        db.execute("INSERT OR IGNORE INTO formalizacoes VALUES (?,?,?)",(chave,job,time.time()))
        db.execute("UPDATE ideias SET estado='formalizada' WHERE chave=?",(chave,))
    return job

def receita_explicita(e,text):
    """Translate only complete, unambiguous declarations. Never infer missing parameters."""
    if not isinstance(text,str) or len(text)>16384:return None
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError("chave JSON duplicada")
            out[k]=v
        return out
    def invalid_constant(v):raise ValueError("número não finito: "+v)
    text=text.strip()
    if text.startswith("MRC:"):
        spec=json.loads(text[4:].strip(),object_pairs_hook=pairs,parse_constant=invalid_constant)
    else:
        n=r"(0|[1-9][0-9]{0,5})"
        prob=r"(0(?:\.[0-9]{1,12})?|1(?:\.0{1,12})?)"
        b=re.fullmatch(r"Binomial: n="+n+r"; p="+prob+r"; minimo="+n,text,re.IGNORECASE)
        h=re.fullmatch(r"Hipergeometrica: populacao="+n+r"; favoraveis="+n+r"; n="+n+r"; minimo="+n,text,re.IGNORECASE)
        if b:spec={"operacao":"binomial","n":int(b[1]),"p":float(b[2]),"minimo":int(b[3])}
        elif h:spec={"operacao":"hipergeometrica","populacao":int(h[1]),"favoraveis":int(h[2]),"n":int(h[3]),"minimo":int(h[4])}
        else:return None
    if not isinstance(spec,dict) or spec.get("operacao") not in ("binomial","hipergeometrica","frequencia"):
        raise ValueError("Formalização automática admite apenas binomial, hipergeométrica e frequência exatas")
    # Restrict memory, work and serialization. No arbitrary code, source paths or simulation.
    if spec["operacao"]=="frequencia" and (not isinstance(spec.get("valores"),list) or len(spec["valores"])>1000):raise ValueError("Frequência explícita limitada a 1000 valores")
    spec=dict(e.validate_task(spec));spec.pop("nome",None)
    return spec

def formalizar_lote(e,project,cursor=0,aplicar=False,limite=500):
    e.projetos.require(e,project)
    if type(cursor) is not int or cursor<0 or type(aplicar) is not bool or type(limite) is not int or not 1<=limite<=500:
        raise ValueError("Parâmetros de formalização inválidos")
    with contextlib.closing(open_library(e,project)) as db,db:
        # Serialize applications; a preview does not mark any hypothesis.
        if aplicar:db.execute("BEGIN IMMEDIATE")
        rows=db.execute("SELECT rowid,chave,descricao,estado FROM ideias WHERE rowid>? ORDER BY rowid LIMIT ?",(cursor,limite+1)).fetchall()
        page=rows[:limite];pending={};links=[];invalid=unmatched=already=eligible=0;examples=[]
        for row in page:
            if row["estado"]=="formalizada":already+=1;continue
            try:
                spec=receita_explicita(e,row["descricao"])
            except (ValueError,TypeError,OverflowError,RecursionError) as exc:
                invalid+=1
                if len(examples)<10:examples.append({"chave":row["chave"],"estado":"invalida","motivo":str(exc)[:250]})
                continue
            if spec is None:
                unmatched+=1;continue
            sig=e.signature(spec);eligible+=1
            links.append((row["chave"],sig))
            if sig not in pending:pending[sig]=spec
            if len(examples)<10:examples.append({"chave":row["chave"],"estado":"elegivel","formula":spec})
        jobs=set();new_job=None
        if aplicar and pending:
            known={}
            for sig in pending:
                rec=db.execute("SELECT job,task FROM receitas_explicitas WHERE assinatura=?",(sig,)).fetchone()
                if rec:
                    job,task=rec
                    # Never link to absent or changed instructions.
                    if e.status(job)["project"]!=project:raise ValueError("Receita cadastrada em outro projeto")
                    with contextlib.closing(e.connect(e.job_path(job)/"job.sqlite")) as jdb:
                        raw=jdb.execute("SELECT spec FROM tasks WHERE id=?",(task,)).fetchone()
                    if raw is None or e.signature(json.loads(raw[0]))!=sig:raise ValueError("Receita anterior alterada")
                    known[sig]=(job,task)
            fresh=sorted(set(pending)-set(known))
            if fresh:
                new_job=e.submit(project,{"versao":1,"recursos":"cpu","calculos":[pending[sig] for sig in fresh]})
                for task,sig in enumerate(fresh,1):
                    known[sig]=(new_job,task)
                    db.execute("INSERT INTO receitas_explicitas VALUES (?,?,?)",(sig,new_job,task))
            jobs={known[sig][0] for _,sig in links}
            for job in sorted(jobs):
                if e.status(job)["state"]!="concluido":e.queue_add(project,job)
            for key,sig in links:
                job,task=known[sig]
                db.execute("INSERT OR IGNORE INTO formalizacoes VALUES (?,?,?)",(key,job,time.time()))
                db.execute("INSERT OR REPLACE INTO formalizacao_tarefas VALUES (?,?,?)",(key,job,task))
                db.execute("UPDATE ideias SET estado='formalizada' WHERE chave=?",(key,))
        return {"lidas":len(page),"elegiveis":eligible,"assinaturas_distintas":len(pending),"ja_formalizadas":already,"sem_receita_explicita":unmatched,"invalidas":invalid,"formalizadas":eligible if aplicar else 0,"filas":sorted(jobs),"nova_fila":new_job,"proximo":page[-1]["rowid"] if len(rows)>limite else None,"exemplos":examples,"escopo":"Somente gramática explícita; descrições ambíguas não são convertidas. Formalização não é execução nem comprovação."}

def evidencias(e,project,chave):
    project=project_name(project)
    with contextlib.closing(open_library(e,project)) as db:
        links=list(db.execute("SELECT f.job,f.criado,t.task FROM formalizacoes f LEFT JOIN formalizacao_tarefas t ON f.chave=t.chave AND f.job=t.job WHERE f.chave=? ORDER BY f.criado DESC LIMIT 20",(chave,)))
    out=[]
    for row in links:
        try:
            s=e.status(row["job"])
            with contextlib.closing(e.connect(e.job_path(row["job"])/"job.sqlite")) as db:
                sql="SELECT id,result FROM tasks WHERE result IS NOT NULL"
                args=()
                if row["task"] is not None:sql+=" AND id=?";args=(row["task"],)
                sample=[{"id":r["id"],"resultado":json.loads(r["result"])} for r in db.execute(sql+" ORDER BY id LIMIT 10",args)]
            out.append({"job":row["job"],"estado":s["state"],"total":s["total"],"concluidos":s["finished"],"amostra":sample,
                        "classificacao":"evidência experimental; não é prova prospectiva"})
        except (OSError,ValueError,sqlite3.Error):
            out.append({"job":row["job"],"estado":"indisponivel"})
    return out

def library_count(e,project):
    with contextlib.closing(open_library(e,project_name(project))) as db:
        return {"total":db.execute("SELECT COUNT(*) FROM ideias").fetchone()[0],"formalizadas":db.execute("SELECT COUNT(*) FROM ideias WHERE estado='formalizada'").fetchone()[0]}

def pesquisar(e,project,query="",cursor=0,limit=25):
    """Paginação por chave estável; busca textual literal, sem interpolação SQL."""
    project=project_name(project)
    if not isinstance(query,str) or len(query)>200:
        raise ValueError("consulta inválida")
    if type(cursor) is not int or cursor<0 or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("paginação inválida")
    with contextlib.closing(open_library(e,project)) as db:
        db.create_function("mrc_normalize",1,normalize,deterministic=True)
        args=[cursor]
        sql="SELECT rowid,chave,id_original,descricao,campos,estado FROM ideias WHERE rowid>?"
        if query.strip():
            sql+=" AND instr(mrc_normalize(descricao),?)>0"
            args.append(normalize(query))
        rows=db.execute(sql+" ORDER BY rowid LIMIT ?",(*args,limit+1)).fetchall()
        items=[{"chave":r["chave"],"id":r["id_original"],"descricao":r["descricao"],"campos":json.loads(r["campos"]),"estado":r["estado"]} for r in rows[:limit]]
        return {"itens":items,"proximo":rows[limit-1]["rowid"] if len(rows)>limit else None}
