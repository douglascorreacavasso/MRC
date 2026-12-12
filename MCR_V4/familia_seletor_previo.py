# -*- coding: utf-8 -*-
"""MCR · família SELETOR PRÉVIO (Claude Fable, 23/11/2026, pedido do doug: partir do agrupamento que fecha as 6 e seguir em frente).
Infraestrutura do Claude, fora do Nerael.

O agrupamento (3 ou 4 linhas de chute que juntas têm ~20 números e contêm as 6) aparece em mais da metade dos concursos quando há 47
linhas empilhadas, mas só se sabe QUAIS linhas depois do sorteio. A pergunta que importa é a de antes do sorteio:
  existe uma regra que, olhando só o passado, escolhe k linhas cuja união acerta mais dezenas do que o tamanho dela manda?
Esta família gera as regras, mede e prova:
  - pontuações de cada linha (só com o passado): desempenho recente da técnica (10, 30, 100 concursos), o contrário (as piores),
    eco (quantas vezes as dezenas da linha saíram de 43 a 52 concursos atrás), quentes dos últimos 50, frias, atraso, técnica que
    mais entrou em agrupamentos passados, diversidade (linhas que menos se repetem entre si) e consenso (as que mais se repetem);
  - para cada pontuação e k = 3, 4, 6: pega as k linhas do topo, junta, e conta acertos contra o esperado EXATO do tamanho da união
    (hipergeométrica: 6·|U|/60), e fechamentos contra C(|U|,6)/C(60,6);
  - escolhe no treino (z >= 2,5), mede no teste com correção pelo número de regras levadas; o teste nunca entra na escolha.
Como as linhas são fixadas antes do sorteio, o acaso é conta exata: não precisa de Mega simulada."""
import math
from collections import defaultdict, deque

import numpy as np

C606 = math.comb(60, 6)
KS = (3, 4, 6)


def _z_bonf(n, alfa=0.05):
    from statistics import NormalDist
    return NormalDist().inv_cdf(1 - alfa / max(1, n))


def estudar(chutes, sorteios, corte=None, faixa_eco=(43, 52)):
    todos = sorted(sorteios)
    pos = {c: i for i, c in enumerate(todos)}
    M = np.zeros((len(todos), 61), np.int32)
    for i, c in enumerate(todos):
        for d in sorteios[c]:
            M[i, d] = 1
    cum = np.vstack([np.zeros((1, 61), np.int32), np.cumsum(M, axis=0)])
    conc = sorted(c for c in chutes if c in sorteios and pos[c] >= 120 and len(chutes[c]) >= 8)
    if len(conc) < 300:
        return dict(aviso='poucos concursos com linhas de chute')
    corte = corte or conc[int(len(conc) * 0.6)]
    hist_tec = defaultdict(lambda: deque(maxlen=100))            # acertos passados de cada técnica
    entrou = defaultdict(float)                                   # quantas vezes a técnica ajudou a fechar grupos (passado)
    ultimo_visto = np.full(61, -1)
    for i in range(pos[conc[0]]):
        ultimo_visto[np.flatnonzero(M[i])] = i
    regras = {}

    def soma(nome, k, c, U, alvo):
        r = regras.setdefault((nome, k), dict(treino=[0.0, 0.0, 0, 0.0, 0], teste=[0.0, 0.0, 0, 0.0, 0], tam=0))
        t = len(U)
        lado = r['treino'] if c <= corte else r['teste']
        lado[0] += len(U & alvo) - 6 * t / 60
        lado[1] += 6 * (t / 60) * (1 - t / 60) * 54 / 59
        lado[2] += alvo <= U
        lado[3] += math.comb(t, 6) / C606
        lado[4] += 1
        r['tam'] += t

    lo, hi = faixa_eco
    i_prev = pos[conc[0]]
    for c in conc:
        i = pos[c]
        for j in range(i_prev, i):                                # atualiza "último visto" com os sorteios até c-1
            ultimo_visto[np.flatnonzero(M[j])] = j
        i_prev = i
        nomes = sorted(chutes[c])
        linhas = [chutes[c][n] for n in nomes]
        alvo = sorteios[c]
        eco = cum[i - lo + 1] - cum[max(0, i - hi)]
        q50 = cum[i] - cum[max(0, i - 50)]
        atr = i - ultimo_visto
        arr = [np.fromiter(l, int) for l in linhas]
        pont = {
            'eco 43–52': [float(eco[a].sum()) for a in arr],
            'quentes 50': [float(q50[a].sum()) for a in arr],
            'frias 50': [-float(q50[a].sum()) for a in arr],
            'mais atrasadas': [float(atr[a].sum()) for a in arr],
            'menos atrasadas': [-float(atr[a].sum()) for a in arr],
            'técnica que mais formou grupos': [entrou[n] for n in nomes],
        }
        for w in (10, 30, 100):
            v = [float(np.mean(list(hist_tec[n])[-w:])) if len(hist_tec[n]) >= 5 else 0.6 for n in nomes]
            pont[f'melhor desempenho {w}'] = v
            pont[f'pior desempenho {w}'] = [-x for x in v]
        sob = np.array([[len(a & b) for b in linhas] for a in linhas], float)
        np.fill_diagonal(sob, 0)
        pont['consenso (mais repetidas entre si)'] = list(sob.sum(1))
        pont['diversidade (menos repetidas entre si)'] = list(-sob.sum(1))
        for nome, v in pont.items():
            ordem = sorted(range(len(nomes)), key=lambda j: (-v[j], nomes[j]))
            for k in KS:
                U = frozenset().union(*(linhas[j] for j in ordem[:k]))
                soma(nome, k, c, U, alvo)
        # regra direta nas dezenas (sem linhas), para comparar: as 18 dezenas de maior eco
        od = np.argsort(-(eco[1:] + (np.arange(60) * 7919 % 60) / 600.0), kind='stable')[:18] + 1
        soma('18 dezenas de maior eco (sem linhas)', 18, c, frozenset(int(x) for x in od), alvo)
        # depois do sorteio: atualiza o passado das técnicas
        for n, l in zip(nomes, linhas):
            h = len(l & alvo)
            hist_tec[n].append(h)
            entrou[n] = 0.98 * entrou[n] + (h >= 2)
    saida = []
    for (nome, k), r in regras.items():
        a, b = r['treino'], r['teste']
        zt = a[0] / math.sqrt(a[1]) if a[1] > 0 else 0.0
        ze = b[0] / math.sqrt(b[1]) if b[1] > 0 else 0.0
        saida.append(dict(regra=nome, linhas=k, uniao_media=round(r['tam'] / (a[4] + b[4]), 1), z_treino=round(zt, 2), z_teste=round(ze, 2),
                          acertos_a_mais_por_concurso_treino=round(a[0] / max(1, a[4]), 4), acertos_a_mais_por_concurso_teste=round(b[0] / max(1, b[4]), 4),
                          fechou_treino=a[2], fechou_esperado_treino=round(a[3], 2), fechou_teste=b[2], fechou_esperado_teste=round(b[3], 2)))
    lev = [s for s in saida if abs(s['z_treino']) >= 2.5]
    lim = _z_bonf(max(1, len(lev)))
    for s in saida:
        s['levada_ao_teste'] = s in lev
        s['passou'] = bool(s in lev and s['z_treino'] * s['z_teste'] > 0 and abs(s['z_teste']) >= lim)
    saida.sort(key=lambda s: -abs(s['z_treino']))
    return dict(concursos=len(conc), treino=[conc[0], corte], teste=[min(c for c in conc if c > corte), conc[-1]], regras_testadas=len(saida),
                levadas_ao_teste=len(lev), limite_z_no_teste=round(lim, 2), passaram=sum(1 for s in saida if s['passou']), regras=saida)


def rodar(d, cad, corte):
    """Entrada pelo registro das famílias abertas."""
    ch, so = d.get('chutes') or {}, d.get('sorteios') or {}
    if not ch or not so:
        return []
    hid = f'seletor_previo:n{len(ch)}:ate{max(ch)}'
    if cad.ja(hid):
        return [cad.vistas[hid]]
    r = estudar(ch, so)
    if 'regras' not in r:
        return []
    melhor = r['regras'][0]
    h = dict(id=hid, familia='seletor_previo', z_treino=melhor['z_treino'], melhor_regra=f"{melhor['regra']} (k={melhor['linhas']})", z_teste_da_melhor=melhor['z_teste'],
             levadas_ao_teste=r['levadas_ao_teste'], passou=bool(r['passaram'] > 0), resumo=r)
    cad.anotar(h)
    return [h]
