"""MRC R1 portable factory candidate: isolated generic binary/threshold series only.
Actual MRC submit/process_core and original four factories; no stable profile access.
"""
from __future__ import annotations
import os, sys, json, hashlib, sqlite3, math, time, uuid, contextlib, copy, importlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
PIN=json.loads((ROOT/'source-pins.json').read_text())
REV=PIN['factory_revision']
def canonical(x): return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def verify_pins():
    for s in PIN['sources']:
        p=ROOT/s['name']; b=p.read_bytes()
        if hashlib.sha256(b).hexdigest()!=s['sha256'] or hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()!=s['blob']: raise ValueError('source pin mismatch: '+s['name'])
verify_pins()
# No original user's HOME, datasets or I/O are used by these operations.
os.environ['MRC_PROGRAM_ROOT']=str(ROOT/'native')
os.environ['MRC_MEGA_DATA']=str(ROOT/'NO-SOURCE-DATA')
sys.path.insert(0,str(ROOT/'native'))
import calculos_json as native
import aprendizado_local as mlp
for q in ('receita','formula','regras','meta'):
    sys.path.insert(0,str(ROOT/'factories'/q))
from receitas_v32 import grafo_receita
from receitas_v31 import conformidade
from mre import MotorRegras, Regra, Observacao, valor_fato, Verdade
from engine import compile_expr,metrics
import evolucao as meta
DOMAIN='synthetic_generic_series'
ALLOWED={'frequencia','padrao_condicional'}
TRACE=['identificar','isolamento','extrair_limitado','qualificar','cruzar','revisar','exportar']
def profile_path(p):
    p=Path(p).resolve()
    d=(ROOT/'profiles').resolve()
    if d not in p.parents: raise ValueError('disposable profile required under profiles/')
    return p
def rules_gate(action, facts):
    m=MotorRegras()
    terms=tuple((k,True) for k in sorted(facts))
    r=Regra('r1-'+action,(terms,),f'permitir:{action}',1,'validado')
    m.autorizar(r)
    obs=[Observacao(k,v,'MRC-R1-typed-adapter') for k,v in facts.items()]
    if any(valor_fato(obs,k)!=Verdade.VERDADEIRO for k in facts): return m.decidir([r],obs,action)
    return m.decidir([r],obs,action)
def admitted(c):
    if type(c)!=dict or set(c)!={'source','split','family','spec'}:raise ValueError('typed case schema')
    if c['source']!=DOMAIN:raise ValueError('only generated synthetic series admitted')
    if c['split'] not in ('train','holdout'):raise ValueError('split')
    if not isinstance(c['family'],str) or not c['family'].startswith(('train-','holdout-')):raise ValueError('family')
    if not c['family'].startswith(c['split']+'-'):raise ValueError('split/family mismatch')
    t=copy.deepcopy(c['spec'])
    if type(t)!=dict or t.get('operacao') not in ALLOWED:raise ValueError('operation unavailable in this candidate')
    v=t.get('valores',t.get('serie'))
    if not isinstance(v,list) or len(v)>5000:raise ValueError('candidate input bound')
    return native.validate_task(t)
def initial_case(case):
    spec=admitted(case)
    return digest({'schema':'mrc-portable-r1/1','source':case['source'],'split':case['split'],'family':case['family'],'spec':spec,'revision':REV,'source_ref':PIN['source_ref'],'steps':TRACE})
def formula_eval(t):
    if t['operacao']=='frequencia':
        # independent counts from raw values. Native result cannot seed formula oracle.
        h=sum(1 for x in t['valores'] if x>=t['limiar']); n=len(t['valores'])
        fn=compile_expr('hits/observations',['hits','observations'])
        p=float(fn([[h,n]])[0])
        return {'status':'evaluated','registry':'threshold-hit-ratio/1','p':p,'hits':h,'n':n,
                'metric':metrics([p],[h/n],atol=1e-12,rtol=1e-12)}
    return {'status':'skipped','reason':'stateful prequential estimator; no scalar formula equivalent registered; independent rolling-window oracle used'}
def oracle(t,formula):
    if t['operacao']=='frequencia':
        return {'probabilidade_empirica':formula['p'],'favoraveis':formula['hits'],'observacoes':formula['n']}
    y=t['serie']; w,k,r,c=(t[x] for x in ('janela','ordem','regularizacao','corte'))
    b={s:[0.,0.,0.,0.,0,0] for s in ('exploracao','teste')}
    for i in range(max(k,10),len(y)):
        lo=max(0,i-w); history=y[lo:i]; base=(sum(history)+1)/(len(history)+2)
        matches=[y[j] for j in range(max(lo,k),i) if tuple(y[j-k:j])==tuple(y[i-k:i])]
        n=len(matches); p=(sum(matches)+r*base)/(n+r); v=y[i]
        z=b['exploracao' if i<c else 'teste']
        z[0]+=(v-p)**2;z[1]+=(v-base)**2;z[2]-=math.log(p if v else 1-p);z[3]-=math.log(base if v else 1-base);z[4]+=1;z[5]+=int(n==0)
    out={}
    for name,(bp,bb,lp,lb,n,empty) in b.items():
        out[name]={'n':n,'brier_candidato':bp/n,'brier_controle':bb/n,'ganho_brier':(bb-bp)/n,'log_loss_candidato':lp/n,'log_loss_controle':lb/n,'contextos_sem_amostra':empty}
    out['veredito']='candidato_exploratorio' if all(out[x]['ganho_brier']>0 and out[x]['log_loss_candidato']<out[x]['log_loss_controle'] for x in b) else 'sem_ganho_consistente'
    out['status_cientifico']='retrospectivo; requer validação independente e correção por seleção'
    out['metodo']='frequencia_condicional_regularizada_v1'
    return out
def same(a,b):
    if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if type(a)==float or type(b)==float:return type(a) in (int,float) and type(b) in (int,float) and math.isclose(a,b,abs_tol=1e-12,rel_tol=1e-12)
    return type(a)==type(b) and a==b
class Candidate:
    def __init__(self,profile):
        verify_pins();self.p=profile_path(profile);self.p.mkdir(parents=True,exist_ok=True)
        native.HOME=self.p/'native-job-store';native.MEGA_DATA=ROOT/'NO-SOURCE-DATA'
        self.db=sqlite3.connect(self.p/'audit.sqlite');self.db.row_factory=sqlite3.Row
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS preflight(key TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS run(id TEXT PRIMARY KEY, key TEXT, case_json TEXT, native_job TEXT, result_json TEXT, result_digest TEXT, state TEXT);
        CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS graph_proof(id TEXT PRIMARY KEY, case_digest TEXT, result_digest TEXT, revision TEXT, label TEXT);
        CREATE TABLE IF NOT EXISTS node(id TEXT PRIMARY KEY, kind TEXT, payload TEXT, x REAL,y REAL,z REAL, weight REAL, count INTEGER);
        CREATE TABLE IF NOT EXISTS edge(src TEXT,dst TEXT,kind TEXT,proof TEXT,PRIMARY KEY(src,dst,kind,proof));
        ''');meta.setup(self.db);self.db.commit()
    def close(self):self.db.close()
    def counts(self):
        return {t:self.db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('preflight','run','audit','graph_proof','node','edge','mmc30_falhas','mmc30_afirmacoes')}
    def preflight(self,case):
        # Rehash source on each new request; source integrity is not a trust flag supplied by caller.
        verify_pins()
        key=initial_case(case)
        if self.db.execute('SELECT 1 FROM preflight WHERE key=?',(key,)).fetchone():
            p=self.db.execute('SELECT * FROM preflight WHERE key=?',(key,)).fetchone()
            payload=json.loads(p['payload'])
            if digest(payload)!=p['digest'] or payload['key']!=key or payload['revision']!=REV or payload['steps']!=TRACE:raise ValueError('stale/corrupt preflight')
            return payload,True
        t=admitted(case)
        plan=meta.choose_recipe(limited=True);steps=plan['escolhida']['passos']
        if steps!=TRACE or not meta.validate(steps)[0]:raise ValueError('invalid native metacognition plan')
        facts={'typed':True,'generated':True,'isolated':True,'pins':True}
        if rules_gate('native',facts)!='permitido':raise ValueError('preflight rules rejected')
        f=formula_eval(t)
        g=grafo_receita({'nos':steps,'arestas':[[a,b] for a,b in zip(steps,steps[1:])]})
        if g['ordem']!=steps:raise ValueError('recipe order')
        p={'schema':'mrc-portable-r1/1','key':key,'revision':REV,'steps':steps,'order':['metacognition_plan','rule_gate','formula_evaluate_or_skip','recipe_graph'],'perStep':{'metacognition':plan,'rule':'permitido','formula':f,'recipe':g},'source_ref':PIN['source_ref']}
        with self.db:self.db.execute('INSERT INTO preflight VALUES(?,?,?)',(key,canonical(p),digest(p)))
        return p,False
    def execute_native(self,case,run_id,p):
        native.HOME=self.p/'native-job-store'
        t=admitted(case)
        # unique native queue per invocation: even a warm path executes fresh, not result-cache-only.
        doc={'calculos':[t],'recursos':'cpu','mrc_r1_receipt_nonce':run_id}
        job=native.submit('synthetic-mrc-portable-r1',doc)
        native.process_core(job)
        status=native.status(job)
        if status['state']!='concluido' or int(status['finished'])!=1:raise ValueError('native incomplete')
        with contextlib.closing(sqlite3.connect(native.job_path(job)/'job.sqlite')) as n:
            row=n.execute('SELECT spec,result FROM tasks WHERE id=1').fetchone()
        if not same(json.loads(row[0]),t):raise ValueError('native spec mismatch')
        result=json.loads(row[1]);rd=digest(result)
        with self.db:self.db.execute('INSERT INTO run VALUES(?,?,?,?,?,?,?)',(run_id,p['key'],canonical(case),job,canonical(result),rd,'native_receipt'))
        return result
    def finalize(self,run_id):
        native.HOME=self.p/'native-job-store'
        row=self.db.execute('SELECT * FROM run WHERE id=?',(run_id,)).fetchone()
        if row is None:raise ValueError('no native receipt')
        prev=self.db.execute('SELECT payload FROM audit WHERE id=?',(run_id,)).fetchone()
        if prev:return json.loads(prev[0])
        case=json.loads(row['case_json']);t=admitted(case)
        p,_=self.preflight(case)
        if row['key']!=p['key'] or row['state']!='native_receipt':raise ValueError('stale receipt')
        # Validate persisted native result again from real queue after restart, not rerun task.
        status=native.status(row['native_job'])
        with contextlib.closing(sqlite3.connect(native.job_path(row['native_job'])/'job.sqlite')) as n:
            s,r=n.execute('SELECT spec,result FROM tasks WHERE id=1').fetchone()
        if status['state']!='concluido' or int(status['finished'])!=1 or not same(json.loads(s),t) or digest(json.loads(r))!=row['result_digest']:raise ValueError('native receipt invalid')
        actual=json.loads(r); formula=p['perStep']['formula']; expected=oracle(t,formula)
        trace=TRACE[:5] # identify, isolated, typed extraction, qualified, actual native crossed now
        semantic=same(actual,expected)
        trace.append('revisar')
        meta_ok=meta.validate(trace+['exportar'])[0]
        # record completed export step only for valid audit export; not synonymous with graph promotion
        trace.append('exportar')
        recipe=conformidade({'variantes':[p['steps']], 'observado':trace})
        approved=rules_gate('audit',{'receipt':True,'semantic':semantic,'conformity':recipe['conforme'],'meta':meta_ok,'revision':p['revision']==REV})=='permitido'
        label='holdout' if case['split']=='holdout' else ('verified_positive' if t['operacao']=='frequencia' or actual.get('veredito')=='candidato_exploratorio' else 'verified_counterevidence')
        res={'schema':'mrc-portable-r1/1','revision':REV,'preflightKey':p['key'],'approved':approved,'resultDigest':digest(actual),'nativeJob':row['native_job'],'stages':['recipe_conformity','rule_gate','metacognition_validate/assertion_or_reflect'],'trace':trace,'native':actual,'label':label,'proofId':digest([p['key'],digest(actual),label]),'recipe':recipe,'pulse':{'data_count':len(t.get('valores',t.get('serie',[]))),'semantic_match':semantic,'novelty':not bool(self.db.execute('SELECT 1 FROM graph_proof WHERE id=?',(digest([p['key'],digest(actual),label]),)).fetchone()),'evidence_gain':actual.get('teste',{}).get('ganho_brier',None),'frequency_unit':'observation count, not physical Hz'},'meta_structural_only':meta_ok}
        with self.db:
            if approved:
                # Meta assertion evidence is audit-only; holdout kept out of graph and weights.
                meta.assertion(self.db,res['proofId'],'native_semantic_verified',True,0,None,row['native_job'])
                if label=='verified_positive':self.add_graph(case,res)
            else: meta.reflect(self.db,'receita','mrc-portable-r1',{'key':p['key'],'result':res['resultDigest']})
            self.db.execute('INSERT INTO audit VALUES(?,?)',(run_id,canonical(res)))
            self.db.execute('UPDATE run SET state=? WHERE id=?',('audited' if approved else 'rejected',run_id))
        return res
    def add_graph(self,case,res):
        pid=res['proofId'];t=case['spec'];op=t['operacao'];gain=res['pulse']['evidence_gain'] or 0.
        inserted=self.db.execute('INSERT OR IGNORE INTO graph_proof VALUES(?,?,?,?,?)',(pid,digest(case),res['resultDigest'],REV,res['label'])).rowcount
        if not inserted:return
        # Coordinates are incremental observed feature centroids; no learned embedding or causal claim.
        seq=t.get('valores',t.get('serie'));vec=[len(seq)/5000,min(1.,max(0.,sum(float(x>=0.5) for x in seq)/len(seq))),min(1.,max(0.,.5+gain))]
        rid='recipe:'+op; sid='proof:'+pid
        row=self.db.execute('SELECT * FROM node WHERE id=?',(rid,)).fetchone();n=row['count'] if row else 0
        centroid=[(float(row[k])*n+v)/(n+1) if row else v for k,v in zip(('x','y','z'),vec)];wt=(float(row['weight'])*n+1)/(n+1) if row else 1.
        self.db.execute('INSERT OR REPLACE INTO node VALUES(?,?,?,?,?,?,?,?)',(rid,'recipe',canonical({'operation':op,'revision':REV}),*centroid,wt,n+1))
        self.db.execute('INSERT INTO node VALUES(?,?,?,?,?,?,?,?)',(sid,'proof',canonical({'result':res['resultDigest'],'nativeJob':res['nativeJob'],'label':res['label']}),*vec,1.,1))
        self.db.execute('INSERT INTO edge VALUES(?,?,?,?)',(rid,sid,'verified_by',pid))
    def run(self,case,run_id=None,defer=False):
        run_id=run_id or uuid.uuid4().hex
        if self.db.execute('SELECT 1 FROM run WHERE id=?',(run_id,)).fetchone(): raise ValueError('id already used; use finalize for audit replay')
        st=time.perf_counter_ns();p,warm=self.preflight(case);mid=time.perf_counter_ns()
        self.execute_native(case,run_id,p);end=time.perf_counter_ns()
        if defer:return {'id':run_id,'deferred':True,'key':p['key']}
        r=self.finalize(run_id);fin=time.perf_counter_ns()
        return {**r,'run_id':run_id,'cacheHit':warm,'timing_ms':{'preflight':(mid-st)/1e6,'native':(end-mid)/1e6,'final':(fin-end)/1e6,'total':(fin-st)/1e6}}

def native_predict(m,x):
    h=[math.tanh(sum(w*f for w,f in zip(row,x))+bias) for row,bias in zip(m['w'],m['b'])]
    return math.tanh(sum(v*z for v,z in zip(m['v'],h))+m['c'])
def fit_compare(train,test):
    # Only predeclared training family receipts train; native update hold=True for test is frozen.
    def extract(rows):
        result=[]
        for case,res in rows:
            sample=mlp.extract(case['spec'],res['native'])
            if sample:result.append((case['family'],sample[2],sample[3],digest(case['spec'])))
        return result
    tr,te=extract(train),extract(test)
    if not tr or not te or {x[0] for x in tr}&{x[0] for x in te} or {x[3] for x in tr}&{x[3] for x in te}:raise ValueError('non-disjoint holdout')
    m=mlp.fresh('condicional:ganho_brier')
    for _ in range(32):
        for _,x,y,_ in tr:mlp.update(m,x,y,False)
    before=digest({k:m[k] for k in ('w','b','v','c')});X=np.array([x for _,x,y,_ in tr]);Y=np.array([y for _,x,y,_ in tr]);A=np.column_stack([np.ones(len(X)),X])
    ridge=np.linalg.solve(A.T@A+np.diag([0]+[.01]*6),A.T@Y)
    rows=[]
    for family,x,y,s in te:
        pred=native_predict(m,x);mlp.update(m,x,y,True)
        rows.append({'family':family,'truth':y,'mlp':pred,'mean':float(Y.mean()),'ridge':float(np.array([1,*x])@ridge),'zero':0.,'source_digest':s})
    after=digest({k:m[k] for k in ('w','b','v','c')})
    if before!=after:raise ValueError('holdout changed weights')
    def mse(rs,k):return sum((r[k]-r['truth'])**2 for r in rs)/len(rs)
    metrics_all={k:mse(rows,k) for k in ('mlp','mean','ridge','zero')}
    family={f:{k:mse([r for r in rows if r['family']==f],k) for k in metrics_all} for f in sorted({r['family'] for r in rows})}
    best=min(metrics_all[k] for k in ('mean','ridge','zero'))
    approved=metrics_all['mlp']<=.95*best and all(v['mlp']<=min(v[k] for k in ('mean','ridge','zero')) for v in family.values())
    return {'train_rows':len(tr),'test_rows':len(te),'epochs':32,'native_train_updates':m['n'],'native_holdouts':m['hold'],'weight_sha_before':before,'weight_sha_after':after,'metrics_mse':metrics_all,'family_mse':family,'approved':approved,'promoted':False,'rows':rows,'weights':m}
