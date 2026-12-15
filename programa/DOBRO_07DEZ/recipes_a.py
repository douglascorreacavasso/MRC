# -*- coding: utf-8 -*-
"""Camada A — receitas executáveis (gramática: sinal → transformação → janela → agregador → atraso → combinação).
Cada receita dá nota às 60 dezenas em cada concurso t usando só os concursos < t.
Tudo tem código real (nenhum nome de modelo sem implementação). Autoria: Claude (07/12/2026)."""
from __future__ import annotations
import os, sys, time, json, math
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np
from numba import njit, prange
import base
import kernels_b as kb

T0 = base.T0
PTS = ["sol_lon", "lua_lon", "mer_lon", "ven_lon", "mar_lon", "jup_lon", "sat_lon", "nod_lon", "asc_lon", "mc_lon"]


# ------------------------------------------------------------------ sinais (conhecidos ao fim do concurso s)
def sinais(d, X, D):
    T = X.shape[0]
    Xf = X.astype(np.float32)
    G = {}
    G["X"] = Xf
    last = np.full(60, -1)
    gap = np.zeros((T, 60), np.float32)
    for t in range(T):
        last = np.where(X[t] > 0, t, last)
        gap[t] = t - last
    gap[gap > 5000] = 5000
    G["gap"] = gap
    G["loggap"] = np.log1p(gap)
    for nome, M in kb.GRADE.items():
        G["viz_" + nome] = (Xf @ M.T).astype(np.float32)
    for m in (2, 3, 5, 7, 10, 12):
        lab = np.array([(j + 1) % m for j in range(60)])
        K = m
        cnt = np.stack([Xf[:, lab == k].sum(1) for k in range(K)], 1)
        G[f"cls_mod{m}"] = cnt[:, lab].astype(np.float32)
    for nome in ("primos", "pares", "metade_baixa"):
        lab = kb.CLASSES[nome]
        cnt = np.stack([Xf[:, lab == k].sum(1) for k in range(2)], 1)
        G["cls_" + nome] = cnt[:, lab].astype(np.float32)
    j = np.arange(1, 61, dtype=np.float32)[None, :]
    Df = D.astype(np.float32)
    mean = Df.mean(1)[:, None]
    G["dist_centro"] = np.abs(j - mean)
    G["sinal_centro"] = j - mean
    G["dist_min"] = j - Df[:, :1]
    G["dist_max"] = Df[:, 5:6] - j
    G["dentro"] = ((j >= Df[:, :1]) & (j <= Df[:, 5:6])).astype(np.float32)
    dd = np.abs(j[:, :, None] - Df[:, None, :])           # T×60×6
    G["prox"] = dd.min(2)
    G["viz3"] = (dd <= 3).sum(2).astype(np.float32) - Xf
    est = kb._stat_series(D, X)
    ref = {"soma": (183, 42), "amplitude": (44, 8), "pares": (3, 1.2), "primos": (1.7, 1.2), "consecutivos": (0.5, 0.7), "repetidas": (0.6, 0.75)}
    for nome, (mu, sd) in ref.items():
        G["Xz_" + nome] = Xf * ((est[nome] - mu) / sd)[:, None].astype(np.float32)
    lon = d["lon"]
    for p in ("sol_lon", "lua_lon", "asc_lon", "mc_lon"):
        r = np.deg2rad(lon[p])[:, None].astype(np.float32)
        G["Xcos_" + p[:3]] = Xf * np.cos(r)
        G["Xsin_" + p[:3]] = Xf * np.sin(r)
    ang = np.deg2rad((np.arange(60) + 0.5) * 6.0)[None, :].astype(np.float32)
    for p in PTS:
        G["alinha_" + p[:3]] = Xf * np.cos(ang - np.deg2rad(lon[p])[:, None].astype(np.float32))
    return G


# ------------------------------------------------------------------ transformações (20, como na gramática antiga)
TRANSFORMS = ["identidade", "diferenca", "segunda_diferenca", "log1p", "raiz", "quadrado", "cubo", "reciproco_seguro", "rank", "quantil",
              "zscore", "robust_z", "winsor", "clip", "sigmoide", "tanh", "seno", "cosseno", "fase_circular", "residuo_mod"]


def _linha_z(G):
    mu = G.mean(1, keepdims=True)
    sd = G.std(1, keepdims=True) + 1e-9
    return (G - mu) / sd


def transformar(G, nome):
    if nome == "identidade": return G
    if nome == "diferenca": return G - kb.shift(G, 1)
    if nome == "segunda_diferenca": return G - 2 * kb.shift(G, 1) + kb.shift(G, 2)
    if nome == "log1p": return np.sign(G) * np.log1p(np.abs(G))
    if nome == "raiz": return np.sign(G) * np.sqrt(np.abs(G))
    if nome == "quadrado": return G * G
    if nome == "cubo": return G * G * G
    if nome == "reciproco_seguro": return 1.0 / (1.0 + np.abs(G))
    if nome in ("rank", "quantil"):
        r = np.argsort(np.argsort(G, axis=1, kind="stable"), axis=1).astype(np.float32)
        return r / 59.0 if nome == "rank" else (r + 0.5) / 60.0
    if nome == "zscore": return _linha_z(G)
    if nome == "robust_z":
        med = np.median(G, axis=1, keepdims=True)
        mad = np.median(np.abs(G - med), axis=1, keepdims=True) * 1.4826 + 1e-9
        return (G - med) / mad
    if nome == "winsor":
        lo = np.quantile(G, 0.05, axis=1, keepdims=True); hi = np.quantile(G, 0.95, axis=1, keepdims=True)
        return np.clip(G, lo, hi)
    if nome == "clip": return np.clip(G, -3.0, 20.0)
    if nome == "sigmoide": return 1.0 / (1.0 + np.exp(-_linha_z(G)))
    if nome == "tanh": return np.tanh(_linha_z(G))
    if nome == "seno": return np.sin(2 * np.pi * G / 60.0)
    if nome == "cosseno": return np.cos(2 * np.pi * G / 60.0)
    if nome == "fase_circular": return np.sin(2 * np.pi * np.mod(G, 10.0) / 10.0)
    if nome == "residuo_mod": return np.mod(G, 10.0)
    raise ValueError(nome)


# ------------------------------------------------------------------ agregadores sobre a janela [u-w, u)
AGGS_ACUM = {"media", "soma", "desvio", "slope", "bayes_mean"}
AGGS_ORD = {"mediana", "min", "max", "mad", "quantil25", "quantil75", "entropy"}
AGGS_OUTROS = {"ewma"}
AGGS_SUPORTADOS = AGGS_ACUM | AGGS_ORD | AGGS_OUTROS
AGGS_NAO = {"tail_prob", "mutual_info"}


def agg_acum(G, w, ag):
    T = G.shape[0]
    cs = np.zeros((T + 1, 60)); cs[1:] = np.cumsum(G, 0, dtype=np.float64)
    u = np.arange(T); lo = np.maximum(u - w, 0); n = np.maximum(u - lo, 1)[:, None].astype(np.float64)
    s = cs[u] - cs[lo]
    if ag == "soma": return s.astype(np.float32)
    if ag in ("media", "bayes_mean"): return (s / n).astype(np.float32)
    if ag == "desvio":
        c2 = np.zeros((T + 1, 60)); c2[1:] = np.cumsum(G.astype(np.float64) ** 2, 0)
        v = (c2[u] - c2[lo]) / n - (s / n) ** 2
        return np.sqrt(np.maximum(v, 0)).astype(np.float32)
    if ag == "slope":
        ix = np.arange(T, dtype=np.float64)[:, None]
        c1 = cs
        c2 = np.zeros((T + 1, 60)); c2[1:] = np.cumsum(G.astype(np.float64) * ix, 0)
        sx = c2[u] - c2[lo]
        num = (sx - lo[:, None] * s) - ((n - 1) / 2) * s
        den = n * (n * n - 1) / 12
        out = np.where(n >= 3, num / np.maximum(den, 1e-9), 0.0)
        return out.astype(np.float32)
    raise ValueError(ag)


@njit(cache=True)
def _ewma_t(G, alpha):
    T = G.shape[0]
    A = np.zeros((T, 60), np.float32)
    e = np.zeros(60)
    ini = False
    for u in range(T):
        A[u] = e
        if not ini:
            e = G[u].astype(np.float64).copy(); ini = True
        else:
            e = (1 - alpha) * e + alpha * G[u]
    return A


@njit(parallel=True, cache=True)
def _agg_ord(G, w, modo):
    T = G.shape[0]
    A = np.zeros((T, 60), np.float32)
    for u in prange(1, T):
        lo = max(0, u - w)
        n = u - lo
        buf = np.empty(n, np.float32)
        for j in range(60):
            for i in range(n):
                buf[i] = G[lo + i, j]
            if modo == 6:          # entropia de histograma (8 caixas)
                mn = buf.min(); mx = buf.max()
                if mx > mn:
                    h = np.zeros(8)
                    for i in range(n):
                        b = int((buf[i] - mn) / (mx - mn) * 7.999)
                        h[b] += 1
                    e = 0.0
                    for b in range(8):
                        if h[b] > 0:
                            p = h[b] / n
                            e -= p * math.log(p)
                    A[u, j] = e
                continue
            s = np.sort(buf)
            if modo == 0:   # mediana
                A[u, j] = s[n // 2] if n % 2 == 1 else 0.5 * (s[n // 2 - 1] + s[n // 2])
            elif modo == 1: A[u, j] = s[0]
            elif modo == 2: A[u, j] = s[n - 1]
            elif modo == 3: A[u, j] = s[int(0.25 * (n - 1))]
            elif modo == 4: A[u, j] = s[int(0.75 * (n - 1))]
            elif modo == 5:  # mad
                med = s[n // 2]
                for i in range(n):
                    buf[i] = abs(buf[i] - med)
                s2 = np.sort(buf)
                A[u, j] = s2[n // 2]
    return A


_MODO = {"mediana": 0, "min": 1, "max": 2, "quantil25": 3, "quantil75": 4, "mad": 5, "entropy": 6}


def agregar(G, w, ag):
    G = np.ascontiguousarray(G, dtype=np.float32)
    if ag in AGGS_ACUM: return agg_acum(G.astype(np.float64), w, ag)
    if ag == "ewma": return _ewma_t(G, 2.0 / (w + 1))
    return _agg_ord(G, w, _MODO[ag])


def linha_z16(A):
    A = np.nan_to_num(A.astype(np.float32), nan=0.0, posinf=1e4, neginf=-1e4)
    mu = A.mean(1, keepdims=True); sd = A.std(1, keepdims=True) + 1e-9
    return np.clip((A - mu) / sd, -30, 30).astype(np.float16)


# ------------------------------------------------------------------ avaliação de uma nota S[T,60]
def avaliar_S(S, X, noise):
    S = np.nan_to_num(np.asarray(S, np.float32), nan=0.0, posinf=1e6, neginf=-1e6)
    R = base.postos(S, noise)
    return base.medir(R, X)


def resumo_medidas(a, T):
    rs, h6, h10, h20 = a
    mid = T0 + (T - T0) // 2
    z = base.zs(rs, h6, h10, h20, T0, T)
    return [z[0], z[1], z[2], z[3], base.zs(rs, h6, h10, h20, T0, mid)[0], base.zs(rs, h6, h10, h20, mid, T)[0],
            base.zs(rs, h6, h10, h20, T - 10, T)[0], float(h6[T - 10:].sum())]
