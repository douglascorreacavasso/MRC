# -*- coding: utf-8 -*-
"""Família MCR: explicação e meta-seletor dos casos 3092/3094."""
import json,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","APROFUNDAMENTO_CASOS_PROMISSORES","RESULTADO.json")
def rodar(d,cad,corte):
    if not os.path.exists(ARQ):raise FileNotFoundError("aprofundamento ausente: "+ARQ)
    with open(ARQ,encoding="utf-8") as f:r=json.load(f)
    m=r["meta_seletor"]
    h={"id":"aprofundamento_casos_promissores:meta_v1","familia":"aprofundamento_casos_promissores",
       "variavel":m["variavel_escolhida"],"meta_validacao":m["meta_validacao"],"holdout":m["holdout"],
       "passou":False,"nota":"2/2 no holdout, mas só 4/54 na meta-validação; explicativo, não promovido automaticamente"}
    if not cad.ja(h["id"]):cad.anotar(h)
    return [h]
