# -*- coding: utf-8 -*-
"""Teste focado do ECO DO FALTANTE (Claude, 07/12/2026): o número que faltou nos últimos k casos 5/6 tende a faltar de novo?
Por grupo de 36 (9 grupos). Só o passado: a candidata é pontuada pelo nº de vezes que foi o faltante nos k casos anteriores (antes do concurso).
Acaso: faltante sorteado entre as 24 candidatas (mundos), refazendo tudo; p por grupo = melhor entre k=10,20,40,80,160 contra o melhor do acaso; p corrigido por 9 grupos (Bonferroni)."""
import json, math, sys
import numpy as np
sys.path.insert(0, r"E:\PROJETOS\MCR - padro de dados massivos\FALTANTE_DIVERGENTE_07DEZ")
import faltante_v2 as F
KS = [10, 20, 40, 80, 160]; START = 100
GR = ["36_diversidade", "36_consenso", "36_confiabilidade", "36_regime_astral", "36_recente", "36_comite", "36_seletor_global", "36_seletor_regime", "36_seletor_recente"]


def avaliar(cands, y):
    """cands: lista de arrays (24,), y: índice verdadeiro por caso. Devolve por k: (top1, top3, top5, posto médio, n)"""
    n = len(y); miss = [int(cands[i][y[i]]) for i in range(n)]; out = {}
    for k in KS:
        r = []
        for i in range(START, n):
            prev = miss[max(0, i - k):i]; cnt = {m: 0 for m in set(prev)}
            for m in prev: cnt[m] += 1
            s = np.array([cnt.get(int(x), 0) for x in cands[i]], float)
            o = np.lexsort((np.arange(len(s)), -s)); r.append(int(np.flatnonzero(o == y[i])[0]) + 1)
        r = np.array(r); N = len(r)
        out[k] = dict(n=N, top1=int((r == 1).sum()), top3=int((r <= 3).sum()), top5=int((r <= 5).sum()), posto=float(r.mean()),
                      z_posto=float((12.5 - r.mean()) / (math.sqrt((24 ** 2 - 1) / 12) / math.sqrt(N))), z_top1=float(((r == 1).sum() - N / 24) / math.sqrt(N / 24 * 23 / 24)))
    return out


def main(W=400):
    rng = np.random.default_rng(7); res = {}
    for g in GR:
        techs, cs = F.casos(g); cs.sort(key=lambda q: q["c"])
        cands = [q["cand"] for q in cs]; y = [q["y"] for q in cs]
        real = avaliar(cands, y); best = max(real.values(), key=lambda v: v["z_posto"])
        nul = []
        for w in range(W):
            yy = [int(rng.integers(24)) for _ in cs]; r = avaliar(cands, yy); nul.append(max(v["z_posto"] for v in r.values()))
        rv = max(v["z_posto"] for v in real.values()); p = (1 + sum(x >= rv for x in nul)) / (1 + W)
        res[g] = dict(casos=len(cs), real=real, melhor_z_posto=rv, p=p, p_9_grupos=min(1.0, p * 9), nulo_media=float(np.mean(nul)), nulo_p95=float(np.quantile(nul, .95)))
        print(g, len(cs), "melhor z_posto %.2f (k=%d) | acaso média %.2f p95 %.2f | p %.3f" % (rv, max(real, key=lambda k: real[k]['z_posto']), np.mean(nul), np.quantile(nul, .95), p), flush=True)
    json.dump(res, open(r"E:\PROJETOS\MCR - padro de dados massivos\FALTANTE_DIVERGENTE_07DEZ\ECO_TESTE.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 400)
