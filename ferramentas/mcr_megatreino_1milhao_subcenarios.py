#!/usr/bin/env python3
"""Adaptador do projeto Mega para o motor genérico de subcenários latentes."""
from __future__ import annotations
import csv,json,sys,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); ROOT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ"
MATRIX=ROOT/"DOZE_ESCOLAS_ASTROLOGICAS/MATRIZ_12_ESCOLAS.csv"; HF=ROOT/"PIRAMIDE_COBERTURA_MULTIVERSOES/HISTORICO_CONCURSO_A_CONCURSO.json"
LF=MCR/"CHUTES_AGRUPADOS_23NOV/fontes/regerado47/linhas_de_chute.csv"; OUT=ROOT/"MEGATREINO_1MILHAO_SUBCENARIOS"
SORTEIOS=MCR/"MEGA_REAL/entradas/real/sorteios.csv"
ULTIMO=3094; CICLOS=1_000_000; SEED=20261207

def main():
    t0=time.time(); H={int(r["concurso"]):r for r in json.loads(HF.read_text(encoding="utf-8")) if int(r["concurso"])<=ULTIMO}
    with SORTEIOS.open(encoding="utf-8-sig",newline="") as f:
        sorteios={int(r["concurso"]):{int(r[f"d{i}"]) for i in range(1,7)} for r in csv.DictReader(f,delimiter=";") if int(r["concurso"])<=ULTIMO}
    with MATRIX.open(encoding="utf-8-sig",newline="") as f: rows={int(r["concurso"]):r for r in csv.DictReader(f,delimiter=";") if int(r["concurso"])<=ULTIMO}
    concursos=sorted(set(sorteios)&set(rows)); cols=[k for k in rows[concursos[0]] if k!="concurso"]
    X=np.array([[float(rows[c][k]) for k in cols] for c in concursos],float); n=len(concursos)
    by=defaultdict(Counter)
    with LF.open(encoding="utf-8",newline="") as f:
        for r in csv.DictReader(f):
            c=int(r["concurso"])
            if c>ULTIMO:continue
            for i in range(1,7):by[c][int(r[f"n{i}"])]+=1
    grupos={6:[],20:[],36:[],60:[]}; verdades=[]
    for c in concursos:
        verdades.append(sorteios[c])
        grupos[6].append(set(n for n,_ in sorted(by[c].items(),key=lambda z:(-z[1],z[0]))[:6]))
        grupos[20].append(set(map(int,H[c]["grupos"]["20_diversidade"]["numeros"])) if c in H else set(n for n,_ in sorted(by[c].items(),key=lambda z:(-z[1],z[0]))[:20]))
        grupos[36].append(set(map(int,H[c]["grupos"]["36_diversidade"]["numeros"])) if c in H else set(n for n,_ in sorted(by[c].items(),key=lambda z:(-z[1],z[0]))[:36]))
        grupos[60].append(set(range(1,61)))
    # Alvo da fantasma = resultado ainda não coberto. Em 60, alvo = qualquer resultado para ordenar/reduzir.
    alvos={}
    for tam in (6,20,36,60):
        m=np.zeros((n,60),bool)
        for i in range(n):
            alvo=verdades[i] if tam==60 else verdades[i]-grupos[tam][i]
            for x in alvo:m[i,x-1]=True
        alvos[f"grupo_{tam}"]=m
    teste=np.arange(n-10,n); valid=np.arange(n-610,n-10); treino=np.arange(0,n-610)
    sys.path.insert(0,str(MCR/"MCR_V4")); from motor_subcenarios_latentes import buscar_subcenarios
    def prog(a,b):print(f"CICLOS {a}/{b}",flush=True)
    elite=buscar_subcenarios(X,alvos,treino,valid,teste,CICLOS,SEED,800,prog)
    baseline={}
    for tam in (6,20,36,60):
        cov=[len(verdades[i]&grupos[tam][i]) for i in range(n)]
        baseline[str(tam)]={"historico_media":float(np.mean(cov)),"teste_media":float(np.mean(np.array(cov)[teste])),"teste":np.array(cov)[teste].tolist(),
                            "nota":"grupo 60 é cobertura trivial; avaliado por ordenação das fórmulas" if tam==60 else "cobertura do grupo antes da fantasma"}
    resumo={}
    for nome,itens in elite.items():
        b=itens[0]; resumo[nome]={"melhor":b,"top10_teste":sum(x["teste"] for x in itens[:10]),"formulas_retidas":len(itens)}
    out={"projeto":"Mega","motor":"motor_subcenarios_latentes genérico","concursos":n,"intervalo":[concursos[0],concursos[-1]],"variaveis":len(cols),"ciclos":CICLOS,"semente":SEED,
         "cortes":{"treino":[concursos[0],concursos[n-611]],"validacao":[concursos[n-610],concursos[n-11]],"teste":[concursos[n-10],concursos[-1]]},
         "baseline":baseline,"resumo":resumo,"elite":elite,"segundos":round(time.time()-t0,2),
         "interpretacao_60":"não conta 6/6; mede se a fórmula ordena uma das seis dezenas para permitir redução posterior de 60",
         "aviso":"um milhão de tentativas exige controle de seleção; elites são candidatas até repetirem prospectivamente"}
    OUT.mkdir(parents=True,exist_ok=True);(OUT/"RESULTADO.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"RELATORIO.md").write_text("# Projeto Mega — um milhão de subcenários\n\n"+json.dumps({"baseline":baseline,"resumo":resumo,"segundos":out["segundos"]},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"concursos":n,"ciclos":CICLOS,"resumo":resumo,"segundos":out["segundos"]},ensure_ascii=False))
if __name__=="__main__":main()
