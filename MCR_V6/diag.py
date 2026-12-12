import sys, numpy as np, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0,'.')
import mcr6, sondas
chaves=sys.argv[1]; plant=sys.argv[2]=="1"
for nome,(g,c) in sondas.SONDAS.items():
    if chaves not in nome: continue
    rng=np.random.default_rng(11); X,nm,ex=g(rng,plant)
    res=mcr6.rodar_matriz(X,nm,np.random.default_rng(1),alvo=ex.get("alvo"))
    for a in mcr6._achados(res): print(a["ferramenta"],"|",a["descricao"][:170],"| p",round(a["p"],3))
