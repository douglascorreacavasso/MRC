# -*- coding: utf-8 -*-
"""Fantasmas afins: dezena = (soma de coeficientes × variáveis conhecidas + b) mod M.
Busca EXAUSTIVA e exata (histograma por b), contra mundos ao acaso refazendo tudo.
G1 sorteio anterior (coef -2..2 × 6 posições)      G2 dois sorteios anteriores (coef -1..1 × 12)
G3 calendário e número do concurso (coef -3..3)    G4 pontos do céu (até 2 pontos, coef ±1/±2)
G5 estatísticas do sorteio anterior (coef -2..2 × 8)
"""
from __future__ import annotations
import itertools, json, math, sys, time
import numpy as np
from numba import njit, prange
import base

@njit(parallel=True, cache=True)
def contar(F, C, D, tlo, tmid, thi):
    nvec = C.shape[0]; nf = C.shape[1]
    c60 = np.zeros((nvec, 2, 60), np.uint16)
    c61 = np.zeros((nvec, 2, 61), np.uint16)
    for i in prange(nvec):
        for t in range(tlo, thi):
            v = 0
            for k in range(nf):
                v += C[i, k] * F[t, k]
            s = 0 if t < tmid else 1
            for q in range(6):
                x = D[t, q]
                b = (x - 1 - v) % 60
                c60[i, s, b] += 1
                b2 = (x - v) % 61
                c61[i, s, b2] += 1
    return c60, c61

def feats_sorteio(D, nprev):
    T = D.shape[0]
    F = np.zeros((T, 6 * nprev), np.int32)
    for p in range(1, nprev + 1):
        F[p:, 6 * (p - 1):6 * p] = D[:T - p]
    return F

def stats_sorteio(D):
    T = D.shape[0]
    d = D.astype(np.int32)
    s = np.zeros((T, 8), np.int32)
    primos = {2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59}
    s[:, 0] = d.sum(1); s[:, 1] = d[:, 5] - d[:, 0]; s[:, 2] = d[:, 0]; s[:, 3] = d[:, 5]
    s[:, 4] = (d % 2 == 0).sum(1); s[:, 5] = np.vectorize(lambda x: x in primos)(d).sum(1)
    s[:, 6] = (d // 10 + d % 10).sum(1); s[:, 7] = np.diff(d, axis=1).max(1)
    F = np.zeros_like(s); F[1:] = s[:-1]
    return F

def coef_grid(nf, lo, hi):
    vals = np.arange(lo, hi + 1, dtype=np.int8)
    idx = np.indices((len(vals),) * nf).reshape(nf, -1).T
    return vals[idx]

def coef_esparsa(nf, valores, max_nz):
    out = [np.zeros(nf, np.int8)]
    for k in range(1, max_nz + 1):
        for pos in itertools.combinations(range(nf), k):
            for cs in itertools.product(valores, repeat=k):
                c = np.zeros(nf, np.int8)
                for p_, v in zip(pos, cs): c[p_] = v
                out.append(c)
    return np.array(out)

def resumo(c60, c61, N):
    tot60 = c60.sum(1).astype(np.int32)   # nvec×60
    tot61 = c61.sum(1).astype(np.int32)
    return tot60, tot61

def rodar_familia(nome, F, C, D, tlo, thi, topk=15):
    t = time.time()
    tmid = tlo + (thi - tlo) // 2
    c60, c61 = contar(F.astype(np.int32), C.astype(np.int32), D.astype(np.int32), tlo, tmid, thi)
    tot60 = c60.sum(1).astype(np.int32); tot61 = c61.sum(1).astype(np.int32)
    N = thi - tlo
    res = dict(nome=nome, n_vetores=int(C.shape[0]), n_formulas=int(C.shape[0]) * 121, N=N, segundos=round(time.time() - t, 1))
    # M = 60 : p = 0,1 exato
    mx60 = int(tot60.max()); res["max_hits_60"] = mx60
    res["z_max_60"] = (mx60 - N * 0.1) / math.sqrt(N * 0.09)
    mx61 = int(tot61.max()); res["max_hits_61"] = mx61
    # escolha no 1º meio, medida no 2º meio (M=60)
    tr = c60[:, 0, :].astype(np.int32)
    i, b = np.unravel_index(int(tr.argmax()), tr.shape)
    n2 = thi - tmid
    h2 = int(c60[i, 1, b]); res["treino_melhor"] = dict(vec=int(i), b=int(b), hits_treino=int(tr[i, b]), hits_teste=h2,
                       z_teste=(h2 - n2 * 0.1) / math.sqrt(n2 * 0.09))
    tr1 = c61[:, 0, :].astype(np.int32)
    i1, b1 = np.unravel_index(int(tr1.argmax()), tr1.shape)
    h21 = int(c61[i1, 1, b1]); res["treino_melhor_61"] = dict(vec=int(i1), b=int(b1), hits_treino=int(tr1[i1, b1]), hits_teste=h21,
                       z_teste=(h21 - n2 * 0.1) / math.sqrt(n2 * 0.09))
    # top-k totais (M=60)
    flat = tot60.reshape(-1)
    ordem = np.argpartition(-flat, topk)[:topk]
    ordem = ordem[np.argsort(-flat[ordem])]
    res["top"] = [dict(vec=int(o // 60), b=int(o % 60), M=60, hits=int(flat[o]),
                       z=(int(flat[o]) - N * 0.1) / math.sqrt(N * 0.09)) for o in ordem]
    flat1 = tot61.reshape(-1)
    o1 = np.argpartition(-flat1, topk)[:topk]; o1 = o1[np.argsort(-flat1[o1])]
    res["top61"] = [dict(vec=int(o // 61), b=int(o % 61), M=61, hits=int(flat1[o])) for o in o1]
    return res

def nucleo(D, cal, lon, nulo=False):
    T = D.shape[0]
    fam = {}
    # G1
    fam["G1_sorteio_anterior"] = (feats_sorteio(D, 1), coef_grid(6, -2, 2))
    # G2
    fam["G2_dois_sorteios_anteriores"] = (feats_sorteio(D, 2), coef_grid(12, -1, 1))
    # G3 calendário (não depende dos sorteios)
    F3 = np.stack([cal["dia"], cal["mes"], cal["ano"] % 100, cal["dsem"], np.arange(1, T + 1)], 1).astype(np.int32)
    fam["G3_calendario"] = (F3, coef_grid(5, -3, 3))
    # G4 céu (graus/6 de cada ponto)
    nomes = list(lon.keys())
    U = np.stack([np.floor(lon[n] / 6.0).astype(np.int32) % 60 for n in nomes], 1)
    fam["G4_ceu"] = (U, coef_esparsa(len(nomes), [-2, -1, 1, 2], 2))
    # G5
    fam["G5_estatisticas_do_anterior"] = (stats_sorteio(D), coef_grid(8, -2, 2))
    return fam

if __name__ == "__main__":
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    quais = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    d = base.carregar(); T = d["T"]; D = d["D"]
    saida = {}
    fams = nucleo(D, d["cal"], d["lon"])
    for nome, (F, C) in fams.items():
        if quais and nome[:2] not in quais: continue
        base.log(f"[ghost] {nome}: {C.shape[0]} vetores x 121 = {C.shape[0]*121:,} fórmulas")
        r = rodar_familia(nome, F, C, D, base.T0, T)
        nw = {"G2": 3, "G5": 4}.get(nome[:2], W)
        nulos = []
        for w in range(nw):
            Xn, Dn = base.mundo_acaso(T, 100 + w)
            Fn, Cn = nucleo(Dn, d["cal"], d["lon"], True)[nome]
            rn = rodar_familia(nome, Fn, Cn, Dn, base.T0, T, topk=1)
            nulos.append(dict(max60=rn["max_hits_60"], max61=rn["max_hits_61"], zteste=rn["treino_melhor"]["z_teste"], zteste61=rn["treino_melhor_61"]["z_teste"]))
        r["nulos"] = nulos
        m60 = [x["max60"] for x in nulos]; m61 = [x["max61"] for x in nulos]
        r["p_max_60"] = (1 + sum(m >= r["max_hits_60"] for m in m60)) / (1 + len(m60))
        r["p_max_61"] = (1 + sum(m >= r["max_hits_61"] for m in m61)) / (1 + len(m61))
        r["p_treino_teste"] = (1 + sum(x["zteste"] >= r["treino_melhor"]["z_teste"] for x in nulos)) / (1 + len(nulos))
        saida[nome] = r
        base.log(f"[ghost] {nome}: máx {r['max_hits_60']} hits (z {r['z_max_60']:.2f}), mundos ao acaso máx {sorted(m60)}; p={r['p_max_60']:.3f}; "
                 f"treino→teste z {r['treino_melhor']['z_teste']:.2f} (p {r['p_treino_teste']:.3f}); {r['segundos']} s")
        json.dump(saida, open(base.SAIDA / "ghost_resultado.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=int)
    base.log("[ghost] PRONTO")
