# -*- coding: utf-8 -*-
"""Família MCR: busca de fantasmas para subcenários 5/6."""
import json,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","FANTASMAS_SUBCENARIOS_TODAS_TECNICAS","RESULTADO.json")
def rodar(d,cad,corte):
    if not os.path.exists(ARQ):raise FileNotFoundError("fantasmas de subcenário ausentes: "+ARQ)
    with open(ARQ,encoding="utf-8") as f:r=json.load(f)
    out=[]
    for i,x in enumerate(r["elite"][:25]):
        h={"id":f"fantasmas_subcenarios:{i}","familia":"fantasmas_subcenarios_todas_tecnicas","formula":x["formula"],
           "treino":x["treino"],"validacao":x["validacao"],"holdout":x["holdout"],"passou":False,
           "nota":"250 mil hipóteses; nenhuma elite acertou o holdout. Mantida como explicação catalogada, não regra."}
        if not cad.ja(h["id"]):cad.anotar(h)
        out.append(h)
    return out
