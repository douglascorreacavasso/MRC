"""Laboratório de probabilidade local. JSON declarativo, sem execução de código."""
import argparse
import concurrent.futures as cf
import contextlib
import hashlib
import itertools
import json
import math
import os
import sqlite3
import shutil
import sys
import time
import tempfile

try:
    from . import auditoria_temporal as auditoria
    from . import motor_condicional as condicional
    from . import projetos_locais as projetos
    from . import aprendizado_local as aprendizado
    from . import autoquestionamento as autoquest
    from . import protocolos_cientificos as protocolos
except ImportError:
    import auditoria_temporal as auditoria
    import motor_condicional as condicional
    import projetos_locais as projetos
    import aprendizado_local as aprendizado
    import autoquestionamento as autoquest
    import protocolos_cientificos as protocolos
from pathlib import Path

ROOT = Path(os.environ.get("MRC_PROGRAM_ROOT",str(Path(__file__).resolve().parents[1]))).resolve()
MEGA_DATA = Path(os.environ.get("MRC_MEGA_DATA",str(ROOT/"pesquisas"/"MEGA_REAL"))).resolve()
HOME = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local/share"))) / "MRC" / "calculos"
CHUNK = 50000
MAX_TASKS = 1000000
MAX_SAMPLES = 1000000000
MAX_BYTES = 32 * 1024 * 1024
MAX_EXPANDED_BYTES = 2 * 1024**3
RESERVE_BYTES = 256 * 1024**2
OPS = {"formula", "binomial", "hipergeometrica", "simular_binomial", "simular_hipergeometrica", "frequencia", "auditoria_temporal", "padrao_condicional", "analise_fonte", "cruzar_fontes", "cruzar_audiovisual", "cruzar_entidades", "protocolo_permutacao", "curvatura_series", "curvatura_series_v2"}
MODES = {"auto", "cpu", "gpu", "hibrido"}

def canonical(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

def integer(x, lo, hi, name):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError(f"{name}: inteiro entre {lo} e {hi}")
    return x

def number(x, lo, hi, name):
    if type(x) not in (int, float) or not lo <= x <= hi or not math.isfinite(x):
        raise ValueError(f"{name}: número finito entre {lo} e {hi}")
    return x

def validate_task(t):
    if not isinstance(t, dict):
        raise ValueError("cada cálculo deve ser um objeto")
    op = t.get("operacao")
    if op not in OPS:
        raise ValueError(f"operação não suportada: {op}. Para cálculo novo use \"expressao\" (fórmula livre); "
                         f"operações prontas: {', '.join(sorted(OPS))}")   # MRC-PATCH-0121-FORMULA-MSG
    keys = {"operacao", "nome"}
    if "nome" in t and (not isinstance(t["nome"], str) or len(t["nome"]) > 160):
        raise ValueError("nome inválido")
    if op == "formula":                         # MRC-PATCH-0121-FORMULA-VALIDAR
        return _formulas().validar(t)
    if op == "curvatura_series_v2":
        return _curvatura_v2().validar(t)
    if op == "curvatura_series":
        return _curvatura().validar(t)
    if op == "protocolo_permutacao":
        return protocolos.validate(t)
    if op == "cruzar_entidades":
        return projetos.validate_paired(t)
    if op == "cruzar_audiovisual":
        return projetos.validate_media_cross(t)
    if op == "cruzar_fontes":
        return projetos.validate_cross(t)
    if op == "analise_fonte":
        return projetos.validate(t)
    if op == "padrao_condicional":
        return condicional.validar(t)
    if op == "auditoria_temporal":
        return auditoria.validar(t)
    if op == "frequencia":
        keys |= {"valores", "limiar"}
        vals = t.get("valores")
        if not isinstance(vals, list) or not 1 <= len(vals) <= 100000:
            raise ValueError("valores: lista de 1 a 100000 números")
        for v in vals:
            number(v, -1e300, 1e300, "valor")
        number(t.get("limiar"), -1e300, 1e300, "limiar")
    else:
        keys |= {"n", "minimo"}
        n = integer(t.get("n"), 0, 1000, "n")
        integer(t.get("minimo"), 0, n, "minimo")
        if op.endswith("binomial"):
            keys.add("p")
            number(t.get("p"), 0, 1, "p")
        else:
            keys |= {"populacao", "favoraveis"}
            N = integer(t.get("populacao"), max(1, n), 100000, "populacao")
            integer(t.get("favoraveis"), 0, N, "favoraveis")
        if op.startswith("simular_"):
            keys |= {"amostras", "semente"}
            integer(t.get("amostras"), 1, MAX_SAMPLES, "amostras")
            integer(t.get("semente", 0), 0, 2**32-1, "semente")
    if set(t) - keys:
        raise ValueError(f"campos desconhecidos: {set(t)-keys}")
    return t

def _curvatura():
    try:
        from . import curvatura_series as motor
    except ImportError:
        import curvatura_series as motor
    return motor


def _curvatura_v2():
    try:
        from . import curvatura_series_v2 as motor
    except ImportError:
        import curvatura_series_v2 as motor
    return motor


def _formulas():
    try:
        from . import formulas_livres as fl
    except ImportError:
        import formulas_livres as fl
    return fl

def expand(doc):
    # MRC-PATCH-0121-EXPAND-LIVRE: aceita "calculos" ou "formulas", qualquer versão e campos descritivos extras;
    # item com "expressao"/"formula" vira operação "formula"; "grupo"/"faixa" do topo valem para as fórmulas.
    if not isinstance(doc, dict):
        raise ValueError("o arquivo deve ser um objeto JSON")
    if doc.get("recursos", "auto") not in MODES:
        raise ValueError("recursos: auto, cpu, gpu ou hibrido")
    items = doc.get("calculos", doc.get("formulas"))
    if isinstance(items, dict):
        items = [{"nome": k, "expressao": v} if isinstance(v, str) else {"nome": k, **v} for k, v in items.items()]
    if not isinstance(items, list) or not items or len(items) > MAX_TASKS:
        raise ValueError("o arquivo precisa de \"calculos\" ou \"formulas\": lista de 1 a 1000000 itens")
    padrao = {k: doc[k] for k in ("grupo", "faixa", "ordem") if k in doc}
    i = 0
    expanded_bytes = 0
    for item in items:
        if isinstance(item, str):
            item = {"expressao": item}
        if isinstance(item, dict) and "operacao" not in item and ("expressao" in item or "formula" in item):
            item = {"operacao": "formula", **{k: v for k, v in item.items() if k != "formula"},
                    "expressao": item.get("expressao", item.get("formula"))}
        if isinstance(item, dict) and item.get("operacao") == "formula":
            item = {**padrao, **item}
            grade_f = item.pop("grade", {}) or {}
            fixos = {k: v for k, v in grade_f.items() if k in ("grupo", "faixa")}
            livres = {k: v for k, v in grade_f.items() if k not in fixos}
            if not isinstance(livres, dict) or any(not isinstance(v, list) or not v or len(v) > 10000 for v in livres.values()):
                raise ValueError("grade da fórmula: cada parâmetro com lista de 1 a 10000 valores")
            item.update({k: (v if isinstance(v, list) else [v]) for k, v in fixos.items()})
            base_par = dict(item.get("parametros") or {})
            nomes = sorted(livres)
            size = math.prod(len(livres[k]) for k in nomes) if nomes else 1
            if i + size > MAX_TASKS:
                raise ValueError("mais de um milhão de cálculos expandidos")
            for valores in (itertools.product(*(livres[k] for k in nomes)) if nomes else [()]):
                spec = {**item, "parametros": {**base_par, **dict(zip(nomes, valores))}}
                if not spec["parametros"]:
                    spec.pop("parametros")
                spec = validate_task(spec)
                i += 1
                encoded = canonical(spec)
                expanded_bytes += len(encoded.encode("utf-8"))
                if expanded_bytes > MAX_EXPANDED_BYTES:
                    raise ValueError("grade excede 2 GiB de instruções expandidas; divida em filas menores")
                yield i, encoded
            continue
        if not isinstance(item, dict):
            raise ValueError("cálculo inválido")
        t = dict(item)                           # MRC-PATCH-0121-EXPAND-LIVRE-B
        grid = t.pop("grade", {})
        if not isinstance(grid, dict) or len(grid) > 8:
            raise ValueError("grade inválida")
        if set(grid) - {"n", "minimo", "p", "populacao", "favoraveis", "amostras", "semente", "limiar", "janela", "ordem", "regularizacao"}:
            raise ValueError("parâmetro de grade desconhecido")
        if any(not isinstance(v, list) or not v or len(v) > 10000 for v in grid.values()):
            raise ValueError("cada eixo de grade precisa de 1 a 10000 valores")
        grid = dict(sorted(grid.items()))
        size = math.prod(map(len, grid.values()))
        if i + size > MAX_TASKS:
            raise ValueError("mais de um milhão de cálculos expandidos")
        for values in itertools.product(*grid.values()):
            spec = validate_task({**t, **dict(zip(grid, values))})
            i += 1
            encoded = canonical(spec)
            expanded_bytes += len(encoded.encode("utf-8"))
            if expanded_bytes > MAX_EXPANDED_BYTES:
                raise ValueError("grade excede 2 GiB de instruções expandidas; divida em filas menores")
            yield i, encoded

def connect(path):
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    return db

def job_path(job):
    if not isinstance(job,str) or len(job) != 64 or any(c not in "0123456789abcdef" for c in job):
        raise ValueError("ID inválido")
    return HOME / job

def signature(spec):
    """Identidade estrutural declarativa, não equivalência algébrica geral."""
    obj=dict(spec); obj.pop("nome",None)
    if obj["operacao"].startswith("simular_"): obj.setdefault("semente",0)
    if "p" in obj: obj["p"]=float(obj["p"]) or 0.0
    if "limiar" in obj: obj["limiar"]=float(obj["limiar"]) or 0.0
    if obj["operacao"]=="frequencia": obj["valores"]=[float(v) or 0.0 for v in obj["valores"]]
    return hashlib.sha256(canonical(obj).encode()).hexdigest()

def submit(project, doc):
    if isinstance(doc,dict) and "faltam_301_a_3096_alvo_das_levas_6_e_7" in doc:
        raise ValueError("Este arquivo é o MAPA de cobertura (relatório), não um cálculo. Importe só os arquivos MRC_LEVA_6 e MRC_LEVA_7.")
    # MRC-PATCH-0121-CATALOGO-V1: catálogos (tipo "catalogo_*") vão para o adaptador mesmo com versao 1
    # MRC-PATCH-0121-ROTA-SUBMIT: catálogo de eixos (qualquer tipo/versão) → adaptador; lista de cálculos/fórmulas → fila
    eixos_soltos=isinstance(doc,dict) and any(isinstance(doc.get(k),dict) for k in ("eixos","perfis","astral","eixos_astrais","eixos_astrais_complementares"))
    lista=isinstance(doc,dict) and ("calculos" in doc or "formulas" in doc)
    if isinstance(doc,dict) and not lista and (doc.get("versao")==2 or str(doc.get("tipo","")).startswith("catalogo_") or eixos_soltos):
        try:
            from . import catalogos_mrc as catalogos
        except ImportError:
            import catalogos_mrc as catalogos
        return catalogos.submit_manifest(sys.modules[__name__],project,doc)
    if not isinstance(project, str) or not 1 <= len(project.strip()) <= 160:
        raise ValueError("projeto inválido")
    project = project.strip()
    payload = canonical(doc)
    job = hashlib.sha256(canonical([project, doc]).encode()).hexdigest()
    folder = job_path(job)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "job.sqlite"
    with contextlib.closing(connect(path)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, spec TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, hits INTEGER NOT NULL DEFAULT 0, result TEXT)")
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM meta WHERE k='project'").fetchone():
                return job
            db.execute("CREATE TEMP TABLE IF NOT EXISTS assinaturas (hash TEXT PRIMARY KEY)")
            rows = expand(doc)
            count = 0
            while True:
                if shutil.disk_usage(folder).free < RESERVE_BYTES:
                    raise ValueError("espaço livre insuficiente; importação revertida")
                # Lotes de importação limitados também pelo tamanho, não apenas pelo número de linhas.
                batch = []
                batch_bytes = 0
                for row in itertools.islice(rows, 1000):
                    batch.append(row)
                    batch_bytes += len(row[1].encode("utf-8"))
                    if batch_bytes >= 8*1024**2:
                        break
                if not batch:
                    break
                # Nome não altera a identidade matemática; semente omitida equivale a zero.
                signatures=[]
                for _, spec in batch:
                    obj=json.loads(spec); obj.pop("nome",None)
                    if obj["operacao"] in ("analise_fonte","cruzar_fontes","cruzar_audiovisual","cruzar_entidades","protocolo_permutacao") and obj["projeto"]!=project:
                        raise ValueError("Fonte vinculada a outro projeto")
                    signatures.append((signature(obj),))
                try:
                    db.executemany("INSERT INTO assinaturas VALUES (?)",signatures)
                except sqlite3.IntegrityError as exc:
                    raise ValueError("cálculos equivalentes repetidos nesta fila; remova a duplicação") from exc
                db.executemany("INSERT INTO tasks(id,spec) VALUES (?,?)", batch)
                count += len(batch)
            db.executemany("INSERT INTO meta VALUES (?,?)", [
                ("project", project), ("mode", doc.get("recursos", "auto")), ("total", str(count)),
                ("state", "pronto"), ("pause", "0"), ("backend", "não iniciado"),
                ("finished", "0"), ("samples", "0"), ("updated", str(time.time()))])
        (folder / "instrucoes.json").write_text(payload, encoding="utf-8")
    return job

def meta(db):
    return dict(db.execute("SELECT k,v FROM meta").fetchall())

def put(db, **values):
    db.executemany("INSERT INTO meta VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
                   [(k, str(v)) for k,v in values.items()])

def status(job):
    folder = job_path(job)
    if not (folder / "job.sqlite").is_file():
        raise ValueError("trabalho inexistente")
    with contextlib.closing(connect(folder / "job.sqlite")) as db:
        m = meta(db)
        if "project" not in m:
            raise ValueError("trabalho ainda não importado")
        row = db.execute("SELECT id,spec,done FROM tasks WHERE id=? AND result IS NULL", (int(m["finished"])+1,)).fetchone()
        m.update(id=job, total=int(m["total"]), finished=int(m["finished"]), samples=int(m["samples"]),
                 current_id=row["id"] if row else None, current_samples=row["done"] if row else 0)
        if row:
            spec = json.loads(row["spec"])
            m["current_target"] = spec.get("amostras", 0)
            m["current_op"] = spec["operacao"]
        return m

def jobs(project=None):
    result = []
    for folder in HOME.glob("*"):
        try:
            s = status(folder.name)
            if project is None or s["project"] == project:
                result.append(s)
        except (ValueError, OSError, sqlite3.Error):
            continue
    return sorted(result, key=lambda s: float(s["updated"]), reverse=True)

@contextlib.contextmanager
def worker_lock(folder):
    with (folder / "worker.lock").open("a+b") as f:
        f.seek(0, 2)
        if f.tell() == 0:
            f.write(b"0"); f.flush()
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            f.seek(0)
            if os.name == "nt":
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

def exact(t):
    op = t["operacao"]
    if op == "formula":                         # MRC-PATCH-0121-FORMULA-EXATO
        return _formulas().avaliar(sys.modules[__name__], t)
    if op == "curvatura_series_v2":
        return _curvatura_v2().avaliar(t)
    if op == "curvatura_series":
        return _curvatura().avaliar(t)
    if op == "protocolo_permutacao":
        return protocolos.run(sys.modules[__name__],t)
    if op == "cruzar_entidades":
        return projetos.cross_paired(sys.modules[__name__],t)
    if op == "cruzar_audiovisual":
        return projetos.media_cross(sys.modules[__name__],t)
    if op == "cruzar_fontes":
        return projetos.cross(sys.modules[__name__],t)
    if op == "analise_fonte":
        return projetos.analyze(sys.modules[__name__],t)
    if op == "padrao_condicional":
        return condicional.avaliar(t)
    if op == "auditoria_temporal":
        return auditoria.avaliar(t)
    if op == "frequencia":
        vals = t["valores"]
        hits = sum(v >= t["limiar"] for v in vals)
        return {"probabilidade_empirica": hits/len(vals), "favoraveis": hits, "observacoes": len(vals)}
    n, k = t["n"], t["minimo"]
    if op.endswith("binomial"):
        p = t["p"]
        if k == 0 or p == 1:
            q = 1.0
        elif p == 0:
            q = 0.0
        else:
            # Log-PMF evita underflow intermediário para n grande.
            q = math.fsum(math.exp(math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*math.log(p)+(n-i)*math.log1p(-p)) for i in range(k,n+1))
    else:
        N, K = t["populacao"], t["favoraveis"]
        lo, hi = max(k, n-(N-K), 0), min(n,K)
        q = sum(math.comb(K,i)*math.comb(N-K,n-i) for i in range(lo,hi+1))/math.comb(N,n)
    return {"probabilidade_teorica": min(1., max(0., q)), "evento": "X >= minimo"}

def wilson(hits,n):
    p=hits/n; z=1.959963984540054; d=1+z*z/n
    centro=(p+z*z/(2*n))/d
    raio=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0.,centro-raio),min(1.,centro+raio)]

def seed_for(t, offset, backend):
    return int.from_bytes(hashlib.sha256(canonical([t.get("semente",0),offset,backend]).encode()).digest()[:4],"little")

def cpu_chunk(t, offset, count):
    import numpy as np
    rng = np.random.default_rng(seed_for(t, offset, "cpu"))
    n = t["n"]
    if t["operacao"] == "simular_binomial":
        x = rng.binomial(n,t["p"],size=count)
    else:
        K,N = t["favoraveis"],t["populacao"]
        x = rng.hypergeometric(K,N-K,n,size=count) if n else np.zeros(count,dtype=int)
    return int((x >= t["minimo"]).sum())

def gpu_probe():
    try:
        import cupy as cp
        if cp.cuda.runtime.getDeviceCount() < 1:
            return None
        cp.zeros(1).sum().item()
        return cp
    except Exception:
        return None

def gpu_chunk(t, offset, count, cp):
    # Vetores de tamanho limitado; amostragem sem reposição por probabilidade condicional.
    rng = cp.random.RandomState(seed_for(t,offset,"gpu"))
    x = cp.zeros(count,dtype=cp.int32)
    n = t["n"]
    if t["operacao"] == "simular_binomial":
        for _ in range(n):
            x += (rng.random_sample(count) < t["p"])
    else:
        K,N = t["favoraveis"],t["populacao"]
        for i in range(n):
            x += (rng.random_sample(count) < (K-x)/(N-i))
    return int((x >= t["minimo"]).sum().item())

def audit_duplicates(project):
    """Somente leitura das filas. Índice descartável em disco, sem alterar resultados."""
    if not isinstance(project,str) or not 1<=len(project)<=160: raise ValueError("projeto inválido")
    HOME.mkdir(parents=True,exist_ok=True)
    lockdir=HOME/".auditoria"; lockdir.mkdir(exist_ok=True)
    with worker_lock(lockdir) as own:
        if not own: raise ValueError("Já existe uma auditoria de duplicidades em execução")
        rows=sorted(jobs(project),key=lambda x:(x["total"],x["id"]))
        examples=[]; summaries=[]; excluded=[]; seen=0; duplicates=0
        with tempfile.TemporaryDirectory(prefix="mrc-auditoria-",dir=lockdir) as tmp:
            with contextlib.closing(connect(Path(tmp)/"indice.sqlite")) as index:
                index.execute("PRAGMA cache_size=-8192")
                index.execute("CREATE TABLE sig(hash TEXT PRIMARY KEY, job TEXT NOT NULL, task INTEGER NOT NULL)")
                for row in rows:
                    jid=row["id"]
                    if row.get("kind") in ("perfis","ideias","periodos_astrais","cobertura"):
                        excluded.append({"id":jid,"arquivo":row.get("filename",jid[:12]),"tipo":row["kind"],"total":row["total"]})
                        continue
                    count=repeat=0
                    path=job_path(jid)/"job.sqlite"
                    with contextlib.closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=30)) as src:
                        for task,spec in src.execute("SELECT id,spec FROM tasks ORDER BY id"):
                            if seen%10000==0 and shutil.disk_usage(HOME).free<RESERVE_BYTES:
                                raise ValueError("Espaço insuficiente para auditoria; filas preservadas")
                            key=signature(json.loads(spec))
                            cur=index.execute("INSERT OR IGNORE INTO sig VALUES (?,?,?)",(key,jid,task))
                            seen+=1; count+=1
                            if not cur.rowcount:
                                duplicates+=1;repeat+=1
                                if len(examples)<20:
                                    first=index.execute("SELECT job,task FROM sig WHERE hash=?",(key,)).fetchone()
                                    examples.append({"primeira_fila":first[0],"primeira_instrucao":first[1],"fila_repetida":jid,"instrucao_repetida":task,"assinatura":key})
                            if seen%10000==0:index.commit()
                    index.commit()
                    summaries.append({"id":jid,"arquivo":row.get("filename",jid[:12]),"instrucoes":count,"repetidas":repeat})
        return {"projeto":project,"instrucoes_verificadas":seen,"assinaturas_distintas":seen-duplicates,"repeticoes":duplicates,"arquivos":summaries,"excluidos":excluded,"exemplos":examples,"escopo":"JSON v1: igualdade estrutural normalizada; não compara equivalência algébrica, resultados, catálogos v2 ou hipóteses TXT. Não elimina nem altera filas."}

def queue_open():
    HOME.mkdir(parents=True,exist_ok=True)
    db=connect(HOME/"filas_ativas.sqlite")
    db.execute("CREATE TABLE IF NOT EXISTS initialized(project TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS entries(project TEXT NOT NULL,job TEXT NOT NULL,created REAL,PRIMARY KEY(project,job))")
    return db

def queue_init(project):
    if not isinstance(project,str) or not 1<=len(project)<=160: raise ValueError("projeto inválido")
    with contextlib.closing(queue_open()) as db,db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM initialized WHERE project=?",(project,)).fetchone(): return
        old=batch_folder(project)/"batch.json"
        active=set(ler_json_robusto(old).get("jobs",[])) if old.is_file() else set()   # MRC-PATCH-0121-LEITURA-C
        for j in jobs(project):
            if j["state"]!="concluido" or j["id"] in active:
                db.execute("INSERT OR IGNORE INTO entries VALUES (?,?,?)",(project,j["id"],time.time()))
        db.execute("INSERT INTO initialized VALUES (?)",(project,))

def queue_add(project,job):
    queue_init(project)
    if status(job)["project"]!=project: raise ValueError("Fila de outro projeto")
    with contextlib.closing(queue_open()) as db,db:
        db.execute("INSERT OR IGNORE INTO entries VALUES (?,?,?)",(project,job,time.time()))

def queue_rows(project):
    queue_init(project)
    with contextlib.closing(queue_open()) as db:
        ids=[r[0] for r in db.execute("SELECT job FROM entries WHERE project=?",(project,))]
    return [status(j) for j in ids]

def archive_settled_queues():
    """MRC 0.1.13: na abertura do aplicativo, a lista atual de cada projeto começa vazia.
    A lista mostra somente o que foi importado desde a abertura. Bancos das filas, progresso
    parcial, biblioteca e resultados permanecem em disco: reimportar o mesmo arquivo retoma do
    ponto salvo. Com processamento ativo (trava global ocupada ou lote em andamento), nada é limpo."""
    HOME.mkdir(parents=True,exist_ok=True)
    global_folder=HOME/".executor";global_folder.mkdir(exist_ok=True)
    with worker_lock(global_folder) as free:
        if not free:return 0
        with contextlib.closing(queue_open()) as db:
            listed={r[0] for r in db.execute("SELECT DISTINCT project FROM entries")}
        count=0
        for project in sorted(listed|{j["project"] for j in jobs()}):
            queue_init(project)
            batch=batch_status(project)
            if batch and batch["state"] in ("iniciando","executando"):continue
            with contextlib.closing(queue_open()) as db,db:
                db.execute("BEGIN IMMEDIATE")
                count+=db.execute("DELETE FROM entries WHERE project=?",(project,)).rowcount
            previous=batch_folder(project)/"batch.json"
            if previous.is_file():previous.replace(previous.with_name("batch-"+str(time.time_ns())+".json"))
        return count

def queue_clear(project):
    queue_init(project)
    global_folder=HOME/".executor";global_folder.mkdir(exist_ok=True)
    with worker_lock(global_folder) as free:
        if not free: raise ValueError("Aguarde ou pause o processamento ativo")
        with contextlib.closing(queue_open()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            ids=[r[0] for r in db.execute("SELECT job FROM entries WHERE project=?",(project,))]
            if any(status(j)["state"]!="concluido" and status(j).get("kind")!="ideias" for j in ids):
                raise ValueError("Há instruções não concluídas; a lista não será limpa.")
            db.execute("DELETE FROM entries WHERE project=?",(project,))
        # Arquiva metadados do lote para não mostrar a barra da rodada anterior.
        previous=batch_folder(project)/"batch.json"
        if previous.is_file():previous.replace(previous.with_name("batch-"+str(time.time_ns())+".json"))
        # A lista é independente das filas e das evidências; nenhum resultado é apagado.
    return len(ids)

def batch_folder(project):
    if not isinstance(project,str) or not 1<=len(project)<=160: raise ValueError("projeto inválido")
    folder=HOME/".lotes"/hashlib.sha256(project.encode()).hexdigest()
    folder.mkdir(parents=True,exist_ok=True)
    return folder

# MRC-PATCH-0121-LOTE-ROBUSTO: no Windows, renomear por cima de um arquivo que outro processo está lendo dá
# PermissionError (WinError 5). Antes isso derrubava o trabalhador do lote. Agora: temporário único por processo,
# várias tentativas com espera, e por último gravação direta (os leitores toleram leitura parcial e tentam de novo).
def _gravar_json_robusto(target,texto,tentativas=40):
    temp=target.with_name(f"{target.stem}.{os.getpid()}.{time.time_ns()}.tmp")
    temp.write_text(texto,encoding="utf8")
    atraso=0.02
    for _ in range(tentativas):
        try:
            os.replace(temp,target);return True
        except PermissionError:
            time.sleep(atraso);atraso=min(atraso*1.5,0.3)
    for _ in range(tentativas):
        try:
            target.write_text(texto,encoding="utf8");break
        except PermissionError:
            time.sleep(0.1)
    else:
        print("aviso: estado do lote não gravado agora (arquivo ocupado); próxima gravação atualiza",flush=True)
    with contextlib.suppress(OSError):
        temp.unlink()
    return False

def ler_json_robusto(path,tentativas=30):
    erro=None
    for _ in range(tentativas):
        try:
            return json.loads(path.read_text(encoding="utf8"))
        except (PermissionError,ValueError) as exc:
            erro=exc;time.sleep(0.05)
    raise erro

def write_batch(project,data):
    target=batch_folder(project)/"batch.json"
    data={**data,"updated":time.time()}
    _gravar_json_robusto(target,canonical(data))
    return data

def batch_status(project):
    folder=batch_folder(project); target=folder/"batch.json"
    if not target.is_file(): return None
    data=ler_json_robusto(target)   # MRC-PATCH-0121-LEITURA-A
    if data["state"] in ("iniciando","executando","aguardando") and time.time()-data["updated"]>15:
        with worker_lock(folder) as owned:
            if owned: data={**data,"state":"interrompido","error":"Lote sem trabalhador ativo; clique Calcular para retomar."}
    data["pause_requested"]=(folder/"pause.request").is_file() and data["state"] in ("iniciando","executando","aguardando")
    return data

def pause_batch(project):
    folder=batch_folder(project)
    data=batch_status(project)
    if not data or data["state"] not in ("iniciando","executando","aguardando"): return False
    # Marcador independente: não disputa a gravação do estado pelo trabalhador.
    (folder/"pause.request").touch()
    # Releia após o marcador para acompanhar eventual troca de arquivo.
    data=batch_status(project)
    job=data.get("current") if data else None
    if job:
        with contextlib.closing(connect(job_path(job)/"job.sqlite")) as db,db:
            if meta(db)["state"]!="concluido": put(db,pause=1)
    return True

def prepare_batch(project):
    """0.1.15: "Calcular todos" com outro cálculo rodando não é recusado: o lote fica
    "aguardando" e começa sozinho assim que o cálculo atual terminar."""
    folder=batch_folder(project)
    global_folder=HOME/".executor";global_folder.mkdir(parents=True,exist_ok=True)
    old=batch_status(project)
    if old and old["state"] in ("iniciando","executando","aguardando"): raise ValueError("Lote já iniciado")
    pending=sorted((s for s in queue_rows(project) if s.get("kind")!="ideias" and s["state"]!="concluido"),key=lambda s:(s["total"],s["id"]))
    if not pending: raise ValueError("Nenhuma fila executável pendente")
    with worker_lock(global_folder) as free:
        pass
    (folder/"pause.request").unlink(missing_ok=True)
    return write_batch(project,{"project":project,"jobs":[s["id"] for s in pending],"totals":[s["total"] for s in pending],"done":0,
                                "state":"iniciando" if free else "aguardando","error":"" if free else "Aguardando o cálculo em andamento terminar; o lote começa sozinho.","current":None})

def process_batch(project):
    folder=batch_folder(project)
    with worker_lock(folder) as owner:
        if not owner:return
        target=folder/"batch.json"
        if not target.is_file():return
        data=ler_json_robusto(target)   # MRC-PATCH-0121-LEITURA-B
        if data["state"] not in ("iniciando","aguardando"):return
        global_folder=HOME/".executor";global_folder.mkdir(parents=True,exist_ok=True)
        while True:
            with worker_lock(global_folder) as free:
                if free:
                    _run_batch(project,folder,data);return
            # Outro cálculo ainda roda: espera em vez de desistir (mantém o lote vivo na tela).
            if (folder/"pause.request").exists():
                write_batch(project,{**data,"state":"pausado","current":None});return
            data=write_batch(project,{**data,"state":"aguardando","error":"Aguardando o cálculo em andamento terminar; o lote começa sozinho."})
            time.sleep(3)

def _run_batch(project,folder,data):
    data=write_batch(project,{**data,"state":"executando","error":""})
    try:
        while True:
            # Reavalia a fila entre arquivos; novas importações entram por quantidade.
            remaining=sorted((j for j in queue_rows(project) if j.get("kind")!="ideias" and j["state"]!="concluido"),key=lambda j:(j["total"],j["id"]))
            done_ids=[jid for jid in data["jobs"] if status(jid)["state"]=="concluido"]
            ids=done_ids+[j["id"] for j in remaining]
            data=write_batch(project,{**data,"jobs":ids,"totals":[status(jid)["total"] for jid in ids],"done":len(done_ids)})
            if not remaining:break
            job=remaining[0]["id"]
            if (folder/"pause.request").exists():
                write_batch(project,{**data,"state":"pausado","current":None});return
            s=status(job)
            if s["project"]!=project or s.get("kind")=="ideias": raise ValueError("Fila incompatível com o lote")
            if s["state"]!="concluido":
                data=write_batch(project,{**data,"current":job})
                with contextlib.closing(connect(job_path(job)/"job.sqlite")) as db,db: put(db,pause=0)
                if (folder/"pause.request").exists():
                    write_batch(project,{**data,"state":"pausado"});return
                process_one(job)
                s=status(job)
                if s["state"]!="concluido":
                    write_batch(project,{**data,"state":s["state"] if s["state"] in ("pausado","erro","bloqueado") else "interrompido","error":s.get("error","")});return
            data=write_batch(project,{**data,"done":data["done"]+1})
        write_batch(project,{**data,"state":"concluido","current":None})
    except Exception as exc:
        write_batch(project,{**data,"state":"erro","error":str(exc)});raise

def process(job):
    folder = job_path(job)
    # Uma fila pesada por vez evita multiplicar threads e alocações CUDA.
    global_folder=HOME/".executor"
    global_folder.mkdir(parents=True,exist_ok=True)
    with worker_lock(global_folder) as global_owned:
        if not global_owned:
            with worker_lock(folder) as own:
                if own:
                    with contextlib.closing(connect(folder/"job.sqlite")) as db,db:
                        if meta(db).get("state")!="concluido":
                            put(db,state="bloqueado",error="Outra fila pesada está em execução; retome após terminar ou pausar.",updated=time.time())
            return
        return process_one(job)

def process_one(job):
    with aprendizado.observe(sys.modules[__name__],job):
        return process_core(job)

def process_core(job):
    folder = job_path(job)
    initial = status(job)
    if initial.get("kind") == "ideias":
        raise ValueError("hipóteses textuais precisam de fórmula declarativa ou adaptador")
    if initial.get("kind") == "periodos_astrais":
        try:
            from . import periodos_mega as periodos
        except ImportError:
            import periodos_mega as periodos
        return periodos.process(sys.modules[__name__],job)
    if initial.get("kind") == "cobertura":
        try:
            from . import cobertura_mega as cobertura
        except ImportError:
            import cobertura_mega as cobertura
        return cobertura.process(sys.modules[__name__],job)
    if initial.get("kind") == "perfis":
        try:
            from . import catalogos_mrc as catalogos
        except ImportError:
            import catalogos_mrc as catalogos
        return catalogos.process_profiles(sys.modules[__name__],job)
    with worker_lock(folder) as owned:
        if not owned:
            return
        with contextlib.closing(connect(folder / "job.sqlite")) as db:
            m = meta(db)
            if m["state"] == "concluido":
                return
            mode = m["mode"]
            cp = gpu_probe() if mode != "cpu" else None
            chosen = ("hibrido" if cp is not None else "cpu") if mode == "auto" else mode
            if mode == "auto" and int(m["samples"]) and m.get("backend") in ("cpu","gpu","hibrido"):
                chosen = m["backend"]
            try:
                if chosen in ("gpu","hibrido") and cp is None:
                    raise RuntimeError("GPU solicitada, mas CuPy/CUDA não está disponível. Use CPU ou instale o suporte.")
                # Preserva a política de backend entre checkpoints.
                prior = m.get("backend")
                if int(m["samples"]) and prior in MODES and prior != chosen:
                    raise RuntimeError("Backend mudou; restaure o ambiente anterior para retomar sem alterar a amostragem.")
                workers = int(m.get("workers", max(1, min(32, os.cpu_count() or 1))))
                with db:
                    put(db,state="executando",backend=chosen,workers=workers,pid=os.getpid(),updated=time.time(),error="")
                with cf.ThreadPoolExecutor(max_workers=workers) as pool:
                    for task_id in range(int(m["finished"])+1, int(m["total"])+1):
                        if task_id % 100 == 1 and shutil.disk_usage(folder).free < RESERVE_BYTES:
                            with db: put(db,state="pausado",error="Pouco espaço livre. Libere armazenamento e retome.",updated=time.time())
                            return
                        row = db.execute("SELECT * FROM tasks WHERE id=?",(task_id,)).fetchone()
                        t = json.loads(row["spec"])
                        done,hits = row["done"],row["hits"]
                        target = t.get("amostras",0)
                        if meta(db)["pause"] == "1":
                            with db: put(db,state="pausado",updated=time.time())
                            return
                        while done < target:
                            if shutil.disk_usage(folder).free < RESERVE_BYTES:
                                with db: put(db,state="pausado",error="Pouco espaço livre. Libere armazenamento e retome.",updated=time.time())
                                return
                            parts = []
                            offset = done
                            width = 1 if chosen == "gpu" else workers + int(chosen == "hibrido")
                            for j in range(width):
                                if offset >= target: break
                                count = min(CHUNK,target-offset)
                                use_gpu = chosen == "gpu" or (chosen == "hibrido" and j == 0)
                                parts.append((offset,count,use_gpu))
                                offset += count
                            futures = [pool.submit(cpu_chunk,t,o,c) for o,c,g in parts if not g]
                            gpu_hits = sum(gpu_chunk(t,o,c,cp) for o,c,g in parts if g)
                            new_hits = gpu_hits + sum(f.result() for f in futures)
                            delta = offset-done
                            done,hits = offset,hits+new_hits
                            with db:
                                db.execute("UPDATE tasks SET done=?,hits=? WHERE id=?",(done,hits,task_id))
                                db.execute("UPDATE meta SET v=CAST(v AS INTEGER)+? WHERE k='samples'",(delta,))
                                put(db,updated=time.time())
                            if meta(db)["pause"] == "1":
                                with db: put(db,state="pausado",updated=time.time())
                                return
                        if target:
                            p = hits/target
                            result = {"amostras":target,"favoraveis":hits,"estimativa":p,
                                      "erro_padrao_estimado":math.sqrt(p*(1-p)/target),
                                      "intervalo_wilson_95":wilson(hits,target),
                                      **exact(t)}
                        else:
                            result = exact(t)
                        with db:
                            db.execute("UPDATE tasks SET result=? WHERE id=?",(canonical(result),task_id))
                            put(db,finished=task_id,updated=time.time())
                with db: put(db,state="concluido",updated=time.time())
            except Exception as exc:
                with db: put(db,state="erro",error=str(exc),updated=time.time())
                raise

def main():
    parser = argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--worker");group.add_argument("--batch")
    args = parser.parse_args()
    if args.batch: process_batch(args.batch)
    else: process(args.worker)

if __name__ == "__main__":
    main()


# ------------------------------------------------------------------ 0.1.20: só calcula com o programa aberto
BATIMENTO_S = 10            # o servidor do aplicativo marca presença a cada 10 s
TOLERANCIA_S = 90           # sem batimento por 90 s = programa fechado


def _batimento():
    return HOME / ".programa_aberto"


def marcar_aberto():
    HOME.mkdir(parents=True, exist_ok=True)
    _batimento().write_text(str(time.time()), encoding="utf8")


def programa_aberto(tolerancia=TOLERANCIA_S):
    try:
        return time.time() - _batimento().stat().st_mtime < tolerancia
    except OSError:
        return False


def exige_programa_aberto():
    """Só vale para cálculos abertos pelo aplicativo desktop (variável MRC_INSTANCE); testes e linha de comando livres."""
    return bool(os.environ.get("MRC_INSTANCE"))


def pausar_por_fechamento(job=None, project=None):
    """Pede pausa com checkpoint, marcando o motivo para retomar sozinho quando o programa abrir de novo."""
    if job:
        with contextlib.closing(connect(job_path(job) / "job.sqlite")) as db, db:
            put(db, pause="1", pausa_motivo="programa_fechado", updated=time.time())
    if project:
        pasta = batch_folder(project)
        (pasta / "pause.request").touch()
        (pasta / "pausado_por_fechamento").touch()


def vigiar_programa(job=None, project=None):
    """Linha de vigia dentro do trabalhador: se o aplicativo fechar, pausa no próximo checkpoint."""
    import threading
    if not exige_programa_aberto():
        return None

    def laco():
        while True:
            time.sleep(BATIMENTO_S)
            if not programa_aberto():
                try:
                    pausar_por_fechamento(job, project)
                    print("vigia: programa fechado — checkpoint de pausa gravado; encerrando o trabalhador", flush=True)
                except Exception as exc:          # nunca derruba o cálculo por causa da vigia
                    print("vigia: pausa não registrada:", exc, flush=True)
                # MRC-PATCH-0121-FILHO-ORFAO
                try:                              # encerra os filhos do Pool antes de sair (nenhum fica órfão)
                    import multiprocessing as _mp
                    for _p in _mp.active_children():
                        try:
                            _p.terminate()
                        except Exception:
                            pass
                    for _p in _mp.active_children():
                        _p.join(2)
                except Exception:
                    pass
                os._exit(0)   # 0.1.21: fechar o programa fecha TODAS as execuções dele (nada fica aberto)
    t = threading.Thread(target=laco, name="mrc-vigia-programa", daemon=True)
    t.start()
    return t


def retomar_fechados():
    """Na abertura: tira a pausa automática de quem parou porque o programa fechou (o ciclo automático retoma)."""
    n = 0
    for s in jobs():
        if str(s.get("pause")) == "1" and s.get("pausa_motivo") == "programa_fechado":
            with contextlib.closing(connect(job_path(s["id"]) / "job.sqlite")) as db, db:
                put(db, pause="0", pausa_motivo="", updated=time.time())
            n += 1
    # MRC-PATCH-0121-RETOMAR-LOTES: lotes pausados pelo fechamento voltam a andar (a função tinha perdido isto e o return)
    lotes = HOME / ".lotes"
    if lotes.is_dir():
        for marca in lotes.glob("*/pausado_por_fechamento"):
            (marca.parent / "pause.request").unlink(missing_ok=True)
            marca.unlink(missing_ok=True)
            n += 1
    return n

# ------------------------------------------------------------------ 0.1.21: painel "Motor agora" (quem usa o motor, ritmo e previsao)
MOTOR_PARADO_S = 120        # sem atualizar por 2 min com o motor livre = o executando morreu
_ritmo: dict = {}           # id do job -> (tempo, finished, ritmo suavizado); memoria do servidor

def engine_status():
    """Estado do motor para a tela: ocupado ou livre, quem calcula, ritmo e previsao de termino.

    A trava global (HOME/.executor) e a fonte da verdade: ocupada significa que um calculo
    pesado esta em andamento — mesmo que o arquivo nao esteja na lista atual, que comeca
    vazia a cada abertura do programa (0.1.13) e era o motivo da tela parecer travada.
    O job em execucao e o mais recentemente atualizado com state=executando; o ritmo sai da
    progressao de `finished` entre chamadas (a tela consulta a cada 2,5 s) e a previsao e
    (total - finished) / ritmo.
    """
    HOME.mkdir(parents=True, exist_ok=True)
    global_folder = HOME / ".executor"
    global_folder.mkdir(exist_ok=True)
    with worker_lock(global_folder) as livre:
        ocupado = not livre
    agora = time.time()
    todos = jobs()
    vivos = [s for s in todos if s["state"] in ("executando", "iniciando")
             and agora - float(s["updated"]) < MOTOR_PARADO_S * 6]
    atual = max(vivos, key=lambda s: float(s["updated"]), default=None)
    info = {"ocupado": ocupado, "gerado_em": time.strftime("%H:%M:%S"),
            "trabalhando": None, "travados": []}
    if atual:
        finished, total = int(atual["finished"]), int(atual["total"])
        anterior = _ritmo.get(atual["id"])
        ritmo = anterior[2] if anterior else None
        if anterior and finished > anterior[1]:
            instante = (finished - anterior[1]) / max(agora - anterior[0], 1e-9)
            ritmo = instante if not anterior[2] else 0.5 * anterior[2] + 0.5 * instante
            _ritmo[atual["id"]] = (agora, finished, ritmo)
        elif not anterior:
            _ritmo[atual["id"]] = (agora, finished, None)
        faltam = (total - finished) / ritmo if ritmo and ritmo > 0 and total > finished else None
        info["trabalhando"] = {
            "id": atual["id"], "filename": atual.get("filename") or atual["id"][:12],
            "kind": atual.get("kind"), "state": atual["state"], "fase": atual.get("fase", ""),
            "finished": finished, "total": total,
            "percentual": round(100 * finished / max(total, 1), 2),
            "por_segundo": round(ritmo, 2) if ritmo else None,
            "faltam_segundos": int(faltam) if faltam is not None else None,
            "backend": atual.get("backend", ""), "pid": atual.get("pid"),
            "processos": atual.get("processos"), "workers": atual.get("workers"),
            "atualizado": time.strftime("%H:%M:%S", time.localtime(float(atual["updated"]))),
        }
    if not ocupado:
        info["travados"] = [
            {"id": s["id"], "filename": s.get("filename") or s["id"][:12],
             "minutos": int((agora - float(s["updated"])) // 60)}
            for s in todos if s["state"] in ("executando", "iniciando")
            and agora - float(s["updated"]) > MOTOR_PARADO_S]
    return info
