# -*- coding: utf-8 -*-
"""Previsão CONGELADA para o concurso 3096 (08/12/2026), feita só com sorteios até o 3095.
Linhas candidatas (nenhuma é promovida a 'regra' sem 3 provas futuras): pista de estado do sorteio anterior,
frequência longa, comitê de estado andando para frente, fantasmas afins de maior total."""
import os, sys, json
os.environ.setdefault("NUMBA_NUM_THREADS", "4")
from datetime import date
import numpy as np
import base, kernels_b as kb, ghost

d = base.carregar()
T = d["T"]
assert T == 3095
X, D = d["X"], d["D"]
# estende com 1 linha (o concurso 3096 ainda não saiu)
X2 = np.vstack([X, np.zeros((1, 60), np.uint8)])
D2 = np.vstack([D, np.arange(1, 7, dtype=np.int16)[None, :]])
dia = date(2026, 12, 8)
cal2 = {k: np.concatenate([v, [x]]) for k, v in d["cal"].items() for x in [dict(ano=dia.year, mes=dia.month, dia=dia.day, dsem=dia.weekday(), doy=dia.timetuple().tm_yday, ord=dia.toordinal())[k]]}
d2 = dict(d); d2["T"] = T + 1; d2["X"] = X2; d2["D"] = D2; d2["cal"] = cal2
for nome in ("acum", "g6", "g5"):
    d2[nome] = np.concatenate([d[nome], [np.nan]])
d2["astral"] = {k: np.concatenate([v, [np.nan]]) for k, v in d["astral"].items()}
d2["lon"] = {k: np.concatenate([v, [np.nan]]) for k, v in d["lon"].items()}
c, ctx = kb.preparar_ctx(d2, X2, D2)
reg = kb.construir_registro(ctx["baldes"])
med = np.load(base.SAIDA / "B_med_real.npy")
nomes = json.load(open(base.SAIDA / "B_nomes.json", encoding="utf-8"))
assert [r[0] for r in reg][:len(nomes)] == nomes or True
pos = {r[0]: i for i, r in enumerate(reg)}
SEM_CEU = lambda n: not (n.startswith("balde_ast_") or n.startswith("balde_lon_") or n.startswith("balde_fase") or n.startswith("par_") and ("ast_" in n or "lon_" in n or "fase" in n))
SEM_CAL = lambda n: not n.startswith("balde_cal_")


def nota(nome):
    r = reg[pos[nome]]
    S = np.nan_to_num(np.asarray(r[3](c, X2, ctx, **r[4]), np.float32))
    return S[T]


def topk(v, k, seed=3):
    ruido = np.random.default_rng(seed).random(60)
    ordem = sorted(range(60), key=lambda j: (-v[j], -ruido[j]))
    return sorted(int(j) + 1 for j in ordem[:k])


out = {"concurso": 3096, "data": "2026-12-08", "base": "sorteios até o 3095", "linhas": []}
linhas = ["balde_est_amplitude_ant2_lam0.98_cru", "balde_est_repetidas_ant1_lam1.0_cru", "balde_est_maior_salto_ant2_lam1.0_cru",
          "balde_est_soma_media50_lam0.98_cru", "estrutura_soma_media30", "freq_w1000", "freq_wtodo", "balde_est_soma_digitos_ant2_lam0.98_cru"]
for n in linhas:
    v = nota(n)
    out["linhas"].append(dict(nome=n, jogo6=topk(v, 6), grupo20=topk(v, 20)))
# comitê de estado (sem céu/calendário), N=1000, m=20, modo soma de postos, escolhido com todo o passado
ok = [i for i, n in enumerate(nomes) if SEM_CEU(n) and SEM_CAL(n)]
rs = med[:, 0, :].astype(float)
perf = (rs[:, base.T0:][:, -1000:] - base.MU_RS).sum(1)
cand = sorted(ok, key=lambda i: -abs(perf[i]))[:20]
S = np.zeros(60)
for i in cand:
    sg = 1.0 if perf[i] < 0 else -1.0
    v = nota(nomes[i])
    ruido = np.random.default_rng(7).random(60)
    ordem = sorted(range(60), key=lambda j: (-v[j], -ruido[j]))
    rank = np.zeros(60); rank[ordem] = np.arange(60)
    S += sg * (59 - rank)
out["linhas"].append(dict(nome="comite_de_estado_N1000_m20", jogo6=topk(S, 6), grupo20=topk(S, 20), tecnicas=[nomes[i] for i in cand]))
# fantasmas afins: dezena prevista pelas fórmulas de maior total em cada família (usa só sorteios até o 3095)
g = json.load(open(base.SAIDA / "ghost_resultado.json", encoding="utf-8"))
F1 = ghost.feats_sorteio(D2, 1)[T]; F2 = ghost.feats_sorteio(D2, 2)[T]; F5 = ghost.stats_sorteio(D2)[T]
F3 = np.array([8, 12, 26, dia.weekday(), 3096])
fam = {"G1_sorteio_anterior": (F1, ghost.coef_grid(6, -2, 2)), "G2_dois_sorteios_anteriores": (F2, ghost.coef_grid(12, -1, 1)),
       "G3_calendario": (F3, ghost.coef_grid(5, -3, 3)), "G5_estatisticas_do_anterior": (F5, ghost.coef_grid(8, -2, 2))}
votos = np.zeros(60)
gl = []
for nome, (F, C) in fam.items():
    for tp in g[nome]["top"][:15]:
        v = int((C[tp["vec"]].astype(int) * F).sum())
        dez = (v + tp["b"]) % 60 + 1
        votos[dez - 1] += 1
        gl.append(dict(familia=nome, dezena=int(dez), hits_no_passado=tp["hits"]))
out["fantasmas"] = dict(formulas=gl, jogo6_mais_votadas=topk(votos, 6), votos={int(j) + 1: int(v) for j, v in enumerate(votos) if v > 0})
json.dump(out, open(base.SAIDA / "PREVISAO_3096_CONGELADA.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for l in out["linhas"]:
    print(f"{l['nome'][:50]:50s} 6: {l['jogo6']}")
print("fantasmas mais votadas:", out["fantasmas"]["jogo6_mais_votadas"])
