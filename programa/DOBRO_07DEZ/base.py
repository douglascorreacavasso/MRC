# -*- coding: utf-8 -*-
"""MCR · DOBRO 07/12 — base comum (dados, avaliação exata, mundos ao acaso).

Autoria: Claude (07/12/2026). Tudo aqui só usa informação até t-1 para prever t.
Convenção: t = índice 0..T-1 (concurso = t+1). Posto 0 = dezena mais bem colocada.
"""
from __future__ import annotations
import csv, json, math, os
from datetime import date
from pathlib import Path
import numpy as np
from numba import njit, prange

MCR = Path(r"E:\PROJETOS\MCR - padro de dados massivos")
SAIDA = MCR / "DOBRO_07DEZ"
T0 = 500            # primeiros 500 concursos = aquecimento (não entram na medida)

# ------------------------------------------------------------------ dados
def _csv(path, delim=None):
    txt = open(path, encoding="utf-8-sig", newline="").read().splitlines()
    if delim is None:
        delim = ";" if ";" in txt[0] else ","
    return list(csv.reader(txt, delimiter=delim))

def carregar():
    s = _csv(MCR / "MEGA_REAL/entradas/real/sorteios.csv", ";")[1:]
    s = sorted(((int(r[0]), sorted(int(x) for x in r[1:7])) for r in s), key=lambda z: z[0])
    T = len(s)
    assert [c for c, _ in s] == list(range(1, T + 1)), "concursos fora de sequência"
    D = np.array([d for _, d in s], dtype=np.int16)          # T×6 (1..60)
    X = np.zeros((T, 60), np.uint8)
    for t in range(T):
        X[t, D[t] - 1] = 1
    # calendário (sabido com antecedência)
    m = _csv(MCR / "ASTRAL_X_MEGA/MAPA_SORTE_06DEZ/mapas_sorte.csv", ";")
    cab = m[0]; ic = cab.index("data")
    datas = [date.fromisoformat(r[ic]) for r in m[1:T + 1]]
    cal = dict(
        ano=np.array([d.year for d in datas]), mes=np.array([d.month for d in datas]),
        dia=np.array([d.day for d in datas]), dsem=np.array([d.weekday() for d in datas]),
        doy=np.array([d.timetuple().tm_yday for d in datas]), ord=np.array([d.toordinal() for d in datas]),
    )
    # astral detalhado (143 colunas, concursos 1..3095)
    a = _csv(MCR / "RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv")
    ac = {h: i for i, h in enumerate(a[0])}
    astral = {}
    for h, i in ac.items():
        if h == "concurso":
            continue
        try:
            v = np.array([float(r[i]) if r[i] != "" else np.nan for r in a[1:T + 1]], dtype=np.float64)
        except ValueError:
            continue
        astral[h] = v
    # mapas de sorte (longitudes brutas, inclui Asc/MC/Parte da Fortuna)
    lon = {}
    mh = {h: i for i, h in enumerate(cab)}
    for h in ["sol_lon", "lua_lon", "mer_lon", "ven_lon", "mar_lon", "jup_lon", "sat_lon", "ura_lon",
              "net_lon", "plu_lon", "nod_lon", "asc_lon", "mc_lon", "parte_fortuna_lon"]:
        lon[h] = np.array([float(r[mh[h]]) for r in m[1:T + 1]])
    # signo do Codex (só céu): id do signo vencedor
    try:
        sg = _csv(MCR / "SIGNO_SORTE_HOLDOUT10_06DEZ/MAPA_SIGNOS_POR_CONCURSO.csv")
        sh = {h: i for i, h in enumerate(sg[0])}
        sid = np.full(T, -1)
        for r in sg[1:]:
            c = int(r[sh["concurso"]]) - 1
            if 0 <= c < T:
                sid[c] = int(r[sh["signo_id"]])
        astral["codex_signo_id"] = sid.astype(float)
    except Exception:
        pass
    # acumulou / ganhadores (calculos até 3033, JSON da Caixa depois)
    acum = np.full(T, np.nan); g6 = np.full(T, np.nan); g5 = np.full(T, np.nan)
    c = _csv(MCR / "MEGA_REAL/entradas/real/calculos.csv", ";")
    ch = {h: i for i, h in enumerate(c[0])}
    for r in c[1:]:
        k = int(r[0]) - 1
        if 0 <= k < T:
            for arr, nome in ((acum, "acumulou"), (g6, "ganhadores_6"), (g5, "ganhadores_5")):
                if r[ch[nome]] != "":
                    arr[k] = float(r[ch[nome]])
    for k in range(T):
        f = MCR / "MEGA_REAL/caixa_json" / f"{k + 1}.json"
        if f.exists() and np.isnan(g6[k]):
            j = json.load(open(f, encoding="utf-8"))
            acum[k] = 1.0 if j.get("acumulado") else 0.0
            for fx in j.get("listaRateioPremio") or []:
                if fx.get("faixa") == 1: g6[k] = fx.get("numeroDeGanhadores")
                if fx.get("faixa") == 2: g5[k] = fx.get("numeroDeGanhadores")
    return dict(T=T, D=D, X=X, cal=cal, astral=astral, lon=lon, acum=acum, g6=g6, g5=g5)

# --------------------------------------------------------------- avaliação
@njit(parallel=True, cache=True)
def postos(S, noise):
    """Posto de cada dezena (0 = melhor) por concurso; empate desfeito por 'noise' (fixo)."""
    T = S.shape[0]
    R = np.empty((T, 60), np.uint8)
    for t in prange(T):
        for j in range(60):
            sj = S[t, j]
            if sj != sj:
                sj = -1e30
            r = 0
            for i in range(60):
                si = S[t, i]
                if si != si:
                    si = -1e30
                if si > sj or (si == sj and noise[t, i] > noise[t, j]):
                    r += 1
            R[t, j] = r
    return R

@njit(cache=True)
def _medidas(R, X, t0):
    T = R.shape[0]
    rs = np.zeros(T, np.int32); h6 = np.zeros(T, np.int8); h10 = np.zeros(T, np.int8); h20 = np.zeros(T, np.int8)
    for t in range(t0, T):
        a = 0; b = 0; c = 0; d = 0
        for j in range(60):
            if X[t, j]:
                r = R[t, j]
                a += r
                if r < 6: b += 1
                if r < 10: c += 1
                if r < 20: d += 1
        rs[t] = a; h6[t] = b; h10[t] = c; h20[t] = d
    return rs, h6, h10, h20

def medir(R, X, t0=T0):
    return _medidas(R, X, t0)

# estatísticas exatas (hipergeométrica; 6 sorteadas de 60)
MU_RS = 6 * 29.5
VAR_RS = 6 * (60 ** 2 - 1) / 12 * (54 / 59)
MU = {6: 0.6, 10: 1.0, 20: 2.0}
VAR = {6: 6 * 0.1 * 0.9 * (54 / 59), 10: 10 * 0.1 * 0.9 * (50 / 59), 20: 20 * 0.1 * 0.9 * (40 / 59)}

def zs(rs, h6, h10, h20, a, b):
    """z de um trecho [a,b) — positivo = melhor que o acaso."""
    n = b - a
    z_rs = -(rs[a:b].sum() - n * MU_RS) / math.sqrt(n * VAR_RS)
    z6 = (h6[a:b].sum() - n * MU[6]) / math.sqrt(n * VAR[6])
    z10 = (h10[a:b].sum() - n * MU[10]) / math.sqrt(n * VAR[10])
    z20 = (h20[a:b].sum() - n * MU[20]) / math.sqrt(n * VAR[20])
    return z_rs, z6, z10, z20

def ruido(T, seed=7):
    return np.random.default_rng(seed).random((T, 60)).astype(np.float32)

def mundo_acaso(T, seed):
    """Mega simulada: 6 de 60 ao acaso, mesmo número de concursos."""
    rng = np.random.default_rng(seed)
    X = np.zeros((T, 60), np.uint8)
    for t in range(T):
        X[t, rng.choice(60, 6, replace=False)] = 1
    D = np.array([np.flatnonzero(X[t]) + 1 for t in range(T)], dtype=np.int16)
    return X, D

def log(msg, arq="progresso.log"):
    with open(SAIDA / arq, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg, flush=True)
