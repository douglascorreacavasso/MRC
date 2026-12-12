#!/usr/bin/env python3
"""Doze escolas astrológicas convertidas em atributos e varredura causal do MRC.

As correspondências são hipóteses simbólicas. O programa mede utilidade estatística
fora da amostra e não trata astrologia médica como diagnóstico.
"""
from __future__ import annotations
import csv, json, math, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos")
ASTRAL=Path(r"E:\PROJETOS\ASTRAL\PROGRAMA_V1")
BASE=MCR/"RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv"
ANCESTRAL=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/MAPA_ANCESTRAL_PERIODOS/MAPA_ANCESTRAL_TODOS_CONCURSOS.csv"
SORTEIOS=MCR/"MEGA_REAL/entradas/real/sorteios.csv"
OUT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/DOZE_ESCOLAS_ASTROLOGICAS"
PLAN=("sol","lua","mer","ven","mar","jup","sat","ura","net","plu","nod")

ESCOLAS={
 "personalidade": "personalidade e desenvolvimento psicológico",
 "ancestral": "familiar, ancestral e transgeracional",
 "relacional": "relacionamentos e grupos",
 "evolutiva": "cármica, espiritual e evolutiva",
 "ciclos": "preditiva e ciclos de vida",
 "geografica": "geográfica e de localização",
 "vocacional": "vocacional e profissional",
 "eventos": "eventos e tomada de decisões",
 "harmonica": "harmônica, matemática e geométrica",
 "sombras": "sombras e inconsciente",
 "financeira": "empresarial, financeira e coletiva",
 "corporal_historica": "médica e corporal histórica (somente simbólica)",
}

def norm(x): return abs((float(x)+180)%360-180)
def prox(a,b,ang=0,orb=8): return max(0.0,1-abs(norm(float(a)-float(b))-ang)/orb)
def num(v,default=0.0):
    try:return float(v)
    except (TypeError,ValueError):return default

def carregar_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return {int(r["concurso"]):r for r in csv.DictReader(f,delimiter=";")}

def montar_features(r,a,i,data):
    lon={p:num(r[f"{p}_lon"]) for p in PLAN}; signo={p:int(lon[p]//30) for p in PLAN}
    retr=sum(int(num(r.get(f"{p}_retro"))) for p in ("mer","ven","mar","jup","sat","ura","net","plu"))
    asp_harm=sum(int(num(r.get(f"asp_{x}_{y}"))) in (2,4) for q,x in enumerate(PLAN) for y in PLAN[q+1:])
    asp_tens=sum(int(num(r.get(f"asp_{x}_{y}"))) in (3,5) for q,x in enumerate(PLAN) for y in PLAN[q+1:])
    eixo=lambda p,q: norm(lon[p]-lon[q])
    vals={}; fam={}
    def add(escola,**kw):
        for k,v in kw.items(): vals[f"{escola}__{k}"]=float(v); fam[f"{escola}__{k}"]=escola
    add("personalidade",sol_signo=signo["sol"],lua_signo=signo["lua"],sol_lua=eixo("sol","lua"),
        mercurio_sol=eixo("mer","sol"),lua_fase=num(r["lua_fase"]),retrogrados=retr)
    add("ancestral",casa4=num(a["ocupacao_casa4"]),casa8=num(a["ocupacao_casa8"]),casa12=num(a["ocupacao_casa12"]),
        triada=num(a["ocupacao_triada"]),eixo_iv_x=num(a["ativacao_eixo_iv_x"]),nodo_sul=num(a["ativacao_nodo_sul"]),
        sat_casa=num(a["sat_casa"]),plu_casa=num(a["plu_casa"]),nod_casa=num(a["nod_casa"]))
    add("relacional",venus_marte=eixo("ven","mar"),venus_lua=eixo("ven","lua"),jupiter_venus=eixo("jup","ven"),
        venus_satur=eixo("ven","sat"),harmonicos=asp_harm,tensos=asp_tens)
    add("evolutiva",nodo_signo=signo["nod"],sol_nodo=eixo("sol","nod"),lua_nodo=eixo("lua","nod"),
        sat_nodo=eixo("sat","nod"),plu_nodo=eixo("plu","nod"),retrogrados=retr)
    add("ciclos",fase_lunar=num(r["lua_fase"]),mansao=num(r["lua_mansao"]),tithi=num(r["tithi"]),
        dia_pessoal=num(r["dia_pessoal_mega"]),ano_pessoal=num(r["ano_pessoal_mega"]),indice_ciclo=i%60)
    add("geografica",asc_signo=int(num(a["asc_lon"])//30),mc_signo=int(num(a["mc_lon"])//30),
        ic_signo=int(num(a["ic_lon"])//30),asc_mc=norm(num(a["asc_lon"])-num(a["mc_lon"])),
        nodo_asc=norm(lon["nod"]-num(a["asc_lon"])))
    add("vocacional",mc_signo=int(num(a["mc_lon"])//30),sat_mc=norm(lon["sat"]-num(a["mc_lon"])),
        jup_mc=norm(lon["jup"]-num(a["mc_lon"])),sol_mc=norm(lon["sol"]-num(a["mc_lon"])),sat_jup=eixo("sat","jup"))
    add("eventos",dia_semana=data.weekday(),dia_mes=data.day,mes=data.month,dia_universal=num(r["dia_universal"]),
        natal_total=num(r["natal_total"]),ceu_harm=asp_harm,ceu_tens=asp_tens)
    add("harmonica",h2=int(lon["sol"]*2)%360,h3=int(lon["lua"]*3)%360,h5=int(lon["jup"]*5)%360,
        h7=int(lon["sat"]*7)%360,h9=int(lon["nod"]*9)%360,soma_graus=sum(lon.values())%360,
        geometria=asp_harm-asp_tens)
    add("sombras",plu_lua=eixo("plu","lua"),net_lua=eixo("net","lua"),sat_lua=eixo("sat","lua"),
        casas_8_12=num(a["ocupacao_casa8"])+num(a["ocupacao_casa12"]),tensao=asp_tens,retrogrados=retr)
    add("financeira",jup_ven=eixo("jup","ven"),jup_sat=eixo("jup","sat"),ven_sat=eixo("ven","sat"),
        jup_plu=eixo("jup","plu"),natal_total=num(r["natal_total"]),natal_trig=num(r["natal_trig"]),natal_opos=num(r["natal_opos"]))
    # Correspondências históricas de elementos/corpo: usadas apenas como classes simbólicas.
    agua=sum(signo[p] in (3,7,11) for p in PLAN[:10]); fogo=sum(signo[p] in (0,4,8) for p in PLAN[:10])
    terra=sum(signo[p] in (1,5,9) for p in PLAN[:10]); ar=sum(signo[p] in (2,6,10) for p in PLAN[:10])
    add("corporal_historica",agua=agua,fogo=fogo,terra=terra,ar=ar,sol_marte=eixo("sol","mar"),
        lua_sat=eixo("lua","sat"),casa12=num(a["ocupacao_casa12"]),fase_lunar=num(r["lua_fase"]))
    # Varredura autônoma: inclui todas as colunas numéricas originais, sem depender das escolas acima.
    for k,v in r.items():
        if k=="concurso":continue
        try: vals[f"auto__{k}"]=float(v); fam[f"auto__{k}"]="auto_mcr"
        except ValueError: pass
    return vals,fam

def chaves_discretas(x,treino):
    z=np.asarray(x,float); base=z[np.asarray(list(treino),int)]; un=np.unique(base)
    if len(un)<=16:return z.astype(str)
    qs=np.unique(np.quantile(base,[0,.1,.25,.5,.75,.9,1]))
    if len(qs)<3:return np.zeros(len(z),int).astype(str)
    return np.digitize(z,qs[1:-1],right=True).astype(str)

def metricas(feature_keys,draws,fit,idxs):
    # O ajuste é fixo dentro de cada corte; contar uma vez evita repetir milhões de somas.
    glob=np.ones(60); por=defaultdict(lambda:np.ones(60))
    for i in fit:
        glob[np.array(draws[i])-1]+=1; por[feature_keys[i]][np.array(draws[i])-1]+=1
    g=glob/glob.sum()
    acc={6:[],20:[],36:[]}
    for t in idxs:
        p=por[feature_keys[t]]; p=p/p.sum(); s=.35*g+.65*p; real=set(draws[t])
        for k in acc: acc[k].append(len(set(np.argpartition(s,-k)[-k:]+1)&real))
    return {f"media_top{k}":float(np.mean(v)) for k,v in acc.items()}|{f"fecha_top{k}":int(sum(x==6 for x in v)) for k,v in acc.items()}

def main():
    t0=time.time(); base=carregar_csv(BASE); anc=carregar_csv(ANCESTRAL)
    raw=carregar_csv(SORTEIOS); concursos=sorted(set(base)&set(anc)&set(raw)); draws=[[int(raw[c][f"d{i}"]) for i in range(1,7)] for c in concursos]
    sys.path.insert(0,str(ASTRAL)); from astral import coisas as C
    import datetime as dt
    datas={int(c):dt.date.fromisoformat(d) for c,d in C.sorteios()}
    linhas=[]; familias={}
    for i,c in enumerate(concursos):
        v,f=montar_features(base[c],anc[c],i,datas[c]); linhas.append(v); familias.update(f)
    nomes=sorted(linhas[0]); X={n:np.array([r[n] for r in linhas],float) for n in nomes}
    n=len(concursos); teste=np.arange(n-10,n); valid=np.arange(n-610,n-10); treino=np.arange(0,n-610); ajuste=np.arange(0,n-10)
    resultados=[]; keycache={}
    for nome in nomes:
        keys=chaves_discretas(X[nome],treino); keycache[nome]=keys; m=metricas(keys,draws,treino,valid)
        resultados.append({"feature":nome,"familia":familias[nome],"validacao":m})
    resultados.sort(key=lambda q:(q["validacao"]["media_top20"],q["validacao"]["media_top36"],q["validacao"]["media_top6"]),reverse=True)
    # Cruzamentos automáticos entre os 24 melhores sinais, ainda escolhidos somente na validação.
    pares=[]
    top=[q["feature"] for q in resultados[:24]]
    for ia,a in enumerate(top):
        for b in top[ia+1:]:
            keys=np.char.add(np.char.add(keycache[a],"|"),keycache[b]); m=metricas(keys,draws,treino,valid)
            pares.append({"a":a,"b":b,"familias":[familias[a],familias[b]],"validacao":m})
    pares.sort(key=lambda q:(q["validacao"]["media_top20"],q["validacao"]["media_top36"]),reverse=True)
    # Abre o teste uma vez: 3 melhores individuais e 3 cruzamentos.
    finais=[]
    for q in resultados[:3]:
        keys=chaves_discretas(X[q["feature"]],ajuste); finais.append(q|{"teste":metricas(keys,draws,ajuste,teste)})
    for q in pares[:3]:
        ka=chaves_discretas(X[q["a"]],ajuste); kb=chaves_discretas(X[q["b"]],ajuste); keys=np.char.add(np.char.add(ka,"|"),kb)
        finais.append(q|{"tipo":"cruzamento","teste":metricas(keys,draws,ajuste,teste)})
    # Comitês por escola e MCR autônomo: média de ranks das melhores variáveis de cada grupo.
    porfam=defaultdict(list)
    for q in resultados: porfam[q["familia"]].append(q)
    resumo_familias={f:{"n_variaveis":len(v),"melhor":v[0]} for f,v in porfam.items()}
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/"MATRIZ_12_ESCOLAS.csv").open("w",encoding="utf-8-sig",newline="") as f:
        campos=["concurso"]+nomes; w=csv.DictWriter(f,fieldnames=campos,delimiter=";"); w.writeheader()
        for i,c in enumerate(concursos):w.writerow({"concurso":c,**linhas[i]})
    out={"programa":"MCR 12 escolas astrológicas","concursos":n,"variaveis":len(nomes),"escolas":ESCOLAS,
         "cortes":{"treino":[concursos[0],concursos[n-611]],"validacao":[concursos[n-610],concursos[n-11]],"teste":[concursos[n-10],concursos[-1]]},
         "resumo_familias":resumo_familias,"top_individuais_validacao":resultados[:50],"top_cruzamentos_validacao":pares[:50],
         "teste_aberto_uma_vez":finais,"segundos":round(time.time()-t0,2),
         "aviso":"hipóteses simbólicas avaliadas estatisticamente; não há garantia causal ou preditiva"}
    (OUT/"RESULTADO.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"RELATORIO.md").write_text("# Doze escolas astrológicas no MRC\n\n"+json.dumps({"concursos":n,"variaveis":len(nomes),"teste":finais},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"concursos":n,"variaveis":len(nomes),"teste":finais,"segundos":out["segundos"]},ensure_ascii=False))
if __name__=="__main__":main()
