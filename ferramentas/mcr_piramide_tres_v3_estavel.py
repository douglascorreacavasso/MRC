#!/usr/bin/env python3
"""Pirâmide V3: estabilidade multibloco e ativadores do mapa detalhado."""
from __future__ import annotations
import csv, importlib.util, json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def mod(name,file):
    s=importlib.util.spec_from_file_location(name,ROOT/"ferramentas"/file); x=importlib.util.module_from_spec(s); s.loader.exec_module(x); return x
m=mod("b3v3","mcr_signos_sorte_holdout10.py"); g=mod("g3v3","mcr_fantasmas_cascata_astral.py"); v2=mod("v2lib","mcr_piramide_tres_v2_recalcular.py")
OUT=m.SAIDA/"PIRAMIDE_TRES_V3_ESTAVEL"; DET=m.MCR/"RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv"

def zrow(a): return (a-a.mean(1,keepdims=True))/np.maximum(a.std(1,keepdims=True),1e-9)
def gates_detalhados(concs):
    rows={int(r["concurso"]):r for r in csv.DictReader(open(DET,encoding="utf-8"),delimiter=";")}
    vals=[]; names=["retro","dignidade","natal_azul","natal_vermelho","natal_total","lua_sin","lua_cos","tithi","dia_universal","dia_pessoal"]
    ps=["sol","lua","mer","ven","mar","jup","sat","ura","net","plu","nod"]
    for c in concs:
        r=rows[int(c)]; fase=float(r["lua_fase"] or 0); t=float(r["tithi"] or 0)
        vals.append([sum(float(r.get(f"{p}_retro",0) or 0) for p in ps),sum(float(r.get(f"{p}_dign",0) or 0) for p in ps),
                     float(r["natal_conj"])+float(r["natal_sext"])+float(r["natal_trig"]),float(r["natal_quad"])+float(r["natal_opos"]),float(r["natal_total"]),
                     np.sin(np.deg2rad(fase)),np.cos(np.deg2rad(fase)),t/30,float(r["dia_universal"])/22,float(r["dia_pessoal_mega"])/22])
    A=np.array(vals,float); A=(A-A[:600].mean(0))/np.maximum(A[:600].std(0),1e-9)
    return np.column_stack([np.ones(len(A)),A]),["constante"]+names

def topk(sc,k): return np.argpartition(sc,-k,axis=1)[:,-k:]
def mh(sc,Y,ix,k):
    t=topk(sc[ix],k); return np.take_along_axis(Y[ix],t,axis=1).sum(1)
def trocar(base,score,maxswap,threshold):
    ans=[]
    for b,s in zip(base,score):
        chosen=list(np.argsort(-b)[:6]); outside=[x for x in np.argsort(-s) if x not in chosen]
        for _ in range(maxswap):
            weak=min(chosen,key=lambda x:s[x]); cand=outside.pop(0)
            if s[cand]-s[weak] < threshold: break
            chosen.remove(weak); chosen.append(cand)
        ans.append(chosen)
    return np.array(ans,int)
def hit_top(t,Y): return np.take_along_axis(Y,t,axis=1).sum(1)

def main():
    OUT.mkdir(parents=True,exist_ok=True); concursos,draws,astro,calc=m.carregar(); natal=m.natal_mega(); win=[]; suns=[]
    for c in concursos:
        _,_,w,_,s=m.placar_signos(astro[c],natal); win.append(w); suns.append(s)
    win=np.array(win); suns=np.array(suns); n=len(concursos); use=np.arange(n-1010,n); tr=np.arange(600); validation=np.arange(600,1000); blocks=[np.arange(a,a+100) for a in range(600,1000,100)]; ho=np.arange(1000,1010)
    acc={c:int(float(calc[c].get("acumulou",0) or 0)) for c in concursos if c in calc}
    F=np.stack([m.features_numeros(i,concursos,draws,win,suns,acc) for i in use]); Y=np.zeros((len(use),60))
    for q,i in enumerate(use): Y[q,np.array(draws[concursos[i]])-1]=1
    saved=json.loads((m.SAIDA/"RESULTADO.json").read_text(encoding="utf-8")); wb=np.array(saved["modelos_holdout10"]["astral_signo"]["pesos"]); base=zrow(F[:,:,[4,5,6,7]]@wb)
    _,cg,_,lon=g.carregar(); pos={int(c):i for i,c in enumerate(cg)}; wall=np.array([m.placar_signos(astro[int(c)],natal)[2] for c in cg]); XA,names,_=v2.engenharia(lon,wall)
    X0=np.stack([XA[pos[int(concursos[i])]] for i in use]); G,gn=gates_detalhados([concursos[i] for i in use]); resid=Y-.1-.08*base
    cov=np.abs(np.einsum("cnf,cn->f",X0[tr]-X0[tr].mean((0,1)),resid[tr])); sel=np.argsort(-cov)[:50]; XS=X0[:,:,sel]
    X=np.concatenate([XS*G[:,k,None,None] for k in range(G.shape[1])],axis=2); feature_names=[f"{names[j]}|{gate}" for gate in gn for j in sel]
    A=X[tr].reshape(-1,X.shape[2]); yy=resid[tr].reshape(-1); support=XS[tr].sum((0,1)); suc=(XS[tr]*Y[tr,:,None]).sum((0,1)); lr=np.log((suc+2)/(support-suc+18)); bayes=zrow(XS@lr)
    candidates=[]
    for lam in (100,1000,10000,100000):
        w=np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@yy); ghost=zrow(X@w)
        for alpha in (.05,.1,.2,.35,.5,.75):
          for beta in (0,.05,.1,.2):
            sc=base+alpha*ghost+beta*bayes
            for swaps in (0,1,2):
              for th in (-.5,0,.25,.5,1.,1.5):
                vals=[]; vals20=[]
                for block in blocks:
                    vals.append(hit_top(trocar(base[block],sc[block],swaps,th),Y[block]).mean()); vals20.append(mh(sc,Y,block,20).mean())
                # Premia média e pior bloco; penaliza oscilação entre regimes.
                quality=np.mean(vals)+.25*min(vals)-.35*np.std(vals)+.15*np.mean(vals20)
                candidates.append((quality,np.mean(vals),np.mean(vals20),min(vals),np.std(vals),lam,alpha,beta,swaps,th,w,ghost,sc))
    best=max(candidates,key=lambda z:z[0]); _,v6,v20,worst,sd,lam,alpha,beta,swaps,th,w,ghost,sc=best
    tb=topk(base[ho],6); tv=trocar(base[ho],sc[ho],swaps,th); hb=hit_top(tb,Y[ho]); hv=hit_top(tv,Y[ho]); b20=mh(base,Y,ho,20); v20h=mh(sc,Y,ho,20)
    # Reajusta os coeficientes com todo o passado pré-holdout, mantendo hiperparâmetros congelados.
    Af=X[validation].reshape(-1,X.shape[2]); yf=resid[validation].reshape(-1); At=np.vstack([A,Af]); yt=np.r_[yy,yf]; wf=np.linalg.solve(At.T@At+lam*np.eye(At.shape[1]),At.T@yt)
    # Futuro 3095.
    fut=3095; fi=pos[fut]; _,_,fwin,_,fs=m.placar_signos(astro[fut],natal); ff=m.features_numeros(n,concursos+[fut],draws,np.append(win,fwin),np.append(suns,fs),acc); bf=ff[:,[4,5,6,7]]@wb; bf=(bf-bf.mean())/max(bf.std(),1e-9)
    GF,_=gates_detalhados([concursos[i] for i in use]+[fut]); gf=GF[-1]; xs=XA[fi][:,sel]; xf=np.concatenate([xs*gf[k] for k in range(len(gf))],axis=1); gh=xf@wf; gh=(gh-gh.mean())/max(gh.std(),1e-9); by=xs@lr; by=(by-by.mean())/max(by.std(),1e-9); sf=bf+alpha*gh+beta*by
    pf=trocar(bf[None,:],sf[None,:],swaps,th)[0]; group=topk(sf[None,:],20)[0]
    lines=[]
    for q,i in enumerate(ho): lines.append({"concurso":int(concursos[use[i]]),"principal":sorted((tb[q]+1).tolist()),"v3":sorted((tv[q]+1).tolist()),"principal_hits":int(hb[q]),"v3_hits":int(hv[q]),"principal20":int(b20[q]),"v3_20":int(v20h[q])})
    res={"auditoria_previa":["V2 fez uma troca certo-por-certo e demais erro-por-erro","um único bloco de validação era frágil","velocidade/retro/dignidade/ciclos detalhados não ativavam origens"],
         "tecnicas_novas":["quatro blocos temporais","penalidade de instabilidade","pior bloco no objetivo","gatilho por margem","retrogradação","dignidade","aspectos natais","fase lunar","tithi","numerologia"],
         "selecao":{"validacao6":float(v6),"validacao20":float(v20),"pior_bloco6":float(worst),"desvio_blocos":float(sd),"lambda":lam,"alpha":alpha,"beta":beta,"trocas_max":swaps,"margem":th},
         "holdout":{"principal6":int(hb.sum()),"v3_6":int(hv.sum()),"principal20":int(b20.sum()),"v3_20":int(v20h.sum()),"linhas":lines},
         "pesos":sorted([{"formula":feature_names[i],"peso":float(wf[i])} for i in range(len(wf))],key=lambda x:-abs(x["peso"]))[:50],
         "proximo_3095":{"positivo":m.SIGNOS[fwin],"oposto":m.SIGNOS[(fwin+6)%12],"jogo6":sorted((pf+1).tolist()),"grupo20":sorted((group+1).tolist()),"congelado":True}}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Pirâmide V3 estável","","## Auditoria antes da aplicação","","- A V2 trocou um correto por outro correto; demais trocas foram erro por erro.","- A validação única foi substituída por quatro blocos e penalização de oscilação.","- Variáveis detalhadas passaram a ativar as origens.","",f"Validação: {v6:.3f}/{v20:.3f}; pior bloco {worst:.3f}; desvio {sd:.3f}.",f"Holdout: top-6 {int(hb.sum())}→{int(hv.sum())}; top-20 {int(b20.sum())}→{int(v20h.sum())}.",f"3095 congelado: **{', '.join(f'{x:02d}' for x in sorted((pf+1).tolist()))}**."]
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"validacao":[v6,v20,worst,sd],"holdout":[int(hb.sum()),int(hv.sum()),int(b20.sum()),int(v20h.sum())],"config":[alpha,beta,swaps,th,lam],"3095":sorted((pf+1).tolist())},ensure_ascii=False))
if __name__=="__main__": main()
