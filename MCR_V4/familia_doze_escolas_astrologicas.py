# -*- coding: utf-8 -*-
"""Família MCR: doze escolas astrológicas e varredura autônoma."""
import json,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ=os.path.join(BASE,"SIGNO_SORTE_HOLDOUT10_06DEZ","DOZE_ESCOLAS_ASTROLOGICAS","RESULTADO.json")
def rodar(d,cad,corte):
    if not os.path.exists(ARQ):raise FileNotFoundError("resultado das 12 escolas ausente: "+ARQ)
    with open(ARQ,encoding="utf-8") as f:r=json.load(f)
    out=[]
    for i,x in enumerate(r["teste_aberto_uma_vez"]):
        nome=x.get("feature") or (x["a"]+"+"+x["b"]); t=x["teste"]
        h={"id":"doze_escolas:"+str(i)+":"+nome,"familia":"doze_escolas_astrologicas","metodo":nome,
           "validacao":x["validacao"],"teste":t,"passou":False,
           "nota":"candidato selecionado antes dos dez finais; precisa regra de três/permutação antes de promoção"}
        if not cad.ja(h["id"]):cad.anotar(h)
        out.append(h)
    return out
