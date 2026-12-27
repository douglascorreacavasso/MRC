"""Native, synthetic recipe smoke test; no production state or historical outcomes."""
import os,sys,tempfile,time,copy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'programa'/'ferramentas'))
with tempfile.TemporaryDirectory(prefix='mrc-recipe-qa-') as profile:
    os.environ['LOCALAPPDATA']=profile
    import calculos_json as e
    import receitas_rastreio as rr
    e.HOME=Path(profile)/'calculos'
    p=e.projetos.create(e,{'name':'QA','types':[next(iter(e.projetos.TYPES))]})
    base={'id':'qa-native','project':p,'name':'Synthetic fixture','description':'No forecast','config':{},'stages':[{'id':'calc','title':'Frequency','description':'Synthetic calculation','operator':'calculo_declarativo','calculations':{'a':[{'operacao':'frequencia','valores':[1,2,3,4],'limiar':3}],'b':[{'operacao':'binomial','n':2,'minimo':1,'p':.5}]}}],'combinations':[{'id':'a','title':'A','description':'synthetic'},{'id':'b','title':'B','description':'synthetic'}]}
    def terminal(run):
        for _ in range(200):
            res=rr.status(e,p,run['id'])
            if res['state'] in {'complete','failed','complete_with_skips'}:return res
            time.sleep(.025)
        raise TimeoutError()
    def bad(obj):
        try:rr.normalize(e,p,obj)
        except ValueError:return True
        return False
    x=rr.save(e,p,base)
    assert len(x['stages'][0]['calculations'])==2
    a=terminal(rr.start(e,p,x['id'],['a']))
    assert a['state']=='complete'
    assert a['receipts'][0]['results']['a'][0]['result']['probabilidade_empirica']==.5
    assert 'b' not in a['receipts'][0]['results']
    b=terminal(rr.start(e,p,x['id'],['b']))
    assert b['state']=='complete' and 'a' not in b['receipts'][0]['results']
    assert rr.sha(rr.run_path(e,p,a['id']).parent/a['receipts'][0]['result_file'])==a['receipts'][0]['result_sha256']
    q=copy.deepcopy(base);q['stages'][0]['calculations']['a'][0]['operacao']='cruzar_fontes';assert bad(q)
    q=copy.deepcopy(base);q['stages'][0]['calculations']['c']=q['stages'][0]['calculations']['a'];assert bad(q)
    q=copy.deepcopy(base);del q['stages'][0]['calculations']['b'];q=rr.save(e,p,q)
    blocked=terminal(rr.start(e,p,q['id'],['b']))
    assert blocked['state']=='complete_with_skips' and blocked['completed_stages']==0 and blocked['skipped_stages']==1
    print('7/7: native calculations, combination isolation, hash, scope, explicit block.')
