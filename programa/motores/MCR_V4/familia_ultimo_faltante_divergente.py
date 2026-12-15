# -*- coding: utf-8 -*-
"""Família MCR: especialistas divergentes para o último faltante."""
import json,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ARQ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","ULTIMO_FALTANTE_VARREDURA_DIVERGENTE","RESULTADO.json")
def rodar(d,cad,corte):
    if not os.path.exists(ARQ):raise FileNotFoundError("varredura divergente ausente: "+ARQ)
    with open(ARQ,encoding="utf-8") as f:r=json.load(f)
    out=[]
    for metodo,x in r["validacao"].items():
        h={"id":"ultimo_faltante_divergente:"+metodo,"familia":"ultimo_faltante_divergente","metodo":metodo,"validacao":x,"holdout":r["holdout"][metodo],
           "passou":bool(r["holdout"][metodo]["top1"]>0),"nota":"especialista; precisa seletor de regime antes de troca automática"}
        if not cad.ja(h["id"]):cad.anotar(h)
        out.append(h)
    return out
