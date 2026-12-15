#!/usr/bin/env python3
"""Varredura divergente para o último faltante dos grupos diversidade-36."""
from __future__ import annotations
import csv,itertools,json,math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); HF=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/PIRAMIDE_COBERTURA_MULTIVERSOES/HISTORICO_CONCURSO_A_CONCURSO.json"; LF=MCR/"CHUTES_AGRUPADOS_23NOV/fontes/regerado47/linhas_de_chute.csv"; OUT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/ULTIMO_FALTANTE_VARREDURA_DIVERGENTE"
METHODS=["pares","trios","negativas","knn","residuos","grafo","comite"]
def main():
    OUT.mkdir(parents=True,exist_ok=True); H=json.loads(HF.read_text(encoding="utf-8")); by=defaultdict(list)
    for r in csv.DictReader(open(LF,encoding="utf-8")):by[int(r["concurso"])].append((r["fonte"],set(int(r[f"n{i}"]) for i in range(1,7))))
    techs=sorted({n for v in by.values() for n,_ in v}); ti={n:i for i,n in enumerate(techs)}; cases=[]
    for r in H:
        base=set(r["grupos"]["36_diversidade"]["numeros"]); truth=set(r["resultado"])
        if len(base&truth)!=5:continue
        bits=np.zeros((60,len(techs)),np.uint8)
        for name,nums in by[r["concurso"]]:bits[np.array(list(nums))-1,ti[name]]=1
        missing=list(truth-base)[0]; cand=sorted(set(range(1,61))-base); signo=["Áries","Touro","Gêmeos","Câncer","Leão","Virgem","Libra","Escorpião","Sagitário","Capricórnio","Aquário","Peixes"].index(r["signo"])
        cases.append({"c":r["concurso"],"missing":missing,"cand":cand,"bits":bits,"signo":signo})
    train=[q for q in cases if q["c"]<=2284]; val=[q for q in cases if 2285<=q["c"]<=3084]; hold=[q for q in cases if 3085<=q["c"]<=3094]
    allc=Counter(); pos=Counter(); pos_proto=[]; class_all=Counter(); class_pos=Counter()
    def patterns(active):
        a=tuple(np.flatnonzero(active)); out=[]
        out += [("s",x) for x in a]
        out += [("p",)+x for x in itertools.combinations(a,2)]
        out += [("t",)+x for x in itertools.combinations(a,3)]
        return out
    for q in train:
        for n in q["cand"]:
            b=q["bits"][n-1]; y=n==q["missing"]
            for p in patterns(b):allc[p]+=1; pos[p]+=y
            act=np.flatnonzero(b); ina=np.flatnonzero(1-b)
            for a in act:
                for z in ina:allc[("n",int(a),int(z))]+=1;pos[("n",int(a),int(z))]+=y
            cls=(n%12,(n-1)//10,n%10,n%2,(n-1)%12==q["signo"],(n-1)%12==(q["signo"]+6)%12)
            for i,x in enumerate(cls):class_all[(i,x)]+=1;class_pos[(i,x)]+=y
        pos_proto.append((q["bits"][q["missing"]-1].copy(),q["missing"],q["signo"]))
    total_all=sum(len(q["cand"]) for q in train); total_pos=len(train); basep=total_pos/total_all
    def lift(key,minall=8,minpos=1):
        a,p=allc[key],pos[key]
        if a<minall or p<minpos:return 0.
        return math.log(((p+1)/(a+2))/basep)
    graph=np.array([lift(("s",i),15,2) for i in range(len(techs))])
    def score(q,n):
        b=q["bits"][n-1]; act=tuple(np.flatnonzero(b)); ina=set(np.flatnonzero(1-b)); pairs=sorted((lift(("p",)+x,10,2) for x in itertools.combinations(act,2)),reverse=True); triples=sorted((lift(("t",)+x,8,2) for x in itertools.combinations(act,3)),reverse=True)
        neg=[]
        for a in act:
            vals=sorted((lift(("n",int(a),int(z)),15,2) for z in ina),reverse=True)[:3];neg+=vals
        neg.sort(reverse=True)
        # vizinhos: só protótipos positivos, sem usar resultados do período avaliado
        sims=[]
        for pb,pn,ps in pos_proto:
            inter=np.logical_and(b,pb).sum(); uni=np.logical_or(b,pb).sum(); sim=inter/max(uni,1)+.08*(n%12==pn%12)+.05*((n-1)//10==(pn-1)//10)+.05*(q["signo"]==ps);sims.append(sim)
        kn=np.mean(sorted(sims,reverse=True)[:7])
        cls=(n%12,(n-1)//10,n%10,n%2,(n-1)%12==q["signo"],(n-1)%12==(q["signo"]+6)%12)
        rs=sum(math.log(((class_pos[(i,x)]+1)/(class_all[(i,x)]+2))/basep) for i,x in enumerate(cls))
        gr=float(b@graph); pa=sum(x for x in pairs[:3] if x>0); tr=sum(x for x in triples[:2] if x>0); ne=sum(x for x in neg[:4] if x>0)
        return {"pares":pa,"trios":tr,"negativas":ne,"knn":kn,"residuos":rs,"grafo":gr}
    def evaluate(rows):
        details=[]; ranks={m:[] for m in METHODS}
        for q in rows:
            raw={n:score(q,n) for n in q["cand"]}; orders={}
            for m in METHODS[:-1]:orders[m]=sorted(q["cand"],key=lambda n:(-raw[n][m],n))
            # comitê por soma de percentis de seis métodos divergentes
            rankscore=Counter()
            for m,o in orders.items():
                for i,n in enumerate(o):rankscore[n]+=(len(o)-i)/len(o)
            orders["comite"]=sorted(q["cand"],key=lambda n:(-rankscore[n],n))
            d={"concurso":q["c"],"missing":q["missing"]}
            for m,o in orders.items():
                r=o.index(q["missing"])+1;ranks[m].append(r);d[m]={"rank":r,"sugerido":o[0],"top5":o[:5]}
            details.append(d)
        return {m:{"n":len(v),"top1":sum(x==1 for x in v),"top3":sum(x<=3 for x in v),"top5":sum(x<=5 for x in v),"media_rank":sum(v)/max(len(v),1)} for m,v in ranks.items()},details
    vr,vd=evaluate(val); hr,hd=evaluate(hold)
    # regras de maior lift, legíveis
    rules=[]
    for k,a in allc.items():
        l=lift(k,10,2)
        if l>0:rules.append({"padrao":[int(v) if isinstance(v,(int,np.integer)) else v for v in k],"suporte":a,"faltantes":pos[k],"lift_log":l})
    rules.sort(key=lambda x:(-x["lift_log"],-x["suporte"]))
    res={"casos":{"total":len(cases),"treino":len(train),"validacao":len(val),"holdout":len(hold)},"tecnicas":techs,"validacao":vr,"holdout":hr,"detalhes_validacao":vd,"detalhes_holdout":hd,"regras_associacao":rules[:100],"proximas_melhorias":["detector prévio de regime 5/6","mistura de especialistas por período","modelo de sobrevivência do faltante","hipergrafo de técnicas","aprendizado por ranking com pares de candidatos","atualizar tabela mestra até o holdout"]}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Último faltante — varredura divergente","",f"Casos: {len(cases)}; validação {len(val)}; holdout {len(hold)}.","","| método | top1 | top3 | top5 | rank médio |","|---|---:|---:|---:|---:|"]
    for m,x in sorted(vr.items(),key=lambda z:(-z[1]["top1"],-z[1]["top3"])):md.append(f"| {m} | {x['top1']} | {x['top3']} | {x['top5']} | {x['media_rank']:.2f} |")
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"casos":res["casos"],"validacao":vr,"holdout":hr,"detalhes":hd,"top_regras":rules[:8]},ensure_ascii=False))
if __name__=="__main__":main()
