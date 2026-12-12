#!/usr/bin/env python3
"""Congela a primeira prova prospectiva da fusão/classificador de regime."""
import json,math
from datetime import datetime
from pathlib import Path
MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); ROOT=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ"; OUT=ROOT/"FUSAO_PROSPECTIVA_REGIMES"
a=json.loads((ROOT/"PROXIMO_CONCURSO_3096.json").read_text(encoding="utf-8")); c=json.loads((MCR/"RODADA_CONTINUA_03DEZ/RESULTADO_ATUAL.json").read_text(encoding="utf-8"))
ga=a["modelos"]["astral_signo"]["grupo_20"];gc=c["chute_experimental"]["grupo_20"];u=sorted(set(ga)|set(gc));inter=sorted(set(ga)&set(gc))
ja=a["modelos"]["astral_signo"]["jogo_6"];jc=c["chute_experimental"]["6_numeros"]
p=lambda k:math.comb(k,6)/math.comb(60,6)
out={"concurso":3096,"data":"2026-12-08","congelado_em":datetime.now().astimezone().isoformat(),"resultado_conhecido":False,
     "classificador":{"regime":"astral + contínuo complementares","decisao_grupo":"união porque tem <=36","decisao_jogo6":"astral porque holdout causal mais recente: 0,8 top6 e 2,5 top20 contra 0,6 e 1,92 do contínuo"},
     "oficial_experimental":{"jogo_6":ja,"grupo_20":ga,"grupo_fusao":u,"tamanho_fusao":len(u)},
     "componentes":{"astral20":ga,"continuo20":gc,"intersecao":inter,"astral6":ja,"continuo6":jc,"uniao_dos_jogos6":sorted(set(ja)|set(jc))},
     "chance_teorica_conjunto_fixo":{"grupo20_conter6":p(20),"grupo_fusao_conter6":p(len(u)),"jogo6":p(6)},
     "protocolo":"não alterar após congelamento; conferir quando o resultado oficial 3096 for baixado"}
OUT.mkdir(parents=True,exist_ok=True);(OUT/"PREVISAO_3096_CONGELADA.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(out,ensure_ascii=False))
