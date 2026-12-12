#!/usr/bin/env python3
"""MCR Pirâmide de Três V2: regime, origem, comitê e troca controlada."""
from __future__ import annotations
import importlib.util, json, math
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def mod(name,file):
    s=importlib.util.spec_from_file_location(name,ROOT/"ferramentas"/file); x=importlib.util.module_from_spec(s); s.loader.exec_module(x); return x
m=mod("b3v2","mcr_signos_sorte_holdout10.py"); g=mod("g3v2","mcr_fantasmas_cascata_astral.py")
OUT=m.SAIDA/"PIRAMIDE_TRES_V2"
ASPECTOS=np.array([0,30,45,60,72,90,120,135,150,180.])

def zrow(a): return (a-a.mean(1,keepdims=True))/np.maximum(a.std(1,keepdims=True),1e-9)
def mid(a,b):
    return np.rad2deg(np.arctan2(np.sin(np.deg2rad(a))+np.sin(np.deg2rad(b)),np.cos(np.deg2rad(a))+np.cos(np.deg2rad(b))))%360
def one(ang,weight=None):
    n=(np.asarray(ang)//6).astype(int)%60; x=np.arange(60)[None,:]==n[:,None]
    return x.astype(np.float32) if weight is None else x*weight[:,None]

def pontos_ampliados(base):
    names=list(g.PONTOS); a=base.copy()
    ix={p:i for i,p in enumerate(names)}
    extras=[("dc",base[:,ix["asc"]]+180),("ic",base[:,ix["mc"]]+180),("nod_sul",base[:,ix["nod"]]+180)]
    for nm,v in extras: names.append(nm); a=np.column_stack([a,v%360])
    return names,a

def engenharia(lon,winners):
    namesp,L=pontos_ampliados(lon); W=np.asarray(winners)%12; O=(W+6)%12; nums=np.arange(60); fs=[]; ns=[]; origin=[]
    fs += [(nums[None,:]%12==W[:,None]),(nums[None,:]%12==O[:,None])]; ns += ["vertice_positivo","vertice_oposto"]
    for i,p in enumerate(namesp):
        for tag,ang in (("exato",L[:,i]),("antiscia",(180-L[:,i])%360),("contra_antiscia",(-L[:,i])%360)):
            fs.append(one(ang)); nm=f"{tag}_{p}"; ns.append(nm); origin.append((nm,(ang//6).astype(int)%60))
        for h in (2,3,5,7,9,11):
            ang=(h*L[:,i])%360; fs.append(one(ang)); nm=f"harm{h}_{p}"; ns.append(nm); origin.append((nm,(ang//6).astype(int)%60))
    for i in range(len(namesp)):
        for j in range(i+1,len(namesp)):
            d=np.abs((L[:,i]-L[:,j]+180)%360-180); near=ASPECTOS[np.argmin(abs(d[:,None]-ASPECTOS),axis=1)]
            exact=np.exp(-((d-near)/3.0)**2/2); harmony=np.where(np.isin(near,[0,60,72,120]),1.,np.where(np.isin(near,[45,90,135,180]),-.7,.35))
            ops={"soma":(L[:,i]+L[:,j])%360,"dif_ij":(L[:,i]-L[:,j])%360,"dif_ji":(L[:,j]-L[:,i])%360,"meio":mid(L[:,i],L[:,j])}
            for op,ang in ops.items():
                sg=(ang//30).astype(int)%12; gate=1+1.5*((sg==W)|(sg==O)); wt=gate*(1+.5*exact*harmony)
                fs.append(one(ang,wt)); nm=f"{namesp[i]}_{namesp[j]}_{op}_exatidao"; ns.append(nm); origin.append((nm,(ang//6).astype(int)%60))
    return np.stack(fs,axis=2).astype(np.float32),ns,origin

def regimes(concursos,draws,use):
    R=[]
    for t in use:
        hist=np.array([draws[c] for c in concursos[max(0,t-60):t]])
        recent=hist[-12:]; last=hist[-1] if len(hist) else np.array([])
        sums=hist.sum(1) if len(hist) else np.array([183.]); spreads=hist.max(1)-hist.min(1) if len(hist) else np.array([50.])
        rsum=float(recent.sum(1).mean()>=np.median(sums)) if len(recent) else 0
        rsp=float((recent.max(1)-recent.min(1)).mean()>=np.median(spreads)) if len(recent) else 0
        rep=float(np.mean([len(set(x)&set(last)) for x in recent])>=.6) if len(recent) else 0
        mass=float(np.mean(recent>30)>=.5) if len(recent) else 0
        R.append([1,rsum,rsp,rep,mass])
    return np.array(R,float)

def constrained(base,score,swaps):
    out=[]
    for b,s in zip(base,score):
        bt=np.argsort(-b)[:6]; keep=list(bt[:6-swaps]); add=[x for x in np.argsort(-s) if x not in keep][:swaps]
        out.append(keep+add)
    return np.array(out,int)
def measure(top,Y): return np.take_along_axis(Y,top,axis=1).sum(1)

def main():
    OUT.mkdir(parents=True,exist_ok=True); concursos,draws,astro,calc=m.carregar(); natal=m.natal_mega(); win=[]; suns=[]
    for c in concursos:
        _,_,w,_,s=m.placar_signos(astro[c],natal); win.append(w); suns.append(s)
    win=np.array(win); suns=np.array(suns); n=len(concursos); use=np.arange(n-610,n); tr=np.arange(400); va=np.arange(400,600); ho=np.arange(600,610)
    acc={c:int(float(calc[c].get("acumulou",0) or 0)) for c in concursos if c in calc}
    F=np.stack([m.features_numeros(i,concursos,draws,win,suns,acc) for i in use]); Y=np.zeros((610,60))
    for q,i in enumerate(use): Y[q,np.array(draws[concursos[i]])-1]=1
    saved=json.loads((m.SAIDA/"RESULTADO.json").read_text(encoding="utf-8")); wb=np.array(saved["modelos_holdout10"]["astral_signo"]["pesos"]); base=zrow(F[:,:,[4,5,6,7]]@wb)
    _,cg,_,lon=g.carregar(); pos={int(c):i for i,c in enumerate(cg)}; wall=np.array([m.placar_signos(astro[int(c)],natal)[2] for c in cg])
    XA,names,origins=engenharia(lon,wall); X0=np.stack([XA[pos[int(concursos[i])]] for i in use]); R=regimes(concursos,draws,use)
    # Seleção no treino: mantém as 100 origens com maior desvio do alvo residual.
    resid=Y-.1-.08*base; cov=np.abs(np.einsum("cnf,cn->f",X0[tr]-X0[tr].mean((0,1)),resid[tr]))
    sel=np.argsort(-cov)[:100]; Xs=X0[:,:,sel]; selected=[names[i] for i in sel]
    X=np.concatenate([Xs]+[Xs*R[:,k,None,None] for k in range(1,R.shape[1])],axis=2)
    fn=selected+sum(([f"{x}|regime{k}" for x in selected] for k in range(1,R.shape[1])),[])
    A=X[tr].reshape(-1,X.shape[2]); yy=resid[tr].reshape(-1); candidates=[]
    # Bayes de origem: taxa suavizada de acerto de cada feature no treino.
    support=Xs[tr].sum((0,1)); suc=(Xs[tr]*Y[tr,:,None]).sum((0,1)); rel=np.log((suc+2)/(support-suc+18)); bayes=zrow(Xs@rel)
    for lam in (10,100,1000,10000,100000):
        w=np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@yy); ghost=zrow(X@w)
        for alpha in (0,.05,.1,.2,.35,.5,.75,1):
          for beta in (0,.05,.1,.2,.35):
            score=base+alpha*ghost+beta*bayes
            for swaps in (0,1,2,3):
                top=constrained(base[va],score[va],swaps); h=measure(top,Y[va]); t20=np.argpartition(score[va],-20,axis=1)[:,-20:]; h20=measure(t20,Y[va])
                candidates.append((h.mean()+.2*h20.mean(),h.mean(),h20.mean(),lam,alpha,beta,swaps,w,ghost,score))
    _,v6,v20,lam,alpha,beta,swaps,w,ghost,score=max(candidates,key=lambda z:z[0])
    tb=constrained(base[ho],base[ho],0); tp=constrained(base[ho],score[ho],swaps); hb=measure(tb,Y[ho]); hp=measure(tp,Y[ho])
    b20=measure(np.argpartition(base[ho],-20,axis=1)[:,-20:],Y[ho]); p20=measure(np.argpartition(score[ho],-20,axis=1)[:,-20:],Y[ho])
    # Futuro 3095: pesos já congelados.
    fut=3095; fi=pos[fut]; _,_,fw,_,fs=m.placar_signos(astro[fut],natal); ff=m.features_numeros(n,concursos+[fut],draws,np.append(win,fw),np.append(suns,fs),acc)
    bf=ff[:,[4,5,6,7]]@wb; bf=(bf-bf.mean())/max(bf.std(),1e-9); rF=regimes(concursos+[fut],draws,np.array([n]))
    xs=XA[fi][:,sel]; xf=np.concatenate([xs]+[xs*rF[0,k] for k in range(1,rF.shape[1])],axis=1); gf=xf@w; gf=(gf-gf.mean())/max(gf.std(),1e-9); by=xs@rel; by=(by-by.mean())/max(by.std(),1e-9)
    sf=bf+alpha*gf+beta*by; pf=constrained(bf[None,:],sf[None,:],swaps)[0]; group=np.argpartition(sf,-20)[-20:]
    linhas=[]
    for q,ii in enumerate(ho):
        linhas.append({"concurso":int(concursos[use[ii]]),"principal":sorted((tb[q]+1).tolist()),"v2":sorted((tp[q]+1).tolist()),"acertos_principal":int(hb[q]),"acertos_v2":int(hp[q])})
    res={"melhorias":["regimes 12/60","exatidao angular gaussiana","DC/IC/Nodo Sul","antiscia/contra-antiscia","harmonicas 2,3,5,7,9,11","Bayes de origem","comite","troca controlada"],
         "selecao":{"lambda":lam,"alpha_fantasma":alpha,"beta_bayes":beta,"trocas":swaps,"validacao6":float(v6),"validacao20":float(v20)},
         "holdout":{"principal6":int(hb.sum()),"v2_6":int(hp.sum()),"principal20":int(b20.sum()),"v2_20":int(p20.sum()),"linhas":linhas},
         "origens_selecionadas":selected,"pesos_maiores":sorted([{"formula":fn[i],"peso":float(w[i])} for i in range(len(w))],key=lambda x:-abs(x["peso"]))[:40],
         "proximo_3095":{"positivo":m.SIGNOS[fw],"oposto":m.SIGNOS[(fw+6)%12],"jogo6":sorted((pf+1).tolist()),"grupo20":sorted((group+1).tolist()),"congelado":True}}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Pirâmide de Três V2 — recálculo","",f"Validação: **{v6:.3f} / {v20:.3f}**. Holdout: **{int(hb.sum())}→{int(hp.sum())}** top-6; **{int(b20.sum())}→{int(p20.sum())}** top-20.","",f"Configuração: fantasma {alpha}, Bayes {beta}, trocas {swaps}, lambda {lam}.","",f"3095 congelado: **{', '.join(f'{x:02d}' for x in sorted((pf+1).tolist()))}**.","","## Concurso a concurso"]
    for x in linhas: md.append(f"- {x['concurso']}: {x['acertos_principal']}→{x['acertos_v2']}; {x['principal']} → {x['v2']}")
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"validacao":[v6,v20],"holdout":[int(hb.sum()),int(hp.sum()),int(b20.sum()),int(p20.sum())],"config":[alpha,beta,swaps,lam],"3095":sorted((pf+1).tolist())},ensure_ascii=False))
if __name__=="__main__": main()
