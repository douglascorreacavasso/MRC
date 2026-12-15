# -*- coding: utf-8 -*-
"""Família MCR: candidatos da revisão lag-1 de todas as tabelas contra cobertura."""
import json,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","REVISAO_PROFUNDA_TODAS_TABELAS","RESULTADO.json")
def rodar(d,cad,corte):
    if not os.path.exists(ARQ): raise FileNotFoundError("revisão profunda ainda não calculada: "+ARQ)
    with open(ARQ,encoding="utf-8") as f:r=json.load(f)
    out=[]
    for i,x in enumerate(r["top_colunas"][:20]):
        h={"id":"revisao_tabelas_fusao:coluna:"+x["coluna"],"familia":"revisao_profunda_tabelas_fusao","tipo":"lag1_coluna","candidato":x,
           "passou":bool(x.get("n_holdout",0)>=5 and x.get("r_holdout") is not None and x["r_treino"]*x["r_holdout"]>0)}
        if not cad.ja(h["id"]):cad.anotar(h)
        out.append(h)
    for i,x in enumerate(r["top_cruzamentos"][:20]):
        hid=f"revisao_tabelas_fusao:cruzamento:{i}:{x['operacao']}"
        h={"id":hid,"familia":"revisao_profunda_tabelas_fusao","tipo":"lag1_cruzamento","candidato":x,"passou":False}
        if not cad.ja(hid):cad.anotar(h)
        out.append(h)
    return out
