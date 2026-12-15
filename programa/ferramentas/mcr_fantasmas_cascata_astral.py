#!/usr/bin/env python3
"""Camada fantasma: interações Sol/Lua/MC e opostos, sem apagar pistas.

Treino 1..2884, validação 2885..3084 e holdout 3085..3094. O resultado do
holdout só é usado para explicar resíduos depois que a receita foi congelada.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
import numpy as np

MCR = Path(r"E:\PROJETOS\MCR - padro de dados massivos")
MAPAS = MCR / "ASTRAL_X_MEGA/MAPA_SORTE_06DEZ/mapas_sorte.csv"
SAIDA = MCR / "SIGNO_SORTE_HOLDOUT10_06DEZ/FANTASMAS_CASCATA"
PONTOS = ["sol", "lua", "mc", "asc", "jup", "ven", "parte_fortuna", "nod"]
AZUIS = {0: 1.00, 60: .70, 120: 1.00}  # conjunção, sextil, trígono
VERMELHOS = {90: -.55, 180: -.70}      # quadratura, oposição

def dist(a, b):
    return abs((a-b+180) % 360 - 180)

def aspecto(a, b):
    d = dist(a, b)
    vals = [(max(0., 1-abs(d-ang)/7.)*w, ang) for ang,w in {**AZUIS, **VERMELHOS}.items()]
    return max(vals, key=lambda z: abs(z[0]))

def carregar():
    rows = list(csv.DictReader(open(MAPAS, encoding="utf-8"), delimiter=";"))
    concursos = np.array([int(r["concurso"]) for r in rows])
    Y = np.zeros((len(rows), 60), float)
    for i,r in enumerate(rows):
        for k in range(1,7):
            x=int(r[f"d{k}"] or 0)
            if x: Y[i,x-1]=1
    lon=np.array([[float(r[f"{p}_lon"]) for p in PONTOS] for r in rows])
    return rows, concursos, Y, lon

def engenharia(lon):
    """Máscaras signo/resto12 + opostos + pares + cascata, com maior azul pesado."""
    C=len(lon); N=60; feats=[]; nomes=[]
    signos=(lon//30).astype(int)%12
    nr=np.arange(N)%12
    blue=np.ones((C,len(PONTOS)))
    for i in range(C):
        for a in range(len(PONTOS)):
            blue[i,a] += sum(max(0, aspecto(lon[i,a],lon[i,b])[0]) for b in range(len(PONTOS)) if b!=a)
        blue[i,np.argmax(blue[i])] *= 1.75  # pedido: maior azul recebe peso extra
    for a,p in enumerate(PONTOS):
        feats += [(nr[None,:]==signos[:,a,None])*blue[:,a,None],
                  (nr[None,:]==((signos[:,a]+6)%12)[:,None])*blue[:,a,None]]
        nomes += [f"{p}_direto_azul",f"{p}_oposto_azul"]
    principais=range(4)  # Sol, Lua, MC, ASC: pares e cascatas
    for a in principais:
        for b in range(a+1,len(PONTOS)):
            sa,sb=signos[:,a],signos[:,b]
            alvos={"soma":(sa+sb)%12,"diferenca":(sa-sb)%12,
                   "meio":np.floor(((lon[:,a]+lon[:,b])/2)%360/30).astype(int)}
            w=np.sqrt(blue[:,a]*blue[:,b])
            for op,t in alvos.items():
                feats += [(nr[None,:]==t[:,None])*w[:,None],
                          (nr[None,:]==((t+6)%12)[:,None])*w[:,None]]
                nomes += [f"{PONTOS[a]}_{PONTOS[b]}_{op}",f"{PONTOS[a]}_{PONTOS[b]}_{op}_oposto"]
    # Efeito cascata: Sol+Lua+MC e seu oposto.
    t=(signos[:,0]+signos[:,1]+signos[:,2])%12
    w=(blue[:,0]*blue[:,1]*blue[:,2])**(1/3)
    feats += [(nr[None,:]==t[:,None])*w[:,None],(nr[None,:]==((t+6)%12)[:,None])*w[:,None]]
    nomes += ["cascata_sol_lua_mc","cascata_sol_lua_mc_oposto"]
    X=np.stack(feats,axis=2).astype(np.float32)
    return X,nomes,blue

def ajustar(X,Y,idx,lam):
    A=X[idx].reshape(-1,X.shape[2]); y=Y[idx].reshape(-1)-.1
    return np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@y)

def medir(X,Y,idx,w):
    sc=X[idx]@w; top=np.argpartition(sc,-6,axis=1)[:,-6:]
    hits=np.take_along_axis(Y[idx],top,axis=1).sum(1)
    return float(hits.mean()),hits.astype(int),sc,top

def main():
    SAIDA.mkdir(parents=True,exist_ok=True)
    rows,c,Y,lon=carregar(); X,nomes,blue=engenharia(lon)
    tr=np.where(c<=2884)[0]; va=np.where((c>=2885)&(c<=3084))[0]; ho=np.where((c>=3085)&(c<=3094))[0]
    candidatos=[]
    for lam in (1,10,100,1000,10000):
        w=ajustar(X,Y,tr,lam); mv,*_=medir(X,Y,va,w); candidatos.append((mv,lam,w))
    mv,lam,w=max(candidatos,key=lambda z:z[0])
    mh,hits,sc,top=medir(X,Y,ho,w)
    residual=[]
    for q,i in enumerate(ho):
        jogo=sorted((top[q]+1).tolist()); real=np.flatnonzero(Y[i])+1
        faltantes=[int(x) for x in real if x not in jogo]
        itens=[]
        for n in faltantes:
            contrib=X[i,n-1]*w; js=np.argsort(-np.abs(contrib))[:5]
            itens.append({"numero":n,"rank":int(1+np.sum(sc[q]>sc[q,n-1])),
                          "fantasmas":[{"interacao":nomes[j],"efeito":round(float(contrib[j]),6)} for j in js]})
        residual.append({"concurso":int(c[i]),"real":real.tolist(),"jogo":jogo,"acertos":int(hits[q]),"faltantes":itens})
    # 3095 fica congelado; sua linha não tem resultado.
    fi=int(np.where(c==3095)[0][0]); sf=X[fi]@w; jogo3095=sorted((np.argpartition(sf,-6)[-6:]+1).tolist())
    pesos=sorted([{"interacao":nomes[j],"peso":round(float(w[j]),6)} for j in range(len(w))],key=lambda z:-abs(z["peso"]))
    res={"regra":"resíduo nunca é descartado; vira variável-fantasma em fila", "splits":{"treino":"1-2884","validacao":"2885-3084","holdout":"3085-3094"},
         "lambda_escolhido_na_validacao":lam,"validacao_top6":mv,"holdout_top6":mh,
         "holdout_acertos_total":int(hits.sum()),"residuos_fantasmas":residual,
         "maiores_interacoes":pesos[:30],"congelado_3095":{"jogo":jogo3095,"sem_resultado":True}}
    (SAIDA/"RESULTADO_FANTASMAS.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# MRC — cascata astral e variáveis-fantasma","",f"Validação: **{mv:.3f}**; holdout: **{mh:.3f}** ({int(hits.sum())} acertos em 10).","",
        "O teste estatístico é diagnóstico, não trava. Todo faltante permanece registrado com seu ranking e as cinco interações que mais o moveram.","",f"Próximo 3095 congelado: **{', '.join(f'{n:02d}' for n in jogo3095)}**.","","## Resíduos"]
    for r in residual:
        md.append(f"- {r['concurso']}: {r['acertos']} acertos; faltantes " + ", ".join(f"{x['numero']:02d}(rank {x['rank']})" for x in r["faltantes"]))
    (SAIDA/"RELATORIO_FANTASMAS.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"validacao":mv,"holdout":mh,"total":int(hits.sum()),"jogo3095":jogo3095},ensure_ascii=False))

if __name__=="__main__": main()
