#!/usr/bin/env python3
"""Pirâmide de três: positivo -> oposto -> origem/exato.

O terceiro vértice usa combinações calculáveis antes do sorteio. Depois do
resultado, a busca reversa apenas explica de qual origem veio cada faltante.
"""
from __future__ import annotations
import importlib.util, json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
    s=importlib.util.spec_from_file_location(name,ROOT/"ferramentas"/file); x=importlib.util.module_from_spec(s); s.loader.exec_module(x); return x
m=load("base3","mcr_signos_sorte_holdout10.py"); g=load("ghost3","mcr_fantasmas_cascata_astral.py")
OUT=m.SAIDA/"PIRAMIDE_TRES"

def zrow(a): return (a-a.mean(1,keepdims=True))/np.maximum(a.std(1,keepdims=True),1e-9)
def hits(sc,y,ix,k):
    t=np.argpartition(sc[ix],-k,axis=1)[:,-k:]
    return np.take_along_axis(y[ix],t,axis=1).sum(1),t

def circular_mid(a,b):
    x=np.cos(np.deg2rad(a))+np.cos(np.deg2rad(b)); y=np.sin(np.deg2rad(a))+np.sin(np.deg2rad(b))
    return np.rad2deg(np.arctan2(y,x))%360

def piramide(lon,winners):
    C=len(lon); nums=np.arange(60); feats=[]; names=[]; origins=[]
    W=np.asarray(winners)%12; O=(W+6)%12
    feats += [(nums[None,:]%12==W[:,None]).astype(float),(nums[None,:]%12==O[:,None]).astype(float)]
    names += ["vertice_positivo","vertice_oposto"]
    # Exatos simples: grau de cada ponto, em setores de 6 graus.
    for a,p in enumerate(g.PONTOS):
        ex=(lon[:,a]//6).astype(int)%60
        feats.append((nums[None,:]==ex[:,None]).astype(float)); names.append(f"exato_{p}")
        origins.append((f"{p}_exato",ex))
    # Origens matemáticas: soma, diferença nos dois sentidos e ponto médio circular.
    for a in range(len(g.PONTOS)):
        for b in range(a+1,len(g.PONTOS)):
            ops={"soma":(lon[:,a]+lon[:,b])%360,"dif_ab":(lon[:,a]-lon[:,b])%360,
                 "dif_ba":(lon[:,b]-lon[:,a])%360,"meio":circular_mid(lon[:,a],lon[:,b])}
            for op,ang in ops.items():
                ex=(ang//6).astype(int)%60; sg=(ang//30).astype(int)%12
                # O exato recebe mais força quando sua origem fecha um dos dois primeiros vértices.
                gate=1.+1.5*((sg==W)|(sg==O))
                feats.append((nums[None,:]==ex[:,None])*gate[:,None])
                nm=f"origem_{g.PONTOS[a]}_{g.PONTOS[b]}_{op}"; names.append(nm); origins.append((nm,ex))
    return np.stack(feats,axis=2).astype(np.float32),names,origins

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    concursos,draws,astro,calc=m.carregar(); natal=m.natal_mega(); win=[]; suns=[]
    for c in concursos:
        _,_,w,_,s=m.placar_signos(astro[c],natal); win.append(w); suns.append(s)
    win=np.array(win); suns=np.array(suns); n=len(concursos); use=np.arange(n-610,n)
    acc={c:int(float(calc[c].get("acumulou",0) or 0)) for c in concursos if c in calc}
    F=np.stack([m.features_numeros(i,concursos,draws,win,suns,acc) for i in use]); Y=np.zeros((610,60))
    for q,i in enumerate(use): Y[q,np.array(draws[concursos[i]])-1]=1
    saved=json.loads((m.SAIDA/"RESULTADO.json").read_text(encoding="utf-8")); wb=np.array(saved["modelos_holdout10"]["astral_signo"]["pesos"])
    base=zrow(F[:,:,[4,5,6,7]]@wb)
    _,cg,_,lon=g.carregar(); pos={int(c):i for i,c in enumerate(cg)}; allw=np.array([m.placar_signos(astro[int(c)],natal)[2] for c in cg])
    XP,names,origins=piramide(lon,allw); X=np.stack([XP[pos[int(concursos[i])]] for i in use])
    tr=np.arange(400); va=np.arange(400,600); ho=np.arange(600,610)
    A=X[tr].reshape(-1,X.shape[2]); target=(Y-.1-.08*base)[tr].reshape(-1); cand=[]
    for lam in (1,10,100,1000,10000,100000):
        w=np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@target); py=zrow(X@w)
        for alpha in (0,.05,.1,.2,.35,.5,.75,1,1.5,2):
            sc=base+alpha*py; h6,_=hits(sc,Y,va,6); h20,_=hits(sc,Y,va,20)
            cand.append((h6.mean()+.2*h20.mean(),h6.mean(),h20.mean(),lam,alpha,w,py))
    _,v6,v20,lam,alpha,w,py=max(cand,key=lambda z:z[0]); final=base+alpha*py
    hb,tb=hits(base,Y,ho,6); hp,tp=hits(final,Y,ho,6); b20,_=hits(base,Y,ho,20); p20,_=hits(final,Y,ho,20)
    diag=[]
    for q,ii in enumerate(ho):
        gi=pos[int(concursos[use[ii]])]; real=np.flatnonzero(Y[ii])+1; jogo=set((tp[q]+1).tolist()); falt=[int(x) for x in real if x not in jogo]
        W=int(win[use[ii]]); itens=[]
        for num in falt:
            rs=(num-1)%12; ger=[nm for nm,ex in origins if int(ex[gi])+1==num]
            itens.append({"numero":num,"origem_signo":m.SIGNOS[rs],"vertice":"positivo" if rs==W else "oposto" if rs==(W+6)%12 else "fora_dos_dois", "geradores_exatos":ger})
        diag.append({"concurso":int(concursos[use[ii]]),"positivo":m.SIGNOS[W],"oposto":m.SIGNOS[(W+6)%12],"acertos_antes":int(hb[q]),"acertos_piramide":int(hp[q]),"faltantes":itens})
    # Congela 3095 com pesos escolhidos antes do holdout.
    fut=3095; fi=pos[fut]; _,_,fw,_,fs=m.placar_signos(astro[fut],natal)
    ff=m.features_numeros(n,concursos+[fut],draws,np.append(win,fw),np.append(suns,fs),acc); sb=ff[:,[4,5,6,7]]@wb; sb=(sb-sb.mean())/max(sb.std(),1e-9)
    pg=XP[fi]@w; pg=(pg-pg.mean())/max(pg.std(),1e-9); sf=sb+alpha*pg
    jogo=sorted((np.argpartition(sf,-6)[-6:]+1).tolist()); grupo=sorted((np.argpartition(sf,-20)[-20:]+1).tolist())
    res={"diretriz":"positivo -> oposto -> origem/exato; se falhar, rastreio reverso do faltante", "selecao":{"lambda":lam,"alpha":alpha,"validacao6":float(v6),"validacao20":float(v20)},
         "holdout":{"principal6":int(hb.sum()),"piramide6":int(hp.sum()),"principal20":int(b20.sum()),"piramide20":int(p20.sum())},"diagnostico":diag,
         "pesos":sorted([{"origem":names[i],"peso":float(w[i])} for i in range(len(w))],key=lambda x:-abs(x["peso"]))[:30],
         "proximo_3095":{"positivo":m.SIGNOS[fw],"oposto":m.SIGNOS[(fw+6)%12],"jogo6":jogo,"grupo20":grupo,"congelado":True}}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Pirâmide de três","","Diretriz: **positivo → oposto → origem/exato**.","",f"Validação: {v6:.3f} / {v20:.3f}. Holdout top-6: {int(hb.sum())} → {int(hp.sum())}; top-20: {int(b20.sum())} → {int(p20.sum())}.","",f"3095: {m.SIGNOS[fw]} / oposto {m.SIGNOS[(fw+6)%12]}; **{', '.join(f'{x:02d}' for x in jogo)}**.","","## Rastreio dos faltantes"]
    for d in diag:
        md.append(f"- {d['concurso']} — {d['positivo']} / {d['oposto']}: "+", ".join(f"{x['numero']:02d}={x['vertice']}({len(x['geradores_exatos'])} origens exatas)" for x in d['faltantes']))
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"validacao":[v6,v20],"holdout":[int(hb.sum()),int(hp.sum()),int(b20.sum()),int(p20.sum())],"alpha":alpha,"3095":jogo},ensure_ascii=False))
if __name__=="__main__": main()
