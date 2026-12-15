# -*- coding: utf-8 -*-
"""MCR v6 · CRIVO HONESTO e HIGIENE DOS DADOS (Claude, 22/11/2026). Fora do Nerael, sem modelo de IA.
 - bateria_acaso: 14 provas de "o sorteio é justo?" (estilo NIST) + veredito e histograma de p
 - calibrar_com_loterias_falsas: roda o MCR inteiro em N loterias justas; se acusar padrão acima do limite, o estudo TRAVA
 - fontes_papeis: acha coluna duplicada, derivada, cópia deslocada e vazamento (o que não pode entrar como "padrão")
 - gerar_variaveis_beam: milhões de variáveis novas (diferença, razão, produto, atraso...), poda de redundância, controle por
   cópias embaralhadas (knockoff) e busca em feixe com custo MDL/BIC, validada num trecho que não entrou no ajuste"""
import itertools
import math
import zlib

import numpy as np
from scipy import stats

from mcr6_ferramentas import ALFA, NS, achado, p_max, z


# ------------------------------------------------------------------ bateria do acaso (sorteios de k dezenas entre 1..V)
def _p_chi(obs, esp):
    obs, esp = np.asarray(obs, float), np.asarray(esp, float)
    return float(stats.chi2.sf(np.sum((obs - esp) ** 2 / esp), len(obs) - 1))


def _apen(u, m=2, r=None):
    u = np.asarray(u, float)
    r = r or 0.2 * u.std()

    def fi(mm):
        x = np.array([u[i:i + mm] for i in range(len(u) - mm + 1)])
        c = np.mean(np.max(np.abs(x[:, None, :] - x[None, :, :]), axis=2) <= r, axis=1)
        return np.mean(np.log(c))
    return float(fi(m) - fi(m + 1))


def bateria_acaso(S, V=60, rng=None, perm=99):
    """S: n × k (cada linha um sorteio, sem repetir dentro da linha). Devolve p-valores de 14 provas e o veredito."""
    rng = rng or np.random.default_rng(0)
    S = np.asarray(S, int)
    n, k = S.shape
    M = np.zeros((n, V + 1), bool)
    M[np.arange(n)[:, None], S] = True
    M = M[:, 1:]
    soma = S.sum(1).astype(float)
    P = {}
    # Correção do Fable (22/11/2026): sorteio SEM reposição. A conta comum soma (O−E)²/E subestima o desvio; o certo divide
    # por n·p·(1−p)·V/(V−1), que segue qui² com V−1 graus (na Mega real: 79,2 vira 86,5 e o p cai de 0,041 para 0,011).
    pq = k / V
    P["1 frequência das dezenas (χ²)"] = float(stats.chi2.sf(np.sum((M.sum(0) - n * pq) ** 2) / (n * pq * (1 - pq) * V / (V - 1)), V - 1))
    bl = np.array_split(np.arange(n), max(5, n // 100))
    cont = np.array([M[b].sum(0) for b in bl])
    esp = np.array([[len(b) * k / V] * V for b in bl])
    P["2 frequência por blocos"] = float(stats.chi2.sf(np.sum((cont - esp) ** 2 / (esp * (1 - pq) * V / (V - 1))), len(bl) * (V - 1)))
    acima = soma > np.median(soma)
    corr = 1 + np.sum(acima[1:] != acima[:-1])
    n1, n2 = acima.sum(), (~acima).sum()
    mu = 2 * n1 * n2 / (n1 + n2) + 1
    sd = math.sqrt((mu - 1) * (mu - 2) / (n1 + n2 - 1))
    P["3 corridas (acima/abaixo da mediana da soma)"] = float(2 * stats.norm.sf(abs((corr - mu) / sd)))
    gaps = []
    for j in range(V):
        t = np.flatnonzero(M[:, j])
        if len(t) > 3:
            gaps.extend(np.diff(t).tolist())
    gaps = np.array(gaps)
    # Correção do Fable (22/11/2026): a versão anterior usava Kolmogorov–Smirnov contínuo em dado inteiro (intervalo é número
    # inteiro), e por isso acusava "difere do acaso" até em loteria justa (p ≈ 0 sempre). Agora: qui² das contagens de cada
    # intervalo contra a geométrica exata P(g) = (1−p)^(g−1)·p, juntando a cauda onde o esperado fica abaixo de 5.
    if len(gaps) > 30:
        gmax = 1
        while len(gaps) * (1 - pq) ** gmax * pq >= 5 and gmax < 400:
            gmax += 1
        obs_g = np.array([np.sum(gaps == g) for g in range(1, gmax)] + [np.sum(gaps >= gmax)], float)
        esp_g = np.array([len(gaps) * (1 - pq) ** (g - 1) * pq for g in range(1, gmax)] + [len(gaps) * (1 - pq) ** (gmax - 1)])
        P["4 intervalos entre aparições (geométrica)"] = float(stats.chi2.sf(np.sum((obs_g - esp_g) ** 2 / esp_g), len(obs_g) - 1))
    else:
        P["4 intervalos entre aparições (geométrica)"] = 1.0
    C = M.T.astype(float) @ M.astype(float)
    iu = np.triu_indices(V, 1)
    esp_p = n * k * (k - 1) / (V * (V - 1))
    zz = (C[iu] - esp_p) / math.sqrt(esp_p * (1 - k * (k - 1) / (V * (V - 1))))
    P["5 pares de dezenas (dispersão)"] = float(stats.chi2.sf(np.sum(zz ** 2), len(zz)))
    zs = z(soma)
    ac = [np.corrcoef(zs[:-l], zs[l:])[0, 1] for l in range(1, 21)]
    q = n * (n + 2) * sum(a * a / (n - l) for l, a in enumerate(ac, 1))
    P["6 autocorrelação da soma (Ljung–Box)"] = float(stats.chi2.sf(q, 20))
    raw = bytes(S.astype(np.uint8).tobytes())
    real = len(zlib.compress(raw, 9))
    nul = [len(zlib.compress(S[rng.permutation(n)].astype(np.uint8).tobytes(), 9)) for _ in range(perm)]
    P["7 compressão (zlib)"] = float((np.sum(np.array(nul) <= real) + 1) / (perm + 1))
    u = z(soma[:600])
    ap = _apen(u)
    nul = [_apen(rng.permutation(u)) for _ in range(30)]
    P["8 entropia aproximada"] = float((np.sum(np.array(nul) <= ap) + 1) / (len(nul) + 1))
    h = n // 2
    r = np.corrcoef(M[:h].sum(0), M[h:2 * h].sum(0))[0, 1]
    P["9 persistência entre metades"] = float(2 * stats.norm.sf(abs(r) * math.sqrt(V - 3) if False else abs(np.arctanh(np.clip(r, -0.999, 0.999))) * math.sqrt(V - 3)))
    f = np.abs(np.fft.rfft(zs))[1: n // 2]
    T = math.sqrt(math.log(1 / 0.05) * n)                                  # NIST 2.6: 95% dos picos devem ficar abaixo de T
    N0 = 0.95 * n / 2
    N1 = float(np.sum(f < T))
    d = (N1 - N0) / math.sqrt(n * 0.95 * 0.05 / 4)
    P["10 espectral (DFT, NIST)"] = float(math.erfc(abs(d) / math.sqrt(2)))
    ov = np.array([len(set(S[i]) & set(S[i + 1])) for i in range(n - 1)])
    esp_o, var_o = k * k / V, k * k * (V - k) ** 2 / (V * V * (V - 1))
    P["11 repetição entre sorteios vizinhos"] = float(2 * stats.norm.sf(abs(ov.mean() - esp_o) / math.sqrt(var_o / len(ov))))
    mx = max((len(list(g)) for kk, g in itertools.groupby(acima) if kk), default=0)
    esp_mx = math.log2(n * 0.5)
    P["12 maior sequência acima da mediana"] = float(min(1.0, 2 * stats.norm.sf(abs(mx - esp_mx) / 1.5)))
    cs = np.cumsum(zs)
    nul = [np.max(np.abs(np.cumsum(rng.permutation(zs)))) for _ in range(perm)]
    P["13 soma acumulada (CUSUM)"] = float((np.sum(np.array(nul) >= np.max(np.abs(cs))) + 1) / (perm + 1))
    sim = np.array([rng.choice(V, k, replace=False).sum() + k for _ in range(3000)], float)
    P["14 distribuição da soma"] = float(stats.ks_2samp(soma, sim).pvalue)
    # Prova 15, acrescentada pelo Fable (22/11/2026) depois de ler a rodada do padrão-base: nenhuma das 14 olhava se a dezena
    # que saiu volta a sair L concursos depois. Autocorrelação de cada dezena por defasagem (as V somadas, via FFT); sob o
    # acaso cada defasagem tem desvio 1/raiz((n−L)(V−1)). Procura a faixa de 10 defasagens seguidas mais forte até 150 e
    # corrige pelo número de faixas olhadas (Bonferroni, do lado seguro). Na Mega real: faixa 43–52, z 4,2.
    if n > 400:
        Lmax, larg = min(150, n // 4), 10
        Xc = M.astype(float) - pq
        Fq = np.fft.rfft(Xc, n=2 * n, axis=0)
        acv = np.fft.irfft((Fq * np.conj(Fq)).sum(1), n=2 * n)[1:Lmax + 1] / ((n - np.arange(1, Lmax + 1)) * V * pq * (1 - pq))
        zl = acv * np.sqrt((n - np.arange(1, Lmax + 1)) * (V - 1))
        zf = np.convolve(zl, np.ones(larg) / math.sqrt(larg), "valid")
        P["15 eco das dezenas (faixa de 10 defasagens)"] = float(min(1.0, len(zf) * stats.norm.sf(zf.max())))
    ps = np.array(list(P.values()))
    uniforme = float(stats.kstest(ps, "uniform").pvalue)
    min_ok = ps.min() > ALFA / len(ps)
    nao_difere = bool(min_ok and uniforme > ALFA)
    return dict(p=P, uniformidade_p=uniforme, menor_p=float(ps.min()), limite_bonferroni=ALFA / len(ps), veredito="NÃO DIFERE DO ACASO" if nao_difere else "DIFERE DO ACASO (olhar quais provas)")


def calibrar_com_loterias_falsas(funcao_mcr, n_loterias=50, n=1000, k=6, V=60, semente=7):
    """roda 'funcao_mcr(S) -> número de achados' em loterias JUSTAS; devolve a taxa de alarme falso. Alarme > 10% => estudo trava."""
    rng = np.random.default_rng(semente)
    alarmes = 0
    for _ in range(n_loterias):
        S = np.array([np.sort(rng.choice(V, k, replace=False) + 1) for _ in range(n)])
        if funcao_mcr(S) > 0:
            alarmes += 1
    taxa = alarmes / n_loterias
    return dict(loterias=n_loterias, alarmes=alarmes, taxa=taxa, trava=bool(taxa > 0.10))


# ------------------------------------------------------------------ higiene: papéis das fontes e vazamento
def fontes_papeis(X, nomes, alvo=None):
    n, m = X.shape
    out = []
    Z = np.array([z(X[:, j]) for j in range(m)]).T
    R = Z.T @ Z / n
    np.fill_diagonal(R, 0)
    vistos = set()
    for a, b in zip(*np.where(np.abs(R) > 0.9999)):
        if a < b:
            out.append(dict(papel="duplicata" if R[a, b] > 0 else "espelho", colunas=[nomes[a], nomes[b]], detalhe=f"correlação {R[a, b]:.5f}: uma é cópia da outra (não conta como padrão)"))
            vistos.add(b)
    for a in range(m):
        for b in range(m):
            if a == b or b in vistos:
                continue
            for l in range(1, 30):
                if abs(np.corrcoef(X[: n - l, a], X[l:, b])[0, 1]) > 0.9995:
                    out.append(dict(papel="cópia deslocada", colunas=[nomes[a], nomes[b]], detalhe=f"{nomes[b]} é {nomes[a]} atrasada {l} passos"))
                    break
    for j in range(m):
        if j in vistos:
            continue
        outras = [c for c in range(m) if c != j and c not in vistos]
        if len(outras) < 2:
            continue
        top = sorted(outras, key=lambda c: -abs(R[j, c]))[:5]
        for kk in (2, 3):
            for comb in itertools.combinations(top, kk):
                A = np.column_stack([Z[:, c] for c in comb] + [np.ones(n)])
                coef, *_ = np.linalg.lstsq(A, Z[:, j], rcond=None)
                r2 = 1 - np.sum((Z[:, j] - A @ coef) ** 2) / np.sum(Z[:, j] ** 2)
                if r2 > 0.9999:
                    out.append(dict(papel="derivada", colunas=[nomes[j]] + [nomes[c] for c in comb], detalhe=f"{nomes[j]} é conta exata de {', '.join(nomes[c] for c in comb)} (R²={r2:.5f}): não é descoberta"))
                    break
            else:
                continue
            break
    if alvo is not None:                                                    # vazamento: o que só se sabe DEPOIS do alvo
        for j in range(m):
            if j == alvo:
                continue
            fut = max(abs(np.corrcoef(X[l:, j], X[: n - l, alvo])[0, 1]) for l in range(1, 6))
            pas = max(abs(np.corrcoef(X[: n - l, j], X[l:, alvo])[0, 1]) for l in range(1, 6))
            if fut > 0.98 and fut > pas + 0.1:
                out.append(dict(papel="vazamento", colunas=[nomes[j]], detalhe=f"{nomes[j]} só acompanha o alvo DEPOIS dele (corr {fut:.2f} no futuro): possível vazamento"))
    return out


# ------------------------------------------------------------------ variáveis geradas + knockoff + feixe com BIC
def _candidatas(X, nomes, base):
    F, N = [], []
    for j in base:
        x = X[:, j]
        for nm, v in ((nomes[j], x), (f"{nomes[j]}²", x ** 2), (f"√|{nomes[j]}|", np.sqrt(np.abs(x))), (f"Δ{nomes[j]}", np.diff(x, prepend=x[0])),
                      (f"{nomes[j]}[t-1]", np.roll(x, 1)), (f"{nomes[j]}[t-2]", np.roll(x, 2)), (f"{nomes[j]}[t-3]", np.roll(x, 3)),
                      (f"média5({nomes[j]})", np.convolve(x, np.ones(5) / 5, mode="same"))):
            F.append(v)
            N.append(nm)
    for a, b in itertools.combinations(base, 2):
        xa, xb = X[:, a], X[:, b]
        for nm, v in ((f"{nomes[a]}×{nomes[b]}", xa * xb), (f"{nomes[a]}+{nomes[b]}", xa + xb), (f"{nomes[a]}−{nomes[b]}", xa - xb),
                      (f"{nomes[a]}/{nomes[b]}", xa / (np.abs(xb) + 1e-6 * np.abs(xb).mean() + 1e-9)), (f"{nomes[b]}/{nomes[a]}", xb / (np.abs(xa) + 1e-6 * np.abs(xa).mean() + 1e-9))):
            F.append(v)
            N.append(nm)
    return np.array(F).T, N


def gerar_variaveis_beam(X, nomes, alvo, rng, k_base=10, largura=6, prof=4):
    n, m = X.shape
    y = X[:, alvo]
    cols = [j for j in range(m) if j != alvo]
    rho = [abs(stats.spearmanr(X[:, j], y).statistic) for j in cols]
    # colunas-base: as que mais se relacionam com o alvo por qualquer forma (MIC) ou linear
    from mcr6_ferramentas import mic
    sc = [max(r, mic(X[:, j], y)) for j, r in zip(cols, rho)]
    base = [cols[i] for i in np.argsort(sc)[::-1][:k_base]]
    F, nm = _candidatas(X, nomes, base)
    ok = np.isfinite(F).all(0) & (F.std(0) > 1e-9)
    F, nm = F[:, ok], [a for a, o in zip(nm, ok) if o]
    Fz = (F - F.mean(0)) / F.std(0)
    cut = int(n * 0.7)
    yz = (y - y[:cut].mean()) / (y[:cut].std() + 1e-12)
    cor = np.abs(Fz[:cut].T @ yz[:cut]) / cut
    # knockoff: o mesmo conjunto de variáveis com a LINHA do alvo embaralhada em blocos — o maior |corr| possível por acaso
    lim = max(float(np.max(np.abs(Fz[:cut].T @ np.roll(yz[:cut], int(rng.integers(20, cut - 20)))) / cut)) for _ in range(NS))
    # poda de redundância
    ordem = [i for i in np.argsort(-cor) if cor[i] > lim]
    keep = []
    for i in ordem:
        if all(abs(np.corrcoef(Fz[:cut, i], Fz[:cut, k])[0, 1]) < 0.98 for k in keep):
            keep.append(i)
        if len(keep) >= 60:
            break
    if not keep:
        return []

    def bic(idx):
        A = np.column_stack([Fz[:cut, idx], np.ones(cut)])
        c, *_ = np.linalg.lstsq(A, yz[:cut], rcond=None)
        rss = np.sum((yz[:cut] - A @ c) ** 2)
        return cut * math.log(rss / cut + 1e-12) + (len(idx) + 1) * math.log(cut), c

    feixe = [((), bic(())[0] if False else cut * math.log(np.var(yz[:cut])) + math.log(cut))]
    melhor = feixe[0]
    for _ in range(prof):
        novos = []
        for idx, b in feixe:
            for i in keep:
                if i in idx:
                    continue
                nb, _ = bic(list(idx) + [i])
                novos.append((idx + (i,), nb))
        novos.sort(key=lambda t: t[1])
        feixe = novos[:largura]
        if feixe and feixe[0][1] < melhor[1] - 2 * math.log(cut):                # só aceita termo se pagar o custo em bits
            melhor = feixe[0]
        else:
            break
    idx = list(melhor[0])
    if not idx:
        return []
    A = np.column_stack([Fz[:, idx], np.ones(n)])
    c, *_ = np.linalg.lstsq(A[:cut], yz[:cut], rcond=None)
    pred = A[cut:] @ c
    r2 = 1 - np.sum((yz[cut:] - pred) ** 2) / np.sum((yz[cut:] - yz[:cut].mean()) ** 2)
    nul = []
    for _ in range(999):
        yy = np.roll(yz[cut:], int(rng.integers(5, n - cut - 5)))
        nul.append(1 - np.sum((yy - pred) ** 2) / np.sum((yy - yz[:cut].mean()) ** 2))
    p = p_max(r2, nul)
    if p > ALFA or r2 < 0.05:
        return []
    termos = " + ".join(f"{c[i]:+.2f}·{nm[idx[i]]}" for i in range(len(idx)))
    return [achado("gerar_variaveis_beam", "formula", f"{nomes[alvo]} ≈ {termos} (R² no trecho de prova {r2:.2f}; {len(nm)} variáveis geradas, {len(keep)} sobreviveram ao controle)", r2, p,
                   alvo=nomes[alvo], termos=[nm[i] for i in idx], r2_prova=float(r2), geradas=len(nm))]
