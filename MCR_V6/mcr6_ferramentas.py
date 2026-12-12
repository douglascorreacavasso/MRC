# -*- coding: utf-8 -*-
"""MCR v6 · CAIXA DE FERRAMENTAS (Claude, 22/11/2026, pedido do doug). Programa FORA do Nerael, sem modelo de IA dentro.

O que o doug pediu (DESENHO do item 15 + V2 + conversa de 22/11): o MCR tem de procurar padrões em QUALQUER massa de dados e achar o que um
modelo de linguagem (Fable 5.2) não acha. A regra de ouro do item 15/16: o algoritmo de padrão é um só; o que muda por área é o extrator.
Este arquivo guarda as FERRAMENTAS (todas sobre uma matriz X de séries n × m); os extratores de imagem/áudio/vídeo ficam em mcr6_extratores.py.

Régua do acaso COMUM a todas as ferramentas (nada vale sem ela):
  • estatística máxima sobre TUDO que foi testado, comparada com a mesma busca inteira em SUBSTITUTOS (surrogates) que mantêm a
    textura da série (fase aleatória = mesmo espectro; AR(1) = mesma autocorrelação; deslocamento circular = mesma forma);
  • p = (b+1)/(S+1); só vira achado com p ≤ ALFA (já corrigido pelo máximo, sem Bonferroni extra); controle embaralhado tem de dar "nada".
Cada ferramenta devolve uma lista de achados: dict(ferramenta, tipo, descricao, escore, p, detalhes).
"""
import itertools
import math
import time
import zlib

import numpy as np
from scipy import signal, stats
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

ALFA = 0.005                                      # erro tolerado POR FERRAMENTA (10 ferramentas => ~5% de alarme falso no conjunto todo)
NS = 39                                           # 1ª etapa: substitutos por ferramenta (p mínimo 0,025)
NS2 = 60                                          # 2ª etapa, só se a 1ª estiver promissora (p ≤ 0,10): total 99; a cauda vem da Gumbel ajustada


def nulos_adapt(real, um_nulo, ns1=NS, ns2=NS2, corte=0.10):
    """régua em 2 etapas: 39 substitutos; se o real parecer promissor, mais 60 (poupa tempo no que é claramente acaso)"""
    nulos = [um_nulo() for _ in range(ns1)]
    if (np.sum(np.asarray(nulos) >= real) + 1) / (len(nulos) + 1) <= corte:
        nulos += [um_nulo() for _ in range(ns2)]
    return nulos


# ------------------------------------------------------------------ base
def z(v):
    v = np.asarray(v, float)
    s = v.std()
    return (v - v.mean()) / s if s > 1e-12 else np.zeros_like(v)


def surr_fase(v, rng):
    """substituto por fase aleatória: mesmo espectro (textura), sem as estruturas exatas"""
    f = np.fft.rfft(v - v.mean())
    ph = rng.uniform(0, 2 * np.pi, len(f))
    ph[0] = 0
    if len(v) % 2 == 0:
        ph[-1] = 0
    y = np.fft.irfft(np.abs(f) * np.exp(1j * ph), n=len(v)) + v.mean()
    return np.sort(v)[np.argsort(np.argsort(y))]               # AAFT: devolve a MESMA distribuição de valores (picos, caudas, degraus) — sem isso um sinal de cauda pesada dava alarme falso


ORDEM_AR = 1                                     # 1 = AR(1) (tabelas); sinais de mídia usam ordem maior (textura espectral própria)


def ar1_de(v, rng, n=None):
    """série aleatória com a MESMA autocorrelação de v (AR de ordem ORDEM_AR por Yule–Walker; o nome ficou por compatibilidade)"""
    v = np.asarray(v, float)
    n = n or len(v)
    if ORDEM_AR > 1 and len(v) > 6 * ORDEM_AR:
        try:
            from scipy.linalg import solve_toeplitz
            x = v - v.mean()
            r = np.array([np.dot(x[:len(x) - k], x[k:]) / len(x) for k in range(ORDEM_AR + 1)])
            phi = solve_toeplitz(r[:-1], r[1:])
            if np.all(np.abs(np.roots(np.r_[1.0, -phi])) < 0.995):             # raízes dentro do círculo: filtro estável
                e = rng.standard_normal(n + 300)
                y = signal.lfilter([1.0], np.r_[1.0, -phi], e)[300:]
                return y * (v.std() / (y.std() + 1e-12))
        except Exception:
            pass
    phi = float(np.clip(np.corrcoef(v[:-1], v[1:])[0, 1], -0.95, 0.99)) if len(v) > 3 else 0.0
    e = rng.standard_normal(n + 50)
    x = signal.lfilter([1.0], [1.0, -phi], e)
    return x[50:]


def _offsets_separados(n, m, rng):
    """m deslocamentos aleatórios (uniformes) com afastamento circular mínimo n/(3m) entre quaisquer duas colunas (rejeição);
    o esquema de passos fixos subamostrava a régua (poucos valores distintos) e deixava o grupo de colunas dar alarme falso"""
    sep = max(2, n // (3 * m))
    for _ in range(300):
        o = rng.integers(0, n, m)
        d = np.abs(o[:, None] - o[None, :])
        d = np.minimum(d, n - d)
        np.fill_diagonal(d, n)
        if d.min() >= sep:
            return o
    return (int(rng.integers(0, n)) + rng.permutation(m) * max(1, n // m)) % n


def desloca_colunas(M, rng, grupo=1):
    """substituto por deslocamento circular COLUNA A COLUNA, sem deixar duas colunas voltarem a se alinhar (ver _offsets_separados).
    grupo = linhas por coluna (p.ex. 3 tipos de evento da mesma coluna andam juntos)."""
    M = np.asarray(M)
    if grupo > 1:                                  # M: (linhas = colunas*grupo, n)
        n = M.shape[1]
        offs = _offsets_separados(n, M.shape[0] // grupo, rng)
        return np.array([np.roll(M[i], int(offs[i // grupo])) for i in range(M.shape[0])])
    n, m = M.shape
    offs = _offsets_separados(n, m, rng)
    return np.column_stack([np.roll(M[:, j], int(offs[j])) for j in range(m)])


def p_max(real, nulos):
    """p empírico (b+1)/(S+1). Se o real passa de TODOS os substitutos, a cauda é estimada por uma Gumbel ajustada aos máximos (estatísticas de máximo
    seguem Gumbel); vale o MENOR dos dois, mas nunca abaixo de 1e-6"""
    nulos = np.asarray(nulos, float)
    p_emp = float((np.sum(nulos >= real) + 1) / (len(nulos) + 1))
    if p_emp <= 1.0 / (len(nulos) + 1) + 1e-12 and len(nulos) >= 30:
        try:
            loc, esc = stats.gumbel_r.fit(nulos)
            pg = float(stats.gumbel_r.sf(real, loc=loc, scale=max(esc, 1e-9)))
            return float(min(p_emp, max(pg * 2.0, 1e-6)))                     # o fator 2 deixa a estimativa de cauda conservadora
        except Exception:
            return p_emp
    return p_emp


def achado(ferr, tipo, desc, escore, p, **det):
    return dict(ferramenta=ferr, tipo=tipo, descricao=desc, escore=float(escore), p=float(p), detalhes=det)


def _tirar_tendencia(v):
    t = np.arange(len(v))
    a, b = np.polyfit(t, v, 1)
    return v - (a * t + b)


# ------------------------------------------------------------------ 1. PERFIL DE MATRIZ (motivo com escala/tempo esticado, entre colunas)
def _janelas(v, m):
    W = np.lib.stride_tricks.sliding_window_view(np.asarray(v, np.float64), m).copy()
    W -= W.mean(1, keepdims=True)
    s = W.std(1, keepdims=True)
    ok = s[:, 0] > 1e-9 * (np.abs(v).max() + 1e-12)
    W = np.where(s > 1e-12, W / np.maximum(s, 1e-12), 0.0)
    return W.astype(np.float32), ok


def _rebaixa(v, fator):
    n2 = max(8, int(round(len(v) * fator)))
    return np.interp(np.linspace(0, len(v) - 1, n2), np.arange(len(v)), v)


def _melhor_par(a, b, m, mesmo, banda=None):
    """melhor correlação entre janelas z-normalizadas de a e de b (fora do trivial se for a mesma série)"""
    Wa, oka = _janelas(a, m)
    Wb, okb = (Wa, oka) if mesmo else _janelas(b, m)
    C = (Wa @ Wb.T) / m
    C[~oka, :] = -2
    C[:, ~okb] = -2
    if mesmo or banda:                             # mesma série, ou colunas diferentes no MESMO tempo (isso é correlação, não repetição)
        i = np.arange(C.shape[0])[:, None]
        j = np.arange(C.shape[1])[None, :]
        C[np.abs(i - j) < (banda or m)] = -2
    k = int(np.argmax(C))
    ii, jj = divmod(k, C.shape[1])
    return float(C[ii, jj]), ii, jj


def _estat_coluna(v, janelas, escalas):
    melhor = (-2.0, 0, 1.0, 0, 0)
    for w in janelas:
        if w * 4 > len(v):
            continue
        for f in escalas:
            b = v if f == 1.0 else _rebaixa(v, f)
            if len(b) < w * 3:
                continue
            c, i, k = _melhor_par(v, b, w, mesmo=(f == 1.0))
            s = math.atanh(min(max(c, -0.99), 0.999)) * math.sqrt(w)          # pontuação que já considera o tamanho da janela (janela longa = prova mais forte)
            if s > melhor[0]:
                melhor = (s, w, f, i, k, c)
    return melhor


def perfil_matriz(X, nomes, rng, janelas=(20, 40), escalas=(1.0, 0.5, 2.0), cruzado=True, max_n=1200, ns=None):
    """motivos repetidos (mesmo desenho, qualquer amplitude), também em tempo esticado/encolhido e entre colunas diferentes.
    Régua: estatística do MÁXIMO sobre todas as colunas e pares contra o máximo em substitutos de fase aleatória (controla o erro da família toda)."""
    n, m = X.shape
    passo = max(1, int(math.ceil(n / max_n)))
    cols = [z(_tirar_tendencia(X[::passo, j])) for j in range(m)]
    pares = list(itertools.combinations(range(m), 2)) if (cruzado and m <= 12) else []
    wp = (janelas[0] + janelas[-1]) // 2

    def pont(c, w):
        return math.atanh(min(max(c, -0.99), 0.999)) * math.sqrt(w)

    def tudo(series):
        est = [_estat_coluna(v, janelas, escalas) for v in series]
        pr = [pont(_melhor_par(series[a], series[b], wp, False, banda=wp)[0], wp) if min(len(series[a]), len(series[b])) > wp * 4 else -2.0 for a, b in pares]
        return est, pr

    est, pr = tudo(cols)
    real_c = max(e[0] for e in est)
    real_p = max(pr) if pr else -2.0
    NC, NP = [], []                                      # por réplica: estatística de CADA coluna e de CADA par nos substitutos

    def um_nulo():
        est_s, pr_s = tudo([surr_fase(v, rng) for v in cols])
        NC.append([e[0] for e in est_s])
        NP.append(list(pr_s))

    def nulo_sem(NM, excluir):
        """máximo por réplica sobre tudo MENOS o que contém a coluna testada: um padrão forte na própria coluna deixa o substituto dela
        'estruturado demais' e inflava a régua (o padrão se escondia atrás do próprio substituto)"""
        if not NM or len(excluir) >= len(NM[0]):             # nada sobra para a régua (1 coluna só, ou todos os pares tocam a coluna): usa tudo, sem excluir
            excluir = set()
        return [max([v for k, v in enumerate(linha) if k not in excluir] or [-2.0]) for linha in NM]

    for _ in range(NS):
        um_nulo()
    prom = min(p_max(max(e[0] for e in est), nulo_sem(NC, set())), p_max(max(pr) if pr else -2.0, nulo_sem(NP, set())))
    if prom <= 0.10:
        for _ in range(NS2):
            um_nulo()
    out = []
    for j, e in enumerate(est):
        s_, w, f, i, k, c = e
        p = p_max(s_, nulo_sem(NC, {j}))
        if p <= ALFA:
            out.append(achado("perfil_matriz", "motivo", f"{nomes[j]}: o mesmo desenho (janela {w}) volta nas posições {i * passo} e {k * passo}"
                              + ("" if f == 1.0 else f", com o tempo esticado ×{1 / f:.2g}"), s_, p, coluna=nomes[j], janela=w, escala=f, pos=[i * passo, k * passo], correlacao=c))
    for idx, ((a_, b_), s_) in enumerate(zip(pares, pr)):
        excl = {q for q, (x, y) in enumerate(pares) if x in (a_, b_) or y in (a_, b_)}
        p = p_max(s_, nulo_sem(NP, excl))
        if p <= ALFA:
            c, i, k = _melhor_par(cols[a_], cols[b_], wp, False, banda=wp)
            out.append(achado("perfil_matriz", "motivo_entre_colunas", f"{nomes[a_]} e {nomes[b_]}: mesmo desenho (janela {wp}) nas posições {i * passo} e {k * passo}", s_, p,
                              colunas=[nomes[a_], nomes[b_]], janela=wp, pos=[i * passo, k * passo], correlacao=c))
    return out


# ------------------------------------------------------------------ 2. MINERAÇÃO DE EPISÓDIOS (A depois B depois C, com atraso)
def _eventos(X, nomes, q=0.12):
    ev, rot = [], []
    for j in range(X.shape[1]):
        v = X[:, j]
        lo, hi = np.quantile(v, [q, 1 - q])
        d = np.abs(np.diff(v, prepend=v[0]))
        alvo = [("alto", v >= hi), ("baixo", v <= lo), ("salto", d >= np.quantile(d, 1 - q))]
        for nome, e in alvo:
            on = e & ~np.roll(e, 1)                                 # só o INÍCIO de cada rajada (tira a autocorrelação trivial)
            on[0] = e[0]
            ev.append(on.astype(np.float32))
            rot.append(f"{nomes[j]} {nome}")
    return np.array(ev), rot


def _escore_pares(E, dmax):
    """z de co-ocorrência E[a](t) -> E[b](t+d), d = 1..dmax (sem d=0: o que importa é ORDEM)"""
    ne, n = E.shape
    out = np.zeros((ne, ne, dmax))
    ma = E.mean(1)
    for d in range(1, dmax + 1):
        C = E[:, : n - d] @ E[:, d:].T                              # contagens
        esp = np.maximum(ma[:, None] * ma[None, :] * (n - d), 1e-6)
        # eventos RAROS: a normal engana (3 ocorrências onde se esperava 0,2 dá z gigante por acaso); vale a cauda de Poisson exata, em -log10(p)
        out[:, :, d - 1] = -stats.poisson.logsf(C - 1, esp) / math.log(10)
    for a in range(ne):
        out[a, a, :] = 0
    return out


def episodios(X, nomes, rng, dmax=24):
    """sequências de eventos A→B (→C) com atraso; a significância é a do MÁXIMO de tudo contra deslocamentos circulares independentes"""
    n, m = X.shape
    E, rot = _eventos(X, nomes)
    ne = len(rot)
    if ne < 2:
        return []
    Z = _escore_pares(E, dmax)
    tri = np.array([[a // 3 != b // 3 for b in range(ne)] for a in range(ne)])[:, :, None]       # pares da MESMA coluna são triviais: ficam fora
    Z = np.where(tri, Z, 0.0)
    real = float(Z.max())

    def um_nulo():
        Es = desloca_colunas(E, rng, grupo=3)
        return float(np.where(tri, _escore_pares(Es, dmax), 0.0).max())

    nulos = nulos_adapt(real, um_nulo)
    p = p_max(real, nulos)
    out = []
    if p > ALFA:
        return out
    lim = float(np.quantile(nulos, 0.97))
    ab = np.argwhere(Z > max(lim, 3.0))
    ab = sorted(ab.tolist(), key=lambda t: -Z[t[0], t[1], t[2]])[:12]
    usados = set()
    for a, b, d in ab:
        if (a // 3 == b // 3):
            continue                                                   # evento e saída da mesma coluna: trivial
        if (a, b) in usados:
            continue
        usados.add((a, b))
        # tenta estender para trio: b -> c
        melhor3 = None
        for c in range(ne):
            if c // 3 in (a // 3, b // 3):
                continue
            for d2 in range(1, dmax + 1):
                if Z[b, c, d2 - 1] > max(lim, 3.0):
                    # confirma a cadeia: A em t, B em t+d, C em t+d+d2 (com tolerância ±1)
                    t = np.flatnonzero(E[a])
                    ok = (t + d + d2 < n - 1)
                    t = t[ok]
                    hb = np.array([E[b, max(0, x + d - 1): x + d + 2].any() for x in t])
                    hc = np.array([E[c, max(0, x + d + d2 - 1): x + d + d2 + 2].any() for x in t])
                    if len(t) >= 6 and (hb & hc).sum() >= 4:
                        sc = float(Z[a, b, d - 1] + Z[b, c, d2 - 1])
                        if melhor3 is None or sc > melhor3[0]:
                            melhor3 = (sc, c, d2)
        desc = f"depois de «{rot[a]}», {d} passos depois vem «{rot[b]}»"
        det = dict(a=rot[a], b=rot[b], atraso=int(d), z_par=float(Z[a, b, d - 1]))
        if melhor3:
            desc += f", e mais {melhor3[2]} passos depois «{rot[melhor3[1]]}»"
            det.update(c=rot[melhor3[1]], atraso2=int(melhor3[2]))
        out.append(achado("episodios", "sequencia", desc, Z[a, b, d - 1], p, **det))
    return out


# ------------------------------------------------------------------ 3. CICLOS MULTIESCALA (ritmo de p em p, também em forma de pico, não só senoide)
def _forca_dobra(v, p):
    """F de ANOVA entre as fases (t mod p): pega ciclos de QUALQUER forma (um pico a cada p, degrau, onda)"""
    idx = np.arange(len(v)) % p
    s = np.bincount(idx, v, minlength=p)
    c = np.bincount(idx, minlength=p)
    mu = s / np.maximum(c, 1)
    ss_b = np.sum(c * (mu - v.mean()) ** 2)
    ss_w = np.sum((v - mu[idx]) ** 2)
    return float((ss_b / max(p - 1, 1)) / (ss_w / max(len(v) - p, 1) + 1e-12))


def _melhor_ciclo(v, periodos):
    f = [(_forca_dobra(v, p), p) for p in periodos]
    return max(f)


def _estat_ciclo(base, escalas, pmax):
    melhor = None
    for esc in escalas:
        v = base if esc == 1 else base[: (len(base) // esc) * esc].reshape(-1, esc).mean(1)
        per = list(range(2, min(pmax, len(v) // 4)))
        if len(per) < 3:
            continue
        f, p = _melhor_ciclo(v, per)
        if melhor is None or f > melhor[0]:
            melhor = (f, p, esc, v, per)
    return melhor


def ciclos_multiescala(X, nomes, rng, pmax=80, escalas=(1, 2, 4)):
    """estatística do MÁXIMO sobre todas as colunas contra o máximo em séries AR(1) de mesma autocorrelação (família inteira controlada)"""
    n, m = X.shape
    bases = [z(_tirar_tendencia(X[:, j])) for j in range(m)]
    est = [_estat_ciclo(b, escalas, pmax) for b in bases]
    est = [e for e in est]
    if all(e is None for e in est):
        return []
    def um_nulo():
        mx = 0.0
        for b in bases:
            e = _estat_ciclo(ar1_de(b, rng), escalas, pmax)
            if e:
                mx = max(mx, e[0])
        return mx

    nulos = nulos_adapt(max(e[0] for e in est if e), um_nulo)
    out = []
    for j, e in enumerate(est):
        if e is None:
            continue
        f, p, esc, v, per = e
        pv = p_max(f, nulos)
        if pv <= ALFA and f > 4:
            idx = np.arange(len(v)) % p
            mu = np.bincount(idx, v) / np.maximum(np.bincount(idx), 1)
            out.append(achado("ciclos_multiescala", "ciclo", f"{nomes[j]}: ritmo de {p * esc} em {p * esc} (fase mais alta = {int(np.argmax(mu)) * esc} de {p * esc})", f, pv,
                              coluna=nomes[j], periodo=int(p * esc), escala=int(esc), fase_alta=int(np.argmax(mu)) * esc))
    return out


# ------------------------------------------------------------------ 4. GRUPOS (comparação entre grupos; contraditórios)
def grupos(X, nomes, rng, diff=True):
    n, m = X.shape
    if m < 3:
        return []
    Y = np.diff(X, axis=0) if diff else X
    Yz = np.array([z(Y[:, j]) for j in range(m)]).T
    R = Yz.T @ Yz / len(Yz)
    np.fill_diagonal(R, 0)
    real = float(np.abs(R).max())
    nulos = []
    for _ in range(299):
        S = desloca_colunas(Yz, rng)
        Rs = S.T @ S / len(S)
        np.fill_diagonal(Rs, 0)
        nulos.append(float(np.abs(Rs).max()))
    lim = float(np.quantile(nulos, 0.97))
    p = p_max(real, nulos)
    if p > ALFA:
        return []
    D = np.clip(1 - np.abs(R), 0.0, None)                       # colunas idênticas dão 1−|r| ligeiramente negativo
    np.fill_diagonal(D, 0)
    D = (D + D.T) / 2
    Lk = linkage(squareform(D, checks=False), "average")
    rot = fcluster(Lk, t=1 - lim, criterion="distance")
    out = []
    for g in sorted(set(rot)):
        mem = [i for i in range(m) if rot[i] == g]
        if len(mem) < 2:
            continue
        sub = R[np.ix_(mem, mem)]
        forca = float(np.abs(sub[np.triu_indices(len(mem), 1)]).mean())
        if forca < lim:
            continue
        ref = mem[0]
        sinal = [int(np.sign(R[ref, i])) if i != ref else 1 for i in mem]
        pos = [nomes[i] for i, s in zip(mem, sinal) if s >= 0]
        neg = [nomes[i] for i, s in zip(mem, sinal) if s < 0]
        desc = f"grupo de {len(mem)} colunas que andam juntas: {', '.join(pos)}"
        if neg:
            desc += f" (e contra elas, no sentido oposto: {', '.join(neg)})"
        out.append(achado("grupos", "grupo", desc, forca, p, colunas=[nomes[i] for i in mem], oposto=neg))
    return out


# ------------------------------------------------------------------ 5. VARIÁVEIS LATENTES (fator oculto que move várias colunas)
def fatores_latentes(X, nomes, rng, diff=True):
    n, m = X.shape
    if m < 4:
        return []
    Y = np.diff(X, axis=0) if diff else X
    Yz = np.array([z(Y[:, j]) for j in range(m)]).T
    ev = np.sort(np.linalg.eigvalsh(Yz.T @ Yz / len(Yz)))[::-1]
    nulo = []
    for _ in range(299):
        S = desloca_colunas(Yz, rng)
        nulo.append(np.sort(np.linalg.eigvalsh(S.T @ S / len(S)))[::-1])
    nulo = np.array(nulo)
    out = []
    for k in range(min(5, m - 1)):
        p = p_max(ev[k], nulo[:, k])
        if p > ALFA:
            break
        w, V = np.linalg.eigh(Yz.T @ Yz / len(Yz))
        vet = V[:, np.argsort(-w)[k]]
        cargas = [(nomes[i], float(vet[i])) for i in np.argsort(-np.abs(vet)) if abs(vet[i]) > 0.5 * np.abs(vet).max()]
        out.append(achado("fatores_latentes", "fator_oculto", f"fator oculto nº {k + 1}: move juntas {len(cargas)} colunas ({', '.join(c for c, _ in cargas[:8])}); "
                          f"explica {100 * ev[k] / ev.sum():.0f}% da variação (acaso: {100 * np.mean(nulo[:, k]) / ev.sum():.0f}%)", ev[k], p, cargas=cargas, variancia=float(ev[k] / ev.sum())))
    return out


# ------------------------------------------------------------------ 6. DECOMPOSIÇÃO (padrão grande = soma de padrões pequenos)
def _ajusta_senoide(r, p):
    t = np.arange(len(r))
    A = np.column_stack([np.sin(2 * np.pi * t / p), np.cos(2 * np.pi * t / p)])
    c, *_ = np.linalg.lstsq(A, r, rcond=None)
    return A @ c


def _melhor_periodo(r, E, periodos):
    """periodograma rápido: potência de Fourier em cada período candidato; o melhor período é refinado pelo ajuste exato"""
    pot = np.abs(E @ r) ** 2 * 2 / len(r)
    k = int(np.argmax(pot))
    return float(np.sum(_ajusta_senoide(r, periodos[k]) ** 2)), float(periodos[k])


def decompor_ciclos(X, nomes, rng, pmax=120, maxcomp=4):
    """1º ciclo: máximo sobre as colunas contra AR(1); depois, em cada coluna selecionada, tira o ciclo e testa o próximo contra o resíduo"""
    n, m = X.shape
    periodos = np.unique(np.round(np.geomspace(2.05, min(pmax, n // 3), 160), 2))
    t = np.arange(n)
    E = np.exp(-2j * np.pi * t[None, :] / periodos[:, None])
    bases = [z(_tirar_tendencia(X[:, j])) for j in range(m)]
    g1 = [_melhor_periodo(b, E, periodos) for b in bases]
    frac1 = [g / np.sum(b ** 2) if np.sum(b ** 2) > 1e-12 else 0.0 for (g, _), b in zip(g1, bases)]      # coluna constante não tem ciclo
    def um_nulo1():
        mx = 0.0
        for b in bases:
            s = ar1_de(b, rng)
            mx = max(mx, _melhor_periodo(s, E, periodos)[0] / np.sum(s ** 2))
        return mx

    nulo1 = nulos_adapt(max(frac1), um_nulo1)
    out = []
    for j, b in enumerate(bases):
        if p_max(frac1[j], nulo1) > ALFA:
            continue
        r = b.copy()
        comp = []
        for k in range(maxcomp):
            g, p = _melhor_periodo(r, E, periodos)
            frac = g / np.sum(r ** 2)
            if k > 0:
                def um_nulo_c():
                    s = ar1_de(r, rng)
                    return _melhor_periodo(s, E, periodos)[0] / np.sum(s ** 2)

                if p_max(frac, nulos_adapt(frac, um_nulo_c)) > ALFA:
                    break
            comp.append((p, g / np.sum(b ** 2)))
            r = r - _ajusta_senoide(r, p)
        if len(comp) >= 2:
            out.append(achado("decompor_ciclos", "soma_de_ciclos", f"{nomes[j]}: é a SOMA de {len(comp)} ciclos de períodos {', '.join(f'{p:g}' for p, _ in comp)} "
                              f"(explicam {100 * sum(f for _, f in comp):.0f}% da variação)", sum(f for _, f in comp), p_max(frac1[j], nulo1), coluna=nomes[j], componentes=comp))
    return out


# ------------------------------------------------------------------ 7. CAUSA E CONTRAFACTUAL (quem puxa quem, por substituto)
def direcao_causal(X, nomes, rng, lagmax=12, pares=None):
    """para cada par com relação atrasada: A→B ou B→A? 'contrafactual': troca A por cópia deslocada e vê quanto a previsão de B cai"""
    n, m = X.shape
    def branquear(x):
        """resíduo de um AR(2): tira a memória própria da série. A diferença (Δ) criava um 'atraso de 1 passo' FALSO entre duas colunas que só têm relação no MESMO instante"""
        x = x - x.mean()
        A = np.column_stack([x[1:-1], x[:-2]])
        c, *_ = np.linalg.lstsq(A, x[2:], rcond=None)
        return z(x[2:] - A @ c)

    D = np.array([branquear(X[:, j]) for j in range(m)]).T
    out = []

    def corrs(Dm):
        """C[l-1][a, b] = correlação de a(t) com b(t+l)"""
        nn = len(Dm)
        return np.array([np.abs(Dm[: nn - l].T @ Dm[l:]) / (nn - l) for l in range(1, lagmax + 1)])

    def maxfora(C):
        C = C.copy()
        for k in range(C.shape[0]):
            np.fill_diagonal(C[k], 0)
        return float(C.max())

    C0 = corrs(D)
    cand = []
    for a in range(m):
        for b in range(a + 1, m):
            lab = int(np.argmax(C0[:, a, b])) + 1
            lba = int(np.argmax(C0[:, b, a])) + 1
            cand.append((float(C0[lab - 1, a, b]), float(C0[lba - 1, b, a]), a, b, lab, lba))
    if not cand:
        return []
    real = maxfora(C0)

    def um_nulo():
        return maxfora(corrs(desloca_colunas(D, rng)))

    nulos = nulos_adapt(real, um_nulo)
    p = p_max(real, nulos)
    if p > ALFA:
        return []
    lim = float(np.quantile(nulos, 0.97))
    for fab, fba, a, b, lab, lba in sorted(cand, key=lambda c: -max(c[0], c[1]))[:6]:
        f = max(fab, fba)
        if f < lim:
            continue
        if fab >= fba:
            de, para, l, fd, fo = a, b, lab, fab, fba
        else:
            de, para, l, fd, fo = b, a, lba, fba, fab
        # contrafactual: cópia deslocada de 'de' no lugar do real -> a relação some?
        nn = len(D)
        cf = np.mean([abs(np.corrcoef(np.roll(D[:, de], int(rng.integers(5, nn - 5)))[: nn - l], D[l:, para])[0, 1]) for _ in range(20)])
        out.append(achado("direcao_causal", "direcao", f"{nomes[de]} puxa {nomes[para]} com {l} passos de atraso (no outro sentido só {fo:.2f}; trocando por uma cópia deslocada cai de {fd:.2f} para {cf:.2f})",
                          fd - fo, p, de=nomes[de], para=nomes[para], atraso=int(l), forca=float(fd), sentido_oposto=float(fo), contrafactual=float(cf)))
    return out


# ------------------------------------------------------------------ 8. PREVISÃO COM INCERTEZA (intervalo conformal; só vale se bate o ingênuo)
def previsao_conformal(X, nomes, rng, alvo=None, lags=(1, 2, 3, 5, 8, 13), nivel=0.9, inversoes=4999):
    n, m = X.shape
    out = []
    alvos = [alvo] if alvo is not None else range(m)
    L = max(lags)
    F = np.column_stack([X[L - l: n - l, c] for c in range(m) for l in lags] + [np.ones(n - L)])
    N = n - L
    i1, i2 = int(N * 0.5), int(N * 0.75)
    cand = []
    for j in alvos:
        y = X[L:, j]
        lam = np.trace(F[:i1].T @ F[:i1]) / F.shape[1] * 0.01
        w = np.linalg.solve(F[:i1].T @ F[:i1] + lam * np.eye(F.shape[1]), F[:i1].T @ y[:i1])
        res = np.abs(y[i1:i2] - F[i1:i2] @ w)
        q = float(np.quantile(res, nivel))
        pred = F[i2:] @ w
        cobertura = float(np.mean(np.abs(y[i2:] - pred) <= q))
        mae = float(np.mean(np.abs(y[i2:] - pred)))
        base = np.r_[y[i2 - 1], y[i2:-1]]
        ingenuo = float(np.mean(np.abs(y[i2:] - base)))
        media = float(np.mean(np.abs(y[i2:] - y[:i2].mean())))
        d = np.abs(y[i2:] - base) - np.abs(y[i2:] - pred)
        d2 = np.abs(y[i2:] - y[:i2].mean()) - np.abs(y[i2:] - pred)
        obs = min(float(np.mean(d)), float(np.mean(d2)))
        sg = rng.choice([-1.0, 1.0], (inversoes, len(d)))
        nul = np.minimum((sg * d).mean(1), (sg * d2).mean(1))
        p = float((np.sum(nul >= obs) + 1) / (inversoes + 1)) * len(list(alvos))              # Bonferroni pelas colunas testadas
        if p <= ALFA and mae < 0.75 * min(ingenuo, media):
            cand.append(achado("previsao_conformal", "previsao", f"{nomes[j]}: previsível com erro {mae:.3g} (melhor ingênuo {min(ingenuo, media):.3g}); intervalo de 90%: ±{q:.3g}, "
                               f"cobertura real fora da amostra {100 * cobertura:.0f}%", min(ingenuo, media) / max(mae, 1e-12), p, coluna=nomes[j], mae=mae, ingenuo=ingenuo, intervalo=q, cobertura=cobertura))
    return cand


# ------------------------------------------------------------------ 9. MIC aproximado (relação de QUALQUER forma, mesmo com correlação zero)
def _mi_ranks(rx, ry, bx, by, n):
    ix = np.minimum(rx * bx // n, bx - 1)
    iy = np.minimum(ry * by // n, by - 1)
    H = np.bincount(ix * by + iy, minlength=bx * by).reshape(bx, by) / n
    px, py = H.sum(1, keepdims=True), H.sum(0, keepdims=True)
    nz = H > 0
    return float(np.sum(H[nz] * np.log(H[nz] / (px @ py)[nz]))) / math.log(min(bx, by))


def _mic_ranks(rx, ry, graus):
    n = len(rx)
    return max(_mi_ranks(rx, ry, bx, by, n) for bx in graus for by in graus if bx * by <= max(25, n // 6))


def mic(x, y, graus=(3, 5, 8)):
    rx = (stats.rankdata(x, method="ordinal") - 1).astype(int)
    ry = (stats.rankdata(y, method="ordinal") - 1).astype(int)
    return _mic_ranks(rx, ry, graus)


def mic_relacoes(X, nomes, rng, max_pares=150, ns=29, graus=(3, 5, 8), pares=None):
    n, m = X.shape
    pares_dados = pares is not None                 # lista de pares escolhida de fora (varredura dirigida): não sorteia
    pares = list(pares) if pares_dados else list(itertools.combinations(range(m), 2))
    if len(pares) > max_pares and not pares_dados:
        pares = [pares[i] for i in rng.choice(len(pares), max_pares, replace=False)]
    if not pares:
        return []
    R = np.array([stats.rankdata(X[:, j], method="ordinal") - 1 for j in range(m)]).astype(int)
    real = [(_mic_ranks(R[a], R[b], graus), a, b) for a, b in pares]
    def um_nulo():
        mx = 0.0
        for a, b in pares:
            mx = max(mx, _mic_ranks(R[a], np.roll(R[b], int(rng.integers(1, n))), graus))
        return mx

    nulos = nulos_adapt(max(r[0] for r in real), um_nulo)
    out = []
    for val, a, b in sorted(real, reverse=True)[:5]:
        p = p_max(val, nulos)
        if p <= ALFA:
            rho = abs(float(stats.spearmanr(X[:, a], X[:, b]).statistic))
            tipo = "relacao_nao_linear" if rho < 0.3 else "relacao"
            out.append(achado("mic_relacoes", tipo, f"{nomes[a]} × {nomes[b]}: relação de qualquer forma (MIC {val:.2f}; correlação comum só {rho:.2f})" + (" — NÃO linear" if rho < 0.3 else ""),
                              val, p, a=nomes[a], b=nomes[b], mic=val, rho=rho))
    return out

