"""Ideias 36 a 55: caminhadas quânticas, massas e períodos (MRC 0.1.26). Cada nota só usa concursos anteriores."""
import math

import numpy as np

try:
    from .ideias_nucleo import INICIO, _imp, acertos, fdr, frase, julgar, p2, veredito
except ImportError:
    from ideias_nucleo import INICIO, _imp, acertos, fdr, frase, julgar, p2, veredito


def freq(C, w):
    i = np.arange(C["n"] + 1)
    return (C["S"][i] - C["S"][np.maximum(i - w, 0)]) / w


def _semente(C, w=60):
    return np.sqrt(_imp("massas_quantico").semente(C, "massa", w))


def _u(H, t):
    """exp(-iHt) de uma ligação simétrica entre dezenas."""
    v, V = np.linalg.eigh(H)
    return (V * np.exp(-1j * v * t)) @ V.T


def _anda(amp, U):
    return np.abs(amp @ U.T) ** 2


def _circulo(ordem=None):
    o = np.arange(60) if ordem is None else np.asarray(ordem)
    H = np.zeros((60, 60))
    H[o, np.roll(o, 1)] = H[np.roll(o, 1), o] = 1
    return H


def _volante():
    H = np.zeros((60, 60))
    for x in range(60):
        for y in (x + 10, x + 1 if x % 10 < 9 else 99):
            if y < 60:
                H[x, y] = H[y, x] = 1
    return H


def _saida(k, linhas, texto, extra=None):
    return {"veredito": veredito(linhas), "resumo": frase(linhas, texto), "numeros": {"variantes": linhas, **(extra or {})}}


def i36(C):
    a, H = _semente(C), _volante()
    return _saida(36, julgar({f"volante 6x10, tempo {t}": _anda(a, _u(H, t)) for t in (0.5, 1, 2, 4, 8)}, C["D"]), "Caminhada no volante")


def i37(C):
    n, D = C["n"], C["D"].astype(float)
    a = _semente(C)
    L = {}
    for t in (0.5, 2, 6):
        P = np.zeros((n + 1, 60))
        for i in range(200, n + 1, 50):                      # a rede é refeita a cada 50 concursos, só com os anteriores
            W = D[:i].T @ D[:i]
            np.fill_diagonal(W, 0)
            W = np.maximum(W - W.sum() / 3540, 0)            # só parcerias acima da média
            W /= np.linalg.eigvalsh(W)[-1]
            P[i:i + 50] = _anda(a[i:i + 50], _u(W, t))
        L[f"rede de parcerias, tempo {t}"] = P
    return _saida(37, julgar(L, C["D"]), "Caminhada na rede de parcerias")


def i38(C):
    n = C["n"]
    a, b = _semente(C), np.sqrt(_imp("massas_quantico").semente(C, "povo", 60))
    ang = np.radians((np.arange(60)[:, None] - np.arange(60)[None]) * 6)
    U = _u(_circulo(), 3)
    L = {}
    for g in (1.0, 3.0):
        E = np.exp(1j * g * np.cos(ang))
        m = np.zeros((n + 1, 60))
        for i in range(0, n + 1, 200):
            psi = a[i:i + 200, :, None] * b[i:i + 200, None, :] * E
            psi = np.einsum("xy,tyz,wz->txw", U, psi, U, optimize=True)
            m[i:i + 200] = (np.abs(psi) ** 2).sum(2)
        L[f"massa x povo, ligação {g:g}"] = m
    return _saida(38, julgar(L, C["D"]), "Duas caminhadas emaranhadas")


def i39(C):
    n, D = C["n"], C["D"]
    L = {}
    for g in (0.1, 0.3, 0.6):
        U = _u(_circulo(), 1.0)
        psi = np.full(60, 60 ** -0.5, complex)
        P = np.zeros((n + 1, 60))
        for i in range(n + 1):
            psi = U @ psi
            P[i] = np.abs(psi) ** 2
            if i < n:                                        # o sorteio mede em parte: puxa para as dezenas que saíram
                psi = psi * np.sqrt(1 - g + g * 10 * D[i])
                psi /= np.linalg.norm(psi)
        L[f"medição de {g:.0%}"] = P
    return _saida(39, julgar(L, C["D"]), "Medição parcial")


def i40(C):
    p0 = _semente(C) ** 2
    H, T = _circulo(), 6.0
    L = {}
    for m in (1, 2, 4, 12, 48):                              # quantas vezes o ruído destrói a onda no caminho
        M = np.linalg.matrix_power(np.abs(_u(H, T / m)) ** 2, m)
        L["quântica pura" if m == 1 else f"ruído {m}x"] = _anda(np.sqrt(p0), _u(H, T)) if m == 1 else p0 @ M.T
    linhas = julgar(L, C["D"])
    a, b = (next(r for r in linhas if r["nome"] == k) for k in ("quântica pura", "ruído 48x"))
    r = _saida(40, linhas, "Da onda pura à caminhada clássica")
    r["resumo"] += f" Diferença entre os extremos: {a['acertos'] - b['acertos']:+.3f} acerto."
    return r


def _espiral():
    G = np.arange(60).reshape(6, 10)
    out = []
    while G.size:
        out += G[0].tolist()
        G = np.rot90(G[1:])
    return out


def i41(C):
    a = _semente(C)
    cobra = [x for i, l in enumerate(np.arange(60).reshape(6, 10)) for x in (l if i % 2 == 0 else l[::-1])]
    col = np.arange(60).reshape(6, 10).T.ravel()
    L = {f"{nome}, tempo {t}": _anda(a, _u(_circulo(o), t)) for nome, o in (("espiral", _espiral()), ("vaivém", cobra), ("por colunas", col)) for t in (2, 6)}
    r = _saida(41, julgar(L, C["D"]), "Outras ordens das bolas")
    r["resumo"] += " A ordem física dentro do globo não é publicada; usei espiral, vaivém e colunas do volante."
    return r


def _ema(C, a):
    D, n = C["D"], C["n"]
    x = np.full((n + 1, 60), 0.1)
    for i in range(n):
        x[i + 1] = x[i] * (1 - a) + a * D[i]
    return x


def i42(C):
    L = {}
    for a, b in ((0.2, 0.05), (0.1, 0.02), (0.05, 0.01)):
        v = _ema(C, a) - _ema(C, b)
        ac = np.vstack([np.zeros((10, 60)), v[10:] - v[:-10]])
        L.update({f"velocidade {a}": v, f"freio {a}": -v, f"aceleração {a}": ac, f"inércia {a}": v + ac})
    return _saida(42, julgar(L, C["D"]), "Massa com velocidade e aceleração")


def i43(C):
    lin, col = np.divmod(np.arange(60), 10)
    d_c = np.abs((np.arange(60)[:, None] - np.arange(60)[None] + 30) % 60 - 30)
    d_v = np.hypot(lin[:, None] - lin[None], col[:, None] - col[None])
    m = freq(C, 60) - 0.1
    L = {}
    for nome, d in (("círculo", d_c), ("volante", d_v)):
        K = np.where(d > 0, 1 / np.maximum(d, 1) ** 2, 0)
        L[f"atração no {nome}"], L[f"repulsão no {nome}"] = m @ K, -m @ K
    return _saida(43, julgar(L, C["D"]), "Gravidade entre dezenas")


def _saiu(C):
    """1 na linha i quando o concurso anterior teve ganhador (o acumulado foi solto)."""
    return np.r_[0, np.nan_to_num(C["acumulou"], nan=1.0) == 0].astype(float)


def i44(C):
    s = _saiu(C)[:, None]
    p = np.nan_to_num(C["pressao"], nan=0.5)[:, None]
    f, i = freq(C, 60) - 0.1, np.minimum(C["idade"], 60) / 60 - 0.15
    L = {"quentes na pressão, atrasadas na soltura": f * p * (1 - s) + i * s, "atrasadas na pressão, quentes na soltura": i * p * (1 - s) + f * s,
         "quentes proporcionais à pressão": f * (2 * p - 1), "atrasadas proporcionais à pressão": i * (2 * p - 1)}
    return _saida(44, julgar(L, C["D"]), "Acumulado como pressão")


def i45(C):
    n = C["n"]
    v = C["volume"]
    g = np.flatnonzero(np.nan_to_num(C["acumulou"], nan=1.0) == 0)
    g = g[(g >= 5) & (g < n - 6)]
    janela = np.arange(-5, 6)
    M = np.array([np.nanmean(v[g + k]) for k in janela])
    d = C["dez"]
    med = d.mean(1)
    rep = np.array([len(set(d[i]) & set(d[i - 1])) for i in range(1, n)])
    x = np.array([med[i + 1:i + 6].mean() - med[i - 5:i].mean() for i in g])
    z1 = float(x.mean() / (x.std() / math.sqrt(len(x))))
    z2 = float((rep[g].mean() - 0.6) / math.sqrt(6 * .1 * .9 * 54 / 59 / len(g)))
    return {"veredito": "confirmada", "resumo": f"{len(g)} prêmios que saíram: as apostas caem {100 * (1 - math.exp(M[6] - M[5])):.0f}% no concurso seguinte e voltam a crescer. "
            f"As dezenas não mudam: média das bolas z {z1:+.1f}, repetidas do concurso premiado z {z2:+.1f}.",
            "numeros": {"premios": len(g), "volume_relativo_de_5_antes_a_5_depois": {str(int(k)): round(float(m), 3) for k, m in zip(janela, M)}, "z_media_das_bolas": round(z1, 2), "z_repetidas": round(z2, 2)}}


def _grade(C):
    mq = _imp("massas_quantico")
    cache, G = {}, {}
    for w in (12, 60, 240):
        for ast, f in (("nenhum", 0), ("lua", 5), ("todos", 5)):
            for t, p in mq.caminhada(C, "massa", w, ast, f, 8, [3, 12, 30], cache).items():
                G[f"{w}/{ast}/{t}"] = p
    return G


def escolher_no_passado(notas, D, recente=300, bloco=25):
    """A cada bloco usa a variante que mais acertou nos concursos anteriores. Devolve a nota montada e as escolhas."""
    nomes = list(notas)
    n = len(D)
    H = np.array([acertos(notas[k], D, inicio=0) for k in nomes])
    out, esc = np.zeros((n + 1, 60)), []
    for a in range(0, n + 1, bloco):
        j = int(np.argmax(H[:, max(0, a - recente):a].mean(1))) if a >= 100 else 0
        out[a:a + bloco] = notas[nomes[j]][a:a + bloco]
        esc.append(nomes[j])
    return out, esc


def i46(C):
    G = _grade(C)
    L, esc = {}, {}
    for r in (300, 1000, 5000):
        L[f"escolha pelos últimos {r}"], esc[r] = escolher_no_passado(G, C["D"], r)
    x = _saida(46, julgar(L, C["D"]), "Parâmetros aprendidos só com o passado", {"escolha_atual": {str(k): v[-1] for k, v in esc.items()}})
    x["proximo"] = {"APRENDIDA": L["escolha pelos últimos 1000"]}
    return x


def i47(C):
    mq = _imp("massas_quantico")
    s = mq.SERIES["MQ_ANTIPOVO"]
    linhas = julgar({"MQ_ANTIPOVO": mq.caminhada(C, *s[:5], [s[5]])[s[5]]}, C["D"])
    r = linhas[0]
    pl = _imp("ideias_prova").congelado(C, "MQ_ANTIPOVO")
    r["confirmou"] = False
    return {"veredito": "em acompanhamento", "resumo": f"No histórico: {r['acertos']:.3f} em 20 (acaso 2), z {r['z']:+.1f}, reserva {r['z_reserva']:+.1f}. Gravada antes do sorteio: {pl['n']} concurso(s) conferido(s). Só essa conta vale.", "numeros": {"historico": r, "congelado": pl}}


# ------------------------------------------------------------------ períodos
def i48(C):
    J = [2, 3, 4, 5, 6, 8, 10, 13, 17, 21, 26, 34, 43, 52, 60, 78, 104, 130, 156, 208, 260, 312, 400]
    G = {f"{s} {w}": x for w in J for s, x in (("quente", freq(C, w)), ("fria", -freq(C, w)))}
    linhas = julgar(G, C["D"])
    nota, esc = escolher_no_passado(G, C["D"], 1000)
    ap = julgar({"tamanho escolhido pelos dados": nota}, C["D"])[0]
    r = _saida(48, linhas, "Tamanhos de período de 2 a 400")
    r["resumo"] += f" Deixando os dados escolherem o tamanho: {ap['acertos']:.3f} (z {ap['z']:+.1f})."
    r["numeros"]["escolhido_pelos_dados"], r["numeros"]["tamanho_atual"] = ap, esc[-1]
    r["proximo"] = {"PERIODO_DOS_DADOS": nota}
    return r


def _quebra(X, rng, voltas=300, borda=100):
    """Maior mudança de frequência (qui-quadrado) em qualquer ponto, contra a mesma conta com a ordem embaralhada."""
    n = len(X)
    k = np.arange(borda, n - borda, 5)

    def maior(Y):
        S = np.cumsum(Y, 0)
        a = S[k - 1]
        p = S[-1] / n
        e = a - p * k[:, None]
        q = (e ** 2 / (np.maximum(p * (1 - p), 1e-9) * (k * (n - k) / n)[:, None])).sum(1)
        return q
    q = maior(X)
    ref = np.array([maior(X[rng.permutation(n)]).max() for _ in range(voltas)])
    return int(k[np.argmax(q)]), float(q.max()), float((1 + (ref >= q.max()).sum()) / (voltas + 1))


def i49(C):
    rng = np.random.default_rng(49)
    i, q, p = _quebra(C["D"].astype(float), rng)
    r = _imp("ideias_premio")._resid_volume(C)
    ok = np.flatnonzero(np.isfinite(r))
    x = r[ok]
    cortes = []

    def parte(a, b, fundo):
        if fundo == 0 or b - a < 160:
            return
        y = x[a:b]
        k = np.arange(60, len(y) - 60)
        s = np.cumsum(y)
        d = np.abs(s[k - 1] / k - (s[-1] - s[k - 1]) / (len(y) - k)) * np.sqrt(k * (len(y) - k) / len(y))
        z = d.max() / (y.std() * 4)                          # dinheiro tem memória: exige quatro vezes mais
        if z > 1.8:
            c = a + int(k[np.argmax(d)])
            cortes.append(c)
            parte(a, c, fundo - 1)
            parte(c, b, fundo - 1)
    parte(0, len(x), 3)
    L = [{"concurso": C["ids"][ok[c]], "data": str(C["datas"][ok[c]])} for c in sorted(cortes)]
    return {"veredito": "confirmada" if p < 0.05 else "igual ao acaso", "resumo": f"Nas dezenas, a maior mudança seria no concurso {C['ids'][i]}, com p {p:.2f}: {'acima do' if p < 0.05 else 'dentro do'} que o embaralhamento produz. Nas apostas há {len(L)} mudanças claras de regime.",
            "numeros": {"dezenas": {"concurso": C["ids"][i], "qui2": round(q, 1), "p": round(p, 4)}, "apostas": L}}


def locais(C):
    """Lugar do sorteio em quatro nomes, juntando as grafias."""
    out = []
    for t in C["F"]["local_sorteio"]:
        out.append("caminhão" if "CAMINH" in t else "auditório" if "AUDIT" in t else "estúdio de TV" if "TV" in t else "espaço fixo" if "ESPA" in t else "")
    return np.array(out)


def _chi_grupos(D, g, rng, voltas=500):
    ks = [k for k in sorted(set(g.tolist())) if k != "" and (g == k).sum() >= 30]
    m = np.isin(g, ks)
    X, y = D[m].astype(float), g[m]
    G = np.array([y == k for k in ks], float)
    N = G.sum(1)[:, None]
    E = N * X.mean(0)

    def q(H):
        return float(((H @ X - E) ** 2 / np.maximum(E, 1e-9)).sum())
    v = q(G)
    ref = np.array([q(G[:, rng.permutation(len(y))]) for _ in range(voltas)])
    return {"grupos": {k: int((y == k).sum()) for k in ks}, "qui2": round(v, 1), "esperado": round(float(ref.mean()), 1), "z": round(float((v - ref.mean()) / ref.std()), 2), "p": round(float((1 + (ref >= v).sum()) / (voltas + 1)), 4)}


def i50(C):
    rng = np.random.default_rng(50)
    r = _chi_grupos(C["D"], locais(C), rng)
    return {"veredito": "confirmada" if r["p"] < 0.01 else "igual ao acaso", "resumo": f"Comparei {', '.join(f'{k} ({v})' for k, v in r['grupos'].items())}. A diferença de frequência das dezenas entre os lugares dá p {r['p']:.2f}"
            + (": maior que a do embaralhamento." if r["p"] < 0.01 else ", o normal do acaso.") + " A Caixa não informa qual globo ou jogo de bolas foi usado.", "numeros": r}


def i51(C):
    rng = np.random.default_rng(51)
    n = 2 ** int(math.log2(C["n"]))
    X = C["D"][-n:].astype(float)

    def energia(Y):
        out, Z = [], Y
        while len(Z) > 8:
            out.append(float((((Z[0::2] - Z[1::2]) / math.sqrt(2)) ** 2).mean()))
            Z = (Z[0::2] + Z[1::2]) / math.sqrt(2)
        return np.array(out)
    v = energia(X)
    ref = np.array([energia(X[rng.permutation(n)]) for _ in range(300)])
    z = (v - ref.mean(0)) / ref.std(0)
    q = fdr([p2(x) for x in z])
    L = [{"escala_em_concursos": 2 ** (j + 1), "z": round(float(a), 2), "q": round(float(b), 3)} for j, (a, b) in enumerate(zip(z, q))]
    a = [x["escala_em_concursos"] for x in L if x["q"] < 0.05]
    return {"veredito": "sinal a acompanhar" if a else "igual ao acaso", "resumo": f"Ondas de 2 a {L[-1]['escala_em_concursos']} concursos: " + (f"energia fora do normal nas escalas {a}." if a else "em nenhuma escala as dezenas oscilam mais do que no embaralhamento."), "numeros": {"escalas": L}}


def i52(C):
    n = C["n"]
    wd = np.array([d.weekday() if d else -1 for d in C["datas"]])
    L = {}
    for w in (20, 60):
        x = np.zeros((n + 1, 60))
        for k in range(7):
            ix = np.flatnonzero(wd == k)
            s = np.vstack([np.zeros((1, 60)), np.cumsum(C["D"][ix[ix < n]], 0)])
            for j, i in enumerate(ix):
                x[i] = s[j] - s[max(0, j - w)]
        L[f"quentes do mesmo dia, {w}"], L[f"frias do mesmo dia, {w}"] = x, -x
    r = _saida(52, julgar(L, C["D"]), "Cada dia da semana como série própria")
    r["numeros"]["frequencia_por_dia"] = _chi_grupos(C["D"], np.array([str(x) if x >= 0 else "" for x in wd[:n]]), np.random.default_rng(52))
    return r


def i53(C):
    n, D = C["n"], C["D"].astype(np.float32)
    L = {}
    for m in (2, 4, 8):
        S = D @ D.T                                          # dezenas em comum entre cada par de concursos
        T = np.zeros((n, n), np.float32)
        for k in range(m):                                   # trecho de m concursos seguidos parecido com outro trecho
            T[m:, m:] += S[m - k - 1:n - k - 1, m - k - 1:n - k - 1]
        x = np.zeros((n + 1, 60))
        for i in range(INICIO - 50, n):
            v = T[i, m:i]
            j = np.argpartition(-v, 25)[:25] + m
            x[i] = D[j].sum(0)
        s = sum(D[n - k - 1] @ D[np.maximum(np.arange(n) - k - 1, 0)].T for k in range(m))
        s[:m] = -1
        x[n] = D[np.argpartition(-s, 25)[:25]].sum(0)
        L[f"trechos de {m} concursos"] = x
    r = _saida(53, julgar(L, C["D"]), "Trechos parecidos do passado e o que veio depois")
    r["proximo"] = {"TRECHOS": L["trechos de 4 concursos"]}
    return r


def i54(C):
    n = C["n"]
    c = INICIO + int((n - INICIO) * 0.7)
    L = []
    for f in range(6):
        fx = slice(10 * f, 10 * f + 10)
        Y = C["D"][:, fx]
        for w in (5, 12, 26, 52, 104, 208):
            x = freq(C, w)[:n, fx]
            x = x - x.mean(1, keepdims=True)
            y = Y - Y.mean(1, keepdims=True)
            g = (x * y).sum(1) / np.sqrt((x ** 2).sum(1) + 1e-9)
            z = lambda t: float(t.mean() / (t.std() / math.sqrt(len(t))))  # noqa: E731
            L.append({"faixa": f"{10 * f + 1} a {10 * f + 10}", "periodo": w, "z_descoberta": round(z(g[INICIO:c]), 2), "z_reserva": round(z(g[c:]), 2)})
    for r, q in zip(L, fdr([p2(r["z_descoberta"]) for r in L])):
        r["q"] = round(float(q), 3)
        r["confirmou"] = bool(q < 0.05 and r["z_descoberta"] * r["z_reserva"] > 0 and abs(r["z_reserva"]) > 1.96)
    L.sort(key=lambda r: -abs(r["z_descoberta"]))
    k = sum(r["confirmou"] for r in L)
    return {"veredito": "confirmada" if k else "igual ao acaso", "resumo": f"{len(L)} combinações de faixa e período; {k} confirmada(s). A mais forte: dezenas {L[0]['faixa']}, período {L[0]['periodo']} (z {L[0]['z_descoberta']:+.1f}, reserva {L[0]['z_reserva']:+.1f}).", "numeros": {"combinacoes": L}}


def i55(C):
    O = C["F"]["ordem"]
    ok = O[:, 0] > 0
    X = O[ok].astype(float)
    n = len(X)
    d = np.abs(np.diff(X, axis=1))
    esp = 61 / 3
    var = 58 * 61 / 18  # variância de |a-b| para duas bolas diferentes de 1 a 60
    rng = np.random.default_rng(55)
    T = {}
    T["distância entre bolas seguidas"] = (d.mean() - esp) / math.sqrt(var / d.size)
    ult = X[1:, 0]
    pen = X[:-1, 5]
    T["última bola e a primeira do próximo"] = float(np.corrcoef(pen, ult)[0, 1]) * math.sqrt(n - 1)
    T["mesma posição em concursos seguidos"] = float(np.mean([np.corrcoef(X[:-1, j], X[1:, j])[0, 1] for j in range(6)])) * math.sqrt(6 * (n - 1))
    T["primeira e última do mesmo sorteio"] = (float(np.corrcoef(X[:, 0], X[:, 5])[0, 1]) + 1 / 59) * math.sqrt(n - 1)
    alt = ((np.diff(X, axis=1)[:, 1:] * np.diff(X, axis=1)[:, :-1]) < 0).mean()
    ref = np.array([((np.diff(Y, axis=1)[:, 1:] * np.diff(Y, axis=1)[:, :-1]) < 0).mean() for Y in (np.take_along_axis(X, np.argsort(rng.random(X.shape), 1), 1) for _ in range(300))])
    T["sobe e desce dentro do sorteio"] = (alt - ref.mean()) / ref.std()
    q = fdr([p2(z) for z in T.values()])
    L = [{"teste": k, "z": round(float(z), 2), "q": round(float(a), 3)} for (k, z), a in zip(T.items(), q)]
    a = [r["teste"] for r in L if r["q"] < 0.05]
    return {"veredito": "sinal a acompanhar" if a else "igual ao acaso", "resumo": f"{n} sorteios com a ordem de saída, {len(L)} testes: " + (f"fora do normal em {', '.join(a)}." if a else "nenhum microperíodo dentro do sorteio."), "numeros": {"testes": L}}


IDEIAS = {k: globals()[f"i{k}"] for k in range(36, 56)}
