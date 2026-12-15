# -*- coding: utf-8 -*-
"""Camada B — técnicas-modelo executáveis (cada uma devolve S[T,60]: nota da dezena j no concurso t,
usando só os concursos < t; calendário/céu do próprio concurso são conhecidos antes).
Autoria: Claude (07/12/2026). Nada aqui usa professor externo."""
from __future__ import annotations
import math
import numpy as np
from numba import njit, prange
import base

PRIMOS = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59}
FIB = {1, 2, 3, 5, 8, 13, 21, 34, 55}
TRI = {1, 3, 6, 10, 15, 21, 28, 36, 45, 55}
QUAD = {1, 4, 9, 16, 25, 36, 49}
POT2 = {1, 2, 4, 8, 16, 32}
REG = []   # (nome, familia, descricao, funcao, kwargs)


def reg(_nome, _fam, _desc, _fn, /, **kw):
    REG.append((_nome, _fam, _desc, _fn, kw))


# ------------------------------------------------------------ utilidades
def cumul(X):
    c = np.zeros((X.shape[0] + 1, X.shape[1]), np.float32)
    np.cumsum(X, axis=0, out=c[1:])
    return c


def janela_soma(c, w):
    T = c.shape[0] - 1
    t = np.arange(T)
    lo = np.maximum(t - w, 0) if w > 0 else np.zeros(T, int)
    return (c[t] - c[lo]).astype(np.float32)


def shift(A, L):
    """A[t-L] (zeros para t<L)."""
    out = np.zeros_like(A)
    if L < A.shape[0]:
        out[L:] = A[:A.shape[0] - L]
    return out


# ------------------------------------------------------------ B1-B9
def k_freq(c, X, ctx, w):
    return janela_soma(c, w)


@njit(cache=True)
def _ewma(X, alpha):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    e = np.zeros(60)
    for t in range(T):
        S[t] = e
        e = (1 - alpha) * e + alpha * X[t]
    return S


def k_ewma(c, X, ctx, alpha):
    return _ewma(X.astype(np.float32), np.float32(alpha))


def _gapcur(X):
    T = X.shape[0]
    G = np.zeros((T, 60), np.float32)
    last = np.full(60, -1)
    for t in range(T):
        G[t] = t - last - 1
        last = np.where(X[t] > 0, t, last)
    return G


def k_gap(c, X, ctx, modo):
    G = ctx["gap"]
    T = X.shape[0]
    t = np.arange(T)[:, None].astype(np.float32)
    if modo == "cru":
        return G
    if modo == "sobre_media_propria":
        return G / (t / (c[:-1] + 1))
    if modo == "sobre_media_100":
        return G / (np.minimum(t, 100) / (janela_soma(c, 100) + 1))
    if modo == "sobre_media_300":
        return G / (np.minimum(t, 300) / (janela_soma(c, 300) + 1))
    if modo == "ecdf":
        return ctx["ecdf_gap"]
    raise ValueError(modo)


@njit(cache=True)
def _ecdf_gap(X):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    last = np.full(60, -1)
    hist = np.zeros((60, 400), np.float32)
    tot = np.zeros(60, np.float32)
    for t in range(T):
        for j in range(60):
            g = t - last[j] - 1
            if g > 399:
                g = 399
            if tot[j] > 0:
                s = 0.0
                for q in range(g + 1):
                    s += hist[j, q]
                S[t, j] = s / tot[j]
        for j in range(60):
            if X[t, j] > 0:
                g = t - last[j] - 1
                if g > 399:
                    g = 399
                hist[j, g] += 1
                tot[j] += 1
                last[j] = t
    return S


@njit(cache=True)
def _hazard(X, own, nb, decay, a):
    T = X.shape[0]
    G = 120
    ni = 60 if own else 1
    risk = np.zeros((ni, nb, G))
    ev = np.zeros((ni, nb, G))
    last = np.full(60, -1)
    pb = np.zeros(60, np.int64)
    S = np.zeros((T, 60), np.float32)
    for t in range(T):
        for j in range(60):
            g = t - last[j] - 1
            if g >= G:
                g = G - 1
            i = j if own else 0
            S[t, j] = (ev[i, pb[j], g] + a * 0.1) / (risk[i, pb[j], g] + a)
        if decay < 1.0:
            risk *= decay
            ev *= decay
        for j in range(60):
            g = t - last[j] - 1
            if g >= G:
                g = G - 1
            i = j if own else 0
            risk[i, pb[j], g] += 1.0
            if X[t, j] > 0:
                ev[i, pb[j], g] += 1.0
                if nb == 3:
                    pb[j] = 0 if g < 5 else (1 if g < 13 else 2)
                last[j] = t
    return S


def k_hazard(c, X, ctx, own, nb, decay):
    return _hazard(X, own, nb, decay, 3.0)


def k_eco(c, X, ctx, L):
    return shift(X.astype(np.float32), L)


def k_eco_conj(c, X, ctx, lags):
    S = np.zeros(X.shape, np.float32)
    for L in lags:
        S += shift(X.astype(np.float32), L)
    return S


def k_periodico(c, X, ctx, p, K=4):
    S = np.zeros(X.shape, np.float32)
    for k in range(1, K + 1):
        S += shift(X.astype(np.float32), k * p)
    return S


@njit(cache=True)
def _periodo_adapt(X, top, passo, pmax):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    AC = np.zeros((pmax + 1, 60))
    best = np.zeros((60, top), np.int64)
    for j in range(60):
        for q in range(top):
            best[j, q] = q + 2
    cnt = np.zeros(60)
    for t in range(T):
        for j in range(60):
            for q in range(top):
                p = best[j, q]
                if t - p >= 0:
                    S[t, j] += X[t - p, j]
        for j in range(60):
            if X[t, j] > 0:
                for p in range(2, pmax + 1):
                    if t - p >= 0 and X[t - p, j] > 0:
                        AC[p, j] += 1.0
            cnt[j] += X[t, j]
        if (t + 1) % passo == 0 and t > 200:
            for j in range(60):
                f = cnt[j] / (t + 1)
                ex = np.empty(pmax + 1)
                for p in range(2, pmax + 1):
                    ex[p] = AC[p, j] - (t + 1 - p) * f * f
                for q in range(top):
                    bi = 2
                    bv = -1e18
                    for p in range(2, pmax + 1):
                        ok = True
                        for r in range(q):
                            if best[j, r] == p:
                                ok = False
                        if ok and ex[p] > bv:
                            bv = ex[p]
                            bi = p
                    best[j, q] = bi
    return S


def k_periodo_adapt(c, X, ctx, top):
    return _periodo_adapt(X, top, 25, 80)


@njit(cache=True)
def _trans(X, lag, win, modo):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    C = np.zeros((60, 60))
    n = np.zeros(60)
    L = lag if lag >= 1 else 0
    for t in range(T):
        src = t - (lag if lag >= 1 else 1)
        if src >= 0:
            for j in range(60):
                s = 0.0
                for i in range(60):
                    if X[src, i] > 0 and (lag >= 1 or i != j):
                        if lag == 0:
                            e = n[i] * (5.0 / 59.0)
                        else:
                            e = n[i] * 0.1
                        if modo == 0:
                            s += C[i, j] / (n[i] + 1.0)
                        else:
                            s += (C[i, j] - e) / math.sqrt(e + 1.0)
                S[t, j] = s
        a = t - L
        if lag == 0:
            for i in range(60):
                if X[t, i] > 0:
                    n[i] += 1
                    for j in range(60):
                        if X[t, j] > 0 and i != j:
                            C[i, j] += 1
        elif a >= 0:
            for i in range(60):
                if X[a, i] > 0:
                    n[i] += 1
                    for j in range(60):
                        if X[t, j] > 0:
                            C[i, j] += 1
        if win > 0:
            o = t - win
            if lag == 0 and o >= 0:
                for i in range(60):
                    if X[o, i] > 0:
                        n[i] -= 1
                        for j in range(60):
                            if X[o, j] > 0 and i != j:
                                C[i, j] -= 1
            elif lag >= 1 and o - L >= 0:
                for i in range(60):
                    if X[o - L, i] > 0:
                        n[i] -= 1
                        for j in range(60):
                            if X[o, j] > 0:
                                C[i, j] -= 1
    return S


def k_trans(c, X, ctx, lag, win, modo):
    return _trans(X, lag, win, modo)


def _grid_offsets():
    sets = {}
    for nome in ["linha_adj", "coluna_adj", "diag4", "viz8", "cavalo", "espelho", "linha_toda", "coluna_toda", "quadrante", "anel2"]:
        M = np.zeros((60, 60), np.float32)
        for j in range(60):
            r, c_ = divmod(j, 10)
            for i in range(60):
                r2, c2 = divmod(i, 10)
                dr, dc = abs(r - r2), abs(c_ - c2)
                if i == j:
                    continue
                ok = {
                    "linha_adj": dr == 0 and dc == 1, "coluna_adj": dc == 0 and dr == 1,
                    "diag4": dr == 1 and dc == 1, "viz8": max(dr, dc) == 1,
                    "cavalo": (dr, dc) in ((1, 2), (2, 1)), "espelho": i == 59 - j,
                    "linha_toda": dr == 0, "coluna_toda": dc == 0,
                    "quadrante": (r // 3 == r2 // 3) and (c_ // 5 == c2 // 5), "anel2": max(dr, dc) == 2,
                }[nome]
                if ok:
                    M[j, i] = 1.0
        sets[nome] = M
    return sets


GRADE = _grid_offsets()


def k_viz(c, X, ctx, conj, lag, janela):
    M = GRADE[conj]
    if janela > 0:
        base_ = janela_soma(c, janela)
    else:
        base_ = shift(X.astype(np.float32), lag)
    return (base_ @ M.T).astype(np.float32)


def _classes_mod():
    out = {}
    for m in list(range(2, 14)) + [15, 20, 30]:
        out[f"mod{m}"] = np.array([(j + 1) % m for j in range(60)])
    return out


def _classes_especiais():
    out = {}
    pares = [("primos", PRIMOS), ("fibonacci", FIB), ("triangulares", TRI), ("quadrados", QUAD), ("potencias2", POT2),
             ("mult3", set(range(3, 61, 3))), ("mult5", set(range(5, 61, 5))),
             ("moldura", {j + 1 for j in range(60) if (j // 10 in (0, 5)) or (j % 10 in (0, 9))}),
             ("metade_baixa", set(range(1, 31))), ("pares", set(range(2, 61, 2))),
             ("capicua_dig", {x for x in range(1, 61) if x < 10 or str(x)[0] == str(x)[1]}),
             ("soma_dig_par", {x for x in range(1, 61) if (x // 10 + x % 10) % 2 == 0})]
    for nome, conj in pares:
        out[nome] = np.array([1 if (j + 1) in conj else 0 for j in range(60)])
    return out


CLASSES = {**_classes_mod(), **_classes_especiais()}


def k_classe_calor(c, X, ctx, cl, w):
    lab = CLASSES[cl]
    T = X.shape[0]
    cnt = janela_soma(c, w)
    K = int(lab.max()) + 1
    soma = np.zeros((T, K), np.float32)
    for k in range(K):
        soma[:, k] = cnt[:, lab == k].sum(1) / max((lab == k).sum(), 1)
    return soma[:, lab]


def k_classe_atraso(c, X, ctx, cl):
    lab = CLASSES[cl]
    T = X.shape[0]
    K = int(lab.max()) + 1
    S = np.zeros((T, K), np.float32)
    last = np.full(K, -1)
    pres = np.stack([X[:, lab == k].sum(1) > 0 for k in range(K)], 1)
    for t in range(T):
        S[t] = t - last - 1
        last = np.where(pres[t], t, last)
    return S[:, lab]


# ------------------------------------------------------------ B10 baldes (condição → dezenas)
@njit(cache=True)
def _heat(X, b, nb, lam, lift):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    cnt = np.zeros((nb, 60))
    n = np.zeros(nb)
    g = np.zeros(60)
    gn = 0.0
    for t in range(T):
        k = b[t]
        if n[k] > 0:
            for j in range(60):
                v = cnt[k, j] / n[k]
                if lift == 1 and gn > 0:
                    v -= g[j] / gn
                S[t, j] = v
        for j in range(60):
            cnt[k, j] = lam * cnt[k, j] + X[t, j]
            g[j] += X[t, j]
        n[k] = lam * n[k] + 1.0
        gn += 1.0
    return S


def k_balde(c, X, ctx, nome, lam, lift):
    lab = ctx["baldes"][nome]
    return _heat(X, lab, int(lab.max()) + 1, lam, lift)


def k_balde_par(c, X, ctx, n1, n2, lift):
    a = ctx["baldes"][n1]
    b = ctx["baldes"][n2]
    lab = a * (int(b.max()) + 1) + b
    return _heat(X, lab, int(lab.max()) + 1, 1.0, lift)


def _rotular(v):
    v = np.asarray(v, dtype=float)
    ok = ~np.isnan(v)
    if not ok.any() or np.nanmax(v) == np.nanmin(v):
        return None
    u = np.unique(v[ok])
    if len(u) <= 31:
        mp = {x: i + 1 for i, x in enumerate(u)}
        lab = np.array([mp.get(x, 0) for x in v])
    else:
        qs = np.nanquantile(v, [0.2, 0.4, 0.6, 0.8])
        lab = np.where(np.isnan(v), 0, 1 + np.searchsorted(qs, v))
    return lab.astype(np.int64)


def _stat_series(D, X):
    S = D.astype(float)
    T = S.shape[0]
    primo = np.vectorize(lambda z: z in PRIMOS)(S).sum(1)
    rep = np.zeros(T)
    rep[1:] = (X[1:] * X[:-1]).sum(1)
    return {
        "soma": S.sum(1), "amplitude": S[:, 5] - S[:, 0], "pares": (S % 2 == 0).sum(1), "primos": primo,
        "consecutivos": (np.diff(S, axis=1) == 1).sum(1), "baixas": (S <= 30).sum(1),
        "soma_digitos": (S // 10 + S % 10).sum(1), "maior_salto": np.diff(S, axis=1).max(1), "repetidas": rep,
        "menor_salto": np.diff(S, axis=1).min(1),
        "colunas_distintas": np.array([len(set((r % 10).tolist())) for r in S]),
        "linhas_distintas": np.array([len(set(((r - 1) // 10).tolist())) for r in S]),
    }


def montar_baldes(d, X, D):
    T = d["T"]
    cal = d["cal"]
    baldes = {}

    def add(nome, v):
        l = _rotular(v)
        if l is not None and l.max() >= 1:
            baldes[nome] = l

    add("cal_dia_semana", cal["dsem"]); add("cal_mes", cal["mes"]); add("cal_dia_mes", cal["dia"])
    add("cal_dia_faixa5", (cal["dia"] - 1) // 6); add("cal_semana_mes", (cal["dia"] - 1) // 7)
    add("cal_trimestre", (cal["mes"] - 1) // 3); add("cal_ano", cal["ano"]); add("cal_ano_par", cal["ano"] % 2)
    add("cal_ano_mod3", cal["ano"] % 3); add("cal_ano_mod4", cal["ano"] % 4)

    def raiz(n):
        return 1 + (n - 1) % 9
    add("cal_raiz_dia", raiz(cal["dia"]))
    add("cal_raiz_data", raiz(cal["dia"] + cal["mes"] + cal["ano"] % 100 + (cal["ano"] // 100)))
    add("cal_raiz_diames", raiz(cal["dia"] + cal["mes"]))
    for m in (7, 12, 10, 13, 30, 5, 3):
        add(f"cal_concurso_mod{m}", np.arange(1, T + 1) % m)
    for h, v in d["astral"].items():
        if h.endswith("_lon"):
            add("ast_" + h + "_signo", (v // 30) % 12)
        else:
            add("ast_" + h, v)
    for h, v in d["lon"].items():
        add("lon_" + h + "_signo", (v // 30) % 12)
        add("lon_" + h + "_decanato", (v // 10) % 36)
    add("fase_lunar8", ((d["lon"]["lua_lon"] - d["lon"]["sol_lon"]) % 360) // 45)
    est = _stat_series(D, X)
    ref = {"soma": (183, 42), "amplitude": (44, 8), "pares": (3, 1.2), "primos": (1.7, 1.2), "consecutivos": (0.5, 0.7), "baixas": (3, 1.2)}

    def binfix(v, mu, sd):
        if sd > 0:
            return np.searchsorted(mu + sd * np.array([-0.84, -0.25, 0.25, 0.84]), v)
        return np.clip(np.round(v), 0, 12) if np.nanmax(v) <= 12 else np.searchsorted(np.array([20, 40, 60, 80]), v)
    for nome, v in est.items():
        mu, sd = ref.get(nome, (0, 0))
        a1 = np.full(T, -1e9); a1[1:] = v[:-1]
        a2 = np.full(T, -1e9); a2[2:] = v[:-2]
        add(f"est_{nome}_ant1", np.where(a1 < -1e8, 0, binfix(np.where(a1 < -1e8, 0, a1), mu, sd) + 1))
        add(f"est_{nome}_ant2", np.where(a2 < -1e8, 0, binfix(np.where(a2 < -1e8, 0, a2), mu, sd) + 1))
        cs = np.cumsum(np.concatenate([[0], v]))
        for w in (10, 50):
            m = np.full(T, np.nan)
            for t in range(1, T):
                lo = max(0, t - w)
                m[t] = (cs[t] - cs[lo]) / (t - lo)
            if sd > 0:
                lab = np.where(np.isnan(m), 0, binfix(np.where(np.isnan(m), 0, m), mu, sd / math.sqrt(w)) + 1)
            else:
                qs = np.nanquantile(m[:700], [.2, .4, .6, .8])
                lab = np.where(np.isnan(m), 0, np.searchsorted(qs, m) + 1)
            add(f"est_{nome}_media{w}", lab)
    ac, g6, g5 = d["acum"], d["g6"], d["g5"]
    a1 = np.zeros(T); a1[1:] = np.nan_to_num(ac[:-1], nan=-1) + 1
    add("acum_anterior", a1)
    st = np.zeros(T)
    for t in range(1, T):
        if ac[t - 1] == 1: st[t] = st[t - 1] + 1
        elif not np.isnan(ac[t - 1]): st[t] = 0
        else: st[t] = -1
    add("acum_sequencia", np.clip(st + 1, 0, 6))
    gg = np.zeros(T); gg[1:] = np.where(np.isnan(g6[:-1]), 0, np.clip(g6[:-1], 0, 3) + 1)
    add("ganhadores6_anterior", gg)
    g5b = np.zeros(T)
    g5b[1:] = np.where(np.isnan(g5[:-1]), 0, np.searchsorted(np.array([20, 40, 60, 90, 130, 200]), np.nan_to_num(g5[:-1])) + 1)
    add("ganhadores5_anterior", g5b)
    return baldes


# ------------------------------------------------------------ massa / estrutura / analogia / grafo
def k_massa(c, X, ctx, pred, h):
    D = ctx["D"].astype(np.float32)
    T = D.shape[0]
    m = D.mean(1)
    mh = np.zeros(T, np.float32)
    cs = np.concatenate([[0], np.cumsum(m)])
    e = m[0]
    ew = np.zeros(T)
    for t in range(1, T):
        ew[t] = e
        e = 0.9 * e + 0.1 * m[t]
    for t in range(3, T):
        if pred == "ultimo":
            mh[t] = m[t - 1]
        elif pred.startswith("media"):
            w = int(pred[5:]); lo = max(0, t - w)
            mh[t] = (cs[t] - cs[lo]) / (t - lo)
        elif pred == "ar1":
            lo = max(0, t - 300)
            a_, b_ = m[lo:t - 1], m[lo + 1:t]
            va = a_.var()
            beta = ((a_ - a_.mean()) * (b_ - b_.mean())).mean() / va if va > 0 else 0
            mh[t] = b_.mean() + beta * (m[t - 1] - a_.mean())
        elif pred == "holt":
            mh[t] = m[t - 1] + 0.5 * (m[t - 1] - m[t - 2])
        elif pred == "ewma":
            mh[t] = ew[t]
    j = np.arange(1, 61, dtype=np.float32)[None, :]
    return np.exp(-(j - mh[:, None]) ** 2 / (2 * h * h)).astype(np.float32)


_CACHE_EST = {}


def _estatistica_pred(D, X, nome, pred):
    chave = (id(D), nome)
    if chave not in _CACHE_EST:
        _CACHE_EST[chave] = _stat_series(D, X)[nome]
    v = _CACHE_EST[chave]
    T = len(v)
    cs = np.concatenate([[0], np.cumsum(v)])
    pr = np.full(T, np.nan)
    for t in range(3, T):
        if pred == "media30":
            lo = max(0, t - 30); pr[t] = (cs[t] - cs[lo]) / (t - lo)
        else:
            lo = 0 if pred == "ar1_todo" else max(0, t - 300)
            a_, b_ = v[lo:t - 1], v[lo + 1:t]
            if len(a_) > 20 and a_.var() > 0:
                beta = ((a_ - a_.mean()) * (b_ - b_.mean())).mean() / a_.var()
                pr[t] = b_.mean() + beta * (v[t - 1] - a_.mean())
            else:
                pr[t] = v[t - 1]
    return v, pr


def k_estrutura(c, X, ctx, nome, pred):
    v, pr = _estatistica_pred(ctx["D"], X, nome, pred)
    if nome in ("soma", "soma_digitos", "maior_salto"):
        qs = np.quantile(v[:700], [.2, .4, .6, .8])
        lab = np.where(np.isnan(pr), 0, np.searchsorted(qs, np.nan_to_num(pr)) + 1)
    else:
        lab = np.where(np.isnan(pr), 0, np.clip(np.round(np.nan_to_num(pr)), 0, 6) + 1)
    lab = lab.astype(np.int64)
    return _heat(X, lab, int(lab.max()) + 1, 1.0, 0)


@njit(parallel=True, cache=True)
def _knn(F, X, k):
    T = F.shape[0]
    S = np.zeros((T, 60), np.float32)
    for t in prange(3, T):
        sims = np.empty(t - 1)
        for s in range(1, t):
            d = 0.0
            for q in range(F.shape[1]):
                d += F[t - 1, q] * F[s - 1, q]
            sims[s - 1] = d
        kk = min(k, t - 1)
        srt = np.sort(sims)
        thr = srt[len(srt) - kk]
        cnt = 0
        for s in range(1, t):
            if sims[s - 1] >= thr and cnt < kk:
                cnt += 1
                for j in range(60):
                    S[t, j] += X[s, j]
        for j in range(60):
            S[t, j] /= max(cnt, 1)
    return S


def k_knn(c, X, ctx, feat, k):
    D = ctx["D"].astype(np.float32)
    nomes = ["soma", "amplitude", "pares", "primos", "baixas", "consecutivos", "soma_digitos", "maior_salto"]
    if feat == "ultimo":
        F = X.astype(np.float32)
    elif feat == "ultimos2":
        F = np.concatenate([X, shift(X, 1)], 1).astype(np.float32)
    elif feat in ("estrutura", "estrutura3"):
        st = np.stack([_estatistica_pred(ctx["D"], X, n, "media30")[0] for n in nomes], 1)
        F = (st - st[:700].mean(0)) / (st[:700].std(0) + 1e-9)
        if feat == "estrutura3":
            F = (F + shift(F, 1) + shift(F, 2)) / 3
        F = F.astype(np.float32)
    else:
        F = (np.concatenate([D / 60, (D / 60) ** 2], 1) * 3).astype(np.float32)
    return _knn(np.ascontiguousarray(F), X.astype(np.float32), k)


@njit(cache=True)
def _grafo(X, win, modo, restart):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    C = np.zeros((60, 60))
    n = 0.0
    for t in range(T):
        if t > 20:
            W = np.zeros((60, 60))
            E = n * (30.0 / (60.0 * 59.0))
            for i in range(60):
                for j in range(60):
                    if i != j:
                        z = (C[i, j] - E) / math.sqrt(E + 1.0)
                        if z > 0:
                            W[i, j] = z
            if modo <= 2:
                r = np.zeros(60)
                if modo == 0:
                    r[:] = 1.0 / 60
                elif modo == 1:
                    for j in range(60):
                        r[j] = X[t - 1, j] / 6.0
                else:
                    for j in range(60):
                        r[j] = (X[t - 1, j] + X[t - 2, j] + X[t - 3, j]) / 18.0
                p = r.copy()
                for it in range(30):
                    q = np.zeros(60)
                    for i in range(60):
                        rs = 0.0
                        for j in range(60):
                            rs += W[i, j]
                        if rs > 0:
                            for j in range(60):
                                q[j] += p[i] * W[i, j] / rs
                        else:
                            for j in range(60):
                                q[j] += p[i] / 60.0
                    for j in range(60):
                        p[j] = (1 - restart) * q[j] + restart * r[j]
                for j in range(60):
                    S[t, j] = p[j]
            elif modo == 3:
                v = np.ones(60)
                for it in range(30):
                    u = np.zeros(60)
                    for i in range(60):
                        for j in range(60):
                            u[i] += W[i, j] * v[j]
                    nr = 0.0
                    for i in range(60):
                        nr += u[i] * u[i]
                    nr = math.sqrt(nr) + 1e-12
                    for i in range(60):
                        v[i] = u[i] / nr
                for j in range(60):
                    S[t, j] = v[j]
            else:
                for j in range(60):
                    s = 0.0
                    for i in range(60):
                        s += W[i, j]
                    S[t, j] = s
        for i in range(60):
            if X[t, i] > 0:
                for j in range(60):
                    if X[t, j] > 0 and i != j:
                        C[i, j] += 1
        n += 1.0
        if win > 0 and t - win >= 0:
            o = t - win
            for i in range(60):
                if X[o, i] > 0:
                    for j in range(60):
                        if X[o, j] > 0 and i != j:
                            C[i, j] -= 1
            n -= 1.0
    return S


def k_grafo(c, X, ctx, win, modo, restart):
    return _grafo(X, win, modo, restart)


# ------------------------------------------------------------ B17 bolsa
def _roll_mean(A, w):
    cs = np.concatenate([np.zeros((1, 60), np.float64), np.cumsum(A, 0, dtype=np.float64)])
    T = A.shape[0]
    t = np.arange(T) + 1
    lo = np.maximum(t - w, 0)
    n = (t - lo)[:, None].astype(np.float64)
    return ((cs[t] - cs[lo]) / n).astype(np.float32)


def _ema(A, span):
    al = 2.0 / (span + 1)
    out = np.zeros_like(A)
    e = A[0].copy()
    for t in range(A.shape[0]):
        e = al * A[t] + (1 - al) * e
        out[t] = e
    return out


def _roll_std(A, w):
    m = _roll_mean(A, w)
    m2 = _roll_mean(A * A, w)
    return np.sqrt(np.maximum(m2 - m * m, 1e-12))


def _janelas(A, w):
    from numpy.lib.stride_tricks import sliding_window_view
    P = np.concatenate([np.repeat(A[:1], w - 1, 0), A], 0)
    return sliding_window_view(P, w, axis=0)


def _roll_max(A, w):
    return _janelas(A, w).max(-1)


def _roll_min(A, w):
    return _janelas(A, w).min(-1)


def _roll_argext(A, w, inv=False):
    V = _janelas(A, w)
    a = V.argmin(-1) if inv else V.argmax(-1)
    return ((a + 1).astype(np.float32) / w)


def k_bolsa(c, X, ctx, ind, base_, p):
    Q = ctx["Q"][base_]
    Xs = shift(X.astype(np.float32), 1)       # o que foi conhecido até o fim do concurso t-1
    if ind == "macd":
        return _ema(Q, p[0]) - _ema(Q, p[1])
    if ind == "macd_hist":
        m = _ema(Q, p[0]) - _ema(Q, p[1])
        return m - _ema(m, 9)
    if ind == "bollinger":
        return (Q - _roll_mean(Q, p)) / _roll_std(Q, p)
    if ind == "estocastico":
        hi, lo = _roll_max(Q, p), _roll_min(Q, p)
        return (Q - lo) / (hi - lo + 1e-9)
    if ind == "williams":
        hi, lo = _roll_max(Q, p), _roll_min(Q, p)
        return (hi - Q) / (hi - lo + 1e-9)
    if ind == "aroon":
        return _roll_argext(Q, p) - _roll_argext(Q, p, True)
    if ind == "cci":
        m = _roll_mean(Q, p)
        dev = _roll_mean(np.abs(Q - m), p)
        return (Q - m) / (0.015 * dev + 1e-9)
    if ind == "trix":
        e3 = _ema(_ema(_ema(Q, p), p), p)
        r = np.zeros_like(e3)
        r[1:] = e3[1:] / (e3[:-1] + 1e-9) - 1
        return r
    if ind == "donchian":
        hi, lo = _roll_max(Q, p), _roll_min(Q, p)
        return (Q - (hi + lo) / 2) / (hi - lo + 1e-9)
    if ind == "roc":
        return Q - shift(Q, p)
    if ind == "aceleracao":
        return Q - 2 * shift(Q, p) + shift(Q, 2 * p)
    if ind == "cruzamento":
        return _ema(Q, p[0]) / (_ema(Q, p[1]) + 1e-9)
    if ind == "preco_sma":
        return Q / (_roll_mean(Q, p) + 1e-9)
    if ind == "reversao_z":
        return -(Q - _roll_mean(Q, p)) / _roll_std(Q, p)
    if ind == "inclinacao":
        w = p
        t_ = np.arange(w, dtype=np.float32)
        t_ -= t_.mean()
        return (_janelas(Q, w) * t_).sum(-1) / (t_ ** 2).sum()
    if ind == "keltner":
        atr = _roll_mean(np.abs(Q - shift(Q, 1)), p)
        return (Q - _ema(Q, p)) / (atr + 1e-9)
    if ind == "ichimoku":
        tk = (_roll_max(Q, 9) + _roll_min(Q, 9)) / 2
        kj = (_roll_max(Q, 26) + _roll_min(Q, 26)) / 2
        return tk - kj
    if ind == "volatilidade":
        return _roll_std(Q - shift(Q, 1), p)
    if ind == "hurst_lite":
        r = _roll_max(Q, p) - _roll_min(Q, p)
        s = _roll_std(Q - shift(Q, 1), p)
        return np.log(r + 1e-9) - np.log(s * math.sqrt(p) + 1e-9)
    if ind == "obv":
        dq = np.sign(Q - shift(Q, 1)) * Xs
        cs = np.cumsum(dq, 0)
        return cs - shift(cs, p)
    if ind == "chaikin":
        m_ = (Q - _roll_min(Q, p)) / (_roll_max(Q, p) - _roll_min(Q, p) + 1e-9) * 2 - 1
        return _roll_mean(m_ * Xs, p)
    if ind == "psar_lite":
        return (Q - _roll_min(Q, p)) / (_roll_std(Q, p) + 1e-9)
    raise ValueError(ind)


# ------------------------------------------------------------ atrasos / complexidade / espectro / markov / hawkes
@njit(cache=True)
def _gapvol(X, modo, k):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    buf = np.zeros((60, 16))
    nb = np.zeros(60, np.int64)
    last = np.full(60, -1)
    for t in range(T):
        for j in range(60):
            cur = t - last[j] - 1
            m = min(nb[j], k)
            if m >= 3:
                s = 0.0
                s2 = 0.0
                for q in range(m):
                    v = buf[j, (nb[j] - 1 - q) % 16]
                    s += v
                    s2 += v * v
                mu = s / m
                sd = math.sqrt(max(s2 / m - mu * mu, 0.0))
                lastg = buf[j, (nb[j] - 1) % 16]
                if modo == 0: S[t, j] = cur / (mu + 1.0)
                elif modo == 1: S[t, j] = sd
                elif modo == 2: S[t, j] = sd / (mu + 1.0)
                elif modo == 3: S[t, j] = cur - lastg
                elif modo == 4: S[t, j] = (cur - mu) / (sd + 1.0)
                else: S[t, j] = cur / (lastg + 1.0)
        for j in range(60):
            if X[t, j] > 0:
                buf[j, nb[j] % 16] = t - last[j] - 1
                nb[j] += 1
                last[j] = t
    return S


def k_gapvol(c, X, ctx, modo, k):
    return _gapvol(X, modo, k)


@njit(parallel=True, cache=True)
def _complex(X, w, modo):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    for t in prange(w, T):
        for j in range(60):
            if modo == 0:
                n = w
                s = X[t - w:t, j]
                i = 0; k = 1; l = 1; cc = 1; kmax = 1
                while True:
                    if s[i + k - 1] == s[l + k - 1]:
                        k += 1
                        if l + k > n:
                            cc += 1
                            break
                    else:
                        if k > kmax:
                            kmax = k
                        i += 1
                        if i == l:
                            cc += 1
                            l += kmax
                            if l + 1 > n:
                                break
                            i = 0; kmax = 1; k = 1
                        else:
                            k = 1
                S[t, j] = cc
            elif modo == 1 or modo == 2:
                m = 3 if modo == 1 else 4
                cnt = np.zeros(1 << m)
                tot = 0.0
                for q in range(t - w, t - m + 1):
                    code = 0
                    for r in range(m):
                        code = code * 2 + int(X[q + r, j])
                    cnt[code] += 1
                    tot += 1
                e = 0.0
                for a in range(1 << m):
                    if cnt[a] > 0:
                        p = cnt[a] / tot
                        e -= p * math.log(p)
                S[t, j] = e
            else:
                sw = 0
                for q in range(t - w + 1, t):
                    if X[q, j] > X[q - 1, j]:
                        sw += 1
                S[t, j] = sw
    return S


def k_complex(c, X, ctx, w, modo):
    return _complex(X.astype(np.float32), w, modo)


def k_fourier(c, X, ctx, w, m):
    from numpy.lib.stride_tricks import sliding_window_view
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    Xf = X.astype(np.float32)
    for t0 in range(w, T, 512):
        t1 = min(T, t0 + 512)
        blocks = sliding_window_view(Xf[t0 - w:t1 - 1], w, axis=0)
        F = np.fft.rfft(blocks, axis=-1)
        mag = np.abs(F)
        mag[..., 0] = 0
        idx = np.argpartition(-mag, m, axis=-1)[..., :m]
        Fk = np.take_along_axis(F, idx, -1)
        S[t0:t1] = (F[..., 0].real + 2 * Fk.real.sum(-1)) / w
    return S


def k_wavelet(c, X, ctx, s, modo):
    m1 = janela_soma(c, s) / s
    m2 = shift(m1, s)
    return (m1 - m2) if modo == 0 else (m1 / (m2 + 1e-3))


@njit(cache=True)
def _contexto(X, m, own):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    nc = 1 << m
    cp = np.zeros((nc, 2))
    co = np.zeros((60, nc, 2))
    cx = np.zeros(60, np.int64)
    for t in range(T):
        for j in range(60):
            if t >= m:
                if own:
                    a, b = co[j, cx[j], 0], co[j, cx[j], 1]
                else:
                    a, b = cp[cx[j], 0], cp[cx[j], 1]
                S[t, j] = (b + 0.3) / (a + b + 3.0)
        for j in range(60):
            if t >= m:
                x = int(X[t, j])
                if own:
                    co[j, cx[j], x] += 1
                else:
                    cp[cx[j], x] += 1
            cx[j] = ((cx[j] << 1) | int(X[t, j])) & (nc - 1)
    return S


def k_contexto(c, X, ctx, m, own):
    return _contexto(X, m, own)


@njit(cache=True)
def _hawkes(X, beta, modo):
    T = X.shape[0]
    S = np.zeros((T, 60), np.float32)
    e = np.zeros(60)
    C = np.zeros((60, 60))
    n = np.zeros(60)
    for t in range(T):
        for j in range(60):
            s = 0.0
            for i in range(60):
                if i != j or modo == 2:
                    if modo != 1:
                        z = (C[i, j] - 0.1 * n[i]) / math.sqrt(0.09 * n[i] + 1.0)
                    else:
                        z = C[i, j] / (n[i] + 1.0)
                    s += z * e[i]
            S[t, j] = s
        if t > 0:
            for i in range(60):
                if X[t - 1, i] > 0:
                    n[i] += 1
                    for j in range(60):
                        if X[t, j] > 0:
                            C[i, j] += 1
        for i in range(60):
            e[i] = (1 - beta) * e[i] + beta * X[t, i]
    return S


def k_hawkes(c, X, ctx, beta, modo):
    return _hawkes(X, beta, modo)


# ------------------------------------------------------------ registro
def construir_registro(baldes):
    REG.clear()
    for w in [3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 1000, 0]:
        reg(f"freq_w{w or 'todo'}", "frequência", f"quantas vezes a dezena saiu nos últimos {w or 'todos os'} concursos", k_freq, w=w)
    for a in [0.3, 0.2, 0.1, 0.05, 0.03, 0.02, 0.01, 0.005]:
        reg(f"ewma_{a}", "frequência", f"média exponencial (alfa {a})", k_ewma, alpha=a)
    for m in ["cru", "sobre_media_propria", "sobre_media_100", "sobre_media_300", "ecdf"]:
        reg(f"atraso_{m}", "atraso", f"atraso atual ({m})", k_gap, modo=m)
    for own in (0, 1):
        for nb in (1, 3):
            for dec in (1.0, 0.9995):
                reg(f"sobrevivencia_{'propria' if own else 'agrupada'}_bins{nb}_dec{dec}", "sobrevivência",
                    "chance de sair dado o atraso atual (risco discreto aprendido, suavizado)", k_hazard, own=own, nb=nb, decay=dec)
    for L in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 21, 34, 55, 89, 100, 125, 144, 233]:
        reg(f"eco_lag{L}", "eco", f"a dezena saiu {L} concursos atrás", k_eco, L=L)
    conj = {"fibonacci": [1, 2, 3, 5, 8, 13, 21, 34, 55, 89], "primos": [2, 3, 5, 7, 11, 13, 17, 19, 23],
            "potencias2": [1, 2, 4, 8, 16, 32, 64, 128], "mult7": [7 * k for k in range(1, 13)],
            "mult10": [10 * k for k in range(1, 11)], "mult12": [12 * k for k in range(1, 9)],
            "mult13": [13 * k for k in range(1, 9)], "mult25": [25 * k for k in range(1, 11)],
            "mult100": [100 * k for k in range(1, 9)], "quadrados": [k * k for k in range(1, 11)],
            "triangulares": [1, 3, 6, 10, 15, 21, 28, 36, 45, 55, 66, 78, 91], "mult3": [3 * k for k in range(1, 21)]}
    for nome, lags in conj.items():
        reg(f"eco_conj_{nome}", "eco", f"soma dos ecos nos atrasos {nome}", k_eco_conj, lags=lags)
    for p in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 20, 25, 30, 40, 50, 60, 75, 100, 125, 150, 200, 250]:
        reg(f"periodo_{p}", "período", f"repetição a cada {p} concursos (4 voltas)", k_periodico, p=p)
    for top in (1, 3):
        reg(f"periodo_adaptativo_top{top}", "período", "período preferido de cada dezena, reaprendido a cada 25 concursos", k_periodo_adapt, top=top)
    for lag in (0, 1, 2, 3):
        for win in (0, 500, 200):
            for modo in (0, 1):
                reg(f"transicao_lag{lag}_w{win}_{'z' if modo else 'prob'}", "transição",
                    "quem costuma sair depois/junto das dezenas do sorteio recente", k_trans, lag=lag, win=win, modo=modo)
    for conjn in GRADE:
        for lag in (1, 2, 3):
            reg(f"vizinhos_{conjn}_lag{lag}", "geometria", f"dezenas vizinhas ({conjn}) do sorteio de {lag} atrás", k_viz, conj=conjn, lag=lag, janela=0)
        for jn in (5, 13):
            reg(f"vizinhos_{conjn}_w{jn}", "geometria", f"dezenas vizinhas ({conjn}) nos últimos {jn} sorteios", k_viz, conj=conjn, lag=1, janela=jn)
    for cl in CLASSES:
        for w in (13, 55, 233):
            reg(f"classe_{cl}_calor{w}", "classe", f"classe {cl} quente nos últimos {w}", k_classe_calor, cl=cl, w=w)
        reg(f"classe_{cl}_atraso", "classe", f"classe {cl}: há quanto tempo não sai", k_classe_atraso, cl=cl)
    for nome in baldes:
        for lam in (1.0, 0.98):
            for lift in (0, 1):
                reg(f"balde_{nome}_lam{lam}_{'lift' if lift else 'cru'}", "condicional",
                    f"dezenas que mais saíram quando '{nome}' valia o mesmo de hoje", k_balde, nome=nome, lam=lam, lift=lift)
    pares_base = ["cal_dia_semana", "cal_mes", "cal_dia_faixa5", "cal_ano", "ast_sol_signo", "ast_lua_signo", "ast_lua_fase",
                  "lon_asc_lon_signo", "lon_mc_lon_signo", "ast_mer_signo", "ast_ven_signo", "ast_mar_signo", "ast_jup_signo",
                  "ast_sat_signo", "ast_nod_signo", "fase_lunar8", "ast_codex_signo_id", "est_soma_ant1", "est_pares_ant1",
                  "est_primos_ant1", "est_repetidas_ant1", "est_amplitude_ant1", "acum_anterior", "acum_sequencia"]
    pb = [p for p in pares_base if p in baldes]
    for i in range(len(pb)):
        for j in range(i + 1, len(pb)):
            for lift in (0, 1):
                reg(f"par_{pb[i]}__{pb[j]}_{'lift' if lift else 'cru'}", "condicional",
                    f"dezenas que mais saíram quando '{pb[i]}' e '{pb[j]}' coincidem", k_balde_par, n1=pb[i], n2=pb[j], lift=lift)
    for pred in ["ultimo", "media10", "media30", "media100", "ar1", "holt", "ewma"]:
        for h in (8, 15, 25):
            reg(f"massa_{pred}_h{h}", "massa", f"centro de massa previsto ({pred}) com largura {h}", k_massa, pred=pred, h=h)
    for nome in ["soma", "amplitude", "pares", "primos", "baixas", "consecutivos", "soma_digitos", "maior_salto", "repetidas"]:
        for pred in ["ar1", "ar1_todo", "media30"]:
            reg(f"estrutura_{nome}_{pred}", "estrutura", f"dezenas típicas dos sorteios cujo '{nome}' é o previsto ({pred})", k_estrutura, nome=nome, pred=pred)
    for feat in ["ultimo", "ultimos2", "estrutura", "estrutura3", "posicao"]:
        for k in (10, 50, 200):
            reg(f"analogo_{feat}_k{k}", "analogia", f"o que veio depois dos {k} sorteios mais parecidos ({feat})", k_knn, feat=feat, k=k)
    for win in (100, 300, 1000, 0):
        for modo, nm, rs in [(0, "pagerank", 0.15), (1, "pagerank_pers1", 0.30), (2, "pagerank_pers3", 0.30), (3, "autovetor", 0.0), (4, "forca", 0.0)]:
            reg(f"grafo_{nm}_w{win or 'todo'}", "grafo", f"{nm} no grafo de coocorrência (janela {win or 'toda'})", k_grafo, win=win, modo=modo, restart=rs)
    inds = [("macd", (12, 26)), ("macd", (5, 13)), ("macd_hist", (12, 26)), ("bollinger", 20), ("bollinger", 50), ("estocastico", 14),
            ("estocastico", 34), ("williams", 14), ("aroon", 25), ("aroon", 50), ("cci", 20), ("cci", 50), ("trix", 15), ("trix", 30),
            ("donchian", 20), ("donchian", 55), ("roc", 10), ("roc", 34), ("aceleracao", 10), ("aceleracao", 30), ("cruzamento", (9, 21)),
            ("cruzamento", (21, 55)), ("preco_sma", 20), ("preco_sma", 100), ("reversao_z", 30), ("reversao_z", 100), ("inclinacao", 20),
            ("inclinacao", 60), ("keltner", 20), ("ichimoku", 0), ("volatilidade", 20), ("hurst_lite", 50), ("obv", 20), ("chaikin", 20),
            ("psar_lite", 30)]
    for base_ in ("q10", "q30", "e05"):
        for ind, p in inds:
            ps = "_".join(map(str, p)) if isinstance(p, tuple) else str(p)
            reg(f"bolsa_{ind}_{base_}_{ps}", "bolsa", f"indicador {ind} aplicado à frequência recente da dezena ({base_})", k_bolsa, ind=ind, base_=base_, p=p)
    for modo in range(6):
        for k in (5, 10):
            reg(f"atraso_vol_m{modo}_k{k}", "atraso", "regularidade dos atrasos passados da dezena", k_gapvol, modo=modo, k=k)
    for w in (64, 128):
        for modo, nm in [(0, "lempel_ziv"), (1, "entropia_bloco3"), (2, "entropia_bloco4"), (3, "trocas")]:
            reg(f"complexidade_{nm}_w{w}", "complexidade", f"{nm} da série da dezena (janela {w})", k_complex, w=w, modo=modo)
    for w in (64, 128, 256):
        for m in (1, 2, 3, 5):
            reg(f"fourier_w{w}_m{m}", "espectro", f"extrapolação de Fourier com {m} componentes (janela {w})", k_fourier, w=w, m=m)
    for s_ in (2, 4, 8, 16, 32):
        for modo in (0, 1):
            reg(f"wavelet_haar_s{s_}_{'dif' if modo == 0 else 'razao'}", "espectro", f"detalhe de Haar na escala {s_}", k_wavelet, s=s_, modo=modo)
    for m in (2, 3, 4, 6, 8, 10, 12):
        for own in (0, 1):
            reg(f"contexto_markov_m{m}_{'propria' if own else 'agrupada'}", "markov",
                f"cadeia de Markov de ordem {m} ({'própria da dezena' if own else 'agrupada'})", k_contexto, m=m, own=own)
    for beta in (0.3, 0.1):
        for modo, nm in [(0, "z"), (1, "prob"), (2, "com_auto")]:
            reg(f"hawkes_mutuo_{nm}_b{beta}", "hawkes", "excitação mútua entre dezenas (Hawkes) com núcleo exponencial", k_hawkes, beta=beta, modo=modo)
    return REG


def preparar_ctx(d, X, D):
    Xf = X.astype(np.float32)
    c = cumul(Xf)
    ctx = dict(D=D, gap=_gapcur(Xf), cal=d["cal"])
    ctx["ecdf_gap"] = _ecdf_gap(Xf)
    ctx["Q"] = {"q10": janela_soma(c, 10) / 10, "q30": janela_soma(c, 30) / 30, "e05": _ewma(Xf, np.float32(0.05))}
    ctx["baldes"] = montar_baldes(d, X, D)
    return c, ctx
