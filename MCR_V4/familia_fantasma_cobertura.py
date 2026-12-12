# -*- coding: utf-8 -*-
"""MCR · família "FANTASMA ESTRATÉGICO NA COBERTURA" (Claude, 22/11/2026, pedido do doug).

O grupinho de 2940–2950: 3 ou 4 linhas de chute (técnicas diferentes) cuja UNIÃO (~20 números) contém as 6 sorteadas.
Quando a união não fecha, o que sobra são os NÚMEROS FANTASMAS (os que faltaram). O doug pediu:
  • fantasma não pode ser número que só acontece uma vez: tem que ser ESTRATÉGICO, gerado por uma regra que vale em períodos que se repetem;
  • se não bastar, faltam SUBVALORES dentro de uma "equação fantasma" (somas e diferenças de números de sorteios anteriores);
  • o programa tem que GERAR isso sozinho, aprender (o que quase passou vira ponto de partida) e provar fora da amostra.
Como este programa faz isso:
  1. GRUPOS: varre todas as uniões de 3 e 4 técnicas (bitmask + popcount, ~36 mil grupos) e fica com os melhores NO TREINO.
  2. GERADORES DE FANTASMA (cada um produz poucos números por concurso, só com o que se sabia ANTES do concurso):
       lag_p_pos  = a i-ésima dezena do sorteio de t−p (p = 1..13, i = 1..6)
       lag_p_todos = as 6 dezenas do sorteio de t−p
       soma/dif   = (a_i ± a_j) do sorteio de t−p   ← os SUBVALORES da equação fantasma
       fase_p     = para cada fase (t mod p), as dezenas que mais saíram NAQUELA fase no treino e não estão na união (aprendido, congelado)
       vizinhos   = ± k nos subvalores dos que quase passaram (aprendizado: o "quase" ganha vizinhos)
  3. RÉGUA EXATA DO ACASO: a união U' (grupo + fantasma) é decidida ANTES do sorteio, então a chance de fechar é C(|U'|,6)/C(60,6) por concurso.
     z = (fechou − esperado)/desvio. Sem simulação: conta exata.
  4. RECORRÊNCIA: o treino é cortado em 4 blocos de períodos; só vale se o ganho aparece em pelo menos 3 dos 4 (a regra "pertence a períodos que se repetem").
  5. PROVA: o melhor do treino é CONGELADO e medido nos concursos nunca vistos (depois do corte), com correção de Bonferroni pelo que foi levado ao teste.
  6. CONTROLE: o mesmo procedimento roda nas Megas SIMULADAS (mesmas linhas de chute, sorteios ao acaso). Se as simuladas "acham" tanto quanto a real, é acaso.
Tudo (cada hipótese) vai para o caderno hipoteses.jsonl; nada é esquecido. Programa fora do Nerael; só lê dados."""
import csv
import itertools
import json
import math
import os
import sys
import time
from collections import defaultdict

import numpy as np

C606 = math.comb(60, 6)
PROB = np.array([math.comb(n, 6) / C606 if n >= 6 else 0.0 for n in range(61)])
LAGS = tuple(range(1, 14))
FASES = (2, 3, 4, 5, 6, 7, 8, 10, 12, 13)
BLOCOS = 4


def mascara(s):
    m = 0
    for n in s:
        m |= 1 << int(n)
    return m


def _pop(a):
    return np.bitwise_count(a).astype(np.int64)


def ler_chutes(caminho):
    ch = defaultdict(dict)
    with open(caminho, encoding="utf-8-sig", errors="ignore") as f:
        for r in csv.DictReader(f):
            try:
                ns = frozenset(int(r[f"n{i}"]) for i in range(1, 7) if r.get(f"n{i}"))
            except ValueError:
                continue
            if len(ns) == 6:
                ch[int(r["concurso"])][r["estrategia"]] = ns
    return ch


def ler_sorteios(caminho):
    so = {}
    with open(caminho, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f, delimiter=";"):
            so[int(r["concurso"])] = tuple(sorted(int(r[f"d{i}"]) for i in range(1, 7)))
    return so


class Dados:
    """chutes e sorteios alinhados em arrays de máscaras"""

    def __init__(self, chutes, sorteios, minimo_fontes=25):
        conc = sorted(c for c in chutes if c in sorteios and len(chutes[c]) >= minimo_fontes and c > 20)
        cont = defaultdict(int)
        for c in conc:
            for t in chutes[c]:
                cont[t] += 1
        self.fontes = sorted(t for t, k in cont.items() if k >= 0.95 * len(conc))
        self.conc = [c for c in conc if all(t in chutes[c] for t in self.fontes)]
        self.sorteios = sorteios
        self.M = np.array([[mascara(chutes[c][t]) for c in self.conc] for t in self.fontes], dtype=np.uint64)
        self.S = np.array([mascara(sorteios[c]) for c in self.conc], dtype=np.uint64)
        self.n = len(self.conc)

    def cortar(self, corte):
        self.i_corte = int(np.searchsorted(np.array(self.conc), corte, side="right"))
        return self.i_corte


# ------------------------------------------------------------------ geradores de fantasma (máscara por concurso)
def _num(s, i):
    return s[i]


def _maskarr(D, f):
    """f(c) -> conjunto de dezenas para o concurso c (só com sorteios ANTERIORES a c)"""
    out = np.zeros(D.n, dtype=np.uint64)
    for k, c in enumerate(D.conc):
        out[k] = np.uint64(mascara(f(c)))
    return out


def geradores_basicos(D):
    G = {}
    so = D.sorteios
    for p in LAGS:
        for i in range(6):
            G[f"lag{p}_pos{i + 1}"] = _maskarr(D, lambda c, p=p, i=i: [so[c - p][i]] if (c - p) in so else [])
        G[f"lag{p}_todos"] = _maskarr(D, lambda c, p=p: so[c - p] if (c - p) in so else [])
        for i, j in itertools.combinations(range(6), 2):
            G[f"lag{p}_soma{i + 1}{j + 1}"] = _maskarr(D, lambda c, p=p, i=i, j=j: [((so[c - p][i] + so[c - p][j] - 1) % 60) + 1] if (c - p) in so else [])
            G[f"lag{p}_dif{i + 1}{j + 1}"] = _maskarr(D, lambda c, p=p, i=i, j=j: [abs(so[c - p][i] - so[c - p][j]) or 60] if (c - p) in so else [])
    return G


def _top_fases(D, p, idx, por_fase):
    cont = np.zeros((p, 61))
    for k in idx:
        c = D.conc[k]
        for n in D.sorteios[c]:
            cont[c % p][n] += 1
    return {q: [int(n) for n in np.argsort(-cont[q][1:])[:por_fase] + 1] for q in range(p)}


def gerador_fase(D, p, treino_idx, teste_idx, por_fase=2):
    """APRENDIDO: para cada fase (c mod p), as dezenas que mais saíram naquela fase.
    No TREINO usa validação cruzada por blocos de períodos (cada bloco é medido com o que foi aprendido nos OUTROS blocos: assim o z de
    treino não é inflado pelo próprio aprendizado, e acertar um bloco com o que veio de outros blocos é a 'forma que se repete').
    No TESTE usa o que foi aprendido em todo o treino, congelado."""
    arr = np.zeros(D.n, dtype=np.uint64)
    blocos = np.array_split(np.asarray(treino_idx), BLOCOS)
    for b, blo in enumerate(blocos):
        outros = np.concatenate([x for j, x in enumerate(blocos) if j != b])
        top = _top_fases(D, p, outros, por_fase)
        for k in blo:
            arr[k] = np.uint64(mascara(top[D.conc[k] % p]))
    top = _top_fases(D, p, treino_idx, por_fase)
    for k in teste_idx:
        arr[k] = np.uint64(mascara(top[D.conc[k] % p]))
    return arr


def vizinhos(G, nome, passos=(-2, -1, 1, 2)):
    """aprendizado: soma/dif que quase passou ganha subvalores (constante k somada à dezena) — a 'equação fantasma' ganha termo"""
    if "soma" not in nome and "dif" not in nome and "pos" not in nome:
        return {}
    base = G[nome]
    out = {}
    for k in passos:
        arr = np.zeros(len(base), dtype=np.uint64)
        for i, m in enumerate(base):
            m = int(m)
            novo = 0
            for n in range(1, 61):
                if m >> n & 1:
                    novo |= 1 << (((n - 1 + k) % 60) + 1)
            arr[i] = np.uint64(novo)
        out[f"{nome}+({k:+d})"] = arr
    return out


# ------------------------------------------------------------------ medição exata
def _cauda_poisson(k, lam):
    """P(X >= k) para X ~ Poisson(lam): contagens raras (esperado ~1 a 3) NÃO seguem a normal; a conta exata é esta"""
    if k <= 0:
        return 1.0
    if lam <= 0:
        return 1e-300
    s = 0.0
    for i in range(k, k + 120):
        s += math.exp(-lam + i * math.log(lam) - math.lgamma(i + 1))
    return min(1.0, max(s, 1e-300))


def _z_de_p(p):
    if p >= 0.5:
        return 0.0
    lo, hi = 0.0, 40.0
    for _ in range(80):
        m = (lo + hi) / 2
        if 0.5 * math.erfc(m / math.sqrt(2)) > p:
            lo = m
        else:
            hi = m
    return hi


def _zs(cobre, p_esp):
    """z EQUIVALENTE da cauda exata de Poisson (o número de fechamentos esperado é pequeno; a normal enganaria)"""
    return _z_de_p(_cauda_poisson(int(cobre.sum()), float(p_esp.sum())))


def _por_bloco(cobre, p_esp, idx):
    blocos = np.array_split(idx, BLOCOS)
    return [round(_zs(cobre[b], p_esp[b]), 2) for b in blocos]


def melhores_grupos(D, treino, topo=40, tamanhos=(3, 4)):
    res = []
    for k in tamanhos:
        for g in itertools.combinations(range(len(D.fontes)), k):
            U = D.M[g[0]]
            for j in g[1:]:
                U = U | D.M[j]
            U = U[treino]
            cobre = (D.S[treino] & ~U) == 0
            p = PROB[_pop(U)]
            res.append((_zs(cobre, p), g))
    res.sort(key=lambda x: -x[0])
    return res[:topo]


def avaliar(D, g, G, treino, teste):
    U = D.M[g[0]]
    for j in g[1:]:
        U = U | D.M[j]
    Ug = U | G
    cobre_tr = (D.S[treino] & ~Ug[treino]) == 0
    p_tr = PROB[_pop(Ug[treino])]
    cobre_te = (D.S[teste] & ~Ug[teste]) == 0
    p_te = PROB[_pop(Ug[teste])]
    return {"z_treino": _zs(cobre_tr, p_tr), "blocos": _por_bloco(((D.S & ~Ug) == 0), PROB[_pop(Ug)], treino),
            "z_teste": _zs(cobre_te, p_te), "fechou_treino": int(cobre_tr.sum()), "esperado_treino": round(float(p_tr.sum()), 2),
            "fechou_teste": int(cobre_te.sum()), "esperado_teste": round(float(p_te.sum()), 2), "tam_uniao_medio": round(float(_pop(Ug).mean()), 1)}


def bonferroni(n, alfa=0.05):
    p = alfa / max(1, n)
    lo, hi = 0.0, 10.0
    for _ in range(60):
        m = (lo + hi) / 2
        if 0.5 * math.erfc(m / math.sqrt(2)) > p:
            lo = m
        else:
            hi = m
    return hi


def procurar(D, corte, cad=None, topo_grupos=40, levar_ao_teste=10, rotulo="real"):
    treino = np.arange(0, D.cortar(corte))
    teste = np.arange(D.i_corte, D.n)
    t0 = time.time()
    grupos = melhores_grupos(D, treino, topo_grupos)
    G = geradores_basicos(D)
    for p in FASES:
        G[f"fase{p}"] = gerador_fase(D, p, treino, teste)
    sem = np.zeros(D.n, dtype=np.uint64)
    cand = []
    for z0, g in grupos:
        base = avaliar(D, g, sem, treino, teste)
        for nome, arr in G.items():
            r = avaliar(D, g, arr, treino, teste)
            r.update(grupo=[D.fontes[j] for j in g], gerador=nome, ganho_z_treino=r["z_treino"] - base["z_treino"])
            cand.append(r)
    # aprendizado: os "quase" (z de treino 2,5..3,5) ganham vizinhos (subvalores) e voltam para a lista
    cand.sort(key=lambda r: -r["z_treino"])
    quase = [r for r in cand[:30] if ("soma" in r["gerador"] or "dif" in r["gerador"] or "pos" in r["gerador"])][:6]
    nviz = 0
    for r in quase:
        g = tuple(D.fontes.index(t) for t in r["grupo"])
        for nome, arr in vizinhos(G, r["gerador"]).items():
            rr = avaliar(D, g, arr, treino, teste)
            rr.update(grupo=r["grupo"], gerador=nome, ganho_z_treino=0.0)
            cand.append(rr)
            nviz += 1
    # 2ª GERAÇÃO (a equação fantasma ganha mais um termo): os 8 melhores geradores do treino se combinam de dois em dois (união das dezenas)
    melhores = []
    for r in cand:
        if r["gerador"] not in [m for m, _ in melhores] and "+" not in r["gerador"].replace("+(", "").replace("-(", "") and r["gerador"] in G:
            melhores.append((r["gerador"], tuple(D.fontes.index(t) for t in r["grupo"])))
        if len(melhores) >= 8:
            break
    ngen2 = 0
    for (a, ga), (b, gb) in itertools.combinations(melhores, 2):
        for g in {ga, gb}:
            rr = avaliar(D, g, G[a] | G[b], treino, teste)
            rr.update(grupo=[D.fontes[j] for j in g], gerador=f"{a}  E  {b}", ganho_z_treino=0.0)
            cand.append(rr)
            ngen2 += 1
    nviz += ngen2
    for r in cand:
        r["recorrente"] = sum(1 for z in r["blocos"] if z > 0.5) >= 3        # o ganho aparece em pelo menos 3 dos 4 blocos de períodos
    cand.sort(key=lambda r: -r["z_treino"])
    candidatos_teste = [r for r in cand if r["recorrente"]][:levar_ao_teste]
    limite = bonferroni(len(candidatos_teste))
    for r in candidatos_teste:
        r["passou_fora_da_amostra"] = bool(r["z_teste"] >= limite and r["fechou_teste"] >= 3)
        r["limite_teste"] = round(limite, 2)
    achados = {"rotulo": rotulo, "concursos": D.n, "treino": int(len(treino)), "teste": int(len(teste)), "fontes": len(D.fontes), "grupos_no_treino": len(grupos),
               "geradores": len(G), "criados_pelo_aprendizado_vizinhos_e_geracao2": nviz, "pares_grupo_x_gerador_testados": len(cand), "melhor_z_treino": round(cand[0]["z_treino"], 2),
               "levados_ao_teste": len(candidatos_teste), "passaram_fora_da_amostra": sum(1 for r in candidatos_teste if r["passou_fora_da_amostra"]),
               "melhor_z_teste_entre_os_levados": round(max((r["z_teste"] for r in candidatos_teste), default=0.0), 2), "limite_bonferroni": round(limite, 2),
               "segundos": round(time.time() - t0, 1), "top": candidatos_teste}
    if cad is not None:
        for r in candidatos_teste:
            cad.anotar({"id": f"fantasma_cobertura:{rotulo}:{'+'.join(r['grupo'])}:{r['gerador']}", "familia": "fantasma_cobertura", **{k: r[k] for k in ("z_treino", "z_teste", "passou_fora_da_amostra")}})
    return achados


def rodar(d, cad, corte):
    """encaixe em familias_abertas.FAMILIAS: d['chutes'] e d['sorteios'] vêm do detector"""
    chutes = {c: dict(v) for c, v in d["chutes"].items()}
    sor = {c: tuple(sorted(s)) for c, s in d["sorteios"].items()}
    if not chutes or not sor:
        return []
    D = Dados(chutes, sor)
    if D.n < 600:
        return []
    return [procurar(D, corte, cad)]


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--chutes", required=True)
    ap.add_argument("--sorteios", required=True, nargs="+", help="o primeiro é o REAL; os seguintes são as Megas simuladas (controle)")
    ap.add_argument("--corte", type=int, default=2200)
    ap.add_argument("--saida", required=True)
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    ch = ler_chutes(a.chutes)
    rel = []
    for i, caminho in enumerate(a.sorteios):
        D = Dados(ch, ler_sorteios(caminho))
        rot = "real" if i == 0 else f"sim_{i:02d}"
        r = procurar(D, a.corte, rotulo=rot)
        rel.append(r)
        print(f"[{rot}] concursos {r['concursos']} · grupos {r['grupos_no_treino']} · geradores {r['geradores']} (+{r['criados_pelo_aprendizado_vizinhos_e_geracao2']} vizinhos) · "
              f"melhor z treino {r['melhor_z_treino']} · levados {r['levados_ao_teste']} · passaram fora da amostra {r['passaram_fora_da_amostra']} "
              f"(melhor z teste {r['melhor_z_teste_entre_os_levados']}, limite {r['limite_bonferroni']}) · {r['segundos']} s", flush=True)
    with open(os.path.join(a.saida, "fantasma_cobertura.json"), "w", encoding="utf-8") as f:
        json.dump(rel, f, ensure_ascii=False, indent=1)
