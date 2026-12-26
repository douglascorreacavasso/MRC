"""Atalhos exatos, persistentes e versionados para operadores puros.
Não é rede neural, extrapolação estatística nem reutilização de resultados de fontes externas.
"""
import hashlib,json,sqlite3,sys,time,types
from functools import lru_cache
from contextlib import closing
from pathlib import Path
from collections import OrderedDict
import threading
_LOCK=threading.RLock()
_LRU=OrderedDict()
_LIMIT=4096
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def code_tree(c):
    return {'bytecode':c.co_code.hex(),'names':c.co_names,'vars':c.co_varnames,'flags':c.co_flags,'args':[c.co_argcount,c.co_kwonlyargcount,c.co_posonlyargcount],'consts':[code_tree(x) if isinstance(x,types.CodeType) else repr(x) for x in c.co_consts]}
@lru_cache(maxsize=8)
def engine_fingerprint(code):return digest({'code':code_tree(code),'python':sys.version})
def signature(e,t):
    op=t.get('operacao')
    # Apenas custos relevantes e operações sem estado, dados, sementes ou previsões.
    fields={'binomial':('n','minimo','p'),'hipergeometrica':('n','minimo','populacao','favoraveis')}
    if op not in fields or t.get('n',0)<256:return None
    if set(t)-set(fields[op])-{'operacao','nome'}:return None
    try:version=engine_fingerprint(e.exact.__code__)
    except (AttributeError,ValueError,TypeError):return None
    return digest({'version':version,'schema':1,'op':op,'params':{k:t[k] for k in fields[op]}})
def connect(path):
    db=sqlite3.connect(path,timeout=.2)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS exact_cache(key TEXT PRIMARY KEY,result TEXT NOT NULL,sha TEXT NOT NULL,stamp INTEGER NOT NULL)')
        return db
    except Exception:db.close();raise
def read_db(path,key):
    if not path.is_file():return None
    with closing(connect(path)) as db:
        row=db.execute('SELECT result,sha FROM exact_cache WHERE key=?',(key,)).fetchone()
    if not row:return None
    data=json.loads(row[0])
    if digest(data)!=row[1]:return None
    if set(data)!={'probabilidade_teorica','evento'} or not 0<=data['probabilidade_teorica']<=1 or data['evento']!='X >= minimo':return None
    return data
def put_db(path,key,result):
    path.parent.mkdir(parents=True,exist_ok=True)
    db=connect(path)
    try:
        with db:
            db.execute('INSERT OR REPLACE INTO exact_cache VALUES(?,?,?,?)',(key,canonical(result),digest(result),time.time_ns()))
            db.execute('DELETE FROM exact_cache WHERE key IN (SELECT key FROM exact_cache ORDER BY stamp DESC LIMIT -1 OFFSET ?)',(_LIMIT,))
    finally:db.close()
def remember(k,result):
    _LRU[k]=canonical(result);_LRU.move_to_end(k)
    while len(_LRU)>_LIMIT:_LRU.popitem(last=False)
def execute(e,t,project_dir):
    # Caller validated task through native operator before lookup.
    began=time.perf_counter_ns();key=signature(e,t)
    if key is None:return e.exact(t),{'kind':'calculated','elapsed_ns':time.perf_counter_ns()-began}
    k=(str(project_dir),key)
    with _LOCK:
        if k in _LRU:
            result=json.loads(_LRU[k]);_LRU.move_to_end(k)
            return result,{'kind':'reused_memory','key':key,'elapsed_ns':time.perf_counter_ns()-began}
        path=Path(project_dir)/'atalhos_exatos.sqlite'
        try:result=read_db(path,key)
        except (OSError,sqlite3.Error,ValueError,TypeError):result=None
        if result is not None:
            remember(k,result)
            return result,{'kind':'reused_disk','key':key,'elapsed_ns':time.perf_counter_ns()-began}
        result=e.exact(t);remember(k,result)
        try:put_db(path,key,result)
        except (OSError,sqlite3.Error,ValueError):pass
        return result,{'kind':'calculated','key':key,'elapsed_ns':time.perf_counter_ns()-began}
