"""Atalhos nativos: primeiro cálculo, equivalência por parâmetros, reinício, isolamento, invalidação."""
import sys,os,tempfile,time,statistics,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'programa'/'ferramentas'))
with tempfile.TemporaryDirectory(prefix='mrc-atalhos-qa-') as p:
    os.environ['LOCALAPPDATA']=p
    import calculos_json as e
    import receitas_rastreio as rr
    import atalhos_exatos as a
    e.HOME=Path(p)/'calculos'
    pid=e.projetos.create(e,{'name':'QA','types':[next(iter(e.projetos.TYPES))]})
    task={'operacao':'binomial','nome':'A','n':1000,'minimo':300,'p':.3}
    e.validate_task(task)
    spec={'id':'qa-shortcut','project':pid,'name':'QA shortcut','description':'Only synthetic','config':{},'stages':[{'id':'calc','operator':'calculo_declarativo','title':'Calc','description':'Only synthetic','calculations':{'a':[task]}}],'combinations':[{'id':'a','title':'A','description':'Synthetic'}]}
    def terminal(r):
        for _ in range(200):
            q=rr.status(e,pid,r['id'])
            if q['state'] in ('complete','failed','complete_with_skips'):return q
            time.sleep(.025)
        raise TimeoutError()
    def go(spec):
        x=rr.save(e,pid,spec);r=terminal(rr.start(e,pid,x['id'],['a']))
        assert r['state']=='complete',r
        return r['receipts'][0]
    r1=go(spec);assert r1['shortcut_stats']['calculated']==1
    spec2=copy.deepcopy(spec);spec2['stages'][0]['calculations']['a'][0]['nome']='Mesmo cálculo rótulo novo'
    r2=go(spec2);assert r2['shortcut_stats']['reused_memory']==1
    assert r1['results']['a'][0]['result']==r2['results']['a'][0]['result']
    assert r1['results']['a'][0]['task_sha256']!=r2['results']['a'][0]['task_sha256']
    a._LRU.clear()
    r3=go(spec2);assert r3['shortcut_stats']['reused_disk']==1
    assert r3['results']['a'][0]['result']==r1['results']['a'][0]['result']
    spec3=copy.deepcopy(spec2);spec3['stages'][0]['calculations']['a'][0]['p']=.31
    r4=go(spec3);assert r4['shortcut_stats']['calculated']==1
    assert r4['results']['a'][0]['result']!=r1['results']['a'][0]['result']
    assert a.execute(e,task,Path(p)/'isolated')[1]['kind']=='calculated'
    freq={'operacao':'frequencia','valores':[1,2,3],'limiar':2}
    assert a.execute(e,freq,Path(p)/'isolated')[1]['kind']=='calculated'
    project_root=rr.root(e,pid);timings=[];hits=[]
    for _ in range(100):
        t=time.perf_counter_ns();expected=e.exact(task);timings.append(time.perf_counter_ns()-t)
        t=time.perf_counter_ns();result,info=a.execute(e,task,project_root);hits.append(time.perf_counter_ns()-t)
        assert result==expected and info['kind']=='reused_memory', (info,result,expected,list(a._LRU.keys()))
    print('10/10 native receipts, changed parameter miss, persistence, isolation, bypass; median cold compute ns',statistics.median(timings),'warm lookup ns',statistics.median(hits),'speedup',round(statistics.median(timings)/statistics.median(hits),2))
