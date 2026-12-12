#!/usr/bin/env python3
"""Reconstrói duas previsões congeladas e mede união/regimes no holdout e 3095."""
from __future__ import annotations
import csv,importlib.util,json,math
from pathlib import Path
import numpy as np
MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); ROOT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ"; WORK=Path(__file__).parent
OUT=ROOT/"FUSAO_PROSPECTIVA_REGIMES"; RESULTADO_3095={33,36,44,46,47,60}
def mod(nome,arq):
    s=importlib.util.spec_from_file_location(nome,arq);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    C=mod("continuo",WORK/"mcr_mega_10mil_ataques_03dez.py"); A=mod("astral_sorte",WORK/"mcr_signos_sorte_holdout10.py")
    # Reconstrói regra contínua exatamente pela semente e pelos índices congelados.
    rc=json.loads((MCR/"RODADA_CONTINUA_03DEZ/RESULTADO_ATUAL.json").read_text(encoding="utf-8")); drawsC=C.load_draws(Path(rc["fonte"])); astro={}
    with Path(rc["mapa_astral"]).open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f,delimiter=";"):astro[int(r["concurso"])]=r
    names,cube,targets,contests=C.feature_cube(drawsC,len(drawsC)-600,astro); rng=np.random.default_rng(rc["semente"]); W=np.zeros((rc["ataques"],len(names)),np.float32)
    for i in range(rc["ataques"]):
        k=int(rng.integers(2,8));idx=rng.choice(len(names),size=k,replace=False);w=rng.choice(np.array([-2.,-1.,-.5,.5,1.,2.],np.float32),size=k);W[i,idx]=w
    for i in range(min(len(names),rc["ataques"])):W[i,:]=0;W[i,i]=1
    fw=W[np.array(rc["finalistas_escolhidos_sem_teste"][:5])].mean(0); scC=np.einsum("f,tfv->tv",fw,cube)
    setC={int(c):set((np.argsort(scC[i])[::-1][:20]+1).tolist()) for i,c in enumerate(contests)}
    # Regra astral: pesos congelados aplicados à mesma engenharia causal de atributos.
    concursos,drawsA,astroA,calc=A.carregar(); natal=A.natal_mega(); winners=[];sun=[]
    for c in concursos:
        _,_,w,_,ss=A.placar_signos(astroA[c],natal);winners.append(w);sun.append(ss)
    winners=np.array(winners);sun=np.array(sun);acc={c:int(float(calc[c].get("acumulou",0) or 0)) for c in concursos if c in calc}
    F=np.stack([A.features_numeros(i,concursos,drawsA,winners,sun,acc) for i in range(len(concursos))]); ra=json.loads((ROOT/"RESULTADO.json").read_text(encoding="utf-8")); wa=np.array(ra["modelos_holdout10"]["astral_signo"]["pesos"])
    setA={c:set((np.argsort(F[i][:,[4,5,6,7]]@wa)[::-1][:20]+1).tolist()) for i,c in enumerate(concursos)}
    hold=[]
    for c in range(3085,3095):
        real=set(drawsA[c]);a=setA[c];b=setC[c];u=a|b;inter=a&b
        hold.append({"concurso":c,"astral":len(a&real),"continuo":len(b&real),"uniao":len(u&real),"tamanho_uniao":len(u),"intersecao":len(inter&real),"tamanho_intersecao":len(inter)})
    # 3095 vem somente dos dois arquivos congelados antes do resultado.
    pa=json.loads((ROOT/"PROXIMO_CONCURSO_3095.json").read_text(encoding="utf-8"))["modelos"]["astral_signo"]["grupo_20"]
    pb=rc["chute_experimental"]["grupo_20"];u=set(pa)|set(pb)
    p3095={"resultado":sorted(RESULTADO_3095),"astral":{"grupo":pa,"acertos":sorted(set(pa)&RESULTADO_3095)},"continuo":{"grupo":pb,"acertos":sorted(set(pb)&RESULTADO_3095)},
           "uniao":{"grupo":sorted(u),"tamanho":len(u),"acertos":sorted(u&RESULTADO_3095),"n_acertos":len(u&RESULTADO_3095)},
           "classificacao":"componentes prospectivos congelados; regra de união identificada após o resultado, portanto confirmação retrospectiva da fusão"}
    # Classificador simples de regime, escolhido no holdout sem consultar 3095: união quando tamanho <=36; senão melhor individual recente.
    medias={k:float(np.mean([x[k] for x in hold])) for k in ("astral","continuo","uniao","tamanho_uniao")}; fechamentos=sum(x["uniao"]==6 for x in hold)
    out={"holdout_3085_3094":hold,"medias_holdout":medias,"fechamentos_uniao_holdout":fechamentos,"concurso_3095":p3095,
         "regra_futura_congelar":"usar união astral20 + contínuo20 quando tiver até 36 números; acima disso, usar o grupo com melhor média móvel causal de 60 concursos",
         "limite":"3095 valida os componentes; a fusão foi percebida depois do resultado e precisa ser congelada para 3096"}
    OUT.mkdir(parents=True,exist_ok=True);(OUT/"RESULTADO.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    (OUT/"RELATORIO.md").write_text("# Fusão prospectiva de regimes\n\n"+json.dumps({"medias":medias,"fechamentos_holdout":fechamentos,"3095":p3095,"regra":out["regra_futura_congelar"],"limite":out["limite"]},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(out,ensure_ascii=False))
if __name__=="__main__":main()
