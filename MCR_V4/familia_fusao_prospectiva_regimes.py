# -*- coding: utf-8 -*-
"""Família MCR: fusão astral+contínua e classificador prévio de regime."""
import json,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));DIR=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","FUSAO_PROSPECTIVA_REGIMES")
def rodar(d,cad,corte):
    with open(os.path.join(DIR,"RESULTADO.json"),encoding="utf-8") as f:r=json.load(f)
    h={"id":"fusao_prospectiva_regimes:v1","familia":"fusao_prospectiva_regimes","holdout":r["medias_holdout"],"fechamentos":r["fechamentos_uniao_holdout"],
       "caso_3095":r["concurso_3095"],"passou":False,"nota":"componentes prospectivos; fusão percebida após 3095. Regra congelada para prova no 3096."}
    if not cad.ja(h["id"]):cad.anotar(h)
    return [h]
