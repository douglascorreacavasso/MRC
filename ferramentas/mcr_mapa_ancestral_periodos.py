#!/usr/bin/env python3
"""Gera mapa ancestral experimental e mede generalização/especificação temporal."""
from __future__ import annotations
import csv, json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos")
ASTRAL=Path(r"E:\PROJETOS\ASTRAL\PROGRAMA_V1")
MAPA=MCR/"RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv"
SORTEIOS=MCR/"MEGA_REAL/entradas/real/sorteios.csv"
OUT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/MAPA_ANCESTRAL_PERIODOS"
SP=(-23.5505,-46.6333)

def carregar():
    draws={}
    with SORTEIOS.open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f,delimiter=";"):
            draws[int(r["concurso"])]=[int(r[f"d{i}"]) for i in range(1,7)]
    rows={}
    with MAPA.open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f,delimiter=";"): rows[int(r["concurso"])]=r
    return sorted(set(draws)&set(rows)),draws,rows

def freq(indices, draws, concursos):
    z=np.zeros(60,float)
    for i in indices: z[np.array(draws[concursos[i]])-1]+=1
    return z/max(1,len(indices))

def top_acertos(score,real,k):
    top=set(np.argpartition(score,-k)[-k:]+1); return len(top & set(real))

def main():
    sys.path.insert(0,str(ASTRAL))
    from astral import ancestral as AN
    from astral import efemerides as E
    concursos,draws,astro=carregar(); feats=[]
    for c in concursos:
        r=astro[c]
        # O CSV já guarda o céu calculado; a data é recuperada da base oficial do ASTRAL.
        # O jd é reconstruído pelo concurso sem consultar as dezenas.
        feats.append(None)
    from astral import coisas as C
    datas={int(c):d for c,d in C.sorteios()}
    for i,c in enumerate(concursos):
        a,m,d=map(int,datas[c].split("-")); jd=E.jd_de(a,m,d,23.0)
        q=AN.calcular(jd,*SP)
        q.update({"concurso":c,"periodo_grande":i//240,"periodo_medio":i//60,"periodo_micro":i//12})
        feats[i]=q
    OUT.mkdir(parents=True,exist_ok=True)
    campos=list(feats[0]);
    with (OUT/"MAPA_ANCESTRAL_TODOS_CONCURSOS.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=campos,delimiter=";"); w.writeheader(); w.writerows(feats)
    test=range(len(concursos)-10,len(concursos)); detalhes=[]
    modelos=("global","ancestral_generalizado","ancestral_periodos","hibrido")
    placares={m:{6:[],20:[],36:[]} for m in modelos}
    for t in test:
        hist=range(t); global_=freq(hist,draws,concursos)
        sig=feats[t]["assinatura_ancestral"]
        gen=[i for i in hist if feats[i]["casa_ancestral_dominante"]==feats[t]["casa_ancestral_dominante"] and abs(feats[i]["ativacao_eixo_iv_x"]-feats[t]["ativacao_eixo_iv_x"])<=1.0]
        med=[i for i in hist if i>=t-240 and feats[i]["sat_casa"]==feats[t]["sat_casa"]]
        mic=[i for i in hist if i>=t-60 and feats[i]["nod_casa"]==feats[t]["nod_casa"]]
        ex=[i for i in hist if feats[i]["assinatura_ancestral"]==sig]
        sgen=.55*global_+.30*freq(gen,draws,concursos)+.15*freq(ex,draws,concursos)
        sper=.45*global_+.25*freq(med,draws,concursos)+.30*freq(mic,draws,concursos)
        scores={"global":global_,"ancestral_generalizado":sgen,"ancestral_periodos":sper,"hibrido":.5*sgen+.5*sper}
        row={"concurso":concursos[t],"resultado":draws[concursos[t]],"n_exatos_anteriores":len(ex),"n_generalizados":len(gen),"n_medio":len(med),"n_micro":len(mic)}
        for nome,sc in scores.items():
            row[nome]={}
            for k in (6,20,36):
                a=top_acertos(sc,draws[concursos[t]],k); placares[nome][k].append(a); row[nome][str(k)]=a
        detalhes.append(row)
    resumo={m:{f"media_top{k}":float(np.mean(v[k])) for k in (6,20,36)}|{f"fechamentos_top{k}":int(sum(x==6 for x in v[k])) for k in (6,20,36)} for m,v in placares.items()}
    out={"hipotese":"astrogenealogia convertida em atributos IV/VIII/XII, IV-X, Nodo Sul e geracionais","concursos":len(concursos),"holdout":10,"resumo":resumo,"detalhes":detalhes,"controle":"global histórico calculado no mesmo corte temporal","aviso":"resultado exploratório simbólico; não implica causalidade nem previsão garantida"}
    (OUT/"RESULTADO.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"RELATORIO.md").write_text("# Mapa ancestral por períodos\n\n"+json.dumps(resumo,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(out,ensure_ascii=False))
if __name__=="__main__": main()
