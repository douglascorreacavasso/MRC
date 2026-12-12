# -*- coding: utf-8 -*-
"""MCR · família "EQUAÇÃO FANTASMA" (Claude, 22/11/2026, pedido do doug). Programa FORA do Nerael: só lê sorteios.

O pedido do doug (palavras dele, resumidas):
  • número fantasma NÃO pode ser caso de uma vez só: tem que ser ESTRATÉGICO e pertencer a PERÍODOS QUE SE REPETEM;
  • se um fantasma não basta, é porque faltam SUBVALORES dentro de uma "equação fantasma";
  • o MCR tem que GERAR isso sozinho, APRENDER sozinho e provar com teste honesto (números reais, fora da amostra).

Como este programa faz (cada passo existe no código abaixo):
  1. GERA equações fantasma. Cada equação usa só o que se sabia ANTES do concurso t e dá 1 número g(t):
        pos   = a_i(t−p) + k                       (a i-ésima dezena de p concursos atrás, com subvalor k)
        par   = (a_i ± a_j)(t−p) + k               (soma ou diferença de duas dezenas do mesmo sorteio)
        cruz  = a_i(t−p) ± a_j(t−q) + k            (cruza dois sorteios diferentes)
        agr   = (soma | amplitude | média)(t−p) + k
     ("mod 60" fecha a conta no intervalo 1..60.)  O "k" é o subvalor.
  2. PERÍODOS QUE SE REPETEM: cada equação só vale dentro de uma fase  (concurso mod p = q, p = 2..13)  ou de um calendário
     (dia da semana, mês, fase da lua) ou de um CONTEXTO (soma/paridade/amplitude do sorteio anterior). Tudo isso é decidido antes do
     sorteio. A equação precisa acertar acima do acaso em pelo menos 3 de 4 blocos do treino ("a mesma forma volta").
  3. ACASO EXATO: g(t) é fixado antes do sorteio, então P(g(t) estar entre as 6 sorteadas) = 6/60 = 10 %, conta binomial exata.
  4. APRENDE SOZINHO: as melhores equações do treino geram MUTANTES (lag ±1, ±2; posição ±1; subvalor ±1; troca soma↔diferença;
     cruzamento trocado). O que mutou e subiu vira novo ponto de partida; 3 gerações. Tudo vai para o caderno (nada é esquecido).
  5. PROVA EM 3 PARTES, sem olhar antes da hora: TREINO (primeiros 60 %), VALIDAÇÃO (próximos 20 %), TESTE CEGO (últimos 20 %).
     Só passa para o cego o que passou na validação com correção de Bonferroni pelo número de candidatas levadas.
  6. RÉGUA DO ACASO COMPLETA: o procedimento INTEIRO (gerar + mutar + escolher + validar + cego) roda também em centenas de
     Megas simuladas (sorteio justo). O valor-p da Mega real é a fração das simuladas que "acharam" tanto quanto ela.
  7. CONTROLE POSITIVO: planta uma equação fantasma de verdade numa Mega simulada e mede se o programa a reencontra
     (poder do método). Se ele não achar o que existe, "não achou nada" não vale.
"""
import csv
import itertools
import json
import math
import os
import time

import numpy as np

try:
    from scipy.stats import binom, norm
except Exception:                                     # sem scipy: aproximação normal (sinalizada no relatório)
    binom = norm = None

PERIODOS = tuple(range(2, 14))
LAG_MAX = 13
ARRANQUE = 16                                           # primeiros concursos sem histórico completo ficam fora
P0 = 0.1                                                # 6/60
BLOCOS = 4


def _wrap(x):
    return ((x - 1) % 60) + 1


def p_anel(m):
    """chance de pelo menos 1 dos m números fantasma (distintos) estar entre as 6 sorteadas: 1 − C(60−m,6)/C(60,6)"""
    return 1.0 - math.comb(60 - m, 6) / math.comb(60, 6)


def p0_de(t):
    return P0 if t[0] != "anel" else p_anel(2 * t[1] + 1)


def _sf_binom(hits, n, p0=P0):
    """P(X >= hits), X ~ Binomial(n, p0) — vetorizado"""
    hits = np.asarray(hits, dtype=float)
    n = np.asarray(n, dtype=float)
    if binom is not None:
        return binom.sf(hits - 1, n, p0)
    mu, sd = n * p0, np.sqrt(np.maximum(n * p0 * (1 - p0), 1e-9))
    z = (hits - 0.5 - mu) / sd
    return 0.5 * np.vectorize(math.erfc)(z / math.sqrt(2))


def _z_de_p(p):
    p = np.clip(p, 1e-300, 1.0)
    if norm is not None:
        return norm.isf(p)
    out = np.zeros_like(p)
    for idx, v in np.ndenumerate(p):
        lo, hi = 0.0, 40.0
        for _ in range(60):
            m = (lo + hi) / 2
            if 0.5 * math.erfc(m / math.sqrt(2)) > v:
                lo = m
            else:
                hi = m
        out[idx] = hi
    return out


def z_exato(hits, n, minimo_n=30, p0=P0):
    """z equivalente à cauda binomial exata; -9 onde n é pequeno ou onde não passou do esperado"""
    hits = np.asarray(hits, dtype=float)
    n = np.asarray(n, dtype=float)
    z = _z_de_p(_sf_binom(hits, n, p0))
    z = np.where((n >= minimo_n) & (hits > n * p0), z, -9.0)
    return z


def bonferroni(k, alfa=0.05):
    return float(_z_de_p(np.array([alfa / max(1, k)]))[0])


class Serie:
    """sorteios em matrizes + colunas de fase/contexto (tudo conhecido ANTES de cada concurso)"""

    def __init__(self, sorteios, calendario=None):
        conc = sorted(sorteios)
        self.conc = np.array(conc)
        self.N = len(conc)
        self.S = np.array([sorted(sorteios[c]) for c in conc], dtype=np.int64)          # N × 6
        self.smask = np.zeros((self.N, 61), dtype=bool)
        self.smask[np.arange(self.N)[:, None], self.S] = True
        self.ar = np.arange(self.N)
        self._montar_colunas(calendario or {})

    def _montar_colunas(self, cal):
        nomes, cols = ["todos"], [np.ones(self.N, bool)]
        for p in PERIODOS:
            for q in range(p):
                nomes.append(f"fase {p}:{q}")
                cols.append((self.conc % p) == q)
        for chave, rotulos in cal.items():                  # calendário: dia da semana, mês, fase da lua
            rotulos = np.array([rotulos.get(int(c), "?") for c in self.conc])
            for v in sorted(set(rotulos) - {"?"}):
                nomes.append(f"{chave}={v}")
                cols.append(rotulos == v)
        # contexto: o sorteio ANTERIOR (conhecido antes do concurso t) em classes
        soma = np.roll(self.S.sum(1), 1)
        amp = np.roll(self.S[:, 5] - self.S[:, 0], 1)
        pares = np.roll((self.S % 2 == 0).sum(1), 1)
        for nome, v in (("ctx soma_ant", soma), ("ctx amp_ant", amp)):
            q1, q2 = np.quantile(v[ARRANQUE:], [1 / 3, 2 / 3])
            for rot, m in (("baixa", v <= q1), ("media", (v > q1) & (v <= q2)), ("alta", v > q2)):
                nomes.append(f"{nome}={rot}")
                cols.append(m)
        for rot, m in (("0-2", pares <= 2), ("3", pares == 3), ("4-6", pares >= 4)):
            nomes.append(f"ctx pares_ant={rot}")
            cols.append(m)
        self.col_nomes = nomes
        P = np.array(cols, dtype=bool).T                     # N × C
        P[:ARRANQUE, :] = False
        self.P = P

    def cortes(self, f_tr=0.6, f_va=0.8):
        i1 = int(self.N * f_tr)
        i2 = int(self.N * f_va)
        self.i_tr, self.i_va = i1, i2
        idx = np.arange(self.N)
        self.m_tr = (idx < i1)
        self.m_va = (idx >= i1) & (idx < i2)
        self.m_te = (idx >= i2)
        bl = np.array_split(np.arange(ARRANQUE, i1), BLOCOS)
        self.m_bl = []
        for b in bl:
            m = np.zeros(self.N, bool)
            m[b] = True
            self.m_bl.append(m)
        f = lambda m: (self.P & m[:, None]).astype(np.float32)
        self.Pm = {"tr": f(self.m_tr), "va": f(self.m_va), "te": f(self.m_te)}
        self.Pb = [f(m) for m in self.m_bl]
        self.n = {k: v.sum(0) for k, v in self.Pm.items()}
        self.nb = [v.sum(0) for v in self.Pb]

    # ---------------------------------------------------------------- uma equação -> o número fantasma de cada concurso
    def valores(self, tpl):
        S, N = self.S, self.N
        g = np.zeros(N, dtype=np.int64)
        kind = tpl[0]
        if kind == "pos":
            _, p, i, k = tpl
            g[p:] = S[:N - p, i] + k
        elif kind == "par":
            _, p, i, j, op, k = tpl
            a, b = S[:N - p, i], S[:N - p, j]
            g[p:] = (a + b if op == "+" else np.abs(a - b)) + k
        elif kind == "cruz":
            _, p, q, i, j, op, k = tpl
            m = max(p, q)
            a, b = S[m - p:N - p, i], S[m - q:N - q, j]
            g[m:] = (a + b if op == "+" else np.abs(a - b)) + k
        elif kind == "agr":
            _, p, tipo, k = tpl
            f = {"soma": S.sum(1), "amp": S[:, 5] - S[:, 0], "med": S.sum(1) // 6}[tipo]
            g[p:] = f[:N - p] + k
        g = _wrap(g)
        g[:ARRANQUE] = 0
        return g

    def acertos(self, tpls):
        H = np.zeros((len(tpls), self.N), dtype=np.float32)
        for r, t in enumerate(tpls):
            if t[0] == "anel":                               # equação + SUBVALORES: o fantasma é a faixa g−r..g+r (acerta se qualquer uma sair)
                g = self.valores(t[2])
                h = np.zeros(self.N, bool)
                for k in range(-t[1], t[1] + 1):
                    h |= self.smask[self.ar, _wrap(g + k)]
                H[r] = h
            else:
                H[r] = self.smask[self.ar, self.valores(t)]
        return H


def descrever(t):
    k = lambda v: f"{v:+d}" if v else ""
    if t[0] == "anel":
        return f"[{descrever(t[2])}] com subvalores ±{t[1]}"
    if t[0] == "pos":
        return f"dezena {t[2] + 1} do sorteio t−{t[1]}{k(t[3])}"
    if t[0] == "par":
        return f"(dez {t[2] + 1} {t[4]} dez {t[3] + 1}) do sorteio t−{t[1]}{k(t[5])}"
    if t[0] == "cruz":
        return f"dez {t[3] + 1} de t−{t[1]} {t[5]} dez {t[4] + 1} de t−{t[2]}{k(t[6])}"
    nome = {"soma": "soma", "amp": "amplitude", "med": "média"}[t[2]]
    return f"{nome} do sorteio t−{t[1]}{k(t[3])}"


# ---------------------------------------------------------------- espaço de busca e mutação
def geracao_zero():
    T = []
    for p in range(1, LAG_MAX + 1):
        for i in range(6):
            for k in range(-5, 6):
                T.append(("pos", p, i, k))
        for i, j in itertools.combinations(range(6), 2):
            for op in "+-":
                for k in range(-2, 3):
                    T.append(("par", p, i, j, op, k))
        for tipo in ("soma", "amp", "med"):
            for k in (-2, -1, 0, 1, 2):
                T.append(("agr", p, tipo, k))
    bases = [t for t in T if t[-1] == 0 and t[0] in ("pos", "par", "agr")]
    for b in bases:
        for r in (1, 2):
            T.append(("anel", r, b))
    for p in range(1, 9):
        for q in range(p + 1, 9):
            for i in range(6):
                for j in range(6):
                    for op in "+-":
                        T.append(("cruz", p, q, i, j, op, 0))
    return T


def _lim(v, a, b):
    return a <= v <= b


def mutantes(t):
    out = []
    kind = t[0]
    if kind == "anel":
        _, r, b = t
        out += [("anel", rr, b) for rr in (r - 1, r + 1) if _lim(rr, 1, 3)]
        out += [("anel", r, m) for m in mutantes(b) if m[0] in ("pos", "par", "agr") and m[-1] == 0]
        return out
    d = (-2, -1, 1, 2)
    if kind == "pos":
        _, p, i, k = t
        out += [("pos", p + x, i, k) for x in d if _lim(p + x, 1, LAG_MAX)]
        out += [("pos", p, i + x, k) for x in (-1, 1) if _lim(i + x, 0, 5)]
        out += [("pos", p, i, k + x) for x in d if _lim(k + x, -7, 7)]
        out += [("par", p, min(i, j), max(i, j), op, k) for j in range(6) if j != i for op in "+-"]
    elif kind == "par":
        _, p, i, j, op, k = t
        out += [("par", p + x, i, j, op, k) for x in d if _lim(p + x, 1, LAG_MAX)]
        out += [("par", p, i, j, "-" if op == "+" else "+", k)]
        out += [("par", p, ii, j, op, k) for ii in (i - 1, i + 1) if _lim(ii, 0, 5) and ii != j]
        out += [("par", p, i, jj, op, k) for jj in (j - 1, j + 1) if _lim(jj, 0, 5) and jj != i]
        out += [("par", p, i, j, op, k + x) for x in d if _lim(k + x, -5, 5)]
        out += [("cruz", p, p + x, i, j, op, k) for x in (1, 2) if p + x <= 9]
    elif kind == "cruz":
        _, p, q, i, j, op, k = t
        out += [("cruz", p + x, q, i, j, op, k) for x in (-1, 1) if _lim(p + x, 1, 12) and p + x != q]
        out += [("cruz", p, q + x, i, j, op, k) for x in (-1, 1) if _lim(q + x, 1, 12) and q + x != p]
        out += [("cruz", p, q, i, j, "-" if op == "+" else "+", k)]
        out += [("cruz", p, q, i + x, j, op, k) for x in (-1, 1) if _lim(i + x, 0, 5)]
        out += [("cruz", p, q, i, j + x, op, k) for x in (-1, 1) if _lim(j + x, 0, 5)]
        out += [("cruz", p, q, i, j, op, k + x) for x in (-2, -1, 1, 2)]
    else:
        _, p, tipo, k = t
        out += [("agr", p + x, tipo, k) for x in d if _lim(p + x, 1, LAG_MAX)]
        out += [("agr", p, tt, k) for tt in ("soma", "amp", "med") if tt != tipo]
        out += [("agr", p, tipo, k + x) for x in d if _lim(k + x, -5, 5)]
    return [o for o in out if not (o[0] == "cruz" and o[1] == o[2])]      # cruzamento exige lags diferentes


# ---------------------------------------------------------------- avaliação em lote
def _lote(S, tpls):
    H = S.acertos(tpls)
    p0 = np.array([p0_de(t) for t in tpls])[:, None]
    h_tr = H @ S.Pm["tr"]
    z_tr = z_exato(h_tr, S.n["tr"][None, :], 30, p0)
    nrec = np.zeros_like(z_tr, dtype=np.int32)
    for Pb, nb in zip(S.Pb, S.nb):
        hb = H @ Pb
        zb = np.where(nb[None, :] >= 8, (hb - nb[None, :] * p0) / np.sqrt(np.maximum(nb[None, :] * p0 * (1 - p0), 1e-9)), -9)
        nrec += (zb > 0.5)
    z_tr = np.where(nrec >= 3, z_tr, -9.0)              # só vale se a forma volta em 3 de 4 blocos
    return H, h_tr, z_tr


def procurar(S, geracoes=3, sementes=40, top_global=400, finalistas=30, cad=None, verbose=False):
    t0 = time.time()
    vistos = set()
    banco = []                                           # (z_tr, tpl, col)
    hist_geracoes = []
    total_hip = 0

    def entrar(tpls):
        nonlocal total_hip, banco
        tpls = [t for t in tpls if t not in vistos]
        for t in tpls:
            vistos.add(t)
        if not tpls:
            return 0
        melhor = -9
        for a in range(0, len(tpls), 1500):
            parte = tpls[a:a + 1500]
            H, h_tr, z = _lote(S, parte)
            total_hip += z.size
            idx = np.argwhere(z > 1.5)
            for r, c in idx:
                banco.append((float(z[r, c]), parte[r], int(c)))
            if z.max() > melhor:
                melhor = float(z.max())
            if len(banco) > 4 * top_global:
                banco.sort(key=lambda x: -x[0])
                banco = banco[:top_global]
        return melhor

    m0 = entrar(geracao_zero())
    banco.sort(key=lambda x: -x[0])
    banco = banco[:top_global]
    hist_geracoes.append({"geracao": 0, "equacoes": len(vistos), "melhor_z_treino": round(banco[0][0], 2) if banco else None})
    expandidos = set()
    for g in range(1, geracoes + 1):
        pais = []
        for z, t, c in banco:
            if t not in pais and t not in expandidos:                 # cada equação gera filhos uma vez só (o que já foi expandido não se repete)
                pais.append(t)
            if len(pais) >= sementes:
                break
        expandidos.update(pais)
        filhos = []
        for t in pais:
            filhos += mutantes(t)
        entrar(filhos)
        banco.sort(key=lambda x: -x[0])
        banco = banco[:top_global]
        hist_geracoes.append({"geracao": g, "equacoes_acumuladas": len(vistos), "pais": len(pais), "melhor_z_treino": round(banco[0][0], 2) if banco else None})
    # finalistas distintos por (equação, coluna)
    fin, vistos_f = [], set()
    for z, t, c in banco:
        if (t, c) in vistos_f:
            continue
        vistos_f.add((t, c))
        fin.append((z, t, c))
        if len(fin) >= finalistas:
            break
    res = {"hipoteses_testadas": int(total_hip), "equacoes_geradas": len(vistos), "geracoes": hist_geracoes, "finalistas": []}
    if not fin:
        res.update(melhor_z_validacao=-9.0, passou_validacao=0, passou_cego=0, segundos=round(time.time() - t0, 1))
        return res
    H = S.acertos([t for _, t, _ in fin])
    h_va = H @ S.Pm["va"]
    h_te = H @ S.Pm["te"]
    lim_va = bonferroni(len(fin))
    for r, (z, t, c) in enumerate(fin):
        hv, nv, ht, nt = h_va[r, c], S.n["va"][c], h_te[r, c], S.n["te"][c]
        pz = p0_de(t)
        zv = float(z_exato(hv, nv, 20, pz))
        zt = float(z_exato(ht, nt, 20, pz))
        res["finalistas"].append({"equacao": descrever(t), "tpl": list(t), "periodo": S.col_nomes[c], "z_treino": round(z, 2),
                                  "n_treino": int(S.n["tr"][c]), "acertos_validacao": int(hv), "n_validacao": int(nv),
                                  "esperado_validacao": round(float(nv * pz), 1), "z_validacao": round(zv, 2),
                                  "acertos_cego": int(ht), "n_cego": int(nt), "esperado_cego": round(float(nt * pz), 1), "z_cego": round(zt, 2),
                                  "passou_validacao": bool(zv >= lim_va)})
    sobr = [f for f in res["finalistas"] if f["passou_validacao"]]
    lim_te = bonferroni(len(sobr)) if sobr else bonferroni(1)
    for f in sobr:
        f["passou_cego"] = bool(f["z_cego"] >= lim_te)
    res.update(limite_validacao=round(lim_va, 2), limite_cego=round(lim_te, 2), passou_validacao=len(sobr),
               passou_cego=sum(1 for f in sobr if f.get("passou_cego")), melhor_z_validacao=max(f["z_validacao"] for f in res["finalistas"]),
               z_cego_do_melhor_treino=res["finalistas"][0]["z_cego"], segundos=round(time.time() - t0, 1))
    if cad is not None:
        for f in res["finalistas"]:
            cad.anotar({"id": f"equacao_fantasma:{f['equacao']}|{f['periodo']}", "familia": "equacao_fantasma", "z_treino": f["z_treino"],
                        "z_teste": f["z_validacao"], "passou": f.get("passou_cego", False)})
    return res


# ---------------------------------------------------------------- dados
def ler_sorteios(caminho):
    out = {}
    with open(caminho, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f, delimiter=";"):
            out[int(r["concurso"])] = tuple(sorted(int(r[f"d{i}"]) for i in range(1, 7)))
    return out


def ler_calendario(caminho):
    """dia da semana, mês e fase da lua por concurso (tabela do ASTRAL). Se não existir, segue sem calendário."""
    if not caminho or not os.path.exists(caminho):
        return {}
    cal = {"dia": {}, "mes": {}, "lua": {}}
    with open(caminho, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f, delimiter=";"):
            try:
                c = int(r["concurso"])
            except (ValueError, KeyError):
                continue
            cal["dia"][c] = r.get("dia_semana", "?")
            cal["mes"][c] = r.get("data", "0000-00")[5:7]
            cal["lua"][c] = r.get("lua_fase", "?")
    return cal


def simular(n_conc, conc0, rng):
    return {conc0 + i: tuple(sorted(int(x) for x in rng.choice(np.arange(1, 61), 6, replace=False))) for i in range(n_conc)}


def plantar(sorteios, regra, forca, rng, espalha=0):
    """CONTROLE POSITIVO: dentro da fase da regra, com prob. 'forca' o fantasma da equação é forçado no sorteio"""
    cs = sorted(sorteios)
    d = {c: list(sorteios[c]) for c in cs}
    p_f, q_f = regra["fase"]
    for c in cs:
        if c - 14 < cs[0] or c % p_f != q_f or rng.random() > forca:
            continue
        g = _wrap(regra["f"](d, c) + (int(rng.integers(-espalha, espalha + 1)) if espalha else 0))     # subvalor: o fantasma cai em g±espalha
        if g in d[c]:
            continue
        d[c][int(rng.integers(0, 6))] = g
        d[c].sort()
    return {c: tuple(sorted(v)) for c, v in d.items()}


REGRAS_PLANTADAS = {
    "soma de 2 dezenas do sorteio t-8, só na fase 7:3": {"fase": (7, 3), "f": lambda d, c: _wrap(d[c - 8][1] + d[c - 8][4]),
                                                         "alvo": "(dez 2 + dez 5) do sorteio t−8"},
    "diferença +1 do sorteio t-2, só na fase 5:2": {"fase": (5, 2), "f": lambda d, c: _wrap(abs(d[c - 2][2] - d[c - 2][5]) + 1),
                                                    "alvo": "(dez 3 - dez 6) do sorteio t−2+1"},
    "cruzando t-3 e t-6, só na fase 4:1": {"fase": (4, 1), "f": lambda d, c: _wrap(d[c - 3][0] + d[c - 6][3]),
                                            "alvo": "dez 1 de t−3 + dez 4 de t−6"},
}


def uma_rodada(sorteios, cal, cad=None):
    S = Serie(sorteios, cal)
    S.cortes()
    return procurar(S, cad=cad)


def rodar(d, cad, corte):
    """encaixe em familias_abertas: usa os sorteios detectados"""
    sor = {c: tuple(sorted(s)) for c, s in d["sorteios"].items()}
    if len(sor) < 600:
        return []
    r = uma_rodada(sor, {}, cad)
    return [{"id": "equacao_fantasma", "familia": "equacao_fantasma", "z_treino": r["finalistas"][0]["z_treino"] if r["finalistas"] else 0,
             "z_teste": r["z_cego_do_melhor_treino"] if r["finalistas"] else 0, "passou": bool(r["passou_cego"]), "resumo": {k: v for k, v in r.items() if k != "finalistas"}}]
