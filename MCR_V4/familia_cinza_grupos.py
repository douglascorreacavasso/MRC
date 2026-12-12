# -*- coding: utf-8 -*-
"""MCR · família "CINZA DOS GRUPOS" (Claude, 02/12/2026, feedback do doug sobre a união dos grupos). Fora do Nerael, só leitura.
Para qualquer tabela de LINHAS DE CHUTE (várias fontes por concurso) mede, SEM olhar só o "6 dentro" nem só o "3 dentro":
  1. TONS DE CINZA: 2, 3, 4, 5 e 6 dentro, em cada fonte, em cada par de fontes e em todas juntas (chance exata de cada nível, tamanho a tamanho)
  2. NÚCLEO COMUM: dezenas escolhidas por várias fontes ao mesmo tempo e quantas delas saíram (é o que faz um concurso parecer excepcional)
  3. PEDACINHOS FINOS: pares do sorteio que caem dentro de uma mesma fonte; voto de consenso
  4. ESTABILIDADE DO MÍNIMO: fonte que dá sempre pelo menos 1 (ou 2)
RÉGUA: não confia só na teoria. Cada estatística é refeita com as linhas DESALINHADAS dos sorteios (mesma frequência de cada dezena, sem a ligação linha-sorteio):
um atacante que vicia dezenas (80% de alarme falso nos testes de 02/12) deixa de enganar. p = (b+1)/(S+1) sobre o desalinhamento.
Teste de 02/12: 100 mil ciclos × 20 atacantes por técnica (LEVA_CINZA_02DEZ\\ciclos_20.py)."""
import itertools
import math

import numpy as np

C606 = math.comb(60, 6)


def _tail(k, m):
    return sum(math.comb(k, h) * math.comb(60 - k, 6 - h) / C606 for h in range(m, 7) if h <= k and 6 - h <= 60 - k)


TAIL = np.array([[_tail(k, m) for m in range(7)] for k in range(61)])


def _mask(ns):
    v = np.zeros(61, np.float32)
    for n in ns:
        v[int(n)] = 1
    return v


def estatisticas(U_comb, K, S, V, PC):
    """U_comb (j,c,61) uniões; K (j,c); S (c,61) sorteios; V (c,61) votos; PC (c,61,61) pares cobertos -> dict de escalares/vetores"""
    H = np.einsum("jcn,cn->jc", U_comb, S)
    out = {}
    for m in (2, 3, 4, 5, 6):
        p = TAIL[K.astype(int), m]
        out[f"nivel{m}"] = ((H >= m).sum(1) - p.sum(1)) / np.sqrt((p * (1 - p)).sum(1) + 1e-9)
    nuc = (V >= 3)
    out["nucleo"] = float((S[:, 1:] * nuc[:, 1:]).sum() - nuc.sum() * 0.1)
    out["voto"] = float((S * V).sum() - 0.1 * V.sum())
    out["pares"] = float(sum(((S[c] @ PC[c]) * S[c]).sum() / 2 for c in range(len(S))) - 15 * (PC.sum((1, 2)) / 2 / 1770).sum())
    return out


def rodar(d, cad, corte, desalinhamentos=200):
    chutes = d["chutes"]
    sor = d["sorteios"]
    conc = sorted(c for c in chutes if c in sor and len(chutes[c]) >= 3)
    if len(conc) < 100:
        return []
    fontes = sorted({f for c in conc for f in chutes[c]})
    fontes = [f for f in fontes if sum(1 for c in conc if f in chutes[c]) >= 0.9 * len(conc)][:12]
    if len(fontes) < 3:
        return []
    conc = [c for c in conc if all(f in chutes[c] for f in fontes)]
    n = len(conc)
    G = np.zeros((n, len(fontes), 61), np.float32)
    for i, c in enumerate(conc):
        for j, f in enumerate(fontes):
            G[i, j] = _mask(chutes[c][f])
    S = np.stack([_mask(sor[c]) for c in conc])
    combos = [list(x) for r in (1, 2) for x in itertools.combinations(range(len(fontes)), r)] + [list(range(len(fontes)))]
    U = np.stack([(G[:, c, :].sum(1) > 0).astype(np.float32) for c in combos])
    K = U.sum(2)
    V = G.sum(1)
    PC = np.zeros((n, 61, 61), np.float32)
    for i in range(n):
        for j in range(len(fontes)):
            v = np.flatnonzero(G[i, j])
            PC[i][np.ix_(v, v)] = 1
        np.fill_diagonal(PC[i], 0)
    real = estatisticas(U, K, S, V, PC)
    rng = np.random.default_rng(2)
    nulos = {k: [] for k in real}
    for _ in range(desalinhamentos):
        s = int(rng.integers(5, n - 5))
        e = estatisticas(U, K, np.roll(S, s, axis=0), V, PC)
        for k, v in e.items():
            nulos[k].append(np.max(v) if isinstance(v, np.ndarray) else v)
    ach = []
    for k, v in real.items():
        val = float(np.max(v)) if isinstance(v, np.ndarray) else float(v)
        p = (np.sum(np.array(nulos[k]) >= val) + 1) / (len(nulos[k]) + 1)
        nome = f"cinza_grupos:{k}"
        h = dict(id=nome, familia="cinza_grupos", z_treino=round(val, 2), z_teste=0.0, passou=bool(p <= 0.01), p_desalinhado=round(float(p), 4), fontes=len(fontes), concursos=n)
        if cad is not None:
            cad.anotar(h)
        ach.append(h)
    return ach
