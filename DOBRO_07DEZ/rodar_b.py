# -*- coding: utf-8 -*-
"""Roda a camada B (2.031 técnicas) no mundo REAL e em mundos AO ACASO (mesmo pipeline, mesmas escolhas),
com comitê andando para frente (escolhe só com o passado). Guarda estatísticas por técnica."""
import os, sys, time, json, math
os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np
from numba import njit
import base
import kernels_b as kb

T0 = base.T0


@njit(cache=True)
def _comite(R, cs, N, m, modo, t_ini, t0):
    K, T, _ = R.shape
    S = np.zeros((T, 60), np.float32)
    absv = np.empty(K)
    m = min(m, K)
    for t in range(t_ini, T):
        lo = t0 if N == 0 else max(t - N, t0)
        for k in range(K):
            absv[k] = abs(cs[k, t] - cs[k, lo])
        idx = np.argsort(-absv)[:m]
        for q in range(m):
            k = idx[q]
            perf = cs[k, t] - cs[k, lo]
            sg = 1.0 if perf < 0 else -1.0       # rs menor = melhor
            for j in range(60):
                r = R[k, t, j]
                if modo == 0:
                    S[t, j] += sg * (59 - r)
                else:
                    if sg > 0 and r < 20:
                        S[t, j] += 1.0
                    if sg < 0 and r >= 40:
                        S[t, j] += 1.0
    return S


def avaliar_comites(R, med, X, noise):
    K, T, _ = R.shape
    rs = med[:, 0, :].astype(np.float64)
    cs = np.zeros((K, T + 1))
    cs[:, 1:] = np.cumsum(np.where(np.arange(T)[None, :] >= T0, rs - base.MU_RS, 0.0), axis=1)
    t_ini = T0 + 300
    out = []
    for N in (100, 300, 1000, 0):
        for m in (1, 5, 20, 100):
            for modo in (0, 1):
                S = _comite(R, cs, N, m, modo, t_ini, T0)
                Rk = base.postos(S, noise)
                a = base.medir(Rk, X, t_ini)
                z = base.zs(*a, t_ini, T)
                z10 = base.zs(*a, T - 10, T)
                out.append(dict(N=N, m=m, modo=modo, z_rs=float(z[0]), z6=float(z[1]), z10=float(z[2]), z20=float(z[3]),
                                ult10_h6=int(a[1][T - 10:].sum()), ult10_h20=int(a[3][T - 10:].sum()), ult10_z_rs=float(z10[0])))
    return out


def estat_tecnicas(med, T):
    K = med.shape[0]
    mid = T0 + (T - T0) // 2
    Z = np.zeros((K, 8), np.float32)   # z_rs,z6,z10,z20, z_rs h1, z_rs h2, z_rs ult10, h6 ult10
    for k in range(K):
        a = (med[k, 0], med[k, 1], med[k, 2], med[k, 3])
        z = base.zs(*a, T0, T)
        Z[k, :4] = z
        Z[k, 4] = base.zs(*a, T0, mid)[0]
        Z[k, 5] = base.zs(*a, mid, T)[0]
        Z[k, 6] = base.zs(*a, T - 10, T)[0]
        Z[k, 7] = a[1][T - 10:].sum()
    return Z


def mundo(args):
    idx, guardar = args
    t = time.time()
    d = base.carregar()
    T = d["T"]
    noise = base.ruido(T)
    if idx == 0:
        X, D = d["X"], d["D"]
    else:
        X, D = base.mundo_acaso(T, 1000 + idx)
    c, ctx = kb.preparar_ctx(d, X, D)
    reg = kb.construir_registro(ctx["baldes"])
    lim = int(os.environ.get("DOBRO_LIM", "0"))
    if lim:
        reg = reg[::max(1, len(reg) // lim)][:lim]
    K = len(reg)
    R = np.zeros((K, T, 60), np.uint8)
    med = np.zeros((K, 4, T), np.int16)
    for k, (nome, fam, desc, fn, kw) in enumerate(reg):
        try:
            S = np.nan_to_num(np.asarray(fn(c, X, ctx, **kw), np.float32), nan=0.0, posinf=1e6, neginf=-1e6)
            Rk = base.postos(S, noise)
        except Exception as e:
            print("ERRO", idx, nome, repr(e), flush=True)
            Rk = np.tile(np.arange(60, dtype=np.uint8), (T, 1))
        R[k] = Rk
        a = base.medir(Rk, X)
        med[k, 0], med[k, 1], med[k, 2], med[k, 3] = a
        if k % 400 == 0:
            base.log(f"[B mundo {idx}] {k}/{K} ({time.time()-t:.0f}s)")
    Z = estat_tecnicas(med, T)
    com = avaliar_comites(R, med, X, noise)
    if guardar:
        np.save(base.SAIDA / "B_R_real.npy", R)
        np.save(base.SAIDA / "B_med_real.npy", med)
        cat = []
        for r in reg:
            cat.append(dict(nome=r[0], familia=r[1], descricao=r[2],
                            params={k: (v if isinstance(v, (int, float, str)) else str(v)[:60]) for k, v in r[4].items()}))
        json.dump(cat, open(base.SAIDA / "B_catalogo.json", "w", encoding="utf-8"), ensure_ascii=False, default=str)
    base.log(f"[B mundo {idx}] PRONTO em {time.time()-t:.0f}s: max|z_rs|={np.abs(Z[:,0]).max():.2f}, max|z20|={np.abs(Z[:,3]).max():.2f}")
    return idx, Z, com, [r[0] for r in reg]


if __name__ == "__main__":
    import multiprocessing as mp
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 14
    A0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    base.log(f"[B] início: real + {W} mundos ao acaso, {procs} processos")
    tarefas = ([(0, True)] if A0 == 1 else []) + [(i, False) for i in range(A0, W + 1)]
    with mp.get_context("spawn").Pool(procs) as pool:
        for idx, Z, com, nomes in pool.imap_unordered(mundo, tarefas):
            np.save(base.SAIDA / f"B_Z_{idx}.npy", Z)
            json.dump(com, open(base.SAIDA / f"B_comite_{idx}.json", "w"), default=float)
            if idx == 0:
                json.dump(nomes, open(base.SAIDA / "B_nomes.json", "w", encoding="utf-8"), ensure_ascii=False)
    base.log("[B] TODOS OS MUNDOS PRONTOS")
