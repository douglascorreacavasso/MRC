"""Receitas versionadas por projeto e varredura histórica com checkpoints.
Não inicia o orquestrador, dá palpites futuros, nem executa código de usuário.
"""
from __future__ import annotations
import csv, json, hashlib, math, os, re, threading, time, uuid, gzip
from pathlib import Path
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

_LOCK=threading.RLock()
_WORKERS={}
_SUMMARY_CACHE={}
OPERATORS={'inventario_historico','mapas_20h','cruzamento_descritivo','validacao','manual','calculo_declarativo','pesquisa_retrospectiva'}
HEX=re.compile(r'^[a-f0-9]{32}$')
SOURCES={'formulas_ml3_chutes.csv':'compostas','formulas_ml3_lab_chutes.csv':'compostas',
         'tecnicas_chutes.csv':'compostas','quantico_chutes.csv':'compostas',
         'juncao_total_chutes.csv':'compostas','massas_quantico_chutes.csv':'compostas',
         'astro8_chutes.csv':'perfil_legado_08h','chutes_planilha_ml3.csv':'compostas'}
POINTS=('sol','lua','mer','ven','mar','jup','sat','ura','net','plu','nod')
def dumps(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(dumps(v).encode()).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def atomic(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    q=p.with_name(p.name+'.tmp-'+uuid.uuid4().hex)
    q.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    os.replace(q,p)
def read(p):return json.loads(p.read_text(encoding='utf8'))
def project_id(e,p):
    e.projetos.require(e,p)
    if p!='mega' and not HEX.fullmatch(p):raise ValueError('Projeto inválido')
    return p
def root(e,p):return e.HOME/'receitas_rastreio'/project_id(e,p)
def ident(x):
    if not isinstance(x,str) or not re.fullmatch(r'[a-z0-9_-]{1,80}',x):raise ValueError('Identificador inválido')
    return x
def text(v,maxlen=2000):
    if not isinstance(v,str) or not v.strip() or len(v)>maxlen:raise ValueError('Texto ausente ou demasiado longo')
    return v.strip()
def now():return datetime.now(timezone.utc).isoformat()

DEFAULT={'id':'mega-rastreio-integrado-r1','project':'mega','version':1,'name':'Rastreio integrado — fórmulas, fantasmas, períodos e perfis',
'description':'Receita de Douglas: reconstrução histórica, mapa natal fixo 20h São Paulo e perfis do dia, cruzamento e prova separada. Sem demonstrar previsão.',
'stages':[
{'id':'inventario','title':'Inventário das três trilhas e acertos de seis','description':'Catalogar receitas compostas, com fantasmas e fantasmas isoladas; numerar sucessos e fracassos históricos; não preencher dados ausentes.','operator':'inventario_historico'},
{'id':'mapas','title':'Mapa natal e perfis por dia','description':'Calcular efemérides de 20h local, mapa fixo e perfil oposto; registrar compatibilidade simbólica e coordenada provisória.','operator':'mapas_20h'},
{'id':'cruzar','title':'Quadro de períodos, perfis e famílias','description':'Cruzar acertos auditados com perfis, janelas e transformações diagnósticas; não confundir família identificada com nova fórmula generalizável.','operator':'cruzamento_descritivo'},
{'id':'validar','title':'Prova temporal e controle','description':'Exigir catálogo integral das trilhas, controle de multiplicidade e reserva fechada antes de qualquer avaliação prospectiva.','operator':'validacao'}],
'combinations':[{'id':'puras','title':'Fórmulas puras','description':'Famílias compostas sem variáveis fantasmas.'},
{'id':'com_fantasmas','title':'Fórmulas + fantasmas','description':'Famílias compostas com termos fantasmas explicitamente identificados.'},
{'id':'fantasmas','title':'Fantasmas isoladas','description':'Famílias isoladas, sem confundir com a trilha composta.'}],
'config':{'families':['todas as fórmulas compostas disponíveis','variações de parâmetros','famílias recorrentes'],
'ghosts':{'mode':'separadas_e_combinadas','variables':[],'notes':'Domínios e operadores a formalizar. Sem inferir que variável não documentada seja fantasma.'},
'astro':{'natal_date':'1996-03-11','time':'20:00','city':'São Paulo','exact_location':'pendente; centro da cidade provisório','timezone':'America/Sao_Paulo','lat':-23.5505,'lon':-46.6333,'opposite':'rotacao_180','profiles':['direto','oposto','compatibilidade_simbolica','incompatibilidade_simbolica'],'orb_degrees':7,'weights':{'0':1.0,'60':0.7,'90':-0.55,'120':1.0,'180':-0.7}},
'periods':{'period':[60,120,240],'micro':[4,12,24],'notes':'Janelas hipotéticas de contest indexado: não afirmar períodos descobertos sem prova.'},
'transform':{'mode':'discretizacao_angular_diagnostica','rules':'(ângulo mod 360)/6, piso+1; medir histórico apenas, não recomendar dezenas. Duplicados registrados.'},
'controls':{'baseline':True,'shuffle':True,'multiple_tests':True,'no_future':True},
'holdout':{'discovery':[1,2019],'validation':[2020,2559],'reserve':[2560,3099],'future':3100,'locked':True}},
}
def normalize(e,project,obj):
    project_id(e,project)
    if not isinstance(obj,dict) or len(dumps(obj).encode())>128*1024:raise ValueError('Receita inválida')
    allowed={'id','project','version','name','description','stages','combinations','config','sha256','created','updated'}
    if set(obj)-allowed:raise ValueError('Campos de receita não reconhecidos')
    if obj.get('project',project)!=project:raise ValueError('Projeto divergente')
    rid=ident(obj.get('id') or uuid.uuid4().hex)
    stages=obj.get('stages');combos=obj.get('combinations')
    if not isinstance(stages,list) or not 1<=len(stages)<=32:raise ValueError('Informe 1 a 32 etapas')
    if not isinstance(combos,list) or not 1<=len(combos)<=32:raise ValueError('Informe 1 a 32 combinações')
    combo_names={x.get('id') for x in combos if isinstance(x,dict) and isinstance(x.get('id'),str)}
    def entries(items,stage):
        out=[];ids=set()
        for i in items:
            if not isinstance(i,dict):raise ValueError('Entrada inválida')
            k=ident(i.get('id',''))
            if k in ids:raise ValueError('ID duplicado')
            ids.add(k);v={'id':k,'title':text(i.get('title',''),120),'description':text(i.get('description',''))}
            if stage:
                op=i.get('operator','manual')
                if op not in OPERATORS:raise ValueError('Operador não formalizado')
                v['operator']=op
                if op=='calculo_declarativo':
                    tasks=i.get('calculations')
                    if not isinstance(tasks,dict) or not tasks or not set(tasks)<=combo_names:
                        raise ValueError('Declare calculos por identificador de combinacao da receita')
                    total=0
                    for combo,items in tasks.items():
                        if not isinstance(items,list) or not items:raise ValueError('Cada combinacao precisa de lista nao vazia')
                        total+=len(items)
                        for task in items:
                            if not isinstance(task,dict) or task.get('operacao') not in {'formula','binomial','hipergeometrica','frequencia'}:
                                raise ValueError('Operacao declarativa nao admitida')
                            e.validate_task(task)
                    if total>32:raise ValueError('Limite de 32 calculos por etapa')
                    v['calculations']=tasks
                elif op=='pesquisa_retrospectiva':
                    from pesquisa_retrospectiva import descriptor
                    if project!='mega' or combo_names!={'retrospectiva'}:raise ValueError('Pesquisa retrospectiva exige o projeto e a combinação cadastrados')
                    v['research']=descriptor(i.get('research'))
                elif 'formalization' in i:
                    if not isinstance(i['formalization'],(dict,list)) or len(dumps(i['formalization']))>32768:raise ValueError('Formalização estruturada inválida')
                    v['formalization']=i['formalization']
            if i.get('hint'):v['hint']=text(i['hint'])
            out.append(v)
        return out
    cfg=obj.get('config',{})
    if not isinstance(cfg,dict):raise ValueError('Configuração inválida')
    recipe={'id':rid,'project':project,'version':1,'name':text(obj.get('name',''),120),
            'description':text(obj.get('description','')),'stages':entries(stages,True),'combinations':entries(combos,False),'config':cfg}
    if project=='mega':
        hold=cfg.get('holdout',{})
        if not isinstance(hold,dict) or hold.get('locked') is not True or hold.get('future',0)<3100:raise ValueError('Reserva e futuro devem permanecer travados')
        parts=[hold.get(n) for n in ('discovery','validation','reserve')]
        if not all(isinstance(x,list) and len(x)==2 and all(type(z)==int for z in x) and 1<=x[0]<=x[1]<hold['future'] for x in parts):raise ValueError('Partições cronológicas inválidas')
        if not (parts[0][1]<parts[1][0] and parts[1][1]<parts[2][0]):raise ValueError('Partições sobrepostas')
    if any(s['operator']=='pesquisa_retrospectiva' for s in recipe['stages']):
        from pesquisa_retrospectiva import config_check,PHASES
        config_check(cfg)
        if len(recipe['stages'])!=3 or any(s['operator']!='pesquisa_retrospectiva' for s in recipe['stages']):raise ValueError('Sequência retrospectiva requer as três etapas tipadas')
        descriptors=[s['research'] for s in recipe['stages']]
        if tuple(d['phase'] for d in descriptors)!=PHASES or len({d['protocol'] for d in descriptors})!=1:raise ValueError('Etapas retrospectivas incompatíveis')
    return recipe
def save(e,project,obj):
    with _LOCK:
        r=normalize(e,project,obj);p=root(e,project)/'recipes'/f"{r['id']}.json"
        if r['id'] in archive_entries(e,project):raise ValueError('Receita arquivada para consulta; use uma alternativa ativa')
        old=read(p) if p.exists() else None
        if old:
            r['version']=old['version']+1
            r['created']=old.get('created',now())
        else:r['created']=now()
        r['updated']=now();r['sha256']=digest({k:v for k,v in r.items() if k!='sha256'})
        atomic(p,r);return r
def ensure_default(e,project):
    if project=='mega':
        p=root(e,project)/'recipes'/f"{DEFAULT['id']}.json"
        if not p.exists():save(e,project,DEFAULT)
def archive_entries(e,project):
    q=root(e,project)/'archived_recipes.json'
    return read(q).get('entries',{}) if q.is_file() else {}
def list_all(e,project):
    with _LOCK:
        ensure_default(e,project);b=root(e,project);archived=archive_entries(e,project)
        recipes=[read(p) for p in sorted((b/'recipes').glob('*.json'))]
        return {'recipes':[r for r in recipes if r['id'] not in archived],
                'archived':[{'recipe':r,**archived[r['id']]} for r in recipes if r['id'] in archived],
                'runs':[status(e,project,p.parent.name) for p in sorted((b/'runs').glob('*/run.json'))]}
def run_path(e,p,i):return root(e,p)/'runs'/ident(i)/'run.json'
def status(e,p,i):
    with _LOCK:
        q=run_path(e,p,i)
        if not q.is_file():raise ValueError('Varredura não encontrada')
        r=read(q)
        if r.get('state')=='running' and (str(q) not in _WORKERS or not _WORKERS[str(q)].is_alive()):
            r['state']='paused' if r.get('pause_requested') else 'failed';r['error']='Processo anterior interrompido; retome do último recibo.';r['updated']=now();atomic(q,r)
        if r.get('state')=='blocked':r={**r,'legacy_state':'blocked','state':'failed'}
        return r
def _run_summary(r,progress_path):
    stages=r.get('recipe_snapshot',{}).get('stages',[])
    current=next((s for s in stages if s.get('id')==r.get('current_stage')),None)
    done=r.get('completed_stages',0); total=r.get('total_stages',0); skipped=r.get('skipped_stages',0); eligible=max(0,total-skipped)
    selected=r.get('combination_ids',[])
    p={'id':r['id'],'project':r['project'],'recipe_id':r['recipe_id'],
       'recipe_name':r.get('recipe_snapshot',{}).get('name',r['recipe_id']),
       'recipe_sha256':r['recipe_sha256'],
       'state':r['state'],'updated':r.get('updated'),'current_stage':r.get('current_stage'),
       'current_stage_title':current.get('title') if current else None,
       'completed_stages':done,'total_stages':total,'skipped_stages':skipped,'processed_stages':r.get('processed_stages',done),'eligible_stages':eligible,
       'stage_percent':100.*done/eligible if eligible and 0<=done<=eligible else None,'scope_percent':100.*done/total if total else None,
       'receipt_count':len(r.get('receipts',[])),'pause_requested':r.get('pause_requested',False),
       'error':r.get('error'),'current_calculations':None}
    if current and current.get('operator')=='calculo_declarativo':
        tasks=current.get('calculations',{})
        if all(isinstance(tasks.get(k),list) for k in selected):
            count=sum(len(tasks[k]) for k in selected)
            if count:
                completed=0
                if progress_path.is_file() and (r['state']=='running' or any(rc.get('stage')==current['id'] and rc.get('status')=='complete' for rc in r.get('receipts',[]))):
                    work=read(progress_path)
                    if work.get('stage')==current['id'] and work.get('recipe_sha256')==r.get('recipe_sha256') and work.get('total')==count:
                        completed=work.get('completed',0)
                if not isinstance(completed,int) or not 0<=completed<=count:completed=0
                p['current_calculations']={'completed':completed,'total':count,'percent':100.*completed/count}
    if current and current.get('operator')=='manual' and r['state']=='running' and progress_path.is_file():
        work=read(progress_path)
        if work.get('mode')=='adapted' and work.get('stage')==current['id'] and work.get('recipe_sha256')==r.get('recipe_sha256'):
            t=work.get('total');d=work.get('completed')
            if type(t) is int and type(d) is int and 0<=d<=t and t>0:p['current_calculations']={'completed':d,'total':t,'percent':100*d/t}
    declarative=[s for s in stages if s.get('operator')=='calculo_declarativo']
    planned=sum(sum(len(s.get('calculations',{}).get(k,[])) for k in selected) for s in declarative if not any(rc.get('stage')==s['id'] and rc.get('status')=='skipped' for rc in r.get('receipts',[]))) + sum(rc.get('adapted_task_count',0) for rc in r.get('receipts',[]) if rc.get('status')=='complete')
    actual=sum(rc.get('count',0) for rc in r.get('receipts',[]) if (rc.get('operator')=='calculo_declarativo' or rc.get('adapted_operator')=='calculo_declarativo') and rc.get('status')=='complete')
    live=p['current_calculations']
    if live and not any(rc.get('stage')==r.get('current_stage') and rc.get('status')=='complete' for rc in r.get('receipts',[])):
        actual+=live['completed']
        if current and current.get('operator')=='manual':planned+=live['total']
    p['declarative_calculations']={'completed':min(actual,planned),'total':planned,
        'percent':100.*min(actual,planned)/planned if planned else None,
        'all_stages_declarative':bool(stages) and len(declarative)==len(stages)}
    return p

def progress(e,p):
    # Read snapshots only when file metadata changes. Work counters are separately
    # journaled; the cache stores summaries, never heavy recipe snapshots.
    with _LOCK:
        b=root(e,p)
        result=[]
        paths=sorted((b/'runs').glob('*/run.json'))
        valid={str(q) for q in paths}
        for k in list(_SUMMARY_CACHE):
            if k.startswith(str(b)+os.sep) and k not in valid:_SUMMARY_CACHE.pop(k,None)
        for q in paths:
            k=str(q); work=q.parent/'progress.json'
            st=q.stat(); ws=work.stat().st_mtime_ns if work.is_file() else None
            alive=bool(_WORKERS.get(k) and _WORKERS[k].is_alive())
            key=(st.st_mtime_ns,st.st_size,ws,alive)
            cached=_SUMMARY_CACHE.get(k)
            if cached and cached[0]==key:result.append(cached[1]);continue
            run=status(e,p,q.parent.name)
            summary=_run_summary(run,work)
            st=q.stat()
            _SUMMARY_CACHE[k]=((st.st_mtime_ns,st.st_size,ws,alive),summary)
            result.append(summary)
        return sorted(result,key=lambda s:(s.get('updated') or '',s['id']),reverse=True)

def start(e,p,rid,combo_ids):
    with _LOCK:
        ensure_default(e,p);r=read(root(e,p)/'recipes'/f'{ident(rid)}.json')
        if rid in archive_entries(e,p):raise ValueError('Receita arquivada; execução indisponível')
        if not isinstance(combo_ids,list) or not all(isinstance(x,str) for x in combo_ids) or len(combo_ids)!=len(set(combo_ids)) or not combo_ids or not set(combo_ids)<={x['id'] for x in r['combinations']}:raise ValueError('Escolha combinações distintas da receita')
        existing=list_all(e,p)['runs']
        if any(x.get('state')=='running' and str(run_path(e,p,x['id'])) in _WORKERS and _WORKERS[str(run_path(e,p,x['id']))].is_alive() for x in existing):raise ValueError('Já existe varredura ativa')
        for x in existing:
            if x['recipe_sha256']==r['sha256'] and sorted(x['combination_ids'])==sorted(combo_ids) and x['state'] in ('running','paused','complete','complete_with_skips','failed','blocked'):
                if x['state'] in ('failed','blocked'):return resume(e,p,x['id'])
                return status(e,p,x['id'])
        i=uuid.uuid4().hex;q=run_path(e,p,i)
        run={'id':i,'project':p,'recipe_id':rid,'recipe_sha256':r['sha256'],'recipe_snapshot':r,'combination_ids':sorted(combo_ids),'state':'queued','current_stage':None,'completed_stages':0,'total_stages':len(r['stages']),'receipts':[],'error':None,'pause_requested':False,'updated':now()}
        import cognicao_mrc as cog
        try:plan=cog.prepare(e,root(e,p),run)
        except Exception as ex:cog.issue(root(e,p),'preflight',ex);raise
        atomic(q.parent/"cognitive-plan.json",plan)
        atomic(q,run);_launch(e,p,i);return read(q)
def pause(e,p,i):
    with _LOCK:
        r=status(e,p,i)
        if r['state'] in ('queued','running'):r['pause_requested']=True;r['updated']=now();atomic(run_path(e,p,i),r)
        return r
def resume(e,p,i):
    with _LOCK:
        r=status(e,p,i)
        if r['recipe_id'] in archive_entries(e,p):raise ValueError('Receita arquivada; execução indisponível')
        if r['state'] not in ('paused','failed','blocked','interrupted','queued'):raise ValueError('Execução já ativa ou concluída')
        q=run_path(e,p,i)
        if any(k!=str(q) and t.is_alive() for k,t in _WORKERS.items()):raise ValueError('Outra varredura em andamento; aguarde ou pause-a.')
        if r.get('error'):r.setdefault('attempt_errors',[]).append({'at':now(),'stage':r.get('current_stage'),'error':r['error'],'completed_stages':r['completed_stages']})
        r['retry_count']=r.get('retry_count',0)+1
        r['pause_requested']=False;r['error']=None;r['state']='queued';r['updated']=now()
        atomic(q,r);_launch(e,p,i);return read(q)
def _launch(e,p,i):
    q=run_path(e,p,i)
    if str(q) in _WORKERS and _WORKERS[str(q)].is_alive():return
    r=read(q);r['state']='running';r['updated']=now();atomic(q,r)
    t=threading.Thread(target=_worker,args=(e,p,i),daemon=True);_WORKERS[str(q)]=t;t.start()
def _worker(e,p,i):
    q=run_path(e,p,i)
    try:
        while True:
            with _LOCK:
                r=read(q);recipe=r['recipe_snapshot'];n=r.get('processed_stages',r['completed_stages'])
                if digest({k:v for k,v in recipe.items() if k!='sha256'})!=r['recipe_sha256']:raise ValueError('Receita congelada não corresponde ao SHA')
                if r['pause_requested']:r.update(state='paused',updated=now());atomic(q,r);return
                if n>=r['total_stages']:r.update(state='complete_with_skips' if r.get('skipped_stages',0) else 'complete',current_stage=None,updated=now());atomic(q,r);return
                stage=recipe['stages'][n];r.update(current_stage=stage['id'],updated=now());atomic(q,r)
                if stage['operator']=='calculo_declarativo':
                    count=sum(len(stage.get('calculations',{}).get(k,[])) for k in r['combination_ids'])
                    atomic(q.parent/'progress.json',{'recipe_sha256':r['recipe_sha256'],'stage':stage['id'],'completed':0,'total':count,'updated':now()})
            import cognicao_mrc as cog
            directory=root(e,p);planfile=q.parent/'cognitive-plan.json'
            plan=read(planfile) if planfile.exists() else cog.prepare(e,directory,r)
            if not planfile.exists():atomic(planfile,plan)
            routes=cog.stage_routes(directory,r,stage,plan,e)
            # Each attempt retains its receipt; completed stages are counted independently.
            rp=q.parent/f"receipt-{len(r['receipts'])+1:02d}.json"
            if rp.exists():
                previous=read(rp)
                if previous.get('stage')!=stage['id'] or previous.get('recipe_sha256')!=r['recipe_sha256'] or previous.get('operator')!=stage['operator'] or previous.get('cognitive',{}).get('revision')!=plan['revision']:raise ValueError('Recibo de recuperação divergente')
                verified=cog.final(e,r,stage,previous,plan,routes,q.parent,n)
                if verified['cognitive']['approved']!=previous['cognitive']['approved'] or verified['status']!=previous['status']:raise ValueError('Contraprova de recuperação reprovada')
                receipt={**previous,'receipt_sha256':sha(rp)}
            else:
                fn=EXEC.get(stage['operator'])
                if stage['operator']=='calculo_declarativo':
                    def confirmed(done,total):
                        with _LOCK:atomic(q.parent/'progress.json',{'recipe_sha256':r['recipe_sha256'],'stage':stage['id'],'completed':done,'total':total,'updated':now()})
                    out=stage_declarative(e,stage,r['combination_ids'],q.parent,n,confirmed,routes)
                elif stage['operator']=='pesquisa_retrospectiva' and p=='mega':
                    from pesquisa_retrospectiva import execute
                    out=execute(e,recipe['config'],stage,r['combination_ids'],q.parent,n)
                elif not fn or p!='mega':out={'status':'blocked','reason':'Etapa precisa de operador formalizado para este projeto.'}
                else:out=fn(e,recipe['config'],r['combination_ids'],q.parent)
                if out.get('status')=='blocked':
                    from formalizacao_adaptativa import attempt
                    previous_error=out.get('reason','Operador indisponível')
                    adapted,formalization=attempt(e,stage,r['combination_ids'],directory)
                    if adapted is not None and stage['operator']=='manual':
                        # Only mathematically explicit, exact tasks are adapted. Independent countercheck is required.
                        synthetic={**stage,'operator':'calculo_declarativo','calculations':adapted}
                        def adapted_progress(done,total):
                            with _LOCK:atomic(q.parent/'progress.json',{'recipe_sha256':r['recipe_sha256'],'stage':stage['id'],'completed':done,'total':total,'mode':'adapted','updated':now()})
                        native=stage_declarative(e,synthetic,r['combination_ids'],q.parent,n,adapted_progress,None)
                        valid=native['status']=='complete' and all(cog.independent(cog.factories(),t,q0['result']) and digest(t)==q0['task_sha256'] for k in r['combination_ids'] for t,q0 in zip(adapted[k],native['results'][k]))
                        if valid:
                            out={**native,'adaptation':formalization,'adapted_operator':'calculo_declarativo','adapted_task_count':native['count'],'independent_adapted_checks':True,'original_error':previous_error}
                        else:out={'status':'skipped','reason':'Contraprova da formalização reprovada','adaptation':formalization,'original_error':previous_error}
                    else:
                        out={'status':'skipped','reason':'Formalização automática esgotada; etapa sem cálculo verificável','adaptation':formalization,'original_error':previous_error}
                out=cog.final(e,r,stage,out,plan,routes,q.parent,n)
                receipt={'stage':stage['id'],'operator':stage['operator'],'recipe_sha256':r['recipe_sha256'],'at':now(),**out}
                atomic(rp,receipt);receipt['receipt_sha256']=sha(rp)
            try:cog.record(directory,r,stage,receipt,rp)
            except Exception as ex:cog.issue(directory,'persistência cognitiva',ex)
            with _LOCK:
                r=read(q);r['receipts'].append(receipt);r['updated']=now()
                if receipt['status']=='blocked':
                    r.update(state='failed',error=receipt.get('reason'));atomic(q,r);return
                if receipt['status']=='skipped':
                    r['skipped_stages']=r.get('skipped_stages',0)+1
                elif receipt['status'] in ('complete','done'):
                    r['completed_stages']+=1
                else:raise ValueError('Estado de recibo desconhecido')
                r['processed_stages']=n+1;atomic(q,r)
    except Exception as exc:
        with _LOCK:
            r=read(q);r.update(state='failed',error=f'{type(exc).__name__}: {str(exc)[:500]}',updated=now());atomic(q,r)
    finally:
        _WORKERS.pop(str(q),None)

def stage_declarative(e,stage,selected,out,n,confirmed=None,routes=None):
    tasks=stage['calculations']
    missing=[k for k in selected if k not in tasks]
    if missing:return {'status':'blocked','reason':'Combinacoes sem calculos declarados: '+', '.join(missing)}
    from atalhos_exatos import execute
    results={};shortcut_stats={'calculated':0,'reused_memory':0,'reused_disk':0,'elapsed_ns':0}
    total=sum(len(tasks[k]) for k in selected);done=0
    route_index=0
    for k in selected:
        result=[]
        for task in tasks[k]:
            e.validate_task(task)
            if routes is not None and task["operacao"] in ("binomial","hipergeometrica","frequencia"):
                import cognicao_mrc as cog
                task=cog.instantiate(e,task,routes[route_index]);route_index+=1
            value,shortcut=execute(e,task,out.parent.parent)
            shortcut_stats[shortcut['kind']]+=1;shortcut_stats['elapsed_ns']+=shortcut['elapsed_ns']
            result.append({'task_sha256':digest(task),'result':value,'shortcut':shortcut})
            done+=1
            if confirmed:confirmed(done,total)
        results[k]=result
    path=out/f'calculations-{n+1:02d}.json'
    atomic(path,results)
    return {'status':'complete','count':sum(map(len,results.values())),'result_file':path.name,'result_sha256':sha(path),'results':results,'shortcut_stats':shortcut_stats}

def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f,delimiter=';')
def stage_inventory(e,cfg,selected,out):
    real=e.MEGA_DATA/'entradas'/'real';h=cfg['holdout'];disc=h['discovery'];val=h['validation']
    draws={int(x['concurso']):set(int(x[f'd{i}']) for i in range(1,7)) for x in rows(real/'sorteios.csv') if disc[0]<=int(x['concurso'])<=val[1]}
    items=[];hits=[];seen=set();dups=0
    for fn,family in SOURCES.items():
        p=real/'legado'/fn
        if not p.is_file():items.append({'source':fn,'status':'missing'});continue
        if family!='compostas' or 'puras' not in selected:
            items.append({'source':fn,'status':'excluded','reason':'legado 08h diferente ou trilha não selecionada'});continue
        total=0;splits=Counter();six=Counter();bad=0
        for row in rows(p):
            k=int(row['concurso'])
            if k not in draws:continue  # no reserva/futuro
            split='discovery' if k<=disc[1] else 'validation'
            try:
                n=[int(row[f'n{i}']) for i in range(1,7)]
                if len(set(n))!=6 or not all(1<=a<=60 for a in n):raise ValueError
            except (KeyError,ValueError):bad+=1;continue
            # Historical stored outputs: no proof of pre-draw timing. Deduplicate exact source-independent technique+contest+set.
            key=(k,row['tecnica'],tuple(sorted(n)))
            if key in seen:dups+=1;continue
            seen.add(key);a=len(set(n)&draws[k]);total+=1;splits[split]+=1
            if a==6:six[split]+=1;hits.append({'contest':k,'technique':row['tecnica'],'family':'compostas_nao_classificada_fantasma','source':fn,'split':split,'kind':'retrospectivo'})
        items.append({'source':fn,'status':'auditado','sha256':sha(p),'rows':total,'splits':dict(splits),'six':dict(six),'invalid':bad})
    # Registered evidence from earlier coverage batches. These are selected reported successes;
    # exact rankings are absent, so they are NOT independent recomputations or prediction evidence.
    evidence=e.HOME/'receitas_rastreio'/'mega'/'evidencias'/'MRC-resultados-leva19-1127520.jsonl.gz'
    declared=[]
    if evidence.is_file():
        if evidence.stat().st_size>32*1024*1024:raise ValueError('Evidência acima do limite para esta bancada')
        records=0;dedup=set()
        with gzip.open(evidence,'rt',encoding='utf-8-sig') as g:
            for line in g:
                if records>=100000:raise ValueError('Evidência excede lote aprovado')
                v=json.loads(line);records+=1
                calc=v.get('calculo',{});result=v.get('resultado',{});rid=v.get('id')
                group=result.get('grupo',calc.get('grupo'));op=calc.get('operacao','não documentado')
                if type(rid)is not int or type(group)is not int or not 6<=group<=60:continue
                for k in result.get('casos_seis',[]):
                    if type(k)is not int or k not in draws or (rid,k) in dedup:continue
                    dedup.add((rid,k))
                    declared.append({'contest':k,'technique':f'LEVA19/{rid}','family':'composicao_massas_quantico_declarada','source':evidence.name,'split':'discovery' if k<=disc[1] else 'validation','kind':'declarado_sem_ranking','group':group,'params':{z:calc[z] for z in calc if z!='operacao'},'operator':op})
        items.append({'source':evidence.name,'status':'evidencia_selecionada_nao_recalculada','sha256':sha(evidence),'records':records,'reported_closings_discovery_validation':len(declared)})
    atomic(out/'historical-six-declared.json',declared)
    # Excluded or unavailable: no false claim of exhaustive formula search, phantom trails, or group coverage.
    inventory={'scope':'existing historical CSV only; discovery and validation; no reserve/future outcomes','draw_count':len(draws),'files':items,'duplicate_rows':dups,
               'exact_six_rows':len(hits),'unique_contests_six':len({x['contest'] for x in hits}),'ghost_trails':'não formalizadas/sem atribuição inequívoca nas fontes','declared_group_closings':len(declared),'declared_unique_contests':len({x['contest'] for x in declared}),'cover_catalogs':'leva 19 selecionada como evidência declarada; outras e rankings originais pendentes'}
    atomic(out/'inventory.json',inventory);atomic(out/'historical-six.json',hits)
    return {'status':'done','scope':'inventário parcial real','rows':sum(v.get('rows',0) for v in items),'six':len(hits),'coverage':inventory['unique_contests_six'],'declared_group_closings':len(declared),'declared_unique_contests':inventory['declared_unique_contests'],'file':'inventory.json','file_sha256':sha(out/'inventory.json'),'note':'Não é varredura exaustiva; as trilhas fantasmas exigem catálogo formal.'}
def astro_point(d,ast):
    import astronomy as ae
    from astro_mapas import longitudes
    loc=datetime.combine(d,datetime.strptime(ast['time'],'%H:%M').time(),tzinfo=ZoneInfo(ast['timezone']))
    utc=loc.astimezone(timezone.utc)
    t=ae.Time.Make(utc.year,utc.month,utc.day,utc.hour,utc.minute,float(utc.second))
    lng=[float(x) for x in longitudes(t)]
    gast=ae.SiderealTime(t)*15;ramc=math.radians((gast+float(ast['lon']))%360);eps=math.radians(23.4393-0.0130*(t.tt/36525));phi=math.radians(float(ast['lat']))
    asc=math.degrees(math.atan2(math.cos(ramc),-(math.sin(ramc)*math.cos(eps)+math.tan(phi)*math.sin(eps))))%360
    mc=math.degrees(math.atan2(math.sin(ramc),math.cos(ramc)*math.cos(eps)))%360
    return dict(zip(POINTS+('asc','mc'),lng+[asc,mc]))
def circular(a,b):return abs((a-b+180)%360-180)
def compat(a,b,w,orb):
    # Symbolic compatibility only; preconfigured weights, no fit to outcomes.
    terms=[]
    for k in a:
        for j in b:
            d=circular(a[k],b[j]);best=min(w,key=lambda x:abs(float(x)-d));z=abs(float(best)-d)
            if z<=orb:terms.append(float(w[best])*(1-z/orb))
    return {'score':sum(terms),'matched_aspects':len(terms)}
def stage_maps(e,cfg,selected,out):
    ast=cfg.get('astro',{});h=cfg['holdout']
    try:
        if ast.get('opposite')!='rotacao_180':raise ValueError('Perfil oposto precisa de operador formalizado')
        if not (-90<float(ast['lat'])<90 and -180<=float(ast['lon'])<=180):raise ValueError('Coordenadas inválidas')
        w=ast['weights'];orb=float(ast['orb_degrees'])
        if not 0<orb<=20 or not w or any(not 0<=float(k)<=180 or abs(float(v))>10 for k,v in w.items()):raise ValueError('Pesos/orbes inválidos')
        natal=astro_point(date.fromisoformat(ast['natal_date']),ast)
    except (ValueError,KeyError,ImportError) as exc:return {'status':'blocked','reason':f'Mapa: {exc}'}
    dfile=e.MEGA_DATA/'entradas'/'real'/'legado'/'datas_concursos.csv'
    ds=sha(dfile)
    # Same convention + same dated source: reuse only a proven completed map receipt.
    for prior in out.parent.glob('*/maps-20h.json'):
        if prior.parent==out:continue
        for rp in prior.parent.glob('receipt-*.json'):
            pr=read(rp)
            if pr.get('operator')!='mapas_20h' or pr.get('status')!='done' or pr.get('file_sha256')!=sha(prior):continue
            old=read(prior)
            if old.get('convention')==ast and old.get('source_sha256')==ds and all(v['contest']<h['future'] and v['contest']<=h['reserve'][1] for v in old['rows']) and len(old['rows'])==sum(1 for row in rows(dfile) if int(row['concurso'])<h['future'] and int(row['concurso'])<=h['reserve'][1]):
                import shutil
                shutil.copyfile(prior,out/'maps-20h.json')
                return {'status':'done','scope':'mapas idênticos reutilizados com SHA','maps':len(old['rows']),'file':'maps-20h.json','file_sha256':sha(out/'maps-20h.json'),'reused_from':prior.parent.name}
    result=[]
    for row in rows(dfile):
        k=int(row['concurso'])
        if k>=h['future'] or k>h['reserve'][1]:continue
        d=date.fromisoformat(row['data']);direct=astro_point(d,ast);opposite={k:(a+180)%360 for k,a in direct.items()}
        sc={'direto':compat(direct,natal,w,orb),'oposto':compat(opposite,natal,w,orb)}
        result.append({'contest':k,'date':row['data'],'day':direct,'opposite':opposite,'natal_aspects':sc,'moon_sun_phase_deg':(direct['lua']-direct['sol'])%360,'symbolic_max':max(sc,key=lambda p:sc[p]['score']),'symbolic_min':min(sc,key=lambda p:sc[p]['score'])})
    atomic(out/'maps-20h.json',{'convention':ast,'reference':natal,'location_verified':False,'source_sha256':sha(dfile),'rows':result,'warning':'Compatibilidade simbólica, hipótese. Sem casas completas ou local exato confirmado.'})
    return {'status':'done','scope':'efemérides históricas, perfis direct/opposite e compatibilidade simbólica; localização provisória','maps':len(result),'file':'maps-20h.json','file_sha256':sha(out/'maps-20h.json')}
def stage_cross(e,cfg,selected,out):
    paths=[out/'historical-six.json',out/'maps-20h.json']
    if not all(p.exists() for p in paths):return {'status':'blocked','reason':'Inventário e mapas devem preceder cruzamento.'}
    h=cfg['holdout'];a=read(paths[0]);d=out/'historical-six-declared.json';a+=read(d) if d.exists() else [];m={x['contest']:x for x in read(paths[1])['rows']};periods=cfg.get('periods',{});pp=periods.get('period',[]);mi=periods.get('micro',[])
    if not all(isinstance(x,list) and 0<len(x)<=24 and all(type(n)==int and 1<=n<=2400 for n in x) for x in (pp,mi)):return {'status':'blocked','reason':'Janelas de período/microperíodo devem ser inteiros explícitos.'}
    table=[];aggregate=Counter()
    for x in a:
        k=x['contest']
        if k not in m:continue
        z=m[k]
        for p in pp:
            for q in mi:
                table.append({'contest':k,'technique':x['technique'],'source':x['source'],'kind':x['kind'],'group':x.get('group',6),'split':x['split'],'period':p,'period_index':(k-1)//p,'micro':q,'micro_index':(k-1)//q,'symbolic_profile':z['symbolic_max']})
                aggregate[(x['split'],x['kind'],p,q,z['symbolic_max'])]+=1
    # Prescribed diagnostic transform only, scored historically; no output of combinations or prospective numbers.
    if cfg.get('transform',{}).get('mode')!='discretizacao_angular_diagnostica':return {'status':'blocked','reason':'Transformação ainda não formalizada em operador executável.'}
    draws=e.MEGA_DATA/'entradas'/'real'/'sorteios.csv';ev={}
    for x in rows(draws):
        k=int(x['concurso'])
        if h['discovery'][0]<=k<=h['validation'][1]:ev[k]={int(x[f'd{i}']) for i in range(1,7)}
    summary=defaultdict(lambda:{'n':0,'hits':0,'expected':0.0,'six':0,'duplicate_positions':0})
    for k,actual in ev.items():
        if k not in m:continue
        split='discovery' if k<=h['discovery'][1] else 'validation'
        for p in ('day','opposite'):
            # Fixed ordered Sun, Moon, Mercury, Venus, Mars, Jupiter. Not optimized.
            values=[int((m[k][p][pt]%360)//6)+1 for pt in POINTS[:6]];nset=set(values)
            a=summary[(split,p)];a['n']+=1;a['hits']+=len(actual&nset);a['expected']+=len(nset)*0.1;a['six']+=int(actual<=nset);a['duplicate_positions']+=6-len(nset)
    scores=[{'partition':k[0],'profile':k[1],**v,'average_hits':v['hits']/v['n'] if v['n'] else None,'baseline_average':v['expected']/v['n'] if v['n'] else None} for k,v in sorted(summary.items())]
    atomic(out/'cross-historical.json',{'scope':'audited and declared historical successes kept distinct; no future/reserve outcomes; windows proposed not discovered','rows':table,'aggregate':[{'partition':k[0],'kind':k[1],'period':k[2],'micro':k[3],'profile':k[4],'count':v} for k,v in aggregate.items()],'diagnostic_transform':scores,'limitations':'no class assignment for ghosts or full formula search; selected success contexts not a causal result'})
    return {'status':'done','scope':'cruzamento descritivo e teste histórico diagnóstico','rows':len(table),'mapped_success_rows':len({(x['contest'],x['source'],x['technique']) for x in table}),'diagnostic':scores,'file':'cross-historical.json','file_sha256':sha(out/'cross-historical.json')}
def stage_validate(e,cfg,selected,out):
    return {'status':'blocked','reason':'O catálogo integral de fórmulas e das trilhas fantasmas não tem recibos completos; local natal exato não confirmado; faltam comparação de todos os concursos com controles e correção de múltiplos testes. Reserva/futuro não abertos. Próxima etapa: formalizar domínios, operadores e evidências antes de prosseguir.'}
EXEC={'inventario_historico':stage_inventory,'mapas_20h':stage_maps,'cruzamento_descritivo':stage_cross,'validacao':stage_validate}


# Explicitly requested serial queue. No background auto-start of a new queue.
_QUEUE_WORKERS={}
def queue_path(e,p):return root(e,p)/'automatic_queue.json'
def queue_status(e,p):
    with _LOCK:
        q=queue_path(e,p)
        if not q.is_file():return {'state':'idle','total_recipes':0,'finished_recipes':0,'eligible_stages':0,'completed_stages':0,'skipped_stages':0,'percent':None}
        v=read(q);worker=_QUEUE_WORKERS.get(str(q))
        if v['state']=='running' and (not worker or not worker.is_alive()):
            v['state']='paused' if v.get('pause_requested') else 'failed'
            v['error']='Processo da fila anterior interrompido; retome do checkpoint.';atomic(q,v)
        entries=v['entries'];progressed=sum(x.get('completed_stages',0) for x in entries);skipped=sum(x.get('skipped_stages',0) for x in entries)
        if v.get('current_run') and v['index']<len(entries):
            try:
                active=status(e,p,v['current_run']);progressed+=active.get('completed_stages',0);skipped+=active.get('skipped_stages',0)
            except (OSError,ValueError,KeyError):pass
        planned=sum(x['total_stages'] for x in entries);eligible=max(0,planned-skipped)
        return {**v,'total_recipes':len(entries),'finished_recipes':v['index'],'planned_stages':planned,'eligible_stages':eligible,'completed_stages':progressed,'skipped_stages':skipped,'percent':100*progressed/eligible if eligible else None,'scope_percent':100*progressed/planned if planned else None}
def queue_start(e,p):
    with _LOCK:
        q=queue_path(e,p);old=queue_status(e,p)
        if old['state'] in ('running','paused','failed'):return old
        if any(t.is_alive() for t in _WORKERS.values()):raise ValueError('Outra execução ativa; aguarde ou pause-a.')
        recipes=list_all(e,p)['recipes'];entries=[{'recipe_id':r['id'],'sha':r['sha256'],'total_stages':len(r['stages']),'combinations':[c['id'] for c in r['combinations']],'state':'pending'} for r in recipes]
        if not entries:raise ValueError('Nenhuma receita cadastrada')
        v={'id':uuid.uuid4().hex,'state':'running','index':0,'entries':entries,'current_run':None,'pause_requested':False,'error':None,'updated':now()}
        if q.exists():atomic(q.parent/'queue-history'/f"{old['id']}.json",read(q))
        atomic(q,v);_queue_launch(e,p);return queue_status(e,p)
def queue_pause(e,p):
    with _LOCK:
        q=queue_path(e,p);v=queue_status(e,p)
        if v['state']=='running':
            raw=read(q);raw['pause_requested']=True;atomic(q,raw)
            if raw.get('current_run'):pause(e,p,raw['current_run'])
        return queue_status(e,p)
def queue_resume(e,p):
    with _LOCK:
        q=queue_path(e,p);v=queue_status(e,p)
        if v['state'] not in ('paused','failed'):raise ValueError('Fila não está pausada ou com erro')
        raw=read(q);raw['pause_requested']=False;raw['error']=None;raw['state']='running';atomic(q,raw);_queue_launch(e,p);return queue_status(e,p)
def _queue_launch(e,p):
    q=queue_path(e,p);old=_QUEUE_WORKERS.get(str(q))
    if old and old.is_alive():return
    worker=threading.Thread(target=_queue_worker,args=(e,p),daemon=True);_QUEUE_WORKERS[str(q)]=worker;worker.start()
def _queue_worker(e,p):
    q=queue_path(e,p)
    try:
        while True:
            with _LOCK:
                v=read(q)
                if v.get('pause_requested'):
                    if v.get('current_run'):
                        active=status(e,p,v['current_run'])
                        if active['state'] in ('running','queued'):
                            pause(e,p,active['id'])
                        else:v['state']='paused';atomic(q,v);return
                    else:v['state']='paused';atomic(q,v);return
                elif v['index']>=len(v['entries']):
                    v['state']='complete_with_skips' if any(x['state']!='complete' for x in v['entries']) else 'complete';v['current_run']=None;atomic(q,v);return
                else:
                    entry=v['entries'][v['index']]
                    if not v.get('current_run'):
                        r=read(root(e,p)/'recipes'/f"{entry['recipe_id']}.json")
                        if r['sha256']!=entry['sha']:
                            entry.update(state='skipped',reason='Receita mudou; inicie nova fila para a revisão atual',completed_stages=0,skipped_stages=entry['total_stages'])
                            v['index']+=1;atomic(q,v);continue
                        run=start(e,p,entry['recipe_id'],entry['combinations']);v['current_run']=run['id'];atomic(q,v)
                    else:
                        run=status(e,p,v['current_run'])
                        if run['state']=='paused':run=resume(e,p,run['id'])
                    if run['state'] in ('complete','complete_with_skips','failed','blocked','interrupted'):
                        entry.update(state=run['state'],run_id=run['id'],completed_stages=run['completed_stages'],skipped_stages=run.get('skipped_stages',0),reason=run.get('error'))
                        # A technical/integrity error remains an error, not a completed or skipped stage.
                        v['index']+=1;v['current_run']=None;v['updated']=now();atomic(q,v)
            time.sleep(.2)
    except Exception as ex:
        with _LOCK:
            v=read(q);v['state']='failed';v['error']=f'{type(ex).__name__}: {str(ex)[:400]}';atomic(q,v)
    finally:_QUEUE_WORKERS.pop(str(q),None)
