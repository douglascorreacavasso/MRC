#!/usr/bin/env python3
"""Aprende especificamente o número ausente quando uma cobertura ficou em 5/6."""
from __future__ import annotations
import csv,json,math
from collections import defaultdict
from pathlib import Path
import numpy as np

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); HFILE=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/PIRAMIDE_COBERTURA_MULTIVERSOES/HISTORICO_CONCURSO_A_CONCURSO.json"; LFILE=MCR/"CHUTES_AGRUPADOS_23NOV/fontes/regerado47/linhas_de_chute.csv"; OUT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/CORRETOR_ULTIMO_FALTANTE_5PARA6"
SIGNOS=["Áries","Touro","Gêmeos","Câncer","Leão","Virgem","Libra","Escorpião","Sagitário","Capricórnio","Aquário","Peixes"]
PRIMOS={2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59}
BASE_FN=["votos","voto_confiavel","membro20","membro36","vizinho_base","espelho_base","mesma_decada","mesma_terminacao","distancia_base","numero","par","primo","signo_positivo","signo_oposto","repetiu_anterior","tecnicas_fortes"]

def main():
    OUT.mkdir(parents=True,exist_ok=True); H=json.loads(HFILE.read_text(encoding="utf-8")); by=defaultdict(list)
    for r in csv.DictReader(open(LFILE,encoding="utf-8")):
        by[int(r["concurso"])].append((r["fonte"],set(int(r[f"n{i}"]) for i in range(1,7))))
    techs=sorted({name for rows in by.values() for name,_ in rows}); ti={x:i for i,x in enumerate(techs)}; FN=BASE_FN+["indicou_"+x for x in techs]+["peso_"+x for x in techs]
    stat=defaultdict(lambda:[0.,0]); cases={20:[],36:[]}; allrows={}; prev=set()
    for row in H:
        c=int(row["concurso"]); truth=set(row["resultado"]); lines=by.get(c,[]); votes=np.zeros(61); weighted=np.zeros(61); strong=np.zeros(61)
        for name,nums in lines:
            h,n=stat[name]; w=(h+3)/(n+5)
            for x in nums: votes[x]+=1; weighted[x]+=w; strong[x]+=w>=.65
        gs=row["grupos"]; g20=[set(v["numeros"]) for k,v in gs.items() if k.startswith("20_") and "seletor" not in k]; g36=[set(v["numeros"]) for k,v in gs.items() if k.startswith("36_") and "seletor" not in k]
        signo=SIGNOS.index(row["signo"]); feats=np.zeros((60,len(FN)))
        for x in range(1,61):
            base=set(gs["36_diversidade"]["numeros"]); dec=sum((y-1)//10==(x-1)//10 for y in base); term=sum(y%10==x%10 for y in base); dist=min(abs(x-y) for y in base)
            feats[x-1,:len(BASE_FN)]=[votes[x],weighted[x],sum(x in q for q in g20),sum(x in q for q in g36),sum(abs(x-y)==1 for y in base),int(61-x in base),dec,term,dist,x/60,int(x%2==0),int(x in PRIMOS),int((x-1)%12==signo),int((x-1)%12==(signo+6)%12),int(x in prev),strong[x]]
        for name,nums in lines:
            h,n=stat[name]; ww=(h+3)/(n+5); j=ti[name]
            for x in nums:
                feats[x-1,len(BASE_FN)+j]=1
                feats[x-1,len(BASE_FN)+len(techs)+j]=ww
        allrows[c]={"features":feats,"truth":truth,"groups":gs}
        for tam in (20,36):
            base=set(gs[f"{tam}_diversidade"]["numeros"]); hit=len(base&truth)
            if hit==5:
                missing=list(truth-base)[0]; candidates=sorted(set(range(1,61))-base); cases[tam].append({"concurso":c,"base":base,"missing":missing,"candidates":candidates,"features":feats})
        for name,nums in lines: stat[name][0]+=len(nums&truth); stat[name][1]+=1
        prev=truth
    result={"features":FN,"casos":{},"proximo_3095":{}}
    for tam in (20,36):
        C=cases[tam]; train=[x for x in C if x["concurso"]<=2284]; val=[x for x in C if 2285<=x["concurso"]<=3084]; hold=[x for x in C if 3085<=x["concurso"]<=3094]
        def matrix(rows):
            A=[]; y=[]
            for q in rows:
                for x in q["candidates"]: A.append(q["features"][x-1]); y.append(x==q["missing"])
            return np.array(A,float),np.array(y,float)
        A,y=matrix(train); mu=A.mean(0); sd=np.maximum(A.std(0),1e-9); Az=(A-mu)/sd; cand=[]
        for lam in (1,10,100,1000,10000):
            w=np.linalg.solve(Az.T@Az+lam*np.eye(Az.shape[1]),Az.T@(y-y.mean()))
            ranks=[]
            for q in val:
                xs=np.array(q["candidates"]); sc=((q["features"][xs-1]-mu)/sd)@w; order=xs[np.argsort(-sc)]; ranks.append(int(np.where(order==q["missing"])[0][0])+1)
            quality=sum(r==1 for r in ranks)*10+sum(r<=3 for r in ranks)*3+sum(r<=5 for r in ranks)-np.mean(ranks or [99])*.05
            cand.append((quality,lam,w,ranks))
        _,lam,w,vr=max(cand,key=lambda z:z[0]); Af,yf=matrix(train+val); wf=np.linalg.solve(((Af-mu)/sd).T@((Af-mu)/sd)+lam*np.eye(len(FN)),((Af-mu)/sd).T@(yf-yf.mean()))
        details=[]
        for q in hold:
            xs=np.array(q["candidates"]); sc=((q["features"][xs-1]-mu)/sd)@wf; order=xs[np.argsort(-sc)]; rank=int(np.where(order==q["missing"])[0][0])+1
            # remoção: menor apoio confiável entre os 36/20 atuais
            inside=np.array(sorted(q["base"])); rem=inside[np.argmin(q["features"][inside-1,1]+.3*q["features"][inside-1,0])]; add=int(order[0]); corrected=(q["base"]-{int(rem)})|{add}; close=len(corrected&allrows[q["concurso"]]["truth"])==6
            details.append({"concurso":q["concurso"],"missing":q["missing"],"rank":rank,"sugerido":add,"removido":int(rem),"fechou_apos_troca":close})
        result["casos"][str(tam)]={"total_5de6":len(C),"treino":len(train),"validacao":len(val),"holdout":len(hold),"lambda":lam,"validacao_top1":sum(r==1 for r in vr),"validacao_top3":sum(r<=3 for r in vr),"validacao_top5":sum(r<=5 for r in vr),"holdout_top1":sum(x["rank"]==1 for x in details),"holdout_top3":sum(x["rank"]<=3 for x in details),"holdout_top5":sum(x["rank"]<=5 for x in details),"holdout_fechou_troca":sum(x["fechou_apos_troca"] for x in details),"detalhes":details,"pesos":sorted([{"feature":FN[i],"peso":float(wf[i])} for i in range(len(FN))],key=lambda z:-abs(z["peso"]))}
        # 3095: sugere correção, mas só deve ativar se o grupo estiver em regime 5/6.
        if 3095 in allrows:
            q=allrows[3095]; base=set(q["groups"][f"{tam}_diversidade"]["numeros"]); xs=np.array(sorted(set(range(1,61))-base)); sc=((q["features"][xs-1]-mu)/sd)@wf; order=xs[np.argsort(-sc)]; inside=np.array(sorted(base)); rem=inside[np.argmin(q["features"][inside-1,1]+.3*q["features"][inside-1,0])]
            result["proximo_3095"][str(tam)]={"base":sorted(base),"adicionar":int(order[0]),"alternativas":order[:5].tolist(),"remover":int(rem),"corrigido":sorted((base-{int(rem)})|{int(order[0])}),"ativacao":"somente se detector indicar regime 5/6"}
    (OUT/"RESULTADO.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Corretor do último faltante — 5→6",""]
    for tam,x in result["casos"].items():md.append(f"- Grupo {tam}: {x['total_5de6']} casos 5/6; holdout top1 {x['holdout_top1']}/{x['holdout']}, top3 {x['holdout_top3']}, trocas que fecharam {x['holdout_fechou_troca']}.")
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"casos":result["casos"],"proximo":result["proximo_3095"]},ensure_ascii=False)[:10000])
if __name__=="__main__":main()
