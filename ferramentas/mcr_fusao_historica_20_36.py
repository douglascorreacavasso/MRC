#!/usr/bin/env python3
"""Cruza historicamente as famílias causais de 20 e 36 e cria seletores prévios."""
from __future__ import annotations
import importlib.util, json, math
from collections import defaultdict, deque
from pathlib import Path

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos")
SRC=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/PIRAMIDE_COBERTURA_MULTIVERSOES/HISTORICO_CONCURSO_A_CONCURSO.json"
OUT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/FUSAO_HISTORICA_20_36"
CORE=MCR/"_COMUM/_NUCLEO_MCR/fusao_cobertura_20_36.py"
s=importlib.util.spec_from_file_location("fusao_core",CORE); core=importlib.util.module_from_spec(s); s.loader.exec_module(core)

def main():
    OUT.mkdir(parents=True,exist_ok=True); hist=json.loads(SRC.read_text(encoding="utf-8")); perf=defaultdict(lambda:[0,0.,0]); recent=defaultdict(lambda:deque(maxlen=120)); out=[]
    for row in hist:
        truth=set(row["resultado"]); grupos=row["grupos"]
        g20={k[3:]:v["numeros"] for k,v in grupos.items() if k.startswith("20_") and "seletor" not in k}
        g36={k[3:]:v["numeros"] for k,v in grupos.items() if k.startswith("36_") and "seletor" not in k}
        fused=core.todas_fusoes(g20,g36); rr={}
        for (tam,met),grp in fused.items():
            h=len(set(grp)&truth); rr[f"{tam}_{met}"]={"hits":h,"fechou":h==6,"numeros":sorted(grp)}
        # seletor global e seletor recente por tamanho: decisão ocorre antes da atualização atual.
        for tam in (20,36):
            mg=max(core.METODOS,key=lambda x:(perf[(tam,x)][1]/max(perf[(tam,x)][0],1))+5*(perf[(tam,x)][2]+1)/(perf[(tam,x)][0]+30))
            mr=max(core.METODOS,key=lambda x:(sum(a for a,b in recent[(tam,x)])/max(len(recent[(tam,x)]),1))+5*(sum(b for a,b in recent[(tam,x)])+1)/(len(recent[(tam,x)])+30))
            for nome,met in (("seletor_global",mg),("seletor_recente",mr)):
                base=rr[f"{tam}_{met}"]; rr[f"{tam}_{nome}"]={**base,"metodo_escolhido":met}
        out.append({"concurso":row["concurso"],"resultado":row["resultado"],"fusoes":rr})
        for (tam,met),grp in fused.items():
            h=len(set(grp)&truth); perf[(tam,met)][0]+=1; perf[(tam,met)][1]+=h; perf[(tam,met)][2]+=h==6; recent[(tam,met)].append((h,h==6))
    def resumo(a,b=None):
        rows=[r for r in out if r["concurso"]>=a and (b is None or r["concurso"]<=b)]; ans={}
        for k in rows[0]["fusoes"]:
            hs=[r["fusoes"][k]["hits"] for r in rows]; ans[k]={"n":len(hs),"media":sum(hs)/len(hs),"fecha6":sum(x==6 for x in hs),"cinco_mais":sum(x>=5 for x in hs),"max":max(hs)}
        return ans
    total=resumo(11); hold=resumo(3085,3094)
    # Grupo pendente 3095 fundido a partir das saídas causais já congeladas.
    base=json.loads((MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/PIRAMIDE_COBERTURA_MULTIVERSOES/RESULTADO.json").read_text(encoding="utf-8"))["proximo"]["grupos"]
    g20={k[3:]:v for k,v in base.items() if k.startswith("20_")}; g36={k[3:]:v for k,v in base.items() if k.startswith("36_")}; prox={f"{t}_{met}":sorted(v) for (t,met),v in core.todas_fusoes(g20,g36).items()}
    res={"metodos":list(core.METODOS),"historico":total,"holdout":hold,"proximo_3095":{"resultado_pendente":True,"grupos":prox},"nota":"todas as fusões usam somente grupos já calculados antes do resultado"}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8"); (OUT/"CONCURSO_A_CONCURSO.json").write_text(json.dumps(out,ensure_ascii=False),encoding="utf-8")
    md=["# Fusão histórica 20 × 36","","| versão | média holdout | 5+ | 6/6 |","|---|---:|---:|---:|"]
    for k,v in sorted(hold.items(),key=lambda x:(x[1]["fecha6"],x[1]["media"]),reverse=True): md.append(f"| {k} | {v['media']:.3f} | {v['cinco_mais']} | {v['fecha6']} |")
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"melhores_historico":sorted(total.items(),key=lambda x:(x[1]["fecha6"],x[1]["media"]),reverse=True)[:8],"melhores_holdout":sorted(hold.items(),key=lambda x:(x[1]["fecha6"],x[1]["media"]),reverse=True)[:8]},ensure_ascii=False))
if __name__=="__main__": main()
