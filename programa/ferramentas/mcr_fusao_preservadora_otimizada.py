#!/usr/bin/env python3
"""Escolhe quantas trocas 20×36 são seguras, preservando diversidade."""
from __future__ import annotations
import importlib.util,json
from pathlib import Path

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); SRC=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/PIRAMIDE_COBERTURA_MULTIVERSOES/HISTORICO_CONCURSO_A_CONCURSO.json"; OUT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/FUSAO_PRESERVADORA"
s=importlib.util.spec_from_file_location("fc",MCR/"_COMUM/_NUCLEO_MCR/fusao_cobertura_20_36.py"); core=importlib.util.module_from_spec(s); s.loader.exec_module(core)

def main():
    OUT.mkdir(parents=True,exist_ok=True); H=json.loads(SRC.read_text(encoding="utf-8")); configs=[(q,m) for q in range(7) for m in (0,1,2,3,4,6,8)]; scores={}
    def grupos(row):
        gs=row["grupos"]; return ({k[3:]:set(v["numeros"]) for k,v in gs.items() if k.startswith("20_") and "seletor" not in k},{k[3:]:set(v["numeros"]) for k,v in gs.items() if k.startswith("36_") and "seletor" not in k})
    train=[r for r in H if 2285<=r["concurso"]<=3084]
    for tam in (20,36):
        basekey=f"{tam}_diversidade"; cand=[]
        for q,margin in configs:
            hs=[]
            for r in train:
                g20,g36=grupos(r); base=r["grupos"][basekey]["numeros"]; fused=core.fundir_preservando(base,g20,g36,q,margin); hs.append(len(set(r["resultado"])&set(fused)))
            blocks=[hs[i:i+100] for i in range(0,len(hs),100)]; closes=sum(x==6 for x in hs); means=[sum(b)/len(b) for b in blocks]
            # objetivo explícito 6/6, depois 5+, média e estabilidade
            quality=20*closes+3*sum(x>=5 for x in hs)+sum(hs)-20*(max(means)-min(means))
            cand.append((quality,closes,sum(x>=5 for x in hs),sum(hs)/len(hs),q,margin))
        scores[tam]=max(cand)
    results={"selecao":{},"holdout":{},"proximo_3095":{}}
    for tam in (20,36):
        _,cl,c5,mean,q,margin=scores[tam]; results["selecao"][str(tam)]={"trocas":q,"margem":margin,"validacao_fecha6":cl,"validacao_5mais":c5,"validacao_media":mean}
        rows=[]
        for r in [x for x in H if 3085<=x["concurso"]<=3094]:
            g20,g36=grupos(r); fused=core.fundir_preservando(r["grupos"][f"{tam}_diversidade"]["numeros"],g20,g36,q,margin); h=len(set(r["resultado"])&set(fused)); rows.append({"concurso":r["concurso"],"hits":h,"fechou":h==6,"numeros":sorted(fused)})
        results["holdout"][str(tam)]={"media":sum(x["hits"] for x in rows)/len(rows),"fecha6":sum(x["fechou"] for x in rows),"cinco_mais":sum(x["hits"]>=5 for x in rows),"linhas":rows}
    # Alvo 3095 parte das versões congeladas no resultado causal.
    base=json.loads((MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/PIRAMIDE_COBERTURA_MULTIVERSOES/RESULTADO.json").read_text(encoding="utf-8"))["proximo"]["grupos"]
    g20={k[3:]:set(v) for k,v in base.items() if k.startswith("20_")}; g36={k[3:]:set(v) for k,v in base.items() if k.startswith("36_")}
    for tam in (20,36):
        q=results["selecao"][str(tam)]["trocas"]; margin=results["selecao"][str(tam)]["margem"]; results["proximo_3095"][str(tam)]=sorted(core.fundir_preservando(base[f"{tam}_diversidade"],g20,g36,q,margin))
    (OUT/"RESULTADO.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(results,ensure_ascii=False))
if __name__=="__main__": main()
