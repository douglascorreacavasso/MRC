# -*- coding: utf-8 -*-
"""Família do projeto Mega: lê a rodada do motor genérico de subcenários."""
import json,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","MEGATREINO_1MILHAO_SUBCENARIOS")
def rodar(d,cad,corte):
    with open(os.path.join(DIR,"RESULTADO.json"),encoding="utf-8") as f:r=json.load(f)
    with open(os.path.join(DIR,"AUDITORIA.json"),encoding="utf-8") as f:a=json.load(f)
    out=[]
    for nome,x in a.items():
        h={"id":"megatreino_1milhao:"+nome,"familia":"megatreino_1milhao_subcenarios","grupo":nome,"resultado":x,
           "passou":False,"nota":"motor genérico aplicado pelo adaptador Mega; seleção entre 1 milhão, exige correção e prova futura"}
        if not cad.ja(h["id"]):cad.anotar(h)
        out.append(h)
    return out
