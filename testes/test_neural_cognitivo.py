"""Native synthetic measurements only, actual persisted receipts as source."""
import contextlib,hashlib,json,os,random,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'programa'/'ferramentas'))
import neural_cognitivo as neural

def sha(x):return hashlib.sha256(x.encode()).hexdigest()
with tempfile.TemporaryDirectory(prefix='mrc-neural-qa-',dir=root) as tmp:
    os.environ['LOCALAPPDATA']=tmp
    import calculos_json as e
    import receitas_rastreio as rr
    e.HOME=Path(tmp)/'calculos'
    pid=e.projetos.create(e,{'name':'QA neural only synthetic','types':[next(iter(e.projetos.TYPES))]})
    dest=Path(tmp)/"neural-unit-independent"
    assert neural.summary(dest)["training"]==0
    assert not (dest/neural._DB).exists()
    rng=random.Random(3012)
    tasks=[]
    # No real outcomes. 288 distinct parameter sets of exact native binomial tasks.
    for i in range(288):
        n=rng.randint(20,245); k=rng.randint(1,n); p=(i+1)/300
        tasks.append({'operacao':'binomial','nome':'QA'+str(i),'n':n,'minimo':k,'p':p})
    # Native receipt stages max 32 calculations.
    stages=[{'id':'calc'+str(j),'operator':'calculo_declarativo','title':'Synthetic','description':'Synthetic latency only',
             'calculations':{'a':tasks[i:i+24]}} for j,i in enumerate(range(0,len(tasks),24))]
    # Save/run two recipes to respect any stage count cap; validation attaches no results to neural.
    for batch in range(0,len(stages),4):
        spec={'id':'qa-neural-'+str(batch),'project':pid,'name':'Synthetic latency QA','description':'No historic or future draw data',
              'config':{},'stages':stages[batch:batch+4],'combinations':[{'id':'a','title':'QA','description':'synthetic'}]}
        recipe=rr.save(e,pid,spec)
        run=rr.start(e,pid,recipe['id'],['a'])
        for _ in range(1200):
            run=rr.status(e,pid,run['id'])
            if run['state'] in ('complete','failed','complete_with_skips'):break
            time.sleep(.01)
        assert run['state']=='complete',run
        q=rr.run_path(e,pid,run['id']).parent
        for i,(stage,receipt) in enumerate(zip(recipe['stages'],run['receipts']),1):
            disk=q/f'receipt-{i:02d}.json'
            assert rr.sha(disk)==receipt['receipt_sha256']
            assert rr.sha(q/receipt['result_file'])==receipt['result_sha256']
            batch_records=[]
            for j,(t,row) in enumerate(zip(stage['calculations']['a'],receipt['results']['a'])):
                assert rr.digest(t)==row['task_sha256']
                assert row['result']==e.exact(t)
                rec={'id':sha(receipt['receipt_sha256']+':a:'+str(j)),'scope':'operational','verified':True,
                     'operator':t['operacao'],'features':neural.features_for_task(t),
                     'kind':row['shortcut']['kind'],'elapsed_ns':row['shortcut']['elapsed_ns']}
                batch_records.append(rec)
            outs=neural.observe_many(dest,batch_records);assert all(o['accepted'] for o in outs),outs
    s=neural.summary(dest);m=s['models'][0]
    assert m['training']>128 and m['evaluation']>=40,s
    assert m['train_groups']==m['training']
    assert m['training']+m['holdout_seen']==288
    assert m['evaluation']+m['holdout_warmup']==m['holdout_seen']
    assert not s['promoted'] and not m['promoted']
    original=neural._new('binomial')
    assert m['weights']['w']!=original['w']
    assert m['metrics']['mse_log10_ns_scaled']['ridge'] is not None
    # Dedup, invalid data, reused shortcuts and identical holdout features don't train.
    prev=neural.summary(dest)
    assert neural.observe(dest,rec)['status']=='duplicate'
    assert neural.observe(dest,dict(rec,id=sha('unverified'),verified=False))['status']=='excluded'
    assert neural.observe(dest,dict(rec,id=sha('wrong'),kind='reused_disk'))['status']=='excluded'
    assert neural.observe(dest,dict(rec,id=sha('nan'),features=[float('nan')]*6))['status']=='excluded'
    assert neural.observe(dest,dict(rec,id=sha('bad scope'),scope='forecast'))['status']=='excluded'
    assert prev==neural.summary(dest)
    for i in range(10000):
        h=[i/10000,0.0,0.0,0.0,0.0,0.0]
        if neural._split(neural._sig('binomial',h))=='holdout':break
    base=dict(rec,features=h,id=sha('hold-a'))
    assert neural.observe(dest,base)['split']=='holdout'
    first=neural.summary(dest)
    assert neural.observe(dest,dict(base,id=sha('hold-b')))['status']=='holdout_repeat_excluded_from_metrics'
    second=neural.summary(dest)
    assert first['models'][0]['weights']==second['models'][0]['weights']
    assert first['training']==second['training'] and first['evaluation']==second['evaluation']
    # Independent process reload, state preserved verbatim. No production path touched.
    cmd=[sys.executable,'-c',"import sys,json; sys.path.insert(0,sys.argv[1]); import neural_cognitivo as n; print(json.dumps(n.summary(sys.argv[2]),sort_keys=True))",str(root/'programa'/'ferramentas'),str(dest)]
    restarted=json.loads(subprocess.check_output(cmd,text=True,encoding='utf8'))
    assert restarted==second
    with contextlib.closing(sqlite3.connect(dest/neural._DB)) as db:
        assert db.execute("SELECT COUNT(*) FROM seen s JOIN groups g ON s.signature=g.signature WHERE s.split!=g.split").fetchone()[0]==0
        assert db.execute("SELECT COUNT(*) FROM seen").fetchone()[0]==290
    assert neural.summary(Path(tmp)/'other')['training']==0
    print(json.dumps({'checks':'17/17','native_receipts':12,'native_tasks':288,'training':second['training'],'evaluation':second['evaluation'],
                      'holdout_seen':second['models'][0]['holdout_seen'],'metrics':m['metrics'],'status':m['status'],
                      'weights_changed':True,'restart_equal':True,'no_promotion':True},ensure_ascii=True,indent=2))
