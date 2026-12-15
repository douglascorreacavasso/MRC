# -*- coding: utf-8 -*-
"""Família MCR: fusões causais 20×36 e versão preservadora (07/12/2026)."""
import json, os

BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ")

def _ler(*partes):
    p=os.path.join(RAIZ,*partes)
    if not os.path.exists(p): raise FileNotFoundError("resultado de fusão ausente: "+p)
    with open(p,encoding="utf-8") as f: return json.load(f)

def rodar(d,cad,corte):
    """Entrega ao caderno resultados já calculados causalmente, sem rebatizar APIs existentes."""
    fus=_ler("FUSAO_HISTORICA_20_36","RESULTADO.json"); pre=_ler("FUSAO_PRESERVADORA","RESULTADO.json"); ach=[]
    for nome,x in fus["historico"].items():
        h=fus["holdout"][nome]
        item={"id":"fusao20x36:"+nome,"familia":"fusao_cobertura_20_36","metodo":nome,
              "historico_media":round(x["media"],4),"historico_fecha6":x["fecha6"],
              "holdout_media":round(h["media"],4),"holdout_fecha6":h["fecha6"],"holdout_5mais":h["cinco_mais"],
              "passou":bool(h["fecha6"]>0)}
        if not cad.ja(item["id"]): cad.anotar(item)
        ach.append(item)
    for tam,x in pre["holdout"].items():
        item={"id":"fusao20x36:preservadora:"+tam,"familia":"fusao_cobertura_20_36","metodo":"preservadora_"+tam,
              "holdout_media":x["media"],"holdout_fecha6":x["fecha6"],"holdout_5mais":x["cinco_mais"],
              "configuracao":pre["selecao"][tam],"passou":bool(x["fecha6"]>0)}
        if not cad.ja(item["id"]): cad.anotar(item)
        ach.append(item)
    return ach
