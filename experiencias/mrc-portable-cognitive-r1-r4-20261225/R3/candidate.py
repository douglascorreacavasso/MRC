"""MRC R3 exact reuse candidate: isolated generic binary/threshold series only.
Actual MRC submit/process_core and original four factories; no stable profile access.
"""
from __future__ import annotations
import os, sys, json, hashlib, sqlite3, math, time, uuid, contextlib, copy, importlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
PIN=json.loads((ROOT/'source-pins.json').read_text())
REV=PIN['factory_revision']
ADAPTER='mrc-portable-r3/1'
PINFILE_SHA='5102078825dd7ca4acfdec4526ec04d6d1a21582a4a8edda0ba2fcac68aaff97'
SOURCE_STATE=None
ADAPTER_CODE_SHA=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def verify_pins():
    global SOURCE_STATE
    paths=[ROOT/'source-pins.json',Path(__file__),*[ROOT/s['name'] for s in PIN['sources']]]
    def stat(p):
        q=p.stat();return(q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
    state=tuple(stat(p) for p in paths)
    if state==SOURCE_STATE:return 'unchanged'
    if hashlib.sha256(paths[0].read_bytes()).hexdigest()!=PINFILE_SHA or hashlib.sha256(paths[1].read_bytes()).hexdigest()!=ADAPTER_CODE_SHA:raise ValueError('source manifest or adapter code tampered')
    for s in PIN['sources']:
        p=ROOT/s['name']; b=p.read_bytes()
        if hashlib.sha256(b).hexdigest()!=s['sha256'] or hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()!=s['blob']: raise ValueError('source pin mismatch: '+s['name'])
    after=tuple(stat(p) for p in paths)
    if after!=state:raise ValueError('source changed while hashing')
    SOURCE_STATE=after
    return 'full_verified'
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
CANONICAL_COMPOSE_VERSION='binary-prefix-conditioned-rate/1'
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
    obs=[Observacao(k,v,'MRC-R2-typed-adapter') for k,v in facts.items()]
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
    return digest({'schema':ADAPTER,'source':case['source'],'split':case['split'],'family':case['family'],'spec':spec,'revision':REV,'source_ref':PIN['source_ref'],'adapter_code_sha':ADAPTER_CODE_SHA,'steps':TRACE})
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
        CREATE TABLE IF NOT EXISTS oracle_cache(key TEXT PRIMARY KEY, result_digest TEXT, prior_run TEXT, digest TEXT);
        CREATE TABLE IF NOT EXISTS composition(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reuse_index(key TEXT PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reuse_audit(id TEXT PRIMARY KEY, key TEXT, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reuse_invalidated(id TEXT PRIMARY KEY, key TEXT, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS graph_proof(id TEXT PRIMARY KEY, case_digest TEXT, result_digest TEXT, revision TEXT, label TEXT);
        CREATE TABLE IF NOT EXISTS node(id TEXT PRIMARY KEY, kind TEXT, payload TEXT, x REAL,y REAL,z REAL, weight REAL, count INTEGER);
        CREATE TABLE IF NOT EXISTS edge(src TEXT,dst TEXT,kind TEXT,proof TEXT,PRIMARY KEY(src,dst,kind,proof));
        ''');meta.setup(self.db);self.db.commit()
    def close(self):self.db.close()
    def counts(self):
        return {t:self.db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('preflight','run','audit','graph_proof','node','edge','mmc30_falhas','mmc30_afirmacoes','oracle_cache','composition','reuse_index','reuse_audit','reuse_invalidated')}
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
        p={'schema':ADAPTER,'semanticRetrieval':self.retrieve(case),'key':key,'revision':REV,'steps':steps,'order':['metacognition_plan','rule_gate','formula_evaluate_or_skip','recipe_graph'],'perStep':{'metacognition':plan,'rule':'permitido','formula':f,'recipe':g},'source_ref':PIN['source_ref'],'adapter_code_sha':ADAPTER_CODE_SHA}
        with self.db:self.db.execute('INSERT INTO preflight VALUES(?,?,?)',(key,canonical(p),digest(p)))
        return p,False
    def execute_native(self,case,run_id,p):
        native.HOME=self.p/'native-job-store'
        t=admitted(case)
        # unique native queue per invocation: even a warm path executes fresh, not result-cache-only.
        doc={'calculos':[t],'recursos':'cpu','mrc_r1_receipt_nonce':run_id}
        job=native.submit('synthetic-mrc-portable-r3',doc)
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
        actual=json.loads(r); formula=p['perStep']['formula']; rd=digest(actual)
        hit=self.db.execute('SELECT * FROM oracle_cache WHERE key=?',(p['key'],)).fetchone()
        reusable=False
        if hit and hit['result_digest']==rd and hit['digest']==digest([p['key'],rd,hit['prior_run'],REV,ADAPTER]):
            prior=self.db.execute('SELECT payload FROM audit WHERE id=?',(hit['prior_run'],)).fetchone()
            prior_run=self.db.execute('SELECT key,result_digest,state FROM run WHERE id=?',(hit['prior_run'],)).fetchone()
            if prior and prior_run:
                old=json.loads(prior[0])
                reusable=old['approved'] and old['revision']==REV and old['schema']==ADAPTER and old['preflightKey']==p['key'] and old['resultDigest']==rd and old['pulse']['semantic_match'] and prior_run['key']==p['key'] and prior_run['result_digest']==rd and prior_run['state']=='audited'
        trace=TRACE[:5]
        semantic=True if reusable else same(actual,oracle(t,formula))
        trace.append('revisar')
        meta_ok=meta.validate(trace+['exportar'])[0]
        # record completed export step only for valid audit export; not synonymous with graph promotion
        trace.append('exportar')
        recipe=conformidade({'variantes':[p['steps']], 'observado':trace})
        approved=rules_gate('audit',{'receipt':True,'semantic':semantic,'conformity':recipe['conforme'],'meta':meta_ok,'revision':p['revision']==REV})=='permitido'
        label='holdout' if case['split']=='holdout' else ('verified_positive' if t['operacao']=='frequencia' or actual.get('veredito')=='candidato_exploratorio' else 'verified_counterevidence')
        res={'schema':ADAPTER,'oracleProofReused':bool(reusable),'semanticRetrieval':p.get('semanticRetrieval'),'revision':REV,'preflightKey':p['key'],'approved':approved,'resultDigest':digest(actual),'nativeJob':row['native_job'],'stages':['recipe_conformity','rule_gate','metacognition_validate/assertion_or_reflect'],'trace':trace,'native':actual,'label':label,'proofId':digest([p['key'],digest(actual),label]),'recipe':recipe,'pulse':{'data_count':len(t.get('valores',t.get('serie',[]))),'semantic_match':semantic,'novelty':not bool(self.db.execute('SELECT 1 FROM graph_proof WHERE id=?',(digest([p['key'],digest(actual),label]),)).fetchone()),'evidence_gain':actual.get('teste',{}).get('ganho_brier',None),'frequency_unit':'observation count, not physical Hz'},'meta_structural_only':meta_ok}
        with self.db:
            if approved:
                # Meta assertion evidence is audit-only; holdout kept out of graph and weights.
                meta.assertion(self.db,res['proofId'],'native_semantic_verified',True,0,None,row['native_job'])
                if not reusable:self.db.execute('INSERT OR REPLACE INTO oracle_cache VALUES(?,?,?,?)',(p['key'],rd,run_id,digest([p['key'],rd,run_id,REV,ADAPTER])))
                if label=='verified_positive':self.add_graph(case,res)
            else: meta.reflect(self.db,'receita','mrc-portable-r1',{'key':p['key'],'result':res['resultDigest']})
            self.db.execute('INSERT INTO audit VALUES(?,?)',(run_id,canonical(res)))
            self.db.execute('UPDATE run SET state=? WHERE id=?',('audited' if approved else 'rejected',run_id))
        return res
    def retrieve(self,case):
        t=admitted(case);op=t['operacao'];vec=coordinates(t)
        rows=self.db.execute("SELECT id,payload,x,y,z,weight FROM node WHERE kind='proof'").fetchall()
        ranked=[]
        for row in rows:
            d=json.loads(row['payload'])
            if d.get('operation')!=op or d.get('revision')!=REV or d.get('source')!=DOMAIN:continue
            dist=math.sqrt(sum((a-float(row[k]))**2 for a,k in zip(vec,('x','y','z'))));w=float(row['weight'])
            ranked.append({'id':row['id'],'sourceProof':d['proofId'],'operation':op,'distance':dist,'weight':w,'score':dist/(.1+w),'nativeJob':d['nativeJob']})
        ranked.sort(key=lambda x:(x['score'],x['id']))
        selected=ranked[0] if ranked and ranked[0]['distance']<=.75 else None
        return {'query_xyz':vec,'selected':selected,'ranked':ranked[:3],'fallback':selected is None,'scope':'verified train evidence only; advisory; typed native input unchanged'}
    def add_graph(self,case,res):
        pid=res['proofId'];t=case['spec'];op=t['operacao'];gain=res['pulse']['evidence_gain'] or 0.
        inserted=self.db.execute('INSERT OR IGNORE INTO graph_proof VALUES(?,?,?,?,?)',(pid,digest(case),res['resultDigest'],REV,res['label'])).rowcount
        if not inserted:return
        vec=coordinates(t);reliability=.95 if op=='frequencia' else min(.99,max(.1,.5+5*gain))
        rid='recipe:'+op;sid='proof:'+pid
        row=self.db.execute('SELECT * FROM node WHERE id=?',(rid,)).fetchone();n=row['count'] if row else 0
        centroid=[(float(row[k])*n+v)/(n+1) if row else v for k,v in zip(('x','y','z'),vec)];wt=(float(row['weight'])*n+reliability)/(n+1) if row else reliability
        self.db.execute('INSERT OR REPLACE INTO node VALUES(?,?,?,?,?,?,?,?)',(rid,'recipe',canonical({'operation':op,'revision':REV,'scope':DOMAIN}),*centroid,wt,n+1))
        self.db.execute('INSERT INTO node VALUES(?,?,?,?,?,?,?,?)',(sid,'proof',canonical({'operation':op,'revision':REV,'source':DOMAIN,'proofId':pid,'result':res['resultDigest'],'nativeJob':res['nativeJob'],'label':res['label']}),*vec,reliability,1))
        self.db.execute('INSERT INTO edge VALUES(?,?,?,?)',(rid,sid,'verified_by',pid))
    def compose(self,case,goal):
        verify_pins();t=admitted(case)
        if t['operacao']!='padrao_condicional' or goal!='compare_conditioned_event_rate' or case['split']!='holdout':raise ValueError('typed goal/scope mismatch')
        prefix=t['serie'][:t['corte']]
        fcase={**case,'spec':{'operacao':'frequencia','valores':prefix,'limiar':.5}}
        if fcase['spec']['valores']!=t['serie'][:t['corte']]:raise ValueError('not same source prefix')
        f,e=self.retrieve(fcase),self.retrieve(case)
        if f['fallback'] or e['fallback']:raise ValueError('no compatible verified recipes to compose')
        facts={'same_source_prefix':True,'allowed_operations':True,'typed_goal':True,'verified_prior_evidence':True,'pins':True}
        if rules_gate('compose',facts)!='permitido':raise ValueError('compose rule')
        chosen=meta.choose_recipe(limited=True)
        if not meta.validate(chosen['escolhida']['passos'])[0]:raise ValueError('meta plan')
        plan=['identificar','isolamento','extrair_limitado','qualificar','executar_frequencia','executar_condicional','cruzar','revisar','exportar']
        gr=grafo_receita({'nos':plan,'arestas':[[a,b] for a,b in zip(plan,plan[1:])]})
        assert gr['ordem']==plan
        trace=plan[:4]
        a=self.run(fcase);trace.append('executar_frequencia')
        b=self.run(case);trace.append('executar_condicional')
        if not a['approved'] or not b['approved']:raise ValueError('native composition substep failed')
        result={'prefix_rate':a['native']['probabilidade_empirica'],'test_gain_brier':b['native']['teste']['ganho_brier']}
        valid=math.isclose(result['prefix_rate'],sum(prefix)/len(prefix),abs_tol=1e-12) and math.isclose(result['test_gain_brier'],oracle(t,formula_eval(t))['teste']['ganho_brier'],abs_tol=1e-12)
        trace+=['cruzar','revisar','exportar']; cf=conformidade({'variantes':[plan],'observado':trace})
        if rules_gate('compose_audit',{'oracle':valid,'conformity':cf['conforme'],'two_native_receipts':a['nativeJob']!=b['nativeJob']})!='permitido':raise ValueError('compose audit')
        rid=digest([goal,CANONICAL_COMPOSE_VERSION,case,result,REV])
        out={'id':rid,'goal':goal,'plan':plan,'trace':trace,'result':result,'source_hash':digest(t['serie']),'retrieval':[f,e],'prior_proofs':[f['selected']['sourceProof'],e['selected']['sourceProof']],'native_receipts':[a['nativeJob'],b['nativeJob']],'recipe':cf,'meta':chosen,'formula':{'freq':'threshold-hit-ratio/1','conditional':'independent rolling oracle'},'approved':True,'holdout':True,'promoted':False}
        with self.db:self.db.execute('INSERT OR IGNORE INTO composition VALUES(?,?)',(rid,canonical(out)))
        return out
    def reuse_key(self,case,goal):
        if goal!='statistical_audit':raise ValueError('unsupported exact-reuse goal')
        return digest([initial_case(case),goal,REV,ADAPTER,ADAPTER_CODE_SHA,PINFILE_SHA])
    def read_reuse_proof(self,case,goal,key,idx):
        # A valid receipt must be present and consistent on real native SQLite. No computation or synthetic receipt.
        obj=json.loads(idx['payload'])
        if digest(obj)!=idx['digest'] or obj['key']!=key or obj['goal']!=goal or obj['revision']!=REV or obj['adapter']!=ADAPTER or obj['code_sha']!=ADAPTER_CODE_SHA or obj['case_key']!=initial_case(case):raise ValueError('index scope/digest mismatch')
        old=self.db.execute('SELECT key,case_json,native_job,result_digest,state FROM run WHERE id=?',(obj['prior_run'],)).fetchone()
        audit=self.db.execute('SELECT payload FROM audit WHERE id=?',(obj['prior_run'],)).fetchone()
        if not old or not audit or old['state']!='audited' or old['key']!=obj['case_key'] or not same(json.loads(old['case_json']),case) or old['native_job']!=obj['native_job'] or old['result_digest']!=obj['result_digest']:raise ValueError('prior run mismatch')
        a=json.loads(audit[0])
        if not a.get('approved') or a['schema']!=ADAPTER or a['revision']!=REV or a['preflightKey']!=obj['case_key'] or a['resultDigest']!=obj['result_digest'] or a['nativeJob']!=obj['native_job'] or not a['pulse']['semantic_match'] or not a['recipe']['conforme']:raise ValueError('prior verified audit mismatch')
        native.HOME=self.p/'native-job-store';p=(native.job_path(obj['native_job'])/'job.sqlite').resolve()
        if (self.p/'native-job-store').resolve() not in p.parents or not p.is_file():raise ValueError('native receipt path mismatch')
        # read-only existing native receipt in ONE connection; avoids queue re-opening and worker.
        with contextlib.closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as n:
            q=dict(n.execute("SELECT k,v FROM meta WHERE k IN ('state','finished','total','project')"))
            row=n.execute('SELECT spec,result FROM tasks WHERE id=1').fetchone()
        if q.get('state')!='concluido' or q.get('finished')!='1' or q.get('total')!='1' or q.get('project')!='synthetic-mrc-portable-r3' or not row:raise ValueError('native job incomplete')
        t,r=json.loads(row[0]),json.loads(row[1])
        if not same(t,admitted(case)) or digest(r)!=obj['result_digest'] or not same(r,a['native']):raise ValueError('native receipt altered')
        return obj,r
    def run_cached(self,case,goal='statistical_audit',request_id=None):
        start=time.perf_counter_ns();verify_pins();key=self.reuse_key(case,goal)
        request_id=request_id or uuid.uuid4().hex
        prior_req=self.db.execute('SELECT key,payload FROM reuse_audit WHERE id=?',(request_id,)).fetchone()
        if prior_req and prior_req['key']!=key:raise ValueError('reuse request context changed')
        idx=self.db.execute('SELECT * FROM reuse_index WHERE key=?',(key,)).fetchone()
        invalid_reason=None
        if idx:
            try:obj,result=self.read_reuse_proof(case,goal,key,idx)
            except (ValueError,KeyError,sqlite3.Error,TypeError) as exc:
                invalid_reason=str(exc)
                if prior_req:raise ValueError('prior reuse receipt now stale') from exc
                with self.db:
                    self.db.execute('INSERT INTO reuse_invalidated VALUES(?,?,?)',(uuid.uuid4().hex,key,canonical({'reason':invalid_reason,'previous_index':idx['payload']})))
                    self.db.execute('DELETE FROM reuse_index WHERE key=?',(key,))
            else:
                payload={'schema':ADAPTER,'key':key,'goal':goal,'reused':True,'new_native_computation':False,'nativeJob':obj['native_job'],'prior_run':obj['prior_run'],'resultDigest':obj['result_digest'],'native':result,'approved':True,'request_id':request_id,'revision':REV,'model_promoted':False,'no_graph_or_weight_write':True}
                if prior_req:
                    if not same(json.loads(prior_req['payload']),payload):raise ValueError('reuse request prior proof changed')
                else:
                    with self.db:self.db.execute('INSERT INTO reuse_audit VALUES(?,?,?)',(request_id,key,canonical(payload)))
                return {**payload,'timing_ms':(time.perf_counter_ns()-start)/1e6}
        if prior_req:raise ValueError('prior reuse index missing')
        r=self.run(case)
        if not r['approved']:return {**r,'reused':False,'new_native_computation':True,'invalidated':invalid_reason,'timing_ms':(time.perf_counter_ns()-start)/1e6}
        item={'key':key,'goal':goal,'adapter':ADAPTER,'revision':REV,'code_sha':ADAPTER_CODE_SHA,'case_key':initial_case(case),'prior_run':r['run_id'],'native_job':r['nativeJob'],'result_digest':r['resultDigest']}
        with self.db:self.db.execute('INSERT INTO reuse_index VALUES(?,?,?)',(key,canonical(item),digest(item)))
        return {**r,'reused':False,'new_native_computation':True,'invalidated':invalid_reason,'request_id':request_id,'timing_ms':(time.perf_counter_ns()-start)/1e6}
    def run(self,case,run_id=None,defer=False):
        run_id=run_id or uuid.uuid4().hex
        if self.db.execute('SELECT 1 FROM run WHERE id=?',(run_id,)).fetchone(): raise ValueError('id already used; use finalize for audit replay')
        st=time.perf_counter_ns();p,warm=self.preflight(case);mid=time.perf_counter_ns()
        self.execute_native(case,run_id,p);end=time.perf_counter_ns()
        if defer:return {'id':run_id,'deferred':True,'key':p['key']}
        r=self.finalize(run_id);fin=time.perf_counter_ns()
        return {**r,'run_id':run_id,'cacheHit':warm,'timing_ms':{'preflight':(mid-st)/1e6,'native':(end-mid)/1e6,'final':(fin-end)/1e6,'total':(fin-st)/1e6}}

def features_v2(t):
    y=np.asarray(t['serie'][:t['corte']],dtype=float);p=float(y.mean())
    ent=-(p*math.log2(p) if p>0 else 0.)-((1-p)*math.log2(1-p) if p<1 else 0.)
    lag=float(np.corrcoef(y[:-1],y[1:])[0,1]) if len(y)>2 and np.std(y[:-1])>1e-12 and np.std(y[1:])>1e-12 else 0.
    a=y[1:][y[:-1]==1];b=y[1:][y[:-1]==0]
    gap=float(a.mean()-b.mean()) if len(a) and len(b) else 0.
    drift=float(abs(y[:len(y)//2].mean()-y[len(y)//2:].mean()))
    return [float(np.mean(y[1:]!=y[:-1])),lag,gap,ent,drift,t['ordem']/8]
def coordinates(t):
    if t['operacao']=='padrao_condicional':
        x=features_v2(t);return [x[0],x[3],x[4]]
    y=np.asarray(t['valores'],float);v=(y>=t['limiar']).astype(float);p=float(v.mean());ent=-(p*math.log2(p) if p>0 else 0.)-((1-p)*math.log2(1-p) if p<1 else 0.)
    trans=float(np.mean(v[1:]!=v[:-1])) if len(v)>1 else 0.;drift=float(abs(v[:len(v)//2].mean()-v[len(v)//2:].mean())) if len(v)>1 else 0.
    return [trans,ent,drift]
def native_predict(m,x):
    h=[math.tanh(sum(w*f for w,f in zip(row,x))+bias) for row,bias in zip(m['w'],m['b'])]
    return math.tanh(sum(v*z for v,z in zip(m['v'],h))+m['c'])
def fit_compare(train,test):
    def extract(rows):
        result=[]
        for case,res in rows:
            sample=mlp.extract(case['spec'],res['native'])
            if sample:result.append((case['family'],features_v2(case['spec']),sample[2],sample[3],digest(case['spec'])))
        return result
    tr,te=extract(train),extract(test)
    if not tr or not te or {x[0] for x in tr}&{x[0] for x in te} or {x[4] for x in tr}&{x[4] for x in te}:raise ValueError('non-disjoint holdout')
    m=mlp.fresh('condicional:ganho_brier:v2-prefix');legacy=mlp.fresh('condicional:ganho_brier')
    for _ in range(32):
        for _,x,old,y,_ in tr:
            mlp.update(m,x,y,False);mlp.update(legacy,old,y,False)
    def wh(q):return digest({k:q[k] for k in ('w','b','v','c')})
    before=wh(m);legacy_before=wh(legacy)
    Y=np.array([y for _,x,o,y,_ in tr]);X=np.array([x for _,x,o,y,_ in tr]);A=np.column_stack([np.ones(len(X)),X])
    ridge=np.linalg.solve(A.T@A+np.diag([0]+[.01]*6),A.T@Y)
    rows=[]
    for family,x,old,y,s in te:
        pred=native_predict(m,x);pred_old=native_predict(legacy,old);mlp.update(m,x,y,True);mlp.update(legacy,old,y,True)
        rows.append({'family':family,'truth':y,'mlp_v2':pred,'mlp_legacy':pred_old,'mean':float(Y.mean()),'ridge':float(np.array([1,*x])@ridge),'zero':0.,'source_digest':s})
    after=wh(m);legacy_after=wh(legacy)
    if before!=after or legacy_before!=legacy_after:raise ValueError('holdout changed weights')
    def mse(rs,k):return sum((r[k]-r['truth'])**2 for r in rs)/len(rs)
    keys=('mlp_v2','mlp_legacy','mean','ridge','zero');metrics_all={k:mse(rows,k) for k in keys}
    family={f:{k:mse([r for r in rows if r['family']==f],k) for k in keys} for f in sorted({r['family'] for r in rows})}
    controls=keys[1:];best=min(metrics_all[k] for k in controls)
    approved=metrics_all['mlp_v2']<=.95*best and all(v['mlp_v2']<=min(v[k] for k in controls) for v in family.values())
    return {'feature_schema':'binary-prefix-v2','train_rows':len(tr),'test_rows':len(te),'epochs':32,'native_train_updates':m['n'],'native_holdouts':m['hold'],'weight_sha_before':before,'weight_sha_after':after,'legacy_weight_sha_before':legacy_before,'legacy_weight_sha_after':legacy_after,'metrics_mse':metrics_all,'family_mse':family,'approved':approved,'promoted':False,'rows':rows,'weights_v2':m,'weights_legacy_comparator':legacy}
