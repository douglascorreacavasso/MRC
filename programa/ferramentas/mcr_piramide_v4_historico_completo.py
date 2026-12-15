#!/usr/bin/env python3
"""Pirâmide V4: todo o histórico 1–3094, sem reduzir a 1.010 concursos."""
from __future__ import annotations
import csv, importlib.util, json, time
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def mod(name,file):
    s=importlib.util.spec_from_file_location(name,ROOT/"ferramentas"/file); x=importlib.util.module_from_spec(s); s.loader.exec_module(x); return x
m=mod("bfull","mcr_signos_sorte_holdout10.py"); g=mod("gfull","mcr_fantasmas_cascata_astral.py"); v2=mod("v2full","mcr_piramide_tres_v2_recalcular.py")
OUT=m.SAIDA/"PIRAMIDE_V4_HISTORICO_COMPLETO"; DET=m.MCR/"RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv"

def zrow(a): return (a-a.mean(1,keepdims=True))/np.maximum(a.std(1,keepdims=True),1e-9)
def raw_gates(concs):
    rows={int(r["concurso"]):r for r in csv.DictReader(open(DET,encoding="utf-8"),delimiter=";")}; vals=[]
    ps=["sol","lua","mer","ven","mar","jup","sat","ura","net","plu","nod"]
    names=["retro","dignidade","natal_azul","natal_vermelho","natal_total","lua_sin","lua_cos","tithi","dia_universal","dia_pessoal"]
    for c in concs:
        r=rows[int(c)]; fase=float(r["lua_fase"] or 0)
        vals.append([sum(float(r.get(f"{p}_retro",0) or 0) for p in ps),sum(float(r.get(f"{p}_dign",0) or 0) for p in ps),
                     float(r["natal_conj"])+float(r["natal_sext"])+float(r["natal_trig"]),float(r["natal_quad"])+float(r["natal_opos"]),float(r["natal_total"]),
                     np.sin(np.deg2rad(fase)),np.cos(np.deg2rad(fase)),float(r["tithi"] or 0)/30,float(r["dia_universal"] or 0)/22,float(r["dia_pessoal_mega"] or 0)/22])
    return np.array(vals,float),names
def norm_gates(raw,fit):
    mu=raw[fit].mean(0); sd=np.maximum(raw[fit].std(0),1e-9); return np.column_stack([np.ones(len(raw)),(raw-mu)/sd]),mu,sd
def topk(sc,k): return np.argpartition(sc,-k,axis=1)[:,-k:]
def hits(top,Y): return np.take_along_axis(Y,top,axis=1).sum(1)
def swap(base,score,nswap,margin):
    out=[]
    for b,s in zip(base,score):
        chosen=list(np.argsort(-b)[:6]); outside=[x for x in np.argsort(-s) if x not in chosen]
        for _ in range(nswap):
            weak=min(chosen,key=lambda x:s[x]); cand=outside.pop(0)
            if s[cand]-s[weak] < margin: break
            chosen.remove(weak); chosen.append(cand)
        out.append(chosen)
    return np.array(out,int)

def main():
    t0=time.time(); OUT.mkdir(parents=True,exist_ok=True); concursos,draws,astro,calc=m.carregar(); natal=m.natal_mega(); n=len(concursos)
    if concursos[0]!=1 or concursos[-1]<3094: raise RuntimeError(f"histórico inesperado {concursos[0]}–{concursos[-1]}")
    win=[]; suns=[]
    for c in concursos:
        _,_,w,_,s=m.placar_signos(astro[c],natal); win.append(w); suns.append(s)
    win=np.array(win); suns=np.array(suns)
    pre=np.flatnonzero(np.array(concursos)<=3084); hold=np.flatnonzero((np.array(concursos)>=3085)&(np.array(concursos)<=3094)); prospect=np.flatnonzero(np.array(concursos)==3095)
    # 1–2284 para estimação inicial; 2285–3084 em oito blocos de validação; depois refit 1–3084.
    fit=np.flatnonzero(np.array(concursos)<=2284); validation=np.flatnonzero((np.array(concursos)>=2285)&(np.array(concursos)<=3084)); blocks=[validation[a:a+100] for a in range(0,len(validation),100)]
    acc={c:int(float(calc[c].get("acumulou",0) or 0)) for c in concursos if c in calc}
    print("ETAPA features numéricas completas",n,flush=True)
    F=np.stack([m.features_numeros(i,concursos,draws,win,suns,acc) for i in range(n)]); Y=np.zeros((n,60),np.float32)
    for i,c in enumerate(concursos): Y[i,np.array(draws[c])-1]=1
    saved=json.loads((m.SAIDA/"RESULTADO.json").read_text(encoding="utf-8")); wb=np.array(saved["modelos_holdout10"]["astral_signo"]["pesos"]); base=zrow(F[:,:,[4,5,6,7]]@wb)
    print("ETAPA origens astrais completas",flush=True)
    _,cg,_,lon=g.carregar(); pos={int(c):i for i,c in enumerate(cg)}; wall=np.array([m.placar_signos(astro[int(c)],natal)[2] for c in cg]); XA,names,_=v2.engenharia(lon,wall); X0=np.stack([XA[pos[int(c)]] for c in concursos])
    resid=Y-.1-.08*base; cov=np.abs(np.einsum("cnf,cn->f",X0[fit]-X0[fit].mean((0,1)),resid[fit])); sel=np.argsort(-cov)[:50]; XS=X0[:,:,sel]
    raw,gn=raw_gates(concursos); G,mu,sd=norm_gates(raw,fit); X=np.concatenate([XS*G[:,k,None,None] for k in range(G.shape[1])],axis=2).astype(np.float32)
    fn=[f"{names[j]}|{gate}" for gate in ["constante"]+gn for j in sel]
    A=X[fit].reshape(-1,X.shape[2]); yy=resid[fit].reshape(-1); support=XS[fit].sum((0,1)); suc=(XS[fit]*Y[fit,:,None]).sum((0,1)); lr=np.log((suc+2)/(support-suc+18)); bayes=zrow(XS@lr)
    print("ETAPA seleção multibloco",len(blocks),"blocos",flush=True); candidates=[]
    for lam in (100,1000,10000,100000):
        w=np.linalg.solve(A.T@A+lam*np.eye(A.shape[1]),A.T@yy); ghost=zrow(X@w)
        for alpha in (.05,.1,.2,.35,.5,.75):
          for beta in (0,.05,.1,.2):
            sc=base+alpha*ghost+beta*bayes
            for ns in (0,1,2):
              for margin in (-.5,0,.25,.5,1,1.5):
                h6=[]; h20=[]
                for b in blocks:
                    h6.append(hits(swap(base[b],sc[b],ns,margin),Y[b]).mean()); h20.append(hits(topk(sc[b],20),Y[b]).mean())
                q=np.mean(h6)+.30*min(h6)-.40*np.std(h6)+.15*np.mean(h20)
                candidates.append((q,np.mean(h6),np.mean(h20),min(h6),np.std(h6),lam,alpha,beta,ns,margin,w,sc))
    best=max(candidates,key=lambda z:z[0]); _,v6,v20,worst,osc,lam,alpha,beta,ns,margin,w0,sc0=best
    # Recalibração final usa literalmente todos 1–3084, sem tocar 3085–3094.
    print("ETAPA recalibração 1-3084",flush=True); Ap=X[pre].reshape(-1,X.shape[2]); yp=resid[pre].reshape(-1); w=np.linalg.solve(Ap.T@Ap+lam*np.eye(Ap.shape[1]),Ap.T@yp)
    support=XS[pre].sum((0,1)); suc=(XS[pre]*Y[pre,:,None]).sum((0,1)); lr=np.log((suc+2)/(support-suc+18)); ghost=zrow(X@w); bayes=zrow(XS@lr); score=base+alpha*ghost+beta*bayes
    tb=topk(base[hold],6); tv=swap(base[hold],score[hold],ns,margin); hb=hits(tb,Y[hold]); hv=hits(tv,Y[hold]); b20=hits(topk(base[hold],20),Y[hold]); h20=hits(topk(score[hold],20),Y[hold])
    # 3095 é alvo pendente: sorteios.csv contém uma linha local, mas Caixa/mapa confirmados terminam no 3094.
    pi=int(prospect[0]) if len(prospect) else None
    pf=swap(base[[pi]],score[[pi]],ns,margin)[0] if pi is not None else np.array([],int); group=topk(score[[pi]],20)[0] if pi is not None else np.array([],int)
    lines=[]
    for q,i in enumerate(hold): lines.append({"concurso":int(concursos[i]),"principal_hits":int(hb[q]),"v4_hits":int(hv[q]),"principal20":int(b20[q]),"v4_20":int(h20[q]),"principal":sorted((tb[q]+1).tolist()),"v4":sorted((tv[q]+1).tolist())})
    res={"historico":{"concursos_calculados":n,"faixa":f"1-{concursos[-1]}","ajuste_final":"1-3084","holdout":"3085-3094","prospectivo":3095,"nenhum_concurso_ignorado":True},
         "validacao":{"blocos":8,"concursos":"2285-3084","media6":float(v6),"media20":float(v20),"pior6":float(worst),"oscilacao6":float(osc)},
         "config":{"lambda":lam,"fantasma":alpha,"bayes":beta,"trocas":ns,"margem":margin},
         "holdout":{"principal6":int(hb.sum()),"v4_6":int(hv.sum()),"principal20":int(b20.sum()),"v4_20":int(h20.sum()),"linhas":lines},
         "pesos":sorted([{"formula":fn[i],"peso":float(w[i])} for i in range(len(w))],key=lambda x:-abs(x["peso"]))[:60],
         "prospectivo_3095":{"positivo":m.SIGNOS[int(win[pi])],"oposto":m.SIGNOS[(int(win[pi])+6)%12],"jogo6":sorted((pf+1).tolist()),"grupo20":sorted((group+1).tolist()),"resultado_confirmado":False,"linha_local_ignorada":draws[3095],"congelado_antes_resultado":True},"segundos":time.time()-t0}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Pirâmide V4 — histórico completo","",f"Processadas **{n} linhas locais**; resultados confirmados usados somente até 3094. Ajuste final: 1–3084; holdout: 3085–3094; 3095 pendente.","",f"Validação em 8 blocos: {v6:.3f}/{v20:.3f}; pior bloco {worst:.3f}; oscilação {osc:.3f}.",f"Holdout: top-6 {int(hb.sum())}→{int(hv.sum())}; top-20 {int(b20.sum())}→{int(h20.sum())}.",f"3095 congelado: **{', '.join(f'{x:02d}' for x in sorted((pf+1).tolist()))}**; resultado ainda não confirmado."]
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"historico":n,"validacao":[float(v6),float(v20),float(worst),float(osc)],"holdout":[int(hb.sum()),int(hv.sum()),int(b20.sum()),int(h20.sum())],"config":[alpha,beta,ns,margin,lam],"3095":res["prospectivo_3095"],"segundos":round(time.time()-t0,1)},ensure_ascii=False))
if __name__=="__main__": main()
