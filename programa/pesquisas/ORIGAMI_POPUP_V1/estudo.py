"""Experiência offline. stdin: JSON produzido por extrair.cjs; argv[1]: padroes_auto.py do MRC."""
import hashlib, json, sys
import numpy as np
from importlib.util import spec_from_file_location, module_from_spec
path = sys.argv[1] if len(sys.argv)>1 else None
if path:
    spec = spec_from_file_location("padroes_auto_mrc",path)
    m = module_from_spec(spec)
    spec.loader.exec_module(m)
else:
    from programa.ferramentas import padroes_auto as m
d=json.load(sys.stdin)
groups=sorted({r["model"] for r in d["fixtures"]},key=lambda s:hashlib.sha256(s.encode()).hexdigest())
c=int(.7*len(groups))
treino=set(groups[:c]); teste=set(groups[c:]); assert treino.isdisjoint(teste)
rs=sorted(d["fixtures"],key=lambda r:r["model"] not in treino)
assert len({r["model"] for r in rs})==23
nomes=["ratio<-.15","ratio<-.4","ratio<-.75","ratio>.15","ratio>.4","ratio>.75","abs(ratio)>.4","contorno>=30","angulo>=45"]
X=np.array([[r["ratio"]<-.15,r["ratio"]<-.4,r["ratio"]<-.75,r["ratio"]>.15,r["ratio"]>.4,r["ratio"]>.75,abs(r["ratio"])>.4,r["large"],r["steep"]] for r in rs],bool)
y=np.array([r["loose"] for r in rs],bool)
cut=sum(r["model"] in treino for r in rs)
testes=m._regras1({"X":X,"corte":cut,"alvos":{"cola_insuficiente":y}})
# A classificação é selecionada no treino por acurácia balanceada, não por p nominal
# (perturbações do mesmo modelo não são independentes).
def score(a,b):
    return {"n":len(a),"acertos":int((a==b).sum()),
            "balanceada":float(.5*(b[a].mean()+(~b[~a]).mean())),
            "tp":int((a&b).sum()),"tn":int((~a&~b).sum()),
            "fp":int((~a&b).sum()),"fn":int((a&~b).sum())}
def pred(regra):
    p=X[:,regra["j"]]; return p if regra["sentido"]>0 else ~p
validas=[r for r in testes if 8<=r["n"]<=cut-8]
best=max(validas,key=lambda r:score(y[:cut],pred(r)[:cut])["balanceada"])
p=pred(best)
baseline=np.repeat(bool(y[:cut].mean()>=.5),len(y))
holdout=score(y[cut:],p[cut:])
cat=d["rows"]
print(json.dumps({"origami":d["rev"],"mrc":"545dfece5656a4c8e6776edcdd41b2317a5b6879",
 "amostra_catalogo":{"modelos":len(cat),"modelos_com_articulacao_filha":sum(x["child"]>0 for x in cat),
 "cola_insuficiente":[x["id"] for x in cat if x["loose"]],"angulos":d["angles"],
 "modelos_com_cruzamento_amostrado":sum(x["cross"]>0 for x in cat)},
 "casos":len(y),"modelos_treino":sorted(treino),"modelos_reserva":sorted(teste),
 "regra":nomes[best["j"]],"prever_defeito_se_regra_verdadeira":best["sentido"]==1,
 "treino":score(y[:cut],p[:cut]),"reserva":holdout,
 "reserva_baseline":score(y[cut:],baseline[cut:]),
 "reserva_sem_alteracoes":score(y[cut:][[not r["offset"] for r in rs[cut:]]],p[cut:][[not r["offset"] for r in rs[cut:]]]) if len(set(y[cut:][[not r["offset"] for r in rs[cut:]]]))==2 else None,
 "limite":"Rotulagem pelo validador original de cola, não por montagem física; variantes de um modelo não são independentes. Ausência de cruzamentos em cinco ângulos não prova ausência contínua. Regra de triagem, sem promoção automática."},ensure_ascii=False,indent=2))
