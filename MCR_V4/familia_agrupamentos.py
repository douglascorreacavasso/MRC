# -*- coding: utf-8 -*-
"""MCR · família "AGRUPAMENTOS" (Claude, 22/11/2026, pedido do doug). Programa FORA do Nerael: só lê sorteios.

Pergunta: existem GRUPOS de dezenas que saem juntos, ou CLASSES de dezenas que saem mais, ou REPETIÇÕES de sorteios antigos,
que valem em PERÍODOS QUE SE REPETEM (fase de concurso, calendário, contexto do sorteio anterior) e se sustentam fora da amostra?
Mesma disciplina da família "equação fantasma" (e a mesma divisão treino 60 % / validação 20 % / teste cego 20 %):

  1. GERA hipóteses de 3 tipos:
       co   : o grupo G de dezenas (pares na geração 0) sai INTEIRO no mesmo sorteio.      Acaso EXATO: C(60−m, 6−m)/C(60,6) (binomial)
       cls  : quantas dezenas do sorteio caem numa CLASSE (década, terminação, paridade, terço, moldura, primos, Fibonacci…)
              acaso: hipergeométrico (média 6·|classe|/60)
       rep  : quantas dezenas repetem o sorteio de t−p (p = 1..13) ou qualquer sorteio dos últimos w concursos (w = 2..8)
              acaso: hipergeométrico (média conta exata por concurso)
  2. PERÍODOS: cada hipótese é medida em cada coluna de período (todos, concurso mod p = q, dia da semana, mês, fase da Lua, contexto do
     sorteio anterior). A mesma forma tem que aparecer em ≥ 3 de 4 blocos do treino (recorrência).
  3. APRENDE: os melhores grupos CRESCEM (par → trio → quarteto → quinteto: o que sustenta ganha mais uma dezena) e as classes/trocas
     de membro mutam. Tudo vai para o caderno.
  4. PROVA: treino → validação (Bonferroni pelos finalistas) → teste cego (Bonferroni pelos sobreviventes). A régua do acaso completa é o
     procedimento INTEIRO rodado em centenas de Megas simuladas (rodar_agrupamentos.py), mais controle positivo com grupo plantado.
"""
import itertools
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import familia_equacao_fantasma as EQ                       # reaproveita Serie (colunas de período), z exato e Bonferroni

P = EQ.P0
PRIMOS = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59}
FIBO = {1, 2, 3, 5, 8, 13, 21, 34, 55}
QUADRADOS = {1, 4, 9, 16, 25, 36, 49}


def classes():
    c = {}
    for d in range(6):
        c[f"década {10 * d + 1}-{10 * d + 10}"] = set(range(10 * d + 1, 10 * d + 11))
    for t in range(10):
        c[f"termina em {t}"] = {n for n in range(1, 61) if n % 10 == t}
    c["pares"] = {n for n in range(1, 61) if n % 2 == 0}
    c["múltiplos de 3"] = {n for n in range(1, 61) if n % 3 == 0}
    c["múltiplos de 5"] = {n for n in range(1, 61) if n % 5 == 0}
    c["primos"] = PRIMOS
    c["fibonacci"] = FIBO
    c["quadrados"] = QUADRADOS
    c["terço baixo 1-20"] = set(range(1, 21))
    c["terço médio 21-40"] = set(range(21, 41))
    c["terço alto 41-60"] = set(range(41, 61))
    c["moldura do volante"] = {n for n in range(1, 61) if (n - 1) // 10 in (0, 5) or (n - 1) % 10 in (0, 9)}
    c["colunas 1-5"] = {n for n in range(1, 61) if (n - 1) % 10 < 5}
    for r in range(10):
        c[f"coluna {r + 1}"] = {n for n in range(1, 61) if (n - 1) % 10 == r}
    return c


def p_grupo(m):
    return math.comb(60 - m, 6 - m) / math.comb(60, 6)


class Agrup:
    def __init__(self, S):
        self.S = S
        self.N = S.N
        self.cls = classes()
        self.nomes_cls = list(self.cls)
        # contagens por concurso (cls) e matrizes de repetição (rep); média/variância exatas por concurso
        self.x_cnt, self.mu_cnt, self.var_cnt, self.rot_cnt = [], [], [], []
        for nome, conj in self.cls.items():
            m = np.zeros(61, bool)
            m[list(conj)] = True
            x = (S.smask & m[None, :]).sum(1).astype(np.float64)
            self._cnt(("cls", nome), x, np.full(self.N, 6 * len(conj) / 60), np.full(self.N, self._v(len(conj))))
        for p in range(1, 14):
            x = np.zeros(self.N)
            u = np.zeros(self.N)
            x[p:] = (S.smask[p:] & S.smask[:-p]).sum(1)
            u[p:] = 6
            self._cnt(("rep", "p", p), x, 6 * u / 60, self._vv(u))
        for w in range(2, 9):
            x = np.zeros(self.N)
            u = np.zeros(self.N)
            for t in range(w, self.N):
                uni = S.smask[t - w:t].any(0)
                u[t] = uni.sum()
                x[t] = (S.smask[t] & uni).sum()
            self._cnt(("rep", "w", w), x, 6 * u / 60, self._vv(u))
        self.X = np.array(self.x_cnt, dtype=np.float32)
        self.MU = np.array(self.mu_cnt, dtype=np.float32)
        self.V = np.array(self.var_cnt, dtype=np.float32)

    @staticmethod
    def _v(u):
        return 6 * (u / 60) * (1 - u / 60) * (54 / 59)

    def _vv(self, u):
        return 6 * (u / 60) * (1 - u / 60) * (54 / 59)

    def _cnt(self, rot, x, mu, v):
        self.rot_cnt.append(rot)
        self.x_cnt.append(x)
        self.mu_cnt.append(mu)
        self.var_cnt.append(v)

    # --------------------------------------------------------------- hipóteses "co" (grupo de dezenas juntas)
    def eventos_co(self, grupos):
        A = np.ones((len(grupos), self.N), dtype=np.float32)
        for r, g in enumerate(grupos):
            m = self.S.smask[:, g[0]].copy()
            for n in g[1:]:
                m &= self.S.smask[:, n]
            A[r] = m
        return A

    def lote_co(self, grupos):
        S = self.S
        A = self.eventos_co(grupos)
        p0 = np.array([p_grupo(len(g)) for g in grupos])[:, None]
        h_tr = A @ S.Pm["tr"]
        z = EQ.z_exato(h_tr, S.n["tr"][None, :], 30, p0)
        rec = np.zeros(z.shape, dtype=np.int32)
        for Pb, nb in zip(S.Pb, S.nb):
            hb = A @ Pb
            rec += (hb > nb[None, :] * p0) & (nb[None, :] >= 8)             # evento raro: precisa passar do esperado (≥1 ocorrência) no bloco
        return np.where(rec >= 3, z, -9.0), A, p0[:, 0]

    def lote_cnt(self):
        S = self.S
        h = self.X @ S.Pm["tr"]
        mu = self.MU @ S.Pm["tr"]
        var = self.V @ S.Pm["tr"]
        z = np.where((S.n["tr"][None, :] >= 30) & (h > mu), (h - 0.5 - mu) / np.sqrt(np.maximum(var, 1e-9)), -9.0)
        rec = np.zeros(z.shape, dtype=np.int32)
        for Pb, nb in zip(S.Pb, S.nb):
            hb, mb, vb = self.X @ Pb, self.MU @ Pb, self.V @ Pb
            rec += np.where(nb[None, :] >= 8, (hb - mb) / np.sqrt(np.maximum(vb, 1e-9)) > 0.5, False)
        return np.where(rec >= 3, z, -9.0)

    def z_fora(self, tipo, ident, c, split):
        """z de um candidato num split ('va' ou 'te'), sem selecionar nada"""
        S = self.S
        n = S.n[split][c]
        if tipo == "co":
            A = self.eventos_co([ident])
            h = float((A @ S.Pm[split])[0, c])
            return float(EQ.z_exato(h, n, 20, p_grupo(len(ident)))), h, float(n * p_grupo(len(ident)))
        i = self.rot_cnt.index(ident)
        h = float(self.X[i] @ S.Pm[split][:, c])
        mu = float(self.MU[i] @ S.Pm[split][:, c])
        var = float(self.V[i] @ S.Pm[split][:, c])
        z = (h - 0.5 - mu) / math.sqrt(max(var, 1e-9)) if (n >= 20 and h > mu) else -9.0
        return z, h, mu


def _desc(tipo, ident):
    if tipo == "co":
        return "dezenas " + "-".join(f"{n:02d}" for n in ident) + " saem juntas"
    if ident[0] == "cls":
        return f"dezenas na classe «{ident[1]}»"
    return f"repetem o sorteio de t−{ident[2]}" if ident[1] == "p" else f"repetem algum dos últimos {ident[2]} sorteios"


def procurar(S, geracoes=3, pais_co=60, top_global=300, finalistas=30, cad=None):
    t0 = time.time()
    G = Agrup(S)
    vistos = set()
    banco = []                                                    # (z, tipo, ident, coluna)
    total = 0

    def juntar(lista):
        nonlocal banco
        banco += lista
        banco.sort(key=lambda x: -x[0])
        banco = banco[:top_global]

    pares = [g for g in itertools.combinations(range(1, 61), 2)]
    for g in pares:
        vistos.add(g)

    def avaliar_co(grupos):
        nonlocal total
        out = []
        for a in range(0, len(grupos), 1200):
            parte = grupos[a:a + 1200]
            z, _, _ = G.lote_co(parte)
            total += z.size
            for r, c in np.argwhere(z > 1.5):
                out.append((float(z[r, c]), "co", parte[r], int(c)))
        juntar(out)

    avaliar_co(pares)
    zc = G.lote_cnt()
    total += zc.size
    juntar([(float(zc[r, c]), "cnt", G.rot_cnt[r], int(c)) for r, c in np.argwhere(zc > 1.5)])
    hist = [{"geracao": 0, "hipoteses": total, "melhor_z_treino": round(banco[0][0], 2) if banco else None}]
    expandidos = set()
    for g in range(1, geracoes + 1):
        paisl = []
        for z, tipo, ident, c in banco:
            if tipo == "co" and ident not in expandidos and len(ident) < 5:
                paisl.append(ident)
            if len(paisl) >= pais_co:
                break
        expandidos.update(paisl)
        filhos = []
        for pg in paisl:
            for n in range(1, 61):
                if n not in pg:
                    novo = tuple(sorted(pg + (n,)))
                    if novo not in vistos:
                        vistos.add(novo)
                        filhos.append(novo)
        avaliar_co(filhos)
        hist.append({"geracao": g, "pais": len(paisl), "grupos_novos": len(filhos), "hipoteses": total, "melhor_z_treino": round(banco[0][0], 2) if banco else None})
    fin, vf = [], set()
    for z, tipo, ident, c in banco:
        if (tipo, ident, c) in vf:
            continue
        vf.add((tipo, ident, c))
        fin.append((z, tipo, ident, c))
        if len(fin) >= finalistas:
            break
    res = {"hipoteses_testadas": int(total), "geracoes": hist, "finalistas": []}
    if not fin:
        res.update(melhor_z_validacao=-9.0, passou_validacao=0, passou_cego=0, segundos=round(time.time() - t0, 1))
        return res
    lim_va = EQ.bonferroni(len(fin))
    for z, tipo, ident, c in fin:
        zv, hv, ev = G.z_fora(tipo, ident, c, "va")
        zt, ht, et = G.z_fora(tipo, ident, c, "te")
        res["finalistas"].append({"padrao": _desc(tipo, ident), "ident": list(ident) if tipo == "co" else list(map(str, ident)), "periodo": S.col_nomes[c],
                                  "z_treino": round(z, 2), "z_validacao": round(zv, 2), "obs_validacao": round(hv, 1), "esperado_validacao": round(ev, 2),
                                  "z_cego": round(zt, 2), "obs_cego": round(ht, 1), "esperado_cego": round(et, 2), "passou_validacao": bool(zv >= lim_va)})
    sobr = [f for f in res["finalistas"] if f["passou_validacao"]]
    lim_te = EQ.bonferroni(len(sobr)) if sobr else EQ.bonferroni(1)
    for f in sobr:
        f["passou_cego"] = bool(f["z_cego"] >= lim_te)
    res.update(limite_validacao=round(lim_va, 2), limite_cego=round(lim_te, 2), passou_validacao=len(sobr),
               passou_cego=sum(1 for f in sobr if f.get("passou_cego")), melhor_z_validacao=max(f["z_validacao"] for f in res["finalistas"]),
               segundos=round(time.time() - t0, 1))
    if cad is not None:
        for f in res["finalistas"]:
            cad.anotar({"id": f"agrupamento:{f['padrao']}|{f['periodo']}", "familia": "agrupamento", "z_treino": f["z_treino"], "z_teste": f["z_validacao"],
                        "passou": f.get("passou_cego", False)})
    return res


def uma_rodada(sorteios, cal, cad=None):
    S = EQ.Serie(sorteios, cal)
    S.cortes()
    return procurar(S, cad=cad)


def plantar_grupo(sorteios, grupo, fase, forca, rng):
    """CONTROLE POSITIVO: na fase (p,q), com prob. 'forca' o grupo inteiro é forçado dentro do sorteio"""
    d = {c: list(v) for c, v in sorteios.items()}
    for c in sorted(d):
        if c % fase[0] != fase[1] or rng.random() > forca:
            continue
        resto = [n for n in d[c] if n not in grupo]
        rng.shuffle(resto)
        d[c] = sorted(list(grupo) + resto[:6 - len(grupo)])
    return {c: tuple(v) for c, v in d.items()}


def rodar(d, cad, corte):
    sor = {c: tuple(sorted(s)) for c, s in d["sorteios"].items()}
    if len(sor) < 600:
        return []
    r = uma_rodada(sor, {}, cad)
    return [{"id": "agrupamentos", "familia": "agrupamentos", "z_treino": r["finalistas"][0]["z_treino"] if r["finalistas"] else 0,
             "z_teste": r["finalistas"][0]["z_cego"] if r["finalistas"] else 0, "passou": bool(r["passou_cego"]),
             "resumo": {k: v for k, v in r.items() if k != "finalistas"}}]
