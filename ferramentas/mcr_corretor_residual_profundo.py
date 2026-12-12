#!/usr/bin/env python3
"""Aprofunda a pista de 9 acertos sem substituí-la: aprende só o resíduo.

Receita principal fica congelada. O corretor é escolhido em 2885..3084 e o
holdout 3085..3094 permanece intocado até a medição final.
"""
from __future__ import annotations
import importlib.util, json
from pathlib import Path
import numpy as np

RAIZ=Path(__file__).resolve().parents[1]
def modulo(nome, arq):
    sp=importlib.util.spec_from_file_location(nome,RAIZ/"ferramentas"/arq)
    m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
m=modulo("base","mcr_signos_sorte_holdout10.py")
g=modulo("ghost","mcr_fantasmas_cascata_astral.py")
OUT=m.SAIDA/"FANTASMAS_CORRETOR_PROFUNDO"

def zn(a):
    mu=a.mean(1,keepdims=True); sd=a.std(1,keepdims=True)
    return (a-mu)/np.maximum(sd,1e-9)

def top_hits(sc,Y,idx,k=6):
    tp=np.argpartition(sc[idx],-k,axis=1)[:,-k:]
    return np.take_along_axis(Y[idx],tp,axis=1).sum(1),tp

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    concursos,draws,astro,calc=m.carregar(); natal=m.natal_mega()
    winners=[]; suns=[]
    for c in concursos:
        _,_,w,_,ss=m.placar_signos(astro[c],natal); winners.append(w); suns.append(ss)
    winners=np.array(winners); suns=np.array(suns)
    acc={c:int(float(calc[c].get("acumulou",0) or 0)) for c in concursos if c in calc}
    n=len(concursos); use=np.arange(n-610,n)
    F=np.stack([m.features_numeros(i,concursos,draws,winners,suns,acc) for i in use])
    Y=np.zeros((len(use),60))
    for q,i in enumerate(use): Y[q,np.array(draws[concursos[i]])-1]=1
    saved=json.loads((m.SAIDA/"RESULTADO.json").read_text(encoding="utf-8"))
    wb=np.array(saved["modelos_holdout10"]["astral_signo"]["pesos"])
    base=zn(F[:,:,[4,5,6,7]]@wb)
    _,cg,Yg,long=g.carregar(); Xg,nomes,_=g.engenharia(long)
    pos={int(c):i for i,c in enumerate(cg)}; X=np.stack([Xg[pos[int(concursos[i])]] for i in use])
    tr=np.arange(0,400); va=np.arange(400,600); ho=np.arange(600,610)
    # O alvo é apenas o que a receita principal ainda não explica.
    residual=Y-.1-.08*base
    A=X[tr].reshape(-1,X.shape[2]); yr=residual[tr].reshape(-1)
    tent=[]
    for lam in (1,10,100,1000,10000,100000):
        w=np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@yr)
        ghost=zn(X@w)
        for alpha in (0,.05,.1,.2,.35,.5,.75,1.,1.5,2.):
            sc=base+alpha*ghost; hv,_=top_hits(sc,Y,va)
            # Critério também recompensa colocar o real no grupo de 20.
            h20,_=top_hits(sc,Y,va,20)
            tent.append((float(hv.mean()+.2*h20.mean()),float(hv.mean()),float(h20.mean()),lam,alpha,w,ghost))
    best=max(tent,key=lambda z:z[0]); _,v6,v20,lam,alpha,w,ghost=best
    final=base+alpha*ghost; hh,tp=top_hits(final,Y,ho); hb,tb=top_hits(base,Y,ho)
    h20,t20=top_hits(final,Y,ho,20); b20,_=top_hits(base,Y,ho,20)
    linhas=[]
    for q,i in enumerate(ho):
        real=(np.flatnonzero(Y[i])+1).tolist(); jogo=sorted((tp[q]+1).tolist()); antigo=sorted((tb[q]+1).tolist())
        linhas.append({"concurso":int(concursos[use[i]]),"real":real,"principal":antigo,"corrigido":jogo,
                       "acertos_principal":int(hb[q]),"acertos_corrigido":int(hh[q]),"acertos20_corrigido":int(h20[q])})
    # Próximo: recompõe features sem conhecer resultado e aplica os pesos já congelados.
    futuro=concursos[-1]+1; _,_,wf,_,ssf=m.placar_signos(astro[futuro],natal)
    ff=m.features_numeros(n,concursos+[futuro],draws,np.append(winners,wf),np.append(suns,ssf),acc)
    sb=ff[:,[4,5,6,7]]@wb; sb=(sb-sb.mean())/max(sb.std(),1e-9)
    fi=pos[futuro]; sg=Xg[fi]@w; sg=(sg-sg.mean())/max(sg.std(),1e-9); sf=sb+alpha*sg
    prox=sorted((np.argpartition(sf,-6)[-6:]+1).tolist()); prox20=sorted((np.argpartition(sf,-20)[-20:]+1).tolist())
    pesos=sorted([{"interacao":nomes[j],"peso":float(w[j])} for j in range(len(w))],key=lambda z:-abs(z["peso"]))[:25]
    res={"metodo":"receita principal + corretor residual fantasma","selecao":{"lambda":lam,"alpha":alpha,"validacao_top6":v6,"validacao_top20":v20},
         "holdout":{"principal_total":int(hb.sum()),"corrigido_total":int(hh.sum()),"principal20_total":int(b20.sum()),"corrigido20_total":int(h20.sum()),"linhas":linhas},
         "interacoes_fantasma":pesos,"proximo_3095":{"jogo6":prox,"grupo20":prox20,"congelado_sem_resultado":True}}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Corretor residual profundo","",f"Validação: top-6 **{v6:.3f}**, top-20 **{v20:.3f}**.",
        f"Holdout: principal **{int(hb.sum())}**, corrigido **{int(hh.sum())}**; top-20 principal **{int(b20.sum())}**, corrigido **{int(h20.sum())}**.","",
        f"3095 congelado: **{', '.join(f'{x:02d}' for x in prox)}**.","","## Concurso a concurso"]
    for x in linhas: md.append(f"- {x['concurso']}: {x['acertos_principal']} → {x['acertos_corrigido']}; {x['principal']} → {x['corrigido']}")
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"validacao":[v6,v20],"holdout_principal":int(hb.sum()),"holdout_corrigido":int(hh.sum()),"top20":[int(b20.sum()),int(h20.sum())],"alpha":alpha,"lambda":lam,"3095":prox},ensure_ascii=False))
if __name__=="__main__": main()
