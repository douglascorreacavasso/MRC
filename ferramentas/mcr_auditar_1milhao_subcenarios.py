#!/usr/bin/env python3
"""Auditoria curta da rodada de um milhão, incluindo expectativa por cobertura."""
import json,math
from pathlib import Path
MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); P=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/MEGATREINO_1MILHAO_SUBCENARIOS"
def poisson_binomial_tail(ps,k):
    d=[1.0]+[0.0]*len(ps)
    for p in ps:
        for j in range(len(ps),0,-1):d[j]=d[j]*(1-p)+d[j-1]*p
        d[0]*=1-p
    return sum(d[k:])
r=json.loads((P/"RESULTADO.json").read_text(encoding="utf-8")); out={}
for tam in (6,20,36,60):
    nome=f"grupo_{tam}"; cob=r["baseline"][str(tam)]["teste"]
    ps=[.1]*10 if tam==60 else [(6-x)/60 for x in cob]
    ac=r["resumo"][nome]["melhor"]["teste"]
    out[nome]={"acertos_melhor":ac,"esperado_aleatorio":sum(ps),"p_cauda_sem_corrigir_milhao":poisson_binomial_tail(ps,ac),
               "top10_soma_acertos":r["resumo"][nome]["top10_teste"],"observacao":"p descritivo; seleção entre 1 milhão exige correção e não permite promoção"}
(P/"AUDITORIA.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(out,ensure_ascii=False))
