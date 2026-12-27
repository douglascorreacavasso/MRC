"""Grafo de receitas: teste exclusivamente sintético, sem perfil de produção."""
import os,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'programa/ferramentas'))
with tempfile.TemporaryDirectory(prefix='mrc-grafo-fixture-') as p:
    os.environ['LOCALAPPDATA']=p
    import calculos_json as e
    import receitas_rastreio as rr
    import grafo_receitas as g
    e.HOME=Path(p)/'calculos'
    pid=e.projetos.create(e,{'name':'QA','types':[next(iter(e.projetos.TYPES))]})
    recipe={'id':'qa-graph','project':pid,'name':'QA','description':'Synthetic','config':{},'stages':[{'id':'calc','title':'Calc','description':'Synthetic','operator':'calculo_declarativo','calculations':{'a':[{'operacao':'binomial','n':2,'minimo':1,'p':.5}]}}],'combinations':[{'id':'a','title':'A','description':'Synthetic'}]}
    x=rr.save(e,pid,recipe)
    first=g.project_graph(e,pid)
    assert first['categorias']['receita']==1 and first['categorias'].get('recibo',0)==0
    run=rr.start(e,pid,x['id'],['a'])
    for _ in range(200):
        run=rr.status(e,pid,run['id'])
        if run['state'] in ('complete','failed','complete_with_skips'):break
        time.sleep(.025)
    assert run['state']=='complete'
    second=g.project_graph(e,pid)
    assert second['categorias']['recibo']==1 and second['categorias']['execucao']==1
    assert len(second['nos'])>len(first['nos']) and not second['issues']
    assert g.project_graph(e,pid)==second
    assert second['categorias']['receita']==1
    rec=rr.run_path(e,pid,run['id']).parent/'receipt-01.json'
    body=rr.read(rec);body['count']=99;rr.atomic(rec,body)
    third=g.project_graph(e,pid)
    assert third['categorias'].get('recibo',0)==0 and third['issues']
    print('7/7: plan versus receipt, growth, stable dedup, tamper excluded.')
