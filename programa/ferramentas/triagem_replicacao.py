"""MRC: opt-in ranking of benign table-pattern hypotheses, never a proof or forecast."""
import contextlib
import hashlib
import json
import math
import re
import numpy as np
try:
    from . import padroes_auto as native, aprendizado_local as graph
except ImportError:
    import padroes_auto as native
    import aprendizado_local as graph

METRIC='triagem:tabela-binaria:replicacao-v1'
METHOD='regra_binaria_replicacao'
MIN_SAMPLES=128


def _features(row):
    n,k,nr,kr=[row[x] for x in ('n','k','nr','kr')]
    sign=row['sentido']
    a=sign*(k/n-row['base']);b=sign*(kr/nr-row['base_r'])
    sig=lambda q:min(1.,-math.log10(max(q,1e-12))/8)
    return [max(-1.,min(1.,a*2)),max(-1.,min(1.,b*2)),
            sig(row['q_descoberta']),sig(row['q_reserva']),
            math.log1p(min(n,nr))/math.log1p(4096),
            -min(1.,abs(a-b)*2.)]


def _predict(m,x):
    h=[math.tanh(sum(w*f for w,f in zip(row,x))+bias) for row,bias in zip(m['w'],m['b'])]
    return (1+math.tanh(sum(v*z for v,z in zip(m['v'],h))+m['c']))/2


def _readonly(e,project):
    path=e.HOME/'aprendizado.sqlite'
    if not path.is_file():return None
    import sqlite3
    with contextlib.closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='model'").fetchone():return None
        row=db.execute('SELECT state FROM model WHERE scope=? AND metric=?',('project:'+project,METRIC)).fetchone()
    return json.loads(row[0]) if row else None


def rank(e,project,X,y,*,corte,policy='native'):
    """Preserve native tests, store no data. Discovery and replication must be separate blocks."""
    if policy not in ('native','replication','learned','shadow'):
        raise ValueError('Política inválida.')
    if not isinstance(X,list) or not 120<=len(X)<=4096 or not isinstance(y,list) or len(y)!=len(X):
        raise ValueError('Exija 120 a 4096 linhas binárias pareadas.')
    if not isinstance(X[0],list) or not 1<=len(X[0])<=64:
        raise ValueError('Exija 1 a 64 colunas binárias.')
    q=len(X[0])
    binary=lambda v:type(v) in (int,bool) and v in (0,1)
    if not all(isinstance(r,list) and len(r)==q and all(binary(v) for v in r) for r in X) or not all(binary(v) for v in y):
        raise ValueError('Entradas estritamente binárias e retangulares.')
    if type(corte) is not int or min(corte,len(X)-corte)<60:raise ValueError('Dois blocos de pelo menos 60 linhas.')
    x=np.asarray(X,bool); target=np.asarray(y,bool)
    if len(set(y[:corte]))<2 or len(set(y[corte:]))<2:raise ValueError('Alvo precisa variar em ambos os blocos.')
    candidates=native._regras1({'X':x,'corte':corte,'alvos':{'alvo_operacional':target}})
    # BH includes all submitted predictors (not only the rows retained for triage).
    qd=native._bh([r['p'] for r in candidates]); ps=[]
    for row in candidates:
        v=native._binom_p(row['kr'],row['nr'],row['base_r'],row['sentido'])
        ps.append(float(v))
    qr=native._bh(ps)
    model=_readonly(e,project) if policy in ('learned','shadow') else None
    # Negative family holdout: neural may run in shadow, not replace the baseline.
    used='shadow' if policy=='shadow' and model and model['n']>=MIN_SAMPLES else ('replication' if policy in ('learned','shadow') else policy)
    result=[]
    for i,row in enumerate(candidates):
        if row['n']<10 or row['nr']<10:continue
        r={**row,'q_descoberta':float(qd[i]),'q_reserva':float(qr[i])}
        features=_features(r); r['features']=features
        # ID binds statistical evidence only, not original input rows or the changing model.
        key=json.dumps(r,sort_keys=True,allow_nan=False)
        r['previsao_heuristica']=_predict(model,features) if model and model['n']>=MIN_SAMPLES else None
        r['evidence_id']=hashlib.sha256(key.encode()).hexdigest()
        result.append(r)
    base=lambda r:(max(r['q_descoberta'],r['q_reserva']),-r['features'][1],r['j'])
    if used=='shadow':
        result.sort(key=lambda r:(-r['previsao_heuristica'],base(r)))
    elif used=='replication':result.sort(key=base)
    else:result.sort(key=lambda r:(r['q_descoberta'],-r['features'][0],r['j']))
    return {'policy':used,'requested':policy,'events':model['n'] if model else 0,'rules':result,'promoted':False,
            'limit':'Prioridade exploratória, não certificação, causalidade ou previsão do acaso.'}


def confirm(e,project,evidence_id,features,positive,proof_id,*,in_review=False):
    """Curated challenge; never auto-promote and never save source rows."""
    if in_review is not True or type(positive) is not bool:raise ValueError('Exija confirmação humana de avaliação independente.')
    if not isinstance(evidence_id,str) or not re.fullmatch(r'[a-f0-9]{64}',evidence_id):
        raise ValueError('ID de hipótese inválido.')
    if not isinstance(proof_id,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,96}',proof_id):raise ValueError('ID técnico inválido.')
    if not isinstance(features,list) or len(features)!=graph.WIDTH or any(type(x) not in (float,int) or not math.isfinite(x) or abs(x)>1 for x in features):
        raise ValueError('Vetor de resumo inválido.')
    with contextlib.closing(graph.connect(e)) as db,db:
        db.execute('CREATE TABLE IF NOT EXISTS replication_labels (project TEXT NOT NULL,evidence TEXT NOT NULL,proof TEXT NOT NULL,positive INTEGER NOT NULL, PRIMARY KEY(project,evidence,proof))')
        db.execute('BEGIN IMMEDIATE')
        n=db.execute('INSERT OR IGNORE INTO replication_labels VALUES (?,?,?,?)',(project,evidence_id,proof_id,int(positive))).rowcount
        if not n:return False
        scope='project:'+project
        old=db.execute('SELECT state FROM model WHERE scope=? AND metric=?',(scope,METRIC)).fetchone()
        m=json.loads(old[0]) if old else graph.fresh(METRIC)
        graph.update(m,features,1. if positive else -1.,False)
        db.execute('INSERT OR REPLACE INTO model VALUES (?,?,?)',(scope,METRIC,json.dumps(m,allow_nan=False)))
        db.execute('INSERT INTO links VALUES (?,?,?,?,?,?) ON CONFLICT(project,method,metric) DO UPDATE SET n=n+1,positive=positive+excluded.positive,negative=negative+excluded.negative',
                   (project,METHOD,METRIC,1,int(positive),int(not positive)))
    return True
