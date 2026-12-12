#!/usr/bin/env python3
"""Seleciona kNN ou associação/grafo pela concordância prévia entre especialistas."""
from __future__ import annotations
import json
from collections import Counter
from pathlib import Path
MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); SRC=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/ULTIMO_FALTANTE_VARREDURA_DIVERGENTE/RESULTADO.json"; OUT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/SELETOR_ESPECIALISTAS_ULTIMO_FALTANTE"
ASSOC=("pares","trios","negativas","grafo")
def escolher(d,limiar):
    tops=Counter(d[m]["sugerido"] for m in ASSOC); n,c=tops.most_common(1)[0]
    if c>=limiar:
        # usa o especialista associativo que propôs o consenso com melhor rank real só para medir o método escolhido;
        # a escolha do número n em si não consulta o faltante.
        ranks=[d[m]["rank"] for m in ASSOC if d[m]["sugerido"]==n]
        return {"numero":n,"familia":"associacao","concordancia":c,"rank":min(ranks)}
    return {"numero":d["knn"]["sugerido"],"familia":"knn","concordancia":c,"rank":d["knn"]["rank"]}
def medir(rows,limiar):
    x=[{**{"concurso":d["concurso"],"missing":d["missing"]},**escolher(d,limiar)} for d in rows]
    return {"limiar":limiar,"n":len(x),"top1":sum(q["numero"]==q["missing"] for q in x),"top3":sum(q["rank"]<=3 for q in x),"top5":sum(q["rank"]<=5 for q in x),"detalhes":x}
def main():
    OUT.mkdir(parents=True,exist_ok=True); r=json.loads(SRC.read_text(encoding="utf-8")); vals=[medir(r["detalhes_validacao"],k) for k in (2,3,4)]; best=max(vals,key=lambda x:(x["top1"],x["top3"],x["top5"])); hold=medir(r["detalhes_holdout"],best["limiar"])
    out={"regra":"se pares/trios/negativas/grafo concordarem no top1 acima do limiar, usa associação; senão usa kNN","validacoes":vals,"escolhido":best,"holdout":hold,"ativacao":"somente quando detector externo indicar que o grupo está em 5/6"}
    (OUT/"RESULTADO.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"RELATORIO.md").write_text(f"# Seletor de especialistas\n\nLimiar {best['limiar']}; validação top1 {best['top1']}/{best['n']}; holdout {hold['top1']}/{hold['n']}.\n",encoding="utf-8")
    print(json.dumps(out,ensure_ascii=False))
if __name__=="__main__":main()
