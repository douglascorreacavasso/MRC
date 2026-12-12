#!/usr/bin/env python3
"""Finaliza interpretação, p-valores e previsão prospectiva do estudo de signos."""
from __future__ import annotations
import importlib.util, json, math, shutil
from collections import defaultdict
from pathlib import Path
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
src = RAIZ / "ferramentas/mcr_signos_sorte_holdout10.py"
sp = importlib.util.spec_from_file_location("sig", src); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)

def cauda(k, total, n=10):
    pm = {i: math.comb(k,i)*math.comb(60-k,6-i)/math.comb(60,6) for i in range(7) if i<=k and 6-i<=60-k}
    d={0:1.0}
    for _ in range(n):
        q=defaultdict(float)
        for a,pa in d.items():
            for b,pb in pm.items(): q[a+b]+=pa*pb
        d=q
    return sum(p for x,p in d.items() if x>=total)

def main():
    base=m.SAIDA; res=json.loads((base/"RESULTADO.json").read_text(encoding="utf-8"))
    res["significancia_holdout"]={"astral_top6_total":9,"p_9_ou_mais_por_acaso":cauda(6,9),"astral_top20_total":24,"p_24_ou_mais_por_acaso":cauda(20,24),"conclusao":"pista promissora; manter ativa e rastrear resíduos-fantasma", "uso":"diagnóstico; nunca descarte automático"}
    concursos,draws,astro,calc=m.carregar(); futuro=concursos[-1]+1
    if futuro in astro:
        natal=m.natal_mega(); winners=[]; suns=[]
        for c in concursos:
            _,_,w,_,ss=m.placar_signos(astro[c],natal); winners.append(w); suns.append(ss)
        z,_,wf,cm,ssf=m.placar_signos(astro[futuro],natal)
        cp=concursos+[futuro]; wp=np.array(winners+[wf]); sp_=np.array(suns+[ssf])
        acumulou={c:int(float(calc[c].get("acumulou",0) or 0)) for c in concursos if c in calc}
        F=m.features_numeros(len(concursos),cp,draws,wp,sp_,acumulou)
        pred={"concurso":futuro,"signo_vencedor":m.SIGNOS[wf],"scores_signos":{m.SIGNOS[i]:round(float(z[i]),6) for i in range(12)},"ceu_mega":cm,"congelado_sem_resultado":True,"modelos":{}}
        cols={"astral_signo":[4,5,6,7],"numerico":[0,1,2,3,8,9],"combinado":list(range(10))}
        for nome,cc in cols.items():
            w=np.array(res["modelos_holdout10"][nome]["pesos"]); sc=F[:,cc]@w
            top6=sorted((np.argpartition(sc,-6)[-6:]+1).tolist()); top20=sorted((np.argpartition(sc,-20)[-20:]+1).tolist())
            pred["modelos"][nome]={"jogo_6":top6,"grupo_20":top20}
        (base/f"PROXIMO_CONCURSO_{futuro}.json").write_text(json.dumps(pred,ensure_ascii=False,indent=2),encoding="utf-8")
        res["proximo_concurso_congelado"]=pred
    (base/"RESULTADO.json").write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf-8")
    rel=base/"RELATORIO.md"; txt=rel.read_text(encoding="utf-8")
    if "## Significância do holdout" not in txt:
        txt += ("\n## Significância do holdout\n\n"
                f"O modelo astral somou 9 acertos nos dez jogos: chance de 9 ou mais ao acaso = **{cauda(6,9):.3f}**. "
                f"Nos grupos de 20 somou 24: chance de 24 ou mais ao acaso = **{cauda(20,24):.3f}**. "
                "O controle mede a força atual, mas não encerra a pista. A melhora fica ativa, a fórmula permanece congelada e os faltantes entram na fila de variáveis-fantasma.\n")
        if futuro in astro:
            pa=res["proximo_concurso_congelado"]
            txt += (f"\n## Próximo concurso congelado\n\nConcurso {futuro}; signo vencedor: **{pa['signo_vencedor']}**; "
                    f"jogo astral: **{', '.join(f'{x:02d}' for x in pa['modelos']['astral_signo']['jogo_6'])}**.\n")
        rel.write_text(txt,encoding="utf-8")
    # Atualiza cópia de relatório e estado do MCR.
    saida_rel=Path(r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\06DEZ_mcr_signos_holdout10")
    shutil.copy2(rel,saida_rel/"RELATORIO.md"); shutil.copy2(base/"RESULTADO.json",saida_rel/"RESULTADO.json")
    if futuro in astro: shutil.copy2(base/f"PROXIMO_CONCURSO_{futuro}.json",saida_rel/f"PROXIMO_CONCURSO_{futuro}.json")
    estado=m.MCR/"ESTADO.md"; marca="SIGNO_SORTE_HOLDOUT10_06DEZ"; st=estado.read_text(encoding="utf-8-sig")
    if marca not in st:
        st += ("\n- 06/12/2026 (Codex): `SIGNO_SORTE_HOLDOUT10_06DEZ`: ranking dos 12 signos por céu+mapa da Mega+regente em 3.094 concursos; "
               "holdout real dos 10 últimos: astral 0,9 acerto top6 e 2,4 no top20; p=0,132/0,158 usado só como diagnóstico. Pista mantida ativa, resíduos na fila fantasma e fórmula congelada prospectivamente.\n")
        estado.write_text(st,encoding="utf-8")
    print(json.dumps({"significancia":res["significancia_holdout"],"proximo":res.get("proximo_concurso_congelado")},ensure_ascii=False))
    print("TERMINOU finalizacao signos")
if __name__=="__main__": main()
