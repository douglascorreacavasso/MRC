# -*- coding: utf-8 -*-
"""Família MCR: atributos astrogenealógicos e regimes temporais."""
import json, os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","MAPA_ANCESTRAL_PERIODOS","RESULTADO.json")
def rodar(d,cad,corte):
    if not os.path.exists(ARQ): raise FileNotFoundError("mapa ancestral ausente: "+ARQ)
    with open(ARQ,encoding="utf-8") as f:r=json.load(f)
    out=[]
    for nome,x in r["resumo"].items():
        h={"id":"mapa_ancestral_periodos:"+nome,"familia":"mapa_ancestral_periodos","metodo":nome,"holdout":x,
           "passou":bool(x["media_top36"]>r["resumo"]["global"]["media_top36"]),
           "nota":"hipótese simbólica experimental; comparação temporal contra controle global"}
        if not cad.ja(h["id"]):cad.anotar(h)
        out.append(h)
    return out
