#!/usr/bin/env python3
"""Reconstrói e melhora cobertura das 47 técnicas em múltiplas versões causais."""
from __future__ import annotations
import csv, importlib.util, json, math
from collections import defaultdict, deque
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def mod(name,file):
    s=importlib.util.spec_from_file_location(name,ROOT/"ferramentas"/file); x=importlib.util.module_from_spec(s); s.loader.exec_module(x); return x
m=mod("bcov","mcr_signos_sorte_holdout10.py")
MCR=m.MCR; SRC=MCR/"CHUTES_AGRUPADOS_23NOV/fontes/regerado47/linhas_de_chute.csv"; OUT=m.SAIDA/"PIRAMIDE_COBERTURA_MULTIVERSOES"
VARIANTS=["consenso","confiabilidade","regime_astral","recente","comite","diversidade"]

def top(score,k): return set((np.argsort(-score)[:k]+1).tolist())
def z(a):
    a=np.asarray(a,float); return (a-a.mean())/max(a.std(),1e-9)
def completar(s,score,k):
    out=set(s)
    for x in np.argsort(-score)+1:
        if len(out)>=k: break
        out.add(int(x))
    if len(out)>k: out=set(sorted(out,key=lambda x:score[x-1],reverse=True)[:k])
    return out
def diversidade(rows,weights,votes,k,maxlines):
    chosen=[]; union=set()
    avail=list(rows)
    for _ in range(maxlines):
        best=None; bv=-1e9
        for name,nums in avail:
            new=len(set(nums)-union); overlap=len(set(nums)&union); val=weights.get(name,1)*new-.45*overlap
            if val>bv: bv=val; best=(name,nums)
        if best is None: break
        avail.remove(best); chosen.append(best[0]); union.update(best[1])
        if len(union)>=k: break
    return completar(union,votes,k),chosen

def main():
    OUT.mkdir(parents=True,exist_ok=True); concursos,draws,astro,calc=m.carregar(); natal=m.natal_mega(); winner={}
    for c in concursos: winner[c]=m.placar_signos(astro[c],natal)[2]
    by=defaultdict(list); techs=set()
    for r in csv.DictReader(open(SRC,encoding="utf-8")):
        c=int(r["concurso"]); name=r["fonte"]; nums=tuple(int(r[f"n{i}"]) for i in range(1,7)); by[c].append((name,nums)); techs.add(name)
    # Caixa/mapa confirmados terminam no 3094; a linha 3095 de sorteios.csv é alvo local, não resultado confirmado.
    oficial_ultimo=3094
    available=sorted(c for c in by if c in draws and c<=oficial_ultimo); stats=defaultdict(lambda:[0.,0]); reg=defaultdict(lambda:[0.,0]); recent=defaultdict(lambda:deque(maxlen=60))
    perf={(k,v):[0,0.,0,0] for k in (20,36) for v in VARIANTS}; regperf=defaultdict(lambda:[0,0.,0,0]); history=[]
    roll=defaultdict(lambda:deque(maxlen=120))
    for c in available:
        rows=by[c]; truth=set(draws[c]); votes=np.zeros(60); reliable=np.zeros(60); rscore=np.zeros(60); rec=np.zeros(60)
        weights={}
        for name,nums in rows:
            votes[np.array(nums)-1]+=1
            h,n=stats[name]; wr=(h+3)/(n+5); weights[name]=wr
            reliable[np.array(nums)-1]+=wr
            hr,nr=reg[(name,winner[c])]; rscore[np.array(nums)-1]+=(hr+2)/(nr+4)
            rr=recent[name]; recw=(sum(rr)+2)/(len(rr)+4); rec[np.array(nums)-1]+=recw
        committee=z(votes)+z(reliable)+z(rscore)+z(rec)
        base_scores={"consenso":votes,"confiabilidade":reliable,"regime_astral":rscore,"recente":rec,"comite":committee}
        groups={}; formations={}
        for k in (20,36):
            for v,sc in base_scores.items(): groups[(k,v)]=top(sc,k)
            gd,form=diversidade(rows,weights,votes,k,4 if k==20 else 7); groups[(k,"diversidade")]=gd; formations[k]=form
            # Três seletores diferentes, escolhidos só pelo passado.
            candidates=[]
            for v in VARIANTS:
                n0,hs,cl,_=perf[(k,v)]; value=(hs/max(n0,1)) + 4*(cl+1)/(n0+25)
                candidates.append((value,v))
            vg=max(candidates)[1]
            vr=max(VARIANTS,key=lambda v:(regperf[(k,v,winner[c])][1]/max(regperf[(k,v,winner[c])][0],1))+4*(regperf[(k,v,winner[c])][2]+1)/(regperf[(k,v,winner[c])][0]+25))
            vv=max(VARIANTS,key=lambda v:(sum(x[0] for x in roll[(k,v)])/max(len(roll[(k,v)]),1))+4*(sum(x[1] for x in roll[(k,v)])+1)/(len(roll[(k,v)])+25))
            groups[(k,"seletor_global")]=groups[(k,vg)]; groups[(k,"seletor_regime")]=groups[(k,vr)]; groups[(k,"seletor_recente")]=groups[(k,vv)]
            formations[f"seletores_{k}"]={"global":vg,"regime":vr,"recente":vv}
        row={"concurso":c,"signo":m.SIGNOS[winner[c]],"resultado":sorted(truth),"formacoes":formations,"grupos":{}}
        for (k,v),grp in groups.items():
            h=len(grp&truth); closed=int(h==6); row["grupos"][f"{k}_{v}"]={"hits":h,"fechou":bool(closed),"numeros":sorted(grp)}
            if v in VARIANTS:
                perf[(k,v)][0]+=1; perf[(k,v)][1]+=h; perf[(k,v)][2]+=closed
                regperf[(k,v,winner[c])][0]+=1; regperf[(k,v,winner[c])][1]+=h; regperf[(k,v,winner[c])][2]+=closed
                roll[(k,v)].append((h,closed))
        history.append(row)
        # Só agora o resultado atual atualiza os pesos para o concurso seguinte.
        for name,nums in rows:
            h=len(set(nums)&truth); stats[name][0]+=h; stats[name][1]+=1; reg[(name,winner[c])][0]+=h; reg[(name,winner[c])][1]+=1; recent[name].append(h)
    def summary(a,b=None):
        rows=[r for r in history if r["concurso"]>=a and (b is None or r["concurso"]<=b)]; out={}
        keys=rows[0]["grupos"].keys() if rows else []
        for key in keys:
            hs=[r["grupos"][key]["hits"] for r in rows]; out[key]={"concursos":len(rows),"media":sum(hs)/max(len(hs),1),"fechamentos6":sum(h==6 for h in hs),"cinco_ou_mais":sum(h>=5 for h in hs),"maximo":max(hs,default=0)}
        return out
    allsum=summary(11); hold=summary(3085,3094); prosp={}
    # Próximo 3095: linhas geradas causalmente; a linha 3096 depende do alvo local não confirmado e é ignorada.
    nextrow=None
    if 3095 in by:
        rows=by[3095]; votes=np.zeros(60); reliable=np.zeros(60); rs=np.zeros(60); recs=np.zeros(60); fw=m.placar_signos(astro[3095],natal)[2]
        weights={}
        for name,nums in rows:
            votes[np.array(nums)-1]+=1; h,n=stats[name]; ww=(h+3)/(n+5); weights[name]=ww; reliable[np.array(nums)-1]+=ww
            hr,nr=reg[(name,fw)]; rs[np.array(nums)-1]+=(hr+2)/(nr+4); rr=recent[name]; recs[np.array(nums)-1]+=(sum(rr)+2)/(len(rr)+4)
        scores={"consenso":votes,"confiabilidade":reliable,"regime_astral":rs,"recente":recs,"comite":z(votes)+z(reliable)+z(rs)+z(recs)}
        nextrow={"concurso":3095,"grupos":{},"resultado_pendente":True}
        for k in (20,36):
            for v,sc in scores.items(): nextrow["grupos"][f"{k}_{v}"]=sorted(top(sc,k))
            gd,form=diversidade(rows,weights,votes,k,4 if k==20 else 7); nextrow["grupos"][f"{k}_diversidade"]=sorted(gd)
    res={"fonte":"47 técnicas regeradas causalmente","faixa":[available[0],available[-1]],"variantes":VARIANTS,"historico_completo":allsum,"holdout_3085_3094":hold,"prospectivo_3095":prosp,"proximo":nextrow,
         "nota":"Fechamento retrospectivo/oráculo é separado; todas estas variantes escolhem o grupo antes de ler o resultado do próprio concurso."}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"HISTORICO_CONCURSO_A_CONCURSO.json").write_text(json.dumps(history,ensure_ascii=False),encoding="utf-8")
    # Tabela resumida legível.
    md=["# Pirâmide de Cobertura — múltiplas versões","",f"Fonte causal: 47 técnicas, concursos {available[0]}–{available[-1]}.","","## Holdout 3085–3094","","| versão | média | 5+ | 6/6 | máximo |","|---|---:|---:|---:|---:|"]
    for key,x in sorted(hold.items()): md.append(f"| {key} | {x['media']:.3f} | {x['cinco_ou_mais']} | {x['fechamentos6']} | {x['maximo']} |")
    if prosp:
        md += ["","## Prospectivo 3095",""]
        for key,x in sorted(prosp.items()): md.append(f"- {key}: {x['media']:.0f} acertos; fechamento {x['fechamentos6']}.")
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"faixa":[available[0],available[-1]],"melhores_holdout":sorted(hold.items(),key=lambda kv:(kv[1]["fechamentos6"],kv[1]["media"]),reverse=True)[:8],"prospectivo":prosp},ensure_ascii=False))
if __name__=="__main__": main()
