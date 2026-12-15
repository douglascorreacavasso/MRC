# -*- coding: utf-8 -*-
r"""MCR - família COBERTURA COMPLETA (Claude Opus 5.5, 26/11/2026, pedido do doug). Infraestrutura do Claude, fora do Nerael.

O cálculo é o do núcleo COMUM com o SUTIL: E:\PROJETOS\_COMUM\_NUCLEO_MCR\cobertura_grupos.py (sem cópia).
Para qualquer pasta com linhas de chute (várias linhas de 6 por concurso) + sorteios, faz as três buscas que faltavam:
  (i)   união de grupos e TODAS as combinações de grupos (1+2, 1+3, ..., todos): tamanho, acertos, % de concursos com
        >=3, >=4, >=5 e 6 dentro, ao lado do acaso do mesmo tamanho (exato + Monte Carlo); escolha no treino, prova no teste;
  (ii)  ciclos de 25 e 100 (e 125) concursos na série "melhor linha do concurso" (a mesma ideia do MEGA_V9), contra Megas
        simuladas, contando quantos lags foram testados;
  (iii) variáveis fantasmas que expliquem quando a cobertura aparece e quando some (só coisas conhecidas ANTES do sorteio,
        e, à parte, as do próprio sorteio), com ajuste pelo número de testes e prova no trecho não visto.
Passou = a combinação escolhida no treino bate o acaso no teste com chance < 1%; o fantasma confirma no teste."""
import os
import sys

import numpy as np

_AQUI = os.path.dirname(os.path.abspath(__file__))
for _c in (os.path.join(_AQUI, '..', '..', '_COMUM', '_NUCLEO_MCR'), r'E:\PROJETOS\_COMUM\_NUCLEO_MCR'):
    if os.path.exists(os.path.join(_c, 'cobertura_grupos.py')):
        sys.path.insert(0, os.path.abspath(_c)); break
import cobertura_grupos as CG  # noqa: E402


def matriz(chutes, sorteios, fontes=None):
    """{conc: {fonte: set}} -> (concursos, nomes, linhas uint64 [conc x fonte], sorteios uint64). Só concursos com todas as fontes."""
    cs = sorted(c for c in chutes if c in sorteios)
    if fontes is None:
        cont = {}
        for c in cs:
            for f in chutes[c]:
                cont[f] = cont.get(f, 0) + 1
        fontes = sorted(f for f, n in cont.items() if n >= 0.9 * len(cs))
    cs = [c for c in cs if all(f in chutes[c] for f in fontes)]
    L = np.array([[CG.mascara(chutes[c][f]) for f in fontes] for c in cs], dtype=np.uint64)
    S = np.array([CG.mascara(sorteios[c]) for c in cs], dtype=np.uint64)
    return cs, list(fontes), L, S


def variaveis_antes(cs, sorteios, L):
    """variáveis que se conhecem ANTES do sorteio do concurso c (fantasmas usáveis)."""
    todos = sorted(sorteios); pos = {c: i for i, c in enumerate(todos)}
    S_all = [sorteios[c] for c in todos]
    uni = np.bitwise_or.reduce(L, axis=1); k = CG.popcount(uni)
    soma_tam = CG.popcount(L).sum(axis=1)
    v = {'tamanho_uniao': k, 'sobreposicao_grupos': soma_tam / np.maximum(k, 1),
         'concurso_mod_25': np.array([c % 25 for c in cs]), 'concurso_mod_100': np.array([c % 100 for c in cs])}
    ant_soma, ant_pares, rep_ant, quentes25, uni_no_ant, atraso_medio = [], [], [], [], [], []
    for i, c in enumerate(cs):
        j = pos[c]
        prev = S_all[j - 1] if j >= 1 else frozenset()
        ant_soma.append(sum(prev) if prev else np.nan); ant_pares.append(sum(1 for x in prev if x % 2 == 0) if prev else np.nan)
        prev2 = S_all[j - 2] if j >= 2 else frozenset()
        rep_ant.append(len(prev & prev2) if prev2 else np.nan)
        u = set(CG.numeros(uni[i]))
        jan = S_all[max(0, j - 25):j]
        freq = {}
        for s in jan:
            for x in s:
                freq[x] = freq.get(x, 0) + 1
        quentes25.append(np.mean([freq.get(x, 0) for x in u]) if u else np.nan)
        uni_no_ant.append(len(u & prev))
        at = []
        for x in u:
            a = 0
            for s in reversed(S_all[max(0, j - 60):j]):
                if x in s:
                    break
                a += 1
            at.append(a)
        atraso_medio.append(np.mean(at) if at else np.nan)
    v.update(soma_sorteio_anterior=np.array(ant_soma, float), pares_sorteio_anterior=np.array(ant_pares, float),
             repetidos_entre_os_2_anteriores=np.array(rep_ant, float), uniao_freq_ultimos_25=np.array(quentes25, float),
             uniao_dentro_do_sorteio_anterior=np.array(uni_no_ant, float), uniao_atraso_medio=np.array(atraso_medio, float))
    return v


def variaveis_do_sorteio(cs, sorteios):
    """propriedades do PRÓPRIO sorteio (explicam quando a cobertura aparece, mas não servem para apostar)."""
    soma, pares, amp, baixas, consec = [], [], [], [], []
    for c in cs:
        s = sorted(sorteios[c])
        soma.append(sum(s)); pares.append(sum(1 for x in s if x % 2 == 0)); amp.append(s[-1] - s[0])
        baixas.append(sum(1 for x in s if x <= 30)); consec.append(sum(1 for a, b in zip(s, s[1:]) if b - a == 1))
    return dict(sorteio_soma=np.array(soma, float), sorteio_pares=np.array(pares, float), sorteio_amplitude=np.array(amp, float),
                sorteio_ate_30=np.array(baixas, float), sorteio_consecutivos=np.array(consec, float))


def serie_melhor_linha(L, S):
    """força do concurso = acerto da melhor linha (a conta do MEGA_V9)."""
    return CG.popcount(L & S[:, None]).max(axis=1)


def rodar(d, cad, corte, sims_mc=2000, sims_ciclo=100, perms=1000):
    ch, so = d['chutes'], d['sorteios']
    if not ch or not so:
        return []
    cs, nomes, L, S = matriz(ch, so)
    if len(cs) < 40 or not nomes:
        return []
    corte = corte if corte and cs[0] < corte <= cs[-1] else cs[int(len(cs) * 0.6)]
    hid = f'cobertura_completa:n{len(cs)}:g{len(nomes)}:corte{corte}'
    if cad.ja(hid):
        return [cad.vistas[hid]]
    itr = np.array([c < corte for c in cs]); ite = ~itr
    # (i) união de todos + todas as combinações (escolha no treino, prova no teste)
    k, h = CG.medir_combinacao(L, S, tuple(range(len(nomes))))
    todos = CG.avaliar(k, h); todos['monte_carlo'] = CG.acaso_monte_carlo(k, h, sims_mc)
    cego = CG.escolher_e_provar(L, S, itr, ite, nomes)
    k2, h2 = CG.medir_combinacao(L[ite], S[ite], tuple(i for i, n in enumerate(nomes) if n in cego['combinacao'].split('+')))
    cego['teste']['monte_carlo'] = CG.acaso_monte_carlo(k2, h2, sims_mc)
    # (ii) ciclos na série da melhor linha
    serie = dict(zip(cs, serie_melhor_linha(L, S).astype(float)))

    def simulada(rng):
        Sx = np.array([CG.mascara(rng.choice(np.arange(1, 61), 6, replace=False)) for _ in cs], dtype=np.uint64)
        return dict(zip(cs, serie_melhor_linha(L, Sx).astype(float)))
    lags = range(2, min(151, len(cs) // 3))
    ciclos = CG.ciclos_contra_simuladas(serie, simulada, sims_ciclo, lags_alvo=tuple(x for x in (25, 100, 125) if x in lags), lags_todos=lags) if len(cs) >= 120 else None
    # (iii) fantasmas da cobertura (excesso sobre o acaso do mesmo tamanho)
    y = h - 6 * k / 60.0
    fa = CG.fantasmas(y, variaveis_antes(cs, so, L), perms=perms)
    fs = CG.fantasmas(y, variaveis_do_sorteio(cs, so), perms=perms)
    passou = bool(cego['teste'].get('n', 0) >= 20 and cego['teste']['p_acerto'] < 0.01 and cego['teste']['acerto_medio'] > cego['teste']['acaso_acerto_medio'])
    hip = dict(id=hid, familia='cobertura_completa', grupos=nomes, concursos=len(cs), corte=corte,
               uniao_todos=todos, teste_cego=cego, ciclos=ciclos, fantasmas_antes=fa, fantasmas_do_sorteio=fs,
               passou=passou, fantasma_confirmado=fa['confirmadas_no_teste'])
    cad.anotar(hip)
    return [hip]
