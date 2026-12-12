#!/usr/bin/env python3
"""Explica 3092/3094 e testa detectores de regime sem memorizar o holdout."""
from __future__ import annotations
import csv,json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos")
ROOT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ"
MATRIZ=ROOT/"DOZE_ESCOLAS_ASTROLOGICAS/MATRIZ_12_ESCOLAS.csv"
DIV=ROOT/"ULTIMO_FALTANTE_VARREDURA_DIVERGENTE/RESULTADO.json"
ANC=ROOT/"MAPA_ANCESTRAL_PERIODOS/MAPA_ANCESTRAL_TODOS_CONCURSOS.csv"
SORTEIOS=MCR/"MEGA_REAL/entradas/real/sorteios.csv"
OUT=ROOT/"APROFUNDAMENTO_CASOS_PROMISSORES"
ASSOC=("pares","trios","negativas","grafo")

def csvrows(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f,delimiter=";"))
def rank(scores,n):
    ordem=np.argsort(-np.asarray(scores),kind="stable")+1
    return int(np.where(ordem==n)[0][0])+1
def chave_col(vals,fit):
    z=np.asarray(vals,float); b=z[fit]; u=np.unique(b)
    if len(u)<=16:return z.astype(str)
    q=np.unique(np.quantile(b,[0,.1,.25,.5,.75,.9,1])); return np.digitize(z,q[1:-1],right=True).astype(str) if len(q)>2 else np.zeros(len(z)).astype(str)
def modelo(keys,draws,fit,t):
    g=np.ones(60); p=np.ones(60); alvo=keys[t]; suporte=0
    for i in fit:
        g[np.array(draws[i])-1]+=1
        if keys[i]==alvo:p[np.array(draws[i])-1]+=1; suporte+=1
    gn=g/g.sum(); pn=p/p.sum(); return .35*gn+.65*pn,gn,pn,suporte
def escolha_assoc(d):
    c=Counter(d[m]["sugerido"] for m in ASSOC); n,k=c.most_common(1)[0]; return n,k

def main():
    mr=csvrows(MATRIZ); concursos=[int(r["concurso"]) for r in mr]; ix={c:i for i,c in enumerate(concursos)}
    sr={int(r["concurso"]):r for r in csvrows(SORTEIOS)}; draws=[[int(sr[c][f"d{i}"]) for i in range(1,7)] for c in concursos]
    cols=[k for k in mr[0] if k!="concurso"]; X={k:np.array([float(r[k]) for r in mr]) for k in cols}
    explicacoes={}
    for concurso,missing in ((3092,39),(3094,17)):
        t=ix[concurso]; fit=np.arange(t); ach=[]
        for col in cols:
            keys=chave_col(X[col],fit); sc,g,p,sup=modelo(keys,draws,fit,t)
            ach.append({"variavel":col,"valor":float(X[col][t]),"suporte_regime":sup,"rank_faltante":rank(sc,missing),
                        "lift_faltante":float(p[missing-1]/g[missing-1]),"rank_global":rank(g,missing),"deslocamento":rank(g,missing)-rank(sc,missing)})
        ach.sort(key=lambda q:(q["rank_faltante"],-q["lift_faltante"],-q["suporte_regime"]))
        explicacoes[str(concurso)]={"faltante":missing,"melhores_entradas":ach[:30],"maiores_deslocamentos":sorted(ach,key=lambda q:q["deslocamento"],reverse=True)[:20]}
    d=json.loads(DIV.read_text(encoding="utf-8")); val=d["detalhes_validacao"]; hold=d["detalhes_holdout"]
    # Meta-seletor temporal: primeiros 100 casos ensinam, 54 seguintes escolhem a variável; holdout só é aberto depois.
    meta_train=val[:100]; meta_val=val[100:]
    candidatos=[]
    for col in cols:
        vals=X[col]; fit_idx=np.array([ix[int(q["concurso"])] for q in meta_train]); keys=chave_col(vals,fit_idx)
        tabela=defaultdict(lambda:[1,1]) # suavização: associação, kNN
        for q in meta_train:
            a,_=escolha_assoc(q); k=q["knn"]["sugerido"]; y=q["missing"]; z=tabela[keys[ix[q["concurso"]]]]
            z[0]+=int(a==y); z[1]+=int(k==y)
        def medir(rows):
            det=[]
            for q in rows:
                a,conc=escolha_assoc(q); k=q["knn"]["sugerido"]; z=tabela[keys[ix[q["concurso"]]]]
                usar_assoc=(conc==4) or (z[0]>z[1]+1); pred=a if usar_assoc else k
                det.append({"concurso":q["concurso"],"missing":q["missing"],"pred":pred,"familia":"associacao" if usar_assoc else "knn","acertou":pred==q["missing"]})
            return {"n":len(det),"top1":sum(x["acertou"] for x in det),"detalhes":det}
        candidatos.append({"variavel":col,"meta_validacao":medir(meta_val),"tabela":{k:v for k,v in tabela.items()}})
    candidatos.sort(key=lambda q:q["meta_validacao"]["top1"],reverse=True); best=candidatos[0]
    # Reajusta o detector vencedor com todos os 154 casos antes de abrir os dois finais.
    col=best["variavel"]; fit_idx=np.array([ix[int(q["concurso"])] for q in val]); keys=chave_col(X[col],fit_idx); tab=defaultdict(lambda:[1,1])
    for q in val:
        a,_=escolha_assoc(q); z=tab[keys[ix[q["concurso"]]]]; z[0]+=int(a==q["missing"]); z[1]+=int(q["knn"]["sugerido"]==q["missing"])
    final=[]
    for q in hold:
        a,conc=escolha_assoc(q); z=tab[keys[ix[q["concurso"]]]]; usar=(conc==4) or (z[0]>z[1]+1); pred=a if usar else q["knn"]["sugerido"]
        final.append({"concurso":q["concurso"],"missing":q["missing"],"pred":pred,"familia":"associacao" if usar else "knn","concordancia":conc,"regime":keys[ix[q["concurso"]]],"placar_regime":z,"acertou":pred==q["missing"]})
    out={"explicacao_dos_dois_casos":explicacoes,"meta_seletor":{"variavel_escolhida":col,"meta_validacao":best["meta_validacao"],"holdout":{"n":len(final),"top1":sum(x["acertou"] for x in final),"detalhes":final}},
         "top_detectores_meta_validacao":[{"variavel":x["variavel"],"top1":x["meta_validacao"]["top1"],"n":x["meta_validacao"]["n"]} for x in candidatos[:30]],
         "limite":"dois casos finais explicam mecanismos, mas não satisfazem sozinhos a regra de três"}
    OUT.mkdir(parents=True,exist_ok=True); (OUT/"RESULTADO.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"RELATORIO.md").write_text("# Aprofundamento 3092 e 3094\n\n"+json.dumps({"meta_seletor":out["meta_seletor"],"limite":out["limite"]},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"meta_seletor":out["meta_seletor"],"top_3092":explicacoes["3092"]["melhores_entradas"][:5],"top_3094":explicacoes["3094"]["melhores_entradas"][:5]},ensure_ascii=False))
if __name__=="__main__":main()
