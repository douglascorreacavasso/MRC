import sys, time, numpy as np, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0,'.')
import mcr6, sondas
nomes=sys.argv[1:] 
for nome,(g,c) in sondas.SONDAS.items():
    if nomes and not any(k in nome for k in nomes): continue
    r={}
    for plant in (True,False):
        rng=np.random.default_rng(11)
        X,nm,ex=g(rng,plant)
        t=time.time()
        res=mcr6.rodar_matriz(X,nm,np.random.default_rng(1),alvo=ex.get("alvo"))
        erros=[a["descricao"] for a in mcr6._achados(res) if False]
        err=[ (k,v[0]["descricao"]) for k,v in res.items() if isinstance(v,list) and v and isinstance(v[0],dict) and v[0].get("tipo")=="erro"]
        r[plant]=(c(res,ex), round(time.time()-t,1), len(mcr6._achados(res)), err)
    print(nome[:50],"| plantado achou:",r[True][0],r[True][1],"s, achados",r[True][2],"| controle achados:",r[False][2],r[False][3] or r[True][3])
