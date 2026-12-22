"""Synthetic pattern discovery; split by generator family, not by rows alone."""
import json,tempfile
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from ferramentas import triagem_replicacao as T

TRAIN=('step_mix','count_slope','trend_batches')
TEST=('sigmoid_mix','additive_plateau','threshold_batches')
NULL=('no_signal',)

def generate(kind,ident):
    r=np.random.default_rng(ident)
    N=460
    colors=r.uniform(.15,.65,24)
    X=r.random((N,24))<colors
    planted=set(r.choice(24,4,replace=False))
    drift=set(r.choice(sorted(set(range(24))-planted),4,replace=False))
    positive=sorted(planted)
    a=X[:,positive].astype(float)@r.uniform(.07,.13,4)
    nuisance=X[:,sorted(drift)].astype(float)@r.uniform(.08,.17,4)
    batch=np.arange(N)<260
    if kind=='step_mix':p=.15+a+.03*(a>.23)+nuisance*(.85+batch*.4)
    elif kind=='count_slope':p=.14+a*.82+nuisance*(1.2-batch*.55)
    elif kind=='trend_batches':p=.17+a+np.sin(np.arange(N)*.04)*.055+nuisance*(.75+batch*.5)
    elif kind=='sigmoid_mix':p=.10+.6/(1+np.exp(-7*(a-.25)))+nuisance*(.80+batch*.45)
    elif kind=='additive_plateau':p=.15+np.minimum(a,.32)+nuisance*(1.2-batch*.42)
    elif kind=='threshold_batches':p=np.where(batch,.18,.14)+a*.8+.05*(a>.22)+nuisance*(.7+batch*.65)
    else:p=np.full(N,.33);planted=set()
    y=r.random(N)<np.clip(p,.01,.94)
    return X.astype(int).tolist(),y.astype(int).tolist(),planted

def main():
    rows=[]
    with tempfile.TemporaryDirectory() as home:
        e=SimpleNamespace(HOME=Path(home)); pid='a'*32
        for g,domain in enumerate(TRAIN):
            for i in range(45):
                ident=10000+1000*g+i;x,y,stable=generate(domain,ident)
                rules=T.rank(e,pid,x,y,corte=260,policy='replication')['rules']
                rng=np.random.default_rng(ident+10)
                rng.shuffle(rules)
                for item in rules:
                    if item['j'] not in stable and item['q_reserva']>.7:continue
                    T.confirm(e,pid,item['evidence_id'],item['features'],item['j'] in stable,f'exp-{ident}',in_review=True)
        before=T.graph.summary(e,pid)
        for g,domain in enumerate(TEST+NULL):
            for i in range(30):
                ident=30000+1000*g+i;x,y,stable=generate(domain,ident)
                for method in ('native','replication','shadow'):
                    r=T.rank(e,pid,x,y,corte=260,policy=method); assert r['policy']==method
                    z=r['rules'][:4]
                    found=[v['j'] for v in z if v['j'] in stable]
                    rows.append({'generator':domain,'id':ident,'method':method,'true_top4':len(found),
                                'fd_q05':sum(max(v['q_descoberta'],v['q_reserva'])<=.05 and v['j'] not in stable for v in r['rules']),
                                'q05':sum(max(v['q_descoberta'],v['q_reserva'])<=.05 for v in r['rules'])})
        assert T.graph.summary(e,pid)==before
    scores={}
    for method in ('native','replication','shadow'):
        non_null=[r for r in rows if r['method']==method and r['generator'] not in NULL]
        null=[r for r in rows if r['method']==method and r['generator'] in NULL]
        scores[method]={'true_top4':sum(r['true_top4'] for r in non_null),
                        'precision_at4':sum(r['true_top4'] for r in non_null)/(len(non_null)*4),
                        'null_q05_any':sum(r['q05']>0 for r in null),
                        'by_generator':{g:sum(r['true_top4'] for r in non_null if r['generator']==g)/120 for g in TEST}}
    return {'train_generators':TRAIN,'test_generators':TEST,'null_control_generators':NULL,'training':before,
            'scores':scores,'rows':rows,'note':'Candidate prioritization; synthetic planted rule identity provides labels, not causal proof.'}
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2))
