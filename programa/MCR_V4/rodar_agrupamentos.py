# -*- coding: utf-8 -*-
"""Roda a família AGRUPAMENTOS na Mega real, em N Megas simuladas (acaso) e com grupos PLANTADOS (controle positivo/poder).
Programa fora do Nerael (Claude, 22/11/2026). Uso: python rodar_agrupamentos.py --saida <pasta> [--sims 200] [--plantadas 30]"""
import argparse, json, os, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "2"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import familia_equacao_fantasma as EQ
import familia_agrupamentos as AG
from rodar_equacao_fantasma import REAL, CAL


def resumo(r):
    return {"melhor_z_treino": max((f["z_treino"] for f in r["finalistas"]), default=0.0), "melhor_z_validacao": r["melhor_z_validacao"],
            "passou_validacao": r["passou_validacao"], "passou_cego": r["passou_cego"], "hipoteses": r["hipoteses_testadas"]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--saida", required=True); ap.add_argument("--sims", type=int, default=200)
    ap.add_argument("--plantadas", type=int, default=30); a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True); t0 = time.time()
    real_sor = EQ.ler_sorteios(REAL); cal = EQ.ler_calendario(CAL); n, c0 = len(real_sor), min(real_sor)
    cad_arq = os.path.join(a.saida, "hipoteses.jsonl")
    class Cad:
        def anotar(self, h):
            with open(cad_arq, "a", encoding="utf-8") as f: f.write(json.dumps(h, ensure_ascii=False) + "\n")
    real = AG.uma_rodada(real_sor, cal, Cad()); rr = resumo(real); print("REAL:", rr, flush=True)
    sims = [resumo(AG.uma_rodada(EQ.simular(n, c0, np.random.default_rng(31102026 + s)), cal)) for s in range(a.sims)]
    fr = lambda k, v: float(np.mean([x[k] >= v for x in sims]))
    acaso = {"simuladas": a.sims,
             "z_treino": {"real": rr["melhor_z_treino"], "sim_media": round(float(np.mean([x["melhor_z_treino"] for x in sims])), 2), "sim_max": round(float(np.max([x["melhor_z_treino"] for x in sims])), 2), "p_acaso": round(fr("melhor_z_treino", rr["melhor_z_treino"]), 3)},
             "z_validacao": {"real": rr["melhor_z_validacao"], "sim_media": round(float(np.mean([x["melhor_z_validacao"] for x in sims])), 2), "sim_max": round(float(np.max([x["melhor_z_validacao"] for x in sims])), 2), "p_acaso": round(fr("melhor_z_validacao", rr["melhor_z_validacao"]), 3)},
             "passou_validacao": {"real": rr["passou_validacao"], "sims_com_algum": int(sum(1 for x in sims if x["passou_validacao"] > 0))},
             "passou_cego": {"real": rr["passou_cego"], "sims_com_algum": int(sum(1 for x in sims if x["passou_cego"] > 0))}}
    print("ACASO:", json.dumps(acaso, ensure_ascii=False), flush=True)
    poder = []
    for grupo, forcas in (((7, 38), (0.05, 0.1, 0.2, 0.4, 0.8)), ((5, 19, 44), (0.2, 0.4, 0.8)), ((3, 22, 41, 58), (0.4, 0.8))):
        for forca in forcas:
            ach, cert, vp = 0, 0, 0
            for s in range(a.plantadas):
                rng = np.random.default_rng(888000 + 1000 * len(poder) + s)
                sor = AG.plantar_grupo(EQ.simular(n, c0, rng), grupo, (6, 2), forca, rng)
                r = AG.uma_rodada(sor, cal); pas = [f for f in r["finalistas"] if f.get("passou_cego")]
                vp += r["passou_validacao"] > 0; ach += len(pas) > 0
                cert += any(set(grupo) <= set(f["ident"]) and f["periodo"] == "fase 6:2" for f in pas)
            poder.append({"grupo_plantado": list(grupo), "periodo": "fase 6:2", "forca_no_periodo": forca, "sorteios_simulados": a.plantadas, "passou_validacao": vp, "achou_algo_no_cego": ach, "achou_o_grupo_certo": cert})
            print("PODER", poder[-1], flush=True)
    out = {"versao": "agrupamentos_v1_22nov", "concursos": n, "real": real, "acaso": acaso, "poder_plantadas": poder, "segundos_total": round(time.time() - t0, 1)}
    json.dump(out, open(os.path.join(a.saida, "agrupamentos_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("pronto em", out["segundos_total"], "s")

if __name__ == "__main__":
    main()
