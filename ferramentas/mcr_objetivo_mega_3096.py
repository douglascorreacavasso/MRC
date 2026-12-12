#!/usr/bin/env python3
"""Materializa as saídas alinhadas ao OBJ e confere o resultado quando existir."""
import csv,hashlib,json
from pathlib import Path
MCR=Path(r"E:\PROJETOS\MCR - padro de dados massivos"); DIR=MCR/"SIGNO_SORTE_HOLDOUT10_06DEZ/FUSAO_PROSPECTIVA_REGIMES"
PRED=DIR/"PREVISAO_3096_CONGELADA.json"; SORTEIOS=MCR/"MEGA_REAL/entradas/real/sorteios.csv"
p=json.loads(PRED.read_text(encoding="utf-8")); o=p["oficial_experimental"]; comp=p["componentes"]
saida={"objetivo":"6/6 com prioridade 6 -> 20 -> até 36","concurso":3096,"hash_previsao":hashlib.sha256(PRED.read_bytes()).hexdigest().upper(),
       "jogo_6":o["jogo_6"],"nucleo_consenso":comp["intersecao"],"grupo_20_principal":o["grupo_20"],
       "cobertura_divergente_ate_36":o["grupo_fusao"],"tamanho_cobertura":o["tamanho_fusao"],"estado":"aguardando resultado"}
real=None
with SORTEIOS.open(encoding="utf-8-sig",newline="") as f:
    for r in csv.DictReader(f,delimiter=";"):
        if int(r["concurso"])==3096:real={int(r[f"d{i}"]) for i in range(1,7)};break
if real:
    saida["estado"]="conferido";saida["resultado"]=sorted(real);saida["placar"]={k:{"tamanho":len(v),"acertos":len(set(v)&real),"dezenas":sorted(set(v)&real),"fechou":real<=set(v)} for k,v in
        (("jogo_6",saida["jogo_6"]),("nucleo_consenso",saida["nucleo_consenso"]),("grupo_20_principal",saida["grupo_20_principal"]),("cobertura_divergente_ate_36",saida["cobertura_divergente_ate_36"]))}
(DIR/"OBJETIVO_3096.json").write_text(json.dumps(saida,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(saida,ensure_ascii=False))
