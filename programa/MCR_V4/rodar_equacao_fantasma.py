# -*- coding: utf-8 -*-
"""Roda a família EQUAÇÃO FANTASMA na Mega real, em N Megas simuladas (acaso) e com regras PLANTADAS (controle positivo/poder).
Programa fora do Nerael (Claude, 22/11/2026). Uso:
  python rodar_equacao_fantasma.py --saida <pasta> [--sims 300] [--plantadas 30]"""
import argparse
import json
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import familia_equacao_fantasma as F

REAL = r"E:\PROJETOS\MCR - padro de dados massivos\MEGA_REAL\entradas\real\sorteios.csv"
CAL = r"E:\PROJETOS\MCR - padro de dados massivos\GRUPO_CHUTES_22NOV\astral_mega_tabela.csv"


def resumo(r):
    return {"melhor_z_treino": max((f["z_treino"] for f in r["finalistas"]), default=0.0), "melhor_z_validacao": r["melhor_z_validacao"],
            "passou_validacao": r["passou_validacao"], "passou_cego": r["passou_cego"], "hipoteses": r["hipoteses_testadas"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--sims", type=int, default=300)
    ap.add_argument("--plantadas", type=int, default=30)
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    t0 = time.time()
    real_sor = F.ler_sorteios(REAL)
    cal = F.ler_calendario(CAL)
    n, c0 = len(real_sor), min(real_sor)
    cad_arq = os.path.join(a.saida, "hipoteses.jsonl")

    class Cad:
        def anotar(self, h):
            with open(cad_arq, "a", encoding="utf-8") as f:
                f.write(json.dumps(h, ensure_ascii=False) + "\n")

    # 1) REAL
    real = F.uma_rodada(real_sor, cal, Cad())
    rr = resumo(real)
    print("REAL:", rr, flush=True)
    # 2) ACASO: procedimento inteiro em Megas simuladas
    sims = []
    for s in range(a.sims):
        rng = np.random.default_rng(22112026 + s)
        r = F.uma_rodada(F.simular(n, c0, rng), cal)
        sims.append(resumo(r))
    def frac(chave, valor):
        return float(np.mean([x[chave] >= valor for x in sims]))
    acaso = {"simuladas": a.sims,
             "z_treino": {"real": rr["melhor_z_treino"], "sim_media": round(float(np.mean([x["melhor_z_treino"] for x in sims])), 2),
                          "sim_max": round(float(np.max([x["melhor_z_treino"] for x in sims])), 2), "p_acaso": round(frac("melhor_z_treino", rr["melhor_z_treino"]), 3)},
             "z_validacao": {"real": rr["melhor_z_validacao"], "sim_media": round(float(np.mean([x["melhor_z_validacao"] for x in sims])), 2),
                             "sim_max": round(float(np.max([x["melhor_z_validacao"] for x in sims])), 2), "p_acaso": round(frac("melhor_z_validacao", rr["melhor_z_validacao"]), 3)},
             "passou_validacao": {"real": rr["passou_validacao"], "sims_com_algum": int(sum(1 for x in sims if x["passou_validacao"] > 0))},
             "passou_cego": {"real": rr["passou_cego"], "sims_com_algum": int(sum(1 for x in sims if x["passou_cego"] > 0))}}
    print("ACASO:", json.dumps(acaso, ensure_ascii=False), flush=True)
    # 3) CONTROLE POSITIVO: regra plantada, várias forças
    poder = []
    configs = [(f, 0) for f in (0.05, 0.1, 0.2, 0.4, 0.8)] + [(f, e) for f in (0.2, 0.4, 0.8) for e in (1, 2)]
    for nome, regra in F.REGRAS_PLANTADAS.items():
        for forca, espalha in configs:
            ach_alguma, ach_certa, vp = 0, 0, 0
            for s in range(a.plantadas):
                rng = np.random.default_rng(777000 + 1000 * len(poder) + s)
                sor = F.plantar(F.simular(n, c0, rng), regra, forca, rng, espalha)
                r = F.uma_rodada(sor, cal)
                pas = [f for f in r["finalistas"] if f.get("passou_cego")]
                vp += r["passou_validacao"] > 0
                ach_alguma += len(pas) > 0
                ach_certa += any(regra["alvo"] in f["equacao"] and f["periodo"] == f"fase {regra['fase'][0]}:{regra['fase'][1]}" for f in pas)
            poder.append({"regra": nome, "forca_no_periodo": forca, "subvalores_espalhados": espalha, "sorteios_simulados": a.plantadas,
                          "passou_validacao": vp, "achou_algo_no_cego": ach_alguma, "achou_a_equacao_certa": ach_certa})
            print("PODER", poder[-1], flush=True)
    out = {"versao": "equacao_fantasma_v1_22nov", "concursos": n, "treino_validacao_cego": [int(n * 0.6), int(n * 0.8) - int(n * 0.6), n - int(n * 0.8)],
           "real": real, "acaso": acaso, "poder_plantadas": poder, "segundos_total": round(time.time() - t0, 1)}
    with open(os.path.join(a.saida, "equacao_fantasma_resultado.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("pronto em", out["segundos_total"], "s")


if __name__ == "__main__":
    main()
