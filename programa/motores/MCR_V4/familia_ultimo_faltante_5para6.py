# -*- coding: utf-8 -*-
"""Família MCR: diagnóstico do número ausente em episódios 5/6."""
import json,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ARQ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","CORRETOR_ULTIMO_FALTANTE_5PARA6","RESULTADO.json")
def rodar(d,cad,corte):
    if not os.path.exists(ARQ):raise FileNotFoundError("corretor 5→6 não calculado: "+ARQ)
    with open(ARQ,encoding="utf-8") as f:r=json.load(f)
    out=[]
    for tam,x in r["casos"].items():
        h={"id":"ultimo_faltante_5para6:"+tam,"familia":"ultimo_faltante_5para6","tamanho":int(tam),"casos_5de6":x["total_5de6"],
           "validacao_top1":x["validacao_top1"],"validacao_top3":x["validacao_top3"],"holdout_top1":x["holdout_top1"],"holdout_fechou":x["holdout_fechou_troca"],
           "passou":bool(x["holdout_fechou_troca"]>0),"modo":"diagnóstico; troca automática bloqueada enquanto não passar"}
        if not cad.ja(h["id"]):cad.anotar(h)
        out.append(h)
    return out
