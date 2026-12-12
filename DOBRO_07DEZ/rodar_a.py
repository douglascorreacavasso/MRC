# -*- coding: utf-8 -*-
"""Executa (1) ~250 mil receitas NOVAS (graus 1 a 4) e (2) as receitas ANTIGAS das 100 mil que têm
equivalente executável, no mundo real e em mundos ao acaso. Uso: python rodar_a.py <mundo> [nprocs]"""
import os, sys, time, json, math
os.environ["NUMBA_NUM_THREADS"] = "1"
import numpy as np
import base
import kernels_b as kb
import recipes_a as ra

SIG_ORDER = None
TRS_NEW = ["identidade", "raiz", "quadrado"]
WIN_NEW = [5, 10, 13, 20, 34, 50, 100, 250, 610]
AGG_NEW = ["media", "desvio", "ewma", "slope"]
WIN_MAX = [5, 10, 13, 20, 34, 50, 100]
LAGS1 = [0, 1, 2, 3, 5, 8, 13, 21, 34]
LAGS_ALL = [0, 0, 0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 47, 89]
OPS = ["soma", "dif", "prod", "max", "min", "cond"]
POOL = base.SAIDA / "pool_A.f16"
_W = {}


def contexto(mundo):
    if _W.get("mundo") != mundo:
        d = base.carregar()
        T = d["T"]
        if mundo == 0:
            X, D = d["X"], d["D"]
        else:
            X, D = base.mundo_acaso(T, 5000 + mundo)
        _W.clear()
        _W.update(mundo=mundo, d=d, X=X, D=D, T=T, noise=base.ruido(T), G=ra.sinais(d, X, D), cache={})
    return _W


def chaves_novas(G):
    sig = list(G.keys())
    ks = []
    for s in sig:
        for tr in TRS_NEW:
            for w in WIN_NEW:
                for ag in AGG_NEW:
                    ks.append((s, tr, w, ag))
            for w in WIN_MAX:
                ks.append((s, tr, w, "max"))
    return ks


def construir_grupo(args):
    mundo, grupo, idxs, ks, P, T = args
    W = contexto(mundo)
    G = W["G"]
    mm = np.memmap(POOL, dtype=np.float16, mode="r+", shape=(P, T, 60))
    s, tr = grupo
    Gt = ra.transformar(G[s], tr).astype(np.float32)
    for i in idxs:
        _, _, w, ag = ks[i]
        mm[i] = ra.linha_z16(ra.agregar(Gt, w, ag))
    mm.flush()
    return len(idxs)


def gerar_specs(P, rng_seed=20261207):
    rng = np.random.default_rng(rng_seed)
    specs = []
    for k in range(P):
        for L in LAGS1:
            specs.append(((k, -1, -1, -1), (L, 0, 0, 0), (0, 0, 0)))
    def sorteio(n, grau):
        out = []
        for _ in range(n):
            it = rng.integers(0, P, 4); lg = [int(rng.choice(LAGS_ALL)) for _ in range(4)]
            ops = [int(rng.integers(0, len(OPS))) for _ in range(3)]
            its = list(it[:grau]) + [-1] * (4 - grau)
            specs.append((tuple(int(x) for x in its), tuple(lg), tuple(ops)))
    sorteio(100000, 2); sorteio(60000, 3); sorteio(30000, 4)
    return specs


def combinar(a, b, op):
    if op == 0: return a + b
    if op == 1: return a - b
    if op == 2: return a * b
    if op == 3: return np.maximum(a, b)
    if op == 4: return np.minimum(a, b)
    return a * (b > 0)


def avaliar_lote(args):
    mundo, P, T, specs = args
    W = contexto(mundo)
    mm = np.memmap(POOL, dtype=np.float16, mode="r", shape=(P, T, 60))
    X, noise = W["X"], W["noise"]
    out = np.zeros((len(specs), 8), np.float32)
    for n, (its, lags, ops) in enumerate(specs):
        S = None
        for q in range(4):
            if its[q] < 0: break
            A = kb.shift(np.asarray(mm[its[q]], np.float32), lags[q]) if lags[q] else np.asarray(mm[its[q]], np.float32)
            S = A if S is None else combinar(S, A, ops[q - 1])
        out[n] = ra.resumo_medidas(ra.avaliar_S(S, X, noise), T)
    return out


def rodar_novas(mundo, procs, pool):
    W = contexto(mundo)
    T = W["T"]
    ks = chaves_novas(W["G"])
    P = len(ks)
    t = time.time()
    if not POOL.exists() or POOL.stat().st_size != P * T * 60 * 2:
        np.memmap(POOL, dtype=np.float16, mode="w+", shape=(P, T, 60)).flush()
    grupos = {}
    for i, (s, tr, w, ag) in enumerate(ks):
        grupos.setdefault((s, tr), []).append(i)
    tarefas = [(mundo, g, idxs, ks, P, T) for g, idxs in grupos.items()]
    pool.map(construir_grupo, tarefas, chunksize=1)
    base.log(f"[A m{mundo}] pool de {P} bases pronto em {time.time()-t:.0f}s")
    specs = gerar_specs(P)
    sub = int(os.environ.get('DOBRO_SUB', '1'))
    if sub > 1:
        specs = specs[::sub]
    lote = 1500
    tarefas = [(mundo, P, T, specs[i:i + lote]) for i in range(0, len(specs), lote)]
    Z = np.concatenate(pool.map(avaliar_lote, tarefas, chunksize=1), 0)
    base.log(f"[A m{mundo}] {len(specs)} receitas novas avaliadas em {time.time()-t:.0f}s; max|z_rs|={np.abs(Z[:,0]).max():.2f}")
    return ks, specs, Z


# ---------------------------------------------------------------- receitas antigas
MAPA_FEAT = {"freq_dezena": "X", "eco_lag": "X", "atraso_dezena": "gap", "tempo_desde_ultimo": "gap"}


def carregar_antigas():
    rec = []
    for line in open(base.MCR / "FABRICA_100MIL_04DEZ/RECEITAS_100MIL.jsonl", encoding="utf-8"):
        rec.append(json.loads(line))
    return rec


def tarefa_antiga(args):
    mundo, sig, tr, w, lista = args       # lista: [(idx_receita, agregador, lag)]
    W = contexto(mundo)
    T = W["T"]; X = W["X"]; noise = W["noise"]
    Gt = ra.transformar(W["G"][sig], tr).astype(np.float32)
    saida = []
    por_agg = {}
    for i, ag, lag in lista:
        por_agg.setdefault(ag, []).append((i, lag))
    for ag, itens in por_agg.items():
        A = ra.agregar(Gt, w, ag)
        for i, lag in itens:
            S = kb.shift(A, lag) if lag else A
            saida.append((i, ra.resumo_medidas(ra.avaliar_S(S, X, noise), T)))
    return saida


def rodar_antigas(mundo, procs, pool):
    rec = carregar_antigas()
    t = time.time()
    grupos = {}
    stat = {"total": len(rec), "sem_dezena": 0, "agregador_sem_equivalente": 0, "feature_sem_equivalente": 0, "executadas": 0}
    por_feat = {}
    for i, r in enumerate(rec):
        f = r["feature"]; por_feat[f] = por_feat.get(f, 0) + 1
        if f in ("soma", "soma_digitos", "amplitude", "saltos"):
            stat["sem_dezena"] += 1; continue
        if f not in MAPA_FEAT:
            stat["feature_sem_equivalente"] += 1; continue
        if r["agregador"] not in ra.AGGS_SUPORTADOS:
            stat["agregador_sem_equivalente"] += 1; continue
        grupos.setdefault((MAPA_FEAT[f], r["transformacao"], r["janela"]), []).append((i, r["agregador"], r["lag"]))
        stat["executadas"] += 1
    tarefas = [(mundo, s, tr, w, lst) for (s, tr, w), lst in grupos.items()]
    tarefas.sort(key=lambda a: -a[3])
    res = pool.map(tarefa_antiga, tarefas, chunksize=1)
    idx = []; Z = []
    for lote in res:
        for i, z in lote:
            idx.append(i); Z.append(z)
    Z = np.array(Z, np.float32); idx = np.array(idx)
    base.log(f"[A m{mundo}] {len(idx)} receitas antigas executadas em {time.time()-t:.0f}s; max|z_rs|={np.abs(Z[:,0]).max():.2f}")
    return stat, por_feat, idx, Z


if __name__ == "__main__":
    import multiprocessing as mp
    mundo = int(sys.argv[1]); procs = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    only = sys.argv[3] if len(sys.argv) > 3 else "ambas"
    t = time.time()
    with mp.get_context("spawn").Pool(procs) as pool:
        if only in ("ambas", "novas"):
            ks, specs, Z = rodar_novas(mundo, procs, pool)
            np.save(base.SAIDA / f"A_novas_Z_{mundo}.npy", Z)
            if mundo == 0:
                json.dump(dict(chaves=ks, specs=[[list(s[0]), list(s[1]), list(s[2])] for s in specs]), open(base.SAIDA / "A_novas_specs.json", "w"))
        if only in ("ambas", "antigas"):
            stat, por_feat, idx, Z = rodar_antigas(mundo, procs, pool)
            np.save(base.SAIDA / f"A_antigas_Z_{mundo}.npy", Z); np.save(base.SAIDA / f"A_antigas_idx_{mundo}.npy", idx)
            if mundo == 0:
                json.dump(dict(stat=stat, por_feature=por_feat), open(base.SAIDA / "A_antigas_auditoria.json", "w"), ensure_ascii=False, indent=1)
    base.log(f"[A m{mundo}] FIM em {time.time()-t:.0f}s")
