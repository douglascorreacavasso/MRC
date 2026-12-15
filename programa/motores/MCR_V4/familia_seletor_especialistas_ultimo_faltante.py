# -*- coding: utf-8 -*-
"""Família MCR: seletor validado entre especialistas do último faltante."""
import json, os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","SELETOR_ESPECIALISTAS_ULTIMO_FALTANTE","RESULTADO.json")
def rodar(d,cad,corte):
    if not os.path.exists(ARQ): raise FileNotFoundError("seletor de especialistas ausente: "+ARQ)
    with open(ARQ,encoding="utf-8") as f: r=json.load(f)
    h={"id":"seletor_especialistas_ultimo_faltante:v1","familia":"seletor_especialistas_ultimo_faltante",
       "limiar":r["escolhido"]["limiar"],"validacao":{k:r["escolhido"][k] for k in ("n","top1","top3","top5")},
       "holdout":{k:r["holdout"][k] for k in ("n","top1","top3","top5")},
       "passou":bool(r["holdout"]["top1"]>0),"nota":"ativar somente após detector causal de grupo 5/6; holdout pequeno"}
    if not cad.ja(h["id"]): cad.anotar(h)
    return [h]
