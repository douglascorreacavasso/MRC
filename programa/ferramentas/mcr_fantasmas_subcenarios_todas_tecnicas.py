#!/usr/bin/env python3
"""Busca variáveis fantasmas como fórmulas latentes e testa repetição temporal.

Uma fórmula que explica um caso isolado é catalogada como explicação. Só vira
candidata de regra quando repete em treino, validação e teste temporal.
"""
from __future__ import annotations
import csv,heapq,json,math
from pathlib import Path
import numpy as np

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); ROOT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ"
HF=ROOT/"PIRAMIDE_COBERTURA_MULTIVERSOES/HISTORICO_CONCURSO_A_CONCURSO.json"
MATRIX=ROOT/"DOZE_ESCOLAS_ASTROLOGICAS/MATRIZ_12_ESCOLAS.csv"; OUT=ROOT/"FANTASMAS_SUBCENARIOS_TODAS_TECNICAS"
SEED=20261207; N_FORMULAS=250000; KEEP=1200

def fam(nome):return nome.split("__",1)[0]
def main():
    H=json.loads(HF.read_text(encoding="utf-8")); casos=[]
    for r in H:
        base=set(r["grupos"]["36_diversidade"]["numeros"]); truth=set(r["resultado"])
        if len(base&truth)==5:
            casos.append({"c":int(r["concurso"]),"missing":int(next(iter(truth-base))),"cand":set(range(1,61))-base})
    with MATRIX.open(encoding="utf-8-sig",newline="") as f: rows={int(r["concurso"]):r for r in csv.DictReader(f,delimiter=";")}
    casos=[q for q in casos if q["c"] in rows]; cols=[k for k in next(iter(rows.values())) if k!="concurso"]
    # Converte cada variável em fase discreta 0..59; conserva relações circulares e módulos.
    X=np.array([[float(rows[q["c"]][k]) for q in casos] for k in cols],float)
    med=np.nanmedian(X,axis=1,keepdims=True); X=np.nan_to_num(X,nan=med); Z=np.mod(np.rint(X),60).astype(np.int16)
    y=np.array([q["missing"]-1 for q in casos],np.int16); allowed=np.array([[n in q["cand"] for n in range(1,61)] for q in casos],bool)
    tr=np.array([q["c"]<=2284 for q in casos]); va=np.array([2285<=q["c"]<=3084 for q in casos]); ho=np.array([q["c"]>=3085 for q in casos])
    rng=np.random.default_rng(SEED); heap=[]; explicacoes={str(q["c"]):{"missing":q["missing"],"formulas_que_explicam":0,"primeira_tentativa":None,"primeiras":[],"melhores_historicas":[]} for q in casos}
    hold_heaps={j:[] for j in np.flatnonzero(ho)}
    coefs=np.array([-5,-3,-2,-1,1,2,3,5],np.int16)
    serial=0
    def registrar(desc,pred,complexidade):
        nonlocal serial
        serial+=1
        ok=(pred==y)&allowed[np.arange(len(casos)),pred]
        ht=int(ok[tr].sum()); hv=int(ok[va].sum())
        chave=(ht,hv,-complexidade)
        item=(chave,serial,desc,pred.copy(),ok.copy())
        if len(heap)<KEEP:heapq.heappush(heap,item)
        elif chave>heap[0][0]:heapq.heapreplace(heap,item)
        for j in np.flatnonzero(ok):
            e=explicacoes[str(casos[j]["c"] )]; e["formulas_que_explicam"]+=1
            if e["primeira_tentativa"] is None:e["primeira_tentativa"]=serial
            if len(e["primeiras"])<5:e["primeiras"].append(desc)
            if j in hold_heaps:
                hi=hold_heaps[j]; registro=(chave,serial,desc)
                if len(hi)<20:heapq.heappush(hi,registro)
                elif chave>hi[0][0]:heapq.heapreplace(hi,registro)
    # Fórmulas simples: base de menor complexidade.
    total=0
    for i,k in enumerate(cols):
        for a in (1,-1,2,3,5):
            pred=np.mod(a*Z[i],60); registrar({"tipo":"simples","x":k,"a":a},pred,1);total+=1
    # Pares e trios fantasmas determinísticos amostrados no espaço combinatório.
    while total<N_FORMULAS:
        if total%3:
            i,j=rng.integers(0,len(cols),2); a,b=rng.choice(coefs,2); off=int(rng.integers(0,60))
            pred=np.mod(a*Z[i]+b*Z[j]+off,60)
            registrar({"tipo":"par","x":cols[i],"y":cols[j],"a":int(a),"b":int(b),"offset":off},pred,2);total+=1
        else:
            i,j,k=rng.integers(0,len(cols),3); a,b,c=rng.choice(coefs,3); off=int(rng.integers(0,60))
            pred=np.mod(a*Z[i]+b*Z[j]+c*Z[k]+off,60)
            registrar({"tipo":"trio","x":cols[i],"y":cols[j],"z":cols[k],"a":int(a),"b":int(b),"c":int(c),"offset":off},pred,3);total+=1
    elite=sorted(heap,key=lambda x:x[0],reverse=True)
    # Escolha final usa validação entre os sobreviventes do treino; holdout permanece fechado até aqui.
    elite.sort(key=lambda x:(x[0][1],x[0][0],x[0][2]),reverse=True); escolhidas=elite[:25]
    res=[]
    for chave,_,desc,pred,ok in escolhidas:
        res.append({"formula":desc,"familias":sorted({fam(v) for k,v in desc.items() if k in ("x","y","z")}),
                    "treino":{"n":int(tr.sum()),"acertos":int(ok[tr].sum())},"validacao":{"n":int(va.sum()),"acertos":int(ok[va].sum())},
                    "holdout":{"n":int(ho.sum()),"acertos":int(ok[ho].sum()),"detalhes":[{"concurso":casos[j]["c"],"missing":casos[j]["missing"],"pred":int(pred[j]+1),"acertou":bool(ok[j])} for j in np.flatnonzero(ho)]}})
    # Comitê: voto dos 25; mede se várias explicações convergem no mesmo número.
    det=[]
    for j in np.flatnonzero(ho):
        votos=np.zeros(60,int)
        for _,_,_,pred,_ in escolhidas:
            if allowed[j,pred[j]]:votos[pred[j]]+=1
        ordem=np.argsort(-votos,kind="stable")+1; det.append({"concurso":casos[j]["c"],"missing":casos[j]["missing"],"top5":ordem[:5].tolist(),"rank":int(np.where(ordem==casos[j]["missing"])[0][0])+1})
    for j,hi in hold_heaps.items():
        explicacoes[str(casos[j]["c"])]["melhores_historicas"]=[{"formula":d,"acertos_treino":k[0],"acertos_validacao":k[1],"complexidade":-k[2]} for k,_,d in sorted(hi,reverse=True)]
    # Taxa esperada aproximada: um palpite entre 24 candidatos por caso.
    out={"semente":SEED,"formulas_testadas":total,"casos":{"total":len(casos),"treino":int(tr.sum()),"validacao":int(va.sum()),"holdout":int(ho.sum())},
         "esperado_aleatorio":{"treino":float(tr.sum()/24),"validacao":float(va.sum()/24),"holdout":float(ho.sum()/24)},
         "elite":res,"comite_holdout":det,"explicacoes_por_caso":explicacoes,
         "classificacao":{"explicacao":"acerta um caso","subcenario":"repete no treino","candidata":"repete na validação","regra":"exige três casos futuros"},
         "aviso":"250 mil tentativas produzem coincidências; validação temporal e complexidade impedem chamar cada ajuste de regra"}
    OUT.mkdir(parents=True,exist_ok=True);(OUT/"RESULTADO.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"RELATORIO.md").write_text("# Fantasmas por subcenário\n\n"+json.dumps({"casos":out["casos"],"esperado":out["esperado_aleatorio"],"elite":res[:10],"comite":det},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"formulas":total,"casos":out["casos"],"elite":res[:5],"comite":det,"exp_3092":explicacoes.get("3092"),"exp_3094":explicacoes.get("3094")},ensure_ascii=False))
if __name__=="__main__":main()
