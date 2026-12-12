#!/usr/bin/env python3
"""Cruza todas as colunas da tabela mestra com cobertura futura (lag 1)."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
import numpy as np

MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); MASTER=MCR/"VARREDURA_COMPLETA_01DEZ/tabela_mestra.csv"; HIST=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/PIRAMIDE_COBERTURA_MULTIVERSOES/HISTORICO_CONCURSO_A_CONCURSO.json"; OUT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/REVISAO_PROFUNDA_TODAS_TABELAS"
def corr(a,b):
    ok=np.isfinite(a)&np.isfinite(b)
    if ok.sum()<80 or np.std(a[ok])<1e-12:return 0.
    return float(np.corrcoef(a[ok],b[ok])[0,1])
def main():
    OUT.mkdir(parents=True,exist_ok=True); H=json.loads(HIST.read_text(encoding="utf-8")); event={int(r["concurso"]):r["grupos"]["36_diversidade"]["hits"] for r in H}
    with open(MASTER,encoding="utf-8-sig",errors="ignore",newline="") as f:
        rd=csv.DictReader(f); names=[x for x in rd.fieldnames if x!="concurso"]; rows={}
        for r in rd:
            try:c=int(float(r["concurso"]))
            except:continue
            vals=[]
            for n in names:
                try:vals.append(float(str(r[n]).replace(",",".")))
                except:vals.append(float("nan"))
            rows[c]=vals
    cs=np.array(sorted(c for c in event if c-1 in rows)); X=np.array([rows[c-1] for c in cs],float); y=np.array([event[c] for c in cs],float); tr=cs<=2284; va=(cs>=2285)&(cs<=3084); ho=(cs>=3085)&(cs<=3094)
    single=[]
    for j,n in enumerate(names):
        if np.isfinite(X[tr,j]).sum()<500:continue
        rt,rv,rh=corr(X[tr,j],y[tr]),corr(X[va,j],y[va]),corr(X[ho,j],y[ho]); stable=(rt*rv>0); nh=int(np.isfinite(X[ho,j]).sum())
        single.append({"coluna":n,"r_treino":rt,"r_validacao":rv,"r_holdout":rh if nh>=5 else None,"n_holdout":nh,"estavel":stable,"score":min(abs(rt),abs(rv)) if stable else 0})
    single.sort(key=lambda z:-z["score"]); top=single[:40]; idx=[names.index(x["coluna"]) for x in top[:25]]; pairs=[]
    for ai,a in enumerate(idx):
        for b in idx[ai+1:]:
            for op,arr in (("soma",X[:,a]+X[:,b]),("diferenca",X[:,a]-X[:,b]),("produto_z",np.nan_to_num((X[:,a]-np.nanmean(X[tr,a]))/(np.nanstd(X[tr,a])+1e-9))*np.nan_to_num((X[:,b]-np.nanmean(X[tr,b]))/(np.nanstd(X[tr,b])+1e-9)))):
                rt,rv,rh=corr(arr[tr],y[tr]),corr(arr[va],y[va]),corr(arr[ho],y[ho]); stable=rt*rv>0
                pairs.append({"a":names[a],"b":names[b],"operacao":op,"r_treino":rt,"r_validacao":rv,"r_holdout":rh,"estavel":stable,"score":min(abs(rt),abs(rv)) if stable else 0})
    pairs.sort(key=lambda z:-z["score"])
    res={"linhas_alinhadas":len(cs),"colunas_lidas":len(names),"colunas_validas":len(single),"regra":"valor do concurso t-1 contra cobertura diversidade36 em t","top_colunas":top,"top_cruzamentos":pairs[:60],"holdout_n":int(ho.sum())}
    (OUT/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    md=["# Revisão profunda — todas as tabelas × cobertura futura","",f"{len(names)} colunas lidas; {len(single)} válidas; {len(cs)} concursos alinhados. Sempre t−1 → cobertura em t.","","## Colunas estáveis",""]
    for x in top[:20]:
        hv="indisponível" if x["r_holdout"] is None else f"{x['r_holdout']:.3f}"
        md.append(f"- {x['coluna']}: r treino {x['r_treino']:.3f}; validação {x['r_validacao']:.3f}; holdout {hv} (n={x['n_holdout']}).")
    md += ["","## Cruzamentos novos",""]
    for x in pairs[:20]:md.append(f"- {x['operacao']}({x['a']}, {x['b']}): {x['r_treino']:.3f}/{x['r_validacao']:.3f}/{x['r_holdout']:.3f}.")
    (OUT/"RELATORIO.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    print(json.dumps({"colunas":len(names),"validas":len(single),"top":top[:5],"cruzamentos":pairs[:5]},ensure_ascii=False))
if __name__=="__main__":main()
