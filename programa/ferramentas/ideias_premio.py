"""Ideias 16 a 35: valor do prêmio e comportamento das pessoas (MRC 0.1.26).

Medida central ("repartir"): log de quantos acertaram a quadra dividido pelo esperado para o número de apostas. Positivo =
saíram dezenas que o povo joga, e o prêmio foi dividido por mais gente. Nada aqui muda a chance de acertar.
"""
import math
from collections import Counter

import numpy as np

try:
    from .ideias_nucleo import N_SENA, P_QUADRA, P_QUINA, fdr, ols, p2, r2
except ImportError:
    from ideias_nucleo import N_SENA, P_QUADRA, P_QUINA, fdr, ols, p2, r2

DESENHOS = ("mesma_linha", "mesma_coluna", "diagonal", "cruz", "vizinhas", "multiplos_de_5", "progressao", "mesmo_final", "ate_12", "ate_31")


def desenho(j):
    """Medidas de um jogo de 6 no volante de 6 linhas × 10 colunas."""
    j = sorted(int(x) for x in j)
    lin, col = [(x - 1) // 10 for x in j], [(x - 1) % 10 for x in j]
    pares = [(a, b) for i, a in enumerate(range(6)) for b in range(i + 1, 6)]
    d = [b - a for a, b in zip(j, j[1:])]
    s = set(j)
    cruz = max(sum(y in s for y in (x, x - 1, x + 1, x - 10, x + 10)) for x in j)
    return np.array([max(Counter(lin).values()), max(Counter(col).values()),
                     sum(abs(lin[a] - lin[b]) == abs(col[a] - col[b]) == 1 for a, b in pares), cruz,
                     sum(x == 1 for x in d), sum(x % 5 == 0 for x in j), max(Counter(d).values()),
                     max(Counter(x % 10 for x in j).values()), sum(x <= 12 for x in j), sum(x <= 31 for x in j)], float)


class Povo:
    """Modelo de popularidade: 60 dezenas mais o desenho do jogo, aprendido no que já foi pago."""

    def __init__(self, C, ate=None, ridge=20.0):
        ok = np.isfinite(C["repartir"])
        ok &= np.arange(C["n"]) < (C["n"] if ate is None else ate)
        self.usados = int(ok.sum())
        G = np.array([desenho(d) for d in C["dez"][ok]])
        self.mu, self.sd = G.mean(0), G.std(0) + 1e-9
        X = np.column_stack([C["D"][ok] - 0.1, (G - self.mu) / self.sd])
        y = C["repartir"][ok]
        self.b = y.mean()
        A = X.T @ X + np.diag(np.r_[np.full(60, ridge), np.full(len(DESENHOS), ridge)])
        self.w = np.linalg.solve(A, X.T @ (y - self.b))
        self.erro = float((y - self.b - X @ self.w).std())
        rng = np.random.default_rng(16)
        self.ref = np.sort(self.prever([rng.choice(60, 6, replace=False) + 1 for _ in range(4000)]))

    def prever(self, jogos):
        X = np.zeros((len(jogos), 60 + len(DESENHOS)))
        for i, j in enumerate(jogos):
            X[i, :60] = -0.1
            X[i, [int(x) - 1 for x in j]] = 0.9
            X[i, 60:] = (desenho(j) - self.mu) / self.sd
        return self.b + X @ self.w

    def nota(self, jogo):
        """17: 0 = ninguém joga assim, 100 = o mais popular."""
        j = sorted({int(x) for x in jogo})
        if len(j) != 6 or j[0] < 1 or j[-1] > 60:
            raise ValueError("Digite 6 dezenas diferentes, de 1 a 60")
        v = float(self.prever([j])[0])
        w = self.w[[x - 1 for x in j]]
        return {"jogo": j, "popularidade_0_a_100": round(100 * float(np.searchsorted(self.ref, v)) / len(self.ref), 1),
                "divide_com": round(math.exp(v - float(np.median(self.ref))), 2),
                "mais_jogada": j[int(np.argmax(w))], "menos_jogada": j[int(np.argmin(w))],
                "leitura": "divide_com: gente por prêmio em relação a um jogo típico (1 = igual). Não muda a chance de acertar."}

    def gerar(self, quantos=10, semente=0, dezenas=None, max_iguais=2):
        """16: jogos pouco jogados e diferentes entre si (no máximo `max_iguais` dezenas repetidas entre dois jogos)."""
        rng = np.random.default_rng(semente)
        base = np.array(sorted(dezenas) if dezenas else range(1, 61))
        peso = np.exp(-1.5 * (self.w[base - 1] - self.w[base - 1].mean()) / (self.w[:60].std() + 1e-9))
        cand = {tuple(sorted(int(x) for x in rng.choice(base, 6, replace=False, p=peso / peso.sum()))) for _ in range(4000)}
        cand = sorted(cand)
        o = np.argsort(self.prever(cand))
        out = []
        for i in o:
            if all(len(set(cand[i]) & set(x)) <= max_iguais for x in out):
                out.append(cand[i])
                if len(out) >= quantos:
                    break
        return [list(x) for x in out]


_POVO = {}


def povo(C):
    k = (C["ids"][-1], C["n"])
    if k not in _POVO:
        _POVO.clear()
        _POVO[k] = Povo(C)
    return _POVO[k]


def _tst(x, y):
    """Correlação e z (Fisher) de duas colunas, só onde há dado."""
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 30 or x.std() == 0 or y.std() == 0:
        return 0.0, 0.0
    r = float(np.corrcoef(x, y)[0, 1])
    return r, math.atanh(max(min(r, 0.999), -0.999)) * math.sqrt(len(x) - 3)


def _duas_partes(nomes, X, y):
    """Correlação de cada coluna com y na descoberta (70%) e na reserva, com FDR."""
    c = int(len(y) * 0.7)
    L = []
    for j, nome in enumerate(nomes):
        a, b, t = _tst(X[:c, j], y[:c]), _tst(X[c:, j], y[c:]), _tst(X[:, j], y)
        L.append({"nome": nome, "correlacao": round(t[0], 3), "z_descoberta": round(a[1], 2), "z_reserva": round(b[1], 2)})
    for r, q in zip(L, fdr([p2(r["z_descoberta"]) for r in L])):
        r["q"] = round(float(q), 4)
        r["confirmou"] = bool(q < 0.05 and r["z_descoberta"] * r["z_reserva"] > 0 and abs(r["z_reserva"]) > 1.96)
    return L


def _ok(L):
    return "confirmada" if any(r["confirmou"] for r in L) else "sem efeito"


def _lista(L):
    c = [f"{r['nome']} ({r['correlacao']:+.2f})" for r in L if r["confirmou"]]
    return "confirmado: " + ", ".join(c) if c else "nenhum efeito se repetiu na reserva"


def _resto(C):
    """repartir sem o que as dezenas soltas explicam (para medir desenho, repetição e listas à parte). Só passado."""
    if "resto" not in C:
        n = C["n"]
        out = np.full(n, np.nan)
        y = C["repartir"]
        ok = np.isfinite(y)
        A, b, s, k = np.eye(60) * 20.0, np.zeros(60), 0.0, 0
        w = np.zeros(60)
        for i in range(n):
            if not ok[i]:
                continue
            x = C["D"][i] - 0.1
            if k >= 200:
                out[i] = y[i] - s / k - x @ w
            A += np.outer(x, x)
            s, k = s + y[i], k + 1
            b += x * (y[i] - s / k)
            if k % 10 == 0:
                w = np.linalg.solve(A, b)
        C["resto"] = out
    return C["resto"]


# ------------------------------------------------------------------ 16 a 23
def i16(C):
    ok = np.flatnonzero(np.isfinite(C["repartir"]))
    c = int(ok[int(len(ok) * 0.7)])
    P = Povo(C, c)
    te = ok[ok >= c]
    prev = P.prever(C["dez"][te])
    y = C["repartir"][te]
    lp = C["premio_real"][te]
    q = np.quantile(prev, [0.2, 0.8])
    ganho = math.exp(np.nanmean(y[prev >= q[1]]) - np.nanmean(y[prev <= q[0]])) - 1
    G = povo(C).gerar(10, C["ids"][-1] + 1)
    P2 = povo(C)
    return {"veredito": "confirmada", "resumo": f"Em {len(te)} concursos que o modelo não viu, ele explica {100 * r2(y, prev, C['repartir'][ok[ok < c]].mean()):.0f}% "
            f"da divisão do prêmio. Quando saem dezenas impopulares, a quadra paga cerca de {100 * ganho:.0f}% mais. Gerador pronto.",
            "numeros": {"r2_fora_da_amostra": round(r2(y, prev, C["repartir"][ok[ok < c]].mean()), 3), "correlacao": round(float(np.corrcoef(prev, y)[0, 1]), 3),
                        "ganho_quadra_impopular_pct": round(100 * ganho, 1), "premio_4_mediano_impopular": round(float(np.exp(np.nanmedian(lp[prev <= q[0]]))), 2),
                        "premio_4_mediano_popular": round(float(np.exp(np.nanmedian(lp[prev >= q[1]]))), 2),
                        "jogos": [{"jogo": j, "popularidade": P2.nota(j)["popularidade_0_a_100"]} for j in G],
                        "menos_jogadas": [int(x) + 1 for x in np.argsort(P2.w[:60])[:15]], "mais_jogadas": [int(x) + 1 for x in np.argsort(-P2.w[:60])[:15]]}}


def i17(C):
    ex = [[1, 2, 3, 4, 5, 6], [5, 10, 15, 20, 25, 30], [7, 12, 18, 23, 25, 31], povo(C).gerar(1, 17)[0]]
    return {"veredito": "ferramenta pronta", "resumo": "Digite 6 dezenas no painel e o MRC diz o quanto o jogo é popular, de 0 a 100.",
            "numeros": {"exemplos": [povo(C).nota(j) for j in ex]}}


def i18(C):
    y = _resto(C)
    ok = np.flatnonzero(np.isfinite(y))
    c = int(len(ok) * 0.7)
    pares = Counter()
    soma = Counter()
    for i in ok[:c]:
        d = C["dez"][i]
        for a in range(6):
            for b in range(a + 1, 6):
                pares[(int(d[a]), int(d[b]))] += 1
                soma[(int(d[a]), int(d[b]))] += y[i]
    enc = {k: soma[k] / (pares[k] + 10) for k in pares}                      # encolhido: par raro vale pouco
    f = lambda d: sum(enc.get((int(d[a]), int(d[b])), 0) for a in range(6) for b in range(a + 1, 6))  # noqa: E731
    x = np.array([f(C["dez"][i]) for i in ok[c:]])
    r, z = _tst(x, y[ok[c:]])
    nomes = ["pares vizinhos", "pares na mesma coluna", "pares na mesma linha", "trios vizinhos", "trios na mesma coluna", "trios na mesma linha"]
    X = []
    for d in C["dez"][ok]:
        cl, cc = Counter((d - 1) // 10), Counter((d - 1) % 10)
        s = set(d.tolist())
        X.append([sum(v + 1 in s for v in s), sum(v * (v - 1) / 2 for v in cc.values()), sum(v * (v - 1) / 2 for v in cl.values()),
                  sum(v + 1 in s and v + 2 in s for v in s), sum(math.comb(v, 3) for v in cc.values()), sum(math.comb(v, 3) for v in cl.values())])
    L = _duas_partes(nomes, np.array(X, float), y[ok])
    top = sorted(enc.items(), key=lambda kv: -kv[1])[:10]
    return {"veredito": "confirmada" if z > 1.96 else _ok(L), "resumo": f"Mapa de {len(pares)} pares: na reserva a correlação foi {r:+.2f} (z {z:+.1f}). Tipos de par e trio: {_lista(L)}.",
            "numeros": {"pares_individuais_z_reserva": round(z, 2), "tipos": L, "pares_que_mais_dividem": [list(k) for k, _ in top]}}


def i19(C):
    y = C["repartir"]
    ok = np.isfinite(y)
    q = (C["dez"] <= 31).sum(1)
    m12 = (C["dez"] <= 12).sum(1)
    L = _duas_partes(["quantas até 31", "quantas até 12"], np.column_stack([q, m12])[ok].astype(float), y[ok])
    t = {int(k): {"concursos": int((ok & (q == k)).sum()), "quadras_sobre_o_esperado": round(float(np.exp(np.mean(y[ok & (q == k)]))), 2),
                  "premio_4_mediano": round(float(np.exp(np.nanmedian(C["premio_real"][ok & (q == k)]))), 2)} for k in range(7) if (ok & (q == k)).sum() >= 5}
    a, b = t[min(t)], t[max(t)]
    return {"veredito": _ok(L), "resumo": f"Com {max(t)} dezenas até 31, {b['quadras_sobre_o_esperado']:.2f} vezes o esperado de gente acerta a quadra; com {min(t)}, {a['quadras_sobre_o_esperado']:.2f}. O povo joga datas.",
            "numeros": {"testes": L, "por_quantidade_ate_31": t}}


def i20(C):
    y = _resto(C)
    ok = np.isfinite(y)
    G = np.array([desenho(d) for d in C["dez"][ok]])
    L = _duas_partes(DESENHOS[:5], G[:, :5], y[ok])
    return {"veredito": _ok(L), "resumo": f"Desenho no volante, já descontada a popularidade de cada dezena: {_lista(L)}.", "numeros": {"testes": L}}


def i21(C):
    y = _resto(C)
    ok = np.isfinite(y)
    G = np.array([desenho(d) for d in C["dez"][ok]])
    L = _duas_partes(DESENHOS[4:8], G[:, 4:8], y[ok])
    return {"veredito": _ok(L), "resumo": f"Sequências e múltiplos: {_lista(L)}. Sorteios assim são raros, então só efeitos grandes apareceriam.", "numeros": {"testes": L}}


def i22(C):
    y = _resto(C)
    n = C["n"]
    X = np.array([[len(set(C["dez"][i]) & set(C["dez"][i - k])) if i >= k else 0 for k in (1, 2, 3)] for i in range(n)], float)
    ok = np.isfinite(y)
    L = _duas_partes(["repetidas do último", "repetidas do penúltimo", "repetidas de 3 atrás"], X[ok], y[ok])
    s = L[0]["correlacao"]
    return {"veredito": _ok(L), "resumo": f"Dezenas do sorteio anterior: {_lista(L)}. " + (("O povo repete as que acabaram de sair." if s > 0 else "O povo foge das que acabaram de sair.") if L[0]["confirmou"] else "Não dá para dizer que o povo repete nem que foge."),
            "numeros": {"testes": L}}


def i23(C):
    y = _resto(C)
    n = C["n"]
    i = np.arange(n)
    X = []
    for w in (10, 50, 200):
        f = C["S"][i] - C["S"][np.maximum(i - w, 0)]
        X.append((f * C["D"]).sum(1) / 6 - f.mean(1))
    f = C["S"][i] / np.maximum(i, 1)[:, None]
    X.append((f * C["D"]).sum(1) / 6 - f.mean(1))
    X.append(np.log1p(C["idade"][:n] * C["D"]).sum(1))
    ok = np.isfinite(y)
    L = _duas_partes(["mais sorteadas em 10", "mais sorteadas em 50", "mais sorteadas em 200", "mais sorteadas de sempre", "atrasadas"], np.column_stack(X)[ok], y[ok])
    return {"veredito": _ok(L), "resumo": f"Listas de mais sorteadas e atrasadas: {_lista(L)}.", "numeros": {"testes": L}}


# ------------------------------------------------------------------ 24 a 28: volume, acúmulo, ganhadores e retorno
def _calendario(C):
    n = C["n"] + 1
    d = C["datas"]
    X = np.zeros((n, 7 + 12 + 5))
    for i in range(n):
        if d[i] is None:
            continue
        X[i, d[i].weekday()] = 1
        X[i, 6 + d[i].month] = 1
        X[i, 19] = virada(d[i])
        X[i, 20] = d[i].day <= 7
        X[i, 21] = d[i].day >= 25
        X[i, 22] = (d[i].month == 12 and 1 <= d[i].day < 31) or (d[i].month == 11 and d[i].day >= 25)
        X[i, 23] = (d[i].month, d[i].day) in FERIADOS or any((d[i].month, d[i].day + k) in FERIADOS for k in (-1, 1))
    return X


FERIADOS = {(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (11, 20), (12, 25)}


def virada(d):
    return bool(d and ((d.month, d.day) in ((12, 31), (1, 1))))


def _variaveis(C):
    """Só o que se sabe antes do sorteio: prêmio estimado, acumulado, calendário, preço e movimento recente."""
    n = C["n"]
    F = C["F"]
    est = np.r_[np.nan, F["estimativa_proximo"]]
    ac = np.r_[np.nan, F["valor_acumulado"]]
    jack = np.where(est > 0, est, np.where(ac > 0, ac * 1.15, np.nan))
    lj = np.log(jack)
    falta = ~np.isfinite(lj)
    lj = np.where(falta, np.nanmedian(lj), lj)
    la = np.log(C["apostas"])
    ant = np.full(n + 1, np.nan)
    for i in range(1, n + 1):
        j = la[max(0, i - 30):i]
        ant[i] = np.nanmedian(j) if np.isfinite(j).any() else np.nan
    ant = np.where(np.isfinite(ant), ant, np.nanmedian(la))
    seq = np.nan_to_num(C["sequencia"])
    pr = np.r_[C["preco"], C["preco"][-1]]
    return np.column_stack([lj, np.maximum(lj - math.log(5e7), 0), np.maximum(lj - math.log(1.5e8), 0), falta, ant, np.log(pr), np.minimum(seq, 10), _calendario(C)]), jack, la


def _prever_volume(C):
    """Previsão das apostas de cada concurso só com o passado (refaz a cada 25). A última linha é o próximo."""
    if "volume_previsto" in C:
        return C["volume_previsto"]
    X, jack, la = _variaveis(C)
    n = C["n"]
    ok = np.isfinite(la)
    prev = np.full(n + 1, np.nan)
    anteriores = np.flatnonzero(ok)
    for a in range(int(anteriores[300]), n + 1, 25):
        t = np.flatnonzero(ok[:a])
        if len(t) < 200:
            continue
        w = 0.5 ** ((a - t) / 600)
        mu, sd = X[t].mean(0), X[t].std(0) + 1e-9
        Z = np.clip((X - mu) / sd, -8, 8)
        A = (Z[t] * w[:, None]).T @ Z[t] + np.eye(X.shape[1]) * 3
        m = np.average(la[t], weights=w)
        b = np.linalg.solve(A, (Z[t] * w[:, None]).T @ (la[t] - m))
        prev[a:a + 25] = m + Z[a:a + 25] @ b
    C["volume_previsto"] = (prev, jack, la)
    return C["volume_previsto"]


def i24(C):
    prev, jack, la = _prever_volume(C)
    n = C["n"]
    ok = np.isfinite(prev[:n]) & np.isfinite(la)
    er = np.abs(np.exp(prev[:n][ok] - la[ok]) - 1)
    ing = np.array([np.nanmedian(la[max(0, i - 200):i][-200:][np.isfinite(la[max(0, i - 200):i])][-30:]) for i in np.flatnonzero(ok)])
    e0 = np.abs(np.exp(ing - la[ok]) - 1)
    s = float(np.std((prev[:n] - la)[ok][-300:]))
    p = float(np.exp(prev[n]))
    return {"veredito": "confirmada", "resumo": f"Erro típico de {100 * np.median(er):.0f}% ao prever as apostas ({100 * np.median(e0):.0f}% repetindo a média recente). Para o {C['ids'][-1] + 1}: cerca de {p / 1e6:.0f} milhões de apostas.",
            "numeros": {"erro_mediano_pct": round(100 * float(np.median(er)), 1), "erro_da_media_recente_pct": round(100 * float(np.median(e0)), 1), "concursos": int(ok.sum()),
                        "r2": round(r2(la[ok], prev[:n][ok], ing), 3), "proximo": {"concurso": C["ids"][-1] + 1, "apostas": round(p), "faixa_80": [round(p * math.exp(-1.28 * s)), round(p * math.exp(1.28 * s))]}}}


def i25(C):
    prev, _, _ = _prever_volume(C)
    n = C["n"]
    ac = C["acumulou"]
    ok = np.isfinite(prev[:n]) & np.isfinite(ac)
    p = np.exp(-np.exp(prev) / N_SENA)
    y, q = ac[ok], p[:n][ok]
    b, b0 = float(np.mean((q - y) ** 2)), float(np.mean((y.mean() - y) ** 2))
    fx = [{"chance_prevista": f"{a:.0%} a {c:.0%}", "concursos": int(m.sum()), "previsto": round(float(q[m].mean()), 3), "aconteceu": round(float(y[m].mean()), 3)}
          for a, c in ((0, .3), (.3, .5), (.5, .7), (.7, .85), (.85, 1.01)) if (m := (q >= a) & (q < c)).sum() >= 10]
    return {"veredito": "confirmada" if b < b0 else "sem efeito", "resumo": f"A chance de acumular segue o número de apostas (erro {b:.3f}, contra {b0:.3f} de um palpite fixo). Para o {C['ids'][-1] + 1}: {100 * p[n]:.0f}%"
            + (", mas a Mega da Virada não acumula: sem sena, o prêmio desce para a quina." if virada(C["datas"][n]) else "."),
            "numeros": {"brier": round(b, 4), "brier_palpite_fixo": round(b0, 4), "faixas": fx, "proximo_sem_ganhador_da_sena": round(float(p[n]), 4)}}


def i26(C):
    prev, _, _ = _prever_volume(C)
    n, F = C["n"], C["F"]
    a = np.exp(prev)
    out, frases = {}, []
    for nome, g, p in (("sena", "ganhadores_6", 1 / N_SENA), ("quina", "ganhadores_5", P_QUINA), ("quadra", "ganhadores_4", P_QUADRA)):
        ok = np.isfinite(a[:n]) & np.isfinite(F[g])
        x, y = a[:n][ok] * p, F[g][ok]
        out[nome] = {"previsto_medio": round(float(x.mean()), 2), "real_medio": round(float(y.mean()), 2), "correlacao": round(float(np.corrcoef(np.log1p(x), np.log1p(y))[0, 1]), 3),
                     "proximo": round(float(a[n] * p), 1)}
        frases.append(f"{out[nome]['proximo']:.0f} na {nome}" if nome != "sena" else f"{out[nome]['proximo']:.1f} na sena")
    return {"veredito": "confirmada", "resumo": f"Ganhadores esperados no {C['ids'][-1] + 1}: " + ", ".join(frases) + ".", "numeros": out}


def _retorno(C):
    F = C["F"]
    pago = np.zeros(C["n"])
    falta = np.zeros(C["n"], bool)
    for k in (6, 5, 4):
        g, v = F[f"ganhadores_{k}"], F[f"premio_{k}"]
        falta |= ~np.isfinite(g) | (~np.isfinite(v) & (g > 0))
        pago += np.nan_to_num(g) * np.nan_to_num(v)
    r = pago / F["arrecadado"]
    r[falta | ~np.isfinite(r)] = np.nan
    # retorno esperado de UM real: quadra e quina pelo prêmio pago; sena pelo prêmio que estava em jogo, dividido entre os que acertassem
    ap = C["apostas"]
    lam = ap / N_SENA
    ant = np.r_[0, F["valor_acumulado"][:-1]]
    pote = np.where(np.nan_to_num(F["ganhadores_6"]) > 0, F["ganhadores_6"] * F["premio_6"], F["valor_acumulado"])
    e6 = pote * (1 - np.exp(-lam)) / ap / C["preco"]
    e45 = (P_QUINA * np.nan_to_num(F["premio_5"]) + P_QUADRA * np.nan_to_num(F["premio_4"])) / C["preco"]
    ev = np.where(np.isfinite(e6) & (e45 > 0), e6 + e45, np.nan)
    return r, ev, ant


def i27(C):
    r, ev, _ = _retorno(C)
    a = np.isfinite(ev)
    return {"veredito": "confirmada", "resumo": f"Cada R$ 1,00 apostado voltou em média R$ {np.nansum(r * C['F']['arrecadado']) / np.nansum(np.where(np.isfinite(r), C['F']['arrecadado'], 0)):.2f} em prêmios. "
            f"O retorno esperado passou de R$ 1,00 em {int((ev[a] > 1).sum())} de {int(a.sum())} concursos. É um jogo que tira dinheiro na média.",
            "numeros": {"pago_por_real": round(float(np.nansum(r * C["F"]["arrecadado"]) / np.nansum(np.where(np.isfinite(r), C["F"]["arrecadado"], 0))), 3),
                        "retorno_esperado_mediano": round(float(np.nanmedian(ev)), 3), "maior": round(float(np.nanmax(ev)), 3), "concursos": int(a.sum())}}


def i28(C):
    _, ev, _ = _retorno(C)
    o = [int(i) for i in np.argsort(-np.nan_to_num(ev))[:20]]
    F = C["F"]
    seq = C["sequencia"][:-1]
    L = [{"concurso": C["ids"][i], "data": str(C["datas"][i]), "retorno_por_real": round(float(ev[i]), 2), "acumulados_antes": int(np.nan_to_num(seq[i])), "arrecadado": float(F["arrecadado"][i])} for i in o]
    nomes = ["prêmio estimado", "acumulados seguidos", "número de apostas", "Virada", "dezenas até 31"]
    X = np.column_stack([np.log(np.r_[np.nan, F["estimativa_proximo"][:-1]]), np.nan_to_num(seq), np.log(C["apostas"]), [virada(d) for d in C["datas"][:-1]], (C["dez"] <= 31).sum(1)]).astype(float)
    ok = np.isfinite(ev)
    T = _duas_partes(nomes, X[ok], np.log(ev[ok]))
    return {"veredito": _ok(T), "resumo": f"O melhor foi o {L[0]['concurso']} (R$ {L[0]['retorno_por_real']:.2f} por real). Em comum entre os 20 maiores: {np.mean([x['acumulados_antes'] for x in L]):.0f} acumulados seguidos em média, contra {np.nanmean(seq[ok]):.0f} no geral.",
            "numeros": {"vinte_maiores": L, "o_que_explica": T}}


# ------------------------------------------------------------------ 29 a 34
def i29(C):
    F, n = C["F"], C["n"]
    v = [i for i in range(n) if virada(C["datas"][i]) and np.isfinite(F["arrecadado"][i])]
    v = [i for i in v if F["arrecadado"][i] > 4 * np.nanmedian(F["arrecadado"][max(0, i - 60):i])]
    if len(v) < 5:
        return {"veredito": "precisa de dado", "resumo": "Menos de 5 Viradas com arrecadação.", "numeros": {}}
    ap = C["apostas"][v]
    g6 = F["ganhadores_6"][v]
    ok = np.isfinite(C["repartir"])
    P = Povo(C)
    c = np.isin(np.arange(n), v)
    s_v = float(np.polyfit(P.prever(C["dez"][ok & c]), C["repartir"][ok & c], 1)[0])
    t = np.arange(len(v))
    b = np.polyfit(t, np.log(ap), 1)
    prox = float(np.exp(np.polyval(b, len(v))))
    disp = float((np.log(ap) - np.polyval(b, t)).std())
    L = [{"concurso": C["ids"][i], "data": str(C["datas"][i]), "apostas": round(float(C["apostas"][i])), "ganhadores_da_sena": int(F["ganhadores_6"][i]),
          "premio_da_sena": float(F["premio_6"][i]), "dezenas": [int(x) for x in C["dez"][i]], "ate_31": int((C["dez"][i] <= 31).sum())} for i in v]
    r = float(np.corrcoef([x["ate_31"] for x in L], np.log((g6 + 0.5) / (ap / N_SENA)))[0, 1])
    eh = virada(C["datas"][n])
    esp = prox / N_SENA
    nota = f"Se a tendência seguir, são cerca de {prox / 1e6:.0f} milhões de apostas e {esp:.0f} ganhadores esperados da sena." if eh else ""
    return {"veredito": "confirmada", "resumo": f"{len(v)} Viradas estudadas: média de {g6.mean():.1f} ganhadores da sena para {np.mean(ap / N_SENA):.1f} esperados. Quanto mais dezenas até 31, mais gente divide (correlação {r:+.2f}, poucos casos). {nota}",
            "numeros": {"viradas": L, "correlacao_ate_31_com_ganhadores": round(r, 3), "forca_da_popularidade_na_virada": round(s_v, 2),
                        "proxima": {"apostas": round(prox), "faixa_80": [round(prox * math.exp(-1.28 * disp)), round(prox * math.exp(1.28 * disp))], "ganhadores_esperados": round(esp, 1)} if eh else None,
                        "jogos_pouco_jogados": povo(C).gerar(10, 29) if eh else None}}


def _resid_volume(C):
    """Apostas sem o efeito do prêmio estimado e do calendário, ajustado no histórico inteiro (para comparar épocas)."""
    X, _, la = _variaveis(C)
    ok = np.flatnonzero(np.isfinite(la))
    Z = X[ok][:, [0, 1, 2, 3, 6]]
    _, _, r = ols(Z, la[ok], 1.0)
    out = np.full(C["n"], np.nan)
    out[ok] = r
    return out


def _antes_depois(v, i, w=100):
    a, b = v[max(0, i - w):i], v[i:i + w]
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if len(a) < 20 or len(b) < 20:
        return None
    blocos = lambda x: np.array([y.mean() for y in np.array_split(x, 8)])  # noqa: E731  (o dinheiro tem memória: erro por blocos)
    ba, bb = blocos(a), blocos(b)
    ep = math.sqrt(ba.var(ddof=1) / 8 + bb.var(ddof=1) / 8)
    return float(b.mean() - a.mean()), float((b.mean() - a.mean()) / ep)


def i30(C):
    r, pr = _resid_volume(C), C["preco"]
    L = []
    for i in range(1, C["n"]):
        if pr[i] != pr[i - 1]:
            x = _antes_depois(r, i)
            d = _antes_depois(C["repartir"], i)
            if x:
                L.append({"concurso": C["ids"][i], "data": str(C["datas"][i]), "de": pr[i - 1], "para": pr[i], "mudanca_nas_apostas_pct": round(100 * (math.exp(x[0]) - 1), 1),
                          "z": round(x[1], 2), "mudanca_no_dinheiro_pct": round(100 * (math.exp(x[0]) * pr[i] / pr[i - 1] - 1), 1), "z_dezenas": round(d[1], 2) if d else None})
    q = sum(x["mudanca_nas_apostas_pct"] < 0 and x["z"] < -1.96 for x in L)
    return {"veredito": "confirmada" if q >= 2 else "sem efeito", "resumo": f"{len(L)} aumentos de preço, já descontado o tamanho do prêmio: em {q} as apostas caíram com clareza nos 100 concursos seguintes. "
            f"Mudança média nas apostas {np.mean([x['mudanca_nas_apostas_pct'] for x in L]):+.0f}% e no dinheiro {np.mean([x['mudanca_no_dinheiro_pct'] for x in L]):+.0f}%.", "numeros": {"aumentos": L}}


def i31(C):
    d = C["datas"][:C["n"]]
    sem = Counter((x.isocalendar()[0], x.isocalendar()[1]) for x in d if x)
    k = np.array([sem[(x.isocalendar()[0], x.isocalendar()[1])] if x else 0 for x in d])
    r = _resid_volume(C)
    ano = np.array([x.year if x else 0 for x in d])
    m = np.isfinite(r) & (ano >= 2019)
    t = {f"{a} por semana": {"concursos": int((k == a).sum()), "apostas_por_concurso_mediana": float(np.nanmedian(C["apostas"][m & (k == a)])) if (m & (k == a)).any() else None,
                             "acumulou": round(float(np.nanmean(C["acumulou"][k == a])), 3), "quadras_sobre_o_esperado": round(float(np.exp(np.nanmean(C["repartir"][k == a]))), 3)} for a in (1, 2, 3) if (k == a).sum() >= 30}
    D = C["D"]
    chi = sum(((D[k == a].sum(0) - (k == a).sum() / 10) ** 2 / ((k == a).sum() * 0.1 * 0.9 * 60 / 59)).sum() for a in (2, 3))
    x, y = (r[m & (k == a)] for a in (2, 3))
    dif = float(np.mean(y) - np.mean(x))
    z = dif / math.sqrt(x.var() / len(x) + y.var() / len(y)) / 2             # /2: concursos vizinhos se parecem
    zc = (chi - 118) / math.sqrt(236)
    return {"veredito": "confirmada" if abs(z) > 2.6 else "sem efeito", "resumo": f"Desde 2019, com três sorteios por semana cada concurso teve {100 * (math.exp(dif) - 1):+.0f}% de apostas (prêmio descontado, z {z:+.1f}); parte disso vem dos aumentos de preço do mesmo período. As dezenas não mudaram (z {zc:+.1f}).",
            "numeros": {"semanas": t, "z_apostas": round(z, 2), "z_dezenas": round(zc, 2)}}


def i32(C):
    r = _resid_volume(C)
    X = _calendario(C)[:C["n"]]
    ok = np.isfinite(r) & (X[:, 19] == 0)
    nomes = ["primeira semana do mês", "fim do mês", "13º salário", "feriado ou véspera"]
    L = _duas_partes(nomes, X[ok][:, 20:24], r[ok])
    for j, x in enumerate(L):
        m = X[ok][:, 20 + j] > 0
        x["efeito_pct"] = round(100 * (math.exp(r[ok][m].mean() - r[ok][~m].mean()) - 1), 1)
    return {"veredito": _ok(L), "resumo": "Sem contar a Virada e o tamanho do prêmio: " + ", ".join(f"{x['nome']} {x['efeito_pct']:+.0f}%{'' if x['confirmou'] else ' (não confirmado)'}" for x in L) + ".", "numeros": {"testes": L}}


# População em milhões (Censo 2022, IBGE), para comparar com os ganhadores
POPULACAO = dict(SP=44.4, MG=20.5, RJ=16.1, BA=14.1, PR=11.4, RS=10.9, PE=9.1, CE=8.8, PA=8.1, SC=7.6, GO=7.1, MA=6.8, PB=4.0, AM=3.9, ES=3.8, MT=3.7,
                 RN=3.3, PI=3.3, AL=3.1, DF=2.8, MS=2.8, SE=2.2, RO=1.6, TO=1.5, AC=0.8, AP=0.7, RR=0.6)


def i33(C):
    c = Counter()
    por = np.zeros(C["n"])
    for i, t in enumerate(C["F"]["uf_ganhador"]):
        u = [x for x in t.replace(",", " ").replace(";", " ").replace("/", " ").replace("|", " ").split() if x in POPULACAO]
        c.update(u)
        por[i] = len(set(u))
    tot, pop = sum(c.values()), sum(POPULACAO.values())
    L = sorted(({"uf": u, "ganhadores": c[u], "esperado_pela_populacao": round(tot * POPULACAO[u] / pop, 1),
                 "z": round((c[u] - tot * POPULACAO[u] / pop) / math.sqrt(tot * POPULACAO[u] / pop), 2)} for u in POPULACAO), key=lambda r: -r["z"])
    m = por > 0
    rr, z = _tst(np.log(C["apostas"])[m], por[m])
    return {"veredito": "confirmada" if z > 1.96 else "sem efeito", "resumo": f"{tot} ganhadores com estado informado. Acima do esperado pela população: {', '.join(x['uf'] for x in L[:3])}. Abaixo: {', '.join(x['uf'] for x in L[-3:])}. "
            f"Mais apostas trazem ganhadores de mais estados (correlação {rr:+.2f}). O MRC não tem as apostas por estado, só a população.", "numeros": {"estados": L, "z_volume_e_estados": round(z, 2)}}


def i34(C):
    y = C["repartir"]
    F = C["F"]
    est = np.r_[np.nan, F["estimativa_proximo"][:-1]]
    ok = np.isfinite(y) & np.isfinite(est) & (est > 0)
    g = (C["dez"] <= 31).sum(1).astype(float)
    P = Povo(C)
    pop = P.prever(C["dez"])
    rec = np.array([est[i] >= np.nanquantile(est[max(0, i - 200):i + 1], 0.95) if i > 50 and np.isfinite(est[i]) else False for i in range(C["n"])])
    a, b = ok & rec, ok & ~rec
    inc = lambda m, x: float(np.polyfit(x[m], y[m], 1)[0])  # noqa: E731
    X = np.column_stack([g[ok] - g[ok].mean(), rec[ok], (g[ok] - g[ok].mean()) * rec[ok]])
    w, t, _ = ols(X, y[ok])
    return {"veredito": "confirmada" if abs(t[3]) > 1.96 else "sem efeito", "resumo": f"Em {int(a.sum())} concursos de prêmio recorde (5% maiores do período), o gosto por datas foi {inc(a, g):.2f} por dezena, contra {inc(b, g):.2f} nos outros (z {t[3]:+.1f}). "
            + ("As dezenas escolhidas mudam." if abs(t[3]) > 1.96 else "Entra mais gente, mas jogando as mesmas dezenas."),
            "numeros": {"concursos_recorde": int(a.sum()), "gosto_por_datas_recorde": round(inc(a, g), 3), "gosto_por_datas_normal": round(inc(b, g), 3), "z_da_mudanca": round(float(t[3]), 2),
                        "popularidade_recorde": round(inc(a, pop), 3), "popularidade_normal": round(inc(b, pop), 3)}}


# ------------------------------------------------------------------ 35: bolões
def simular_pacotes(pacotes, sorteios=200000, semente=35):
    """Chance de pelo menos uma quadra, quina e sena e número médio de quadras, por simulação com os mesmos sorteios."""
    rng = np.random.default_rng(semente)
    s = np.argpartition(rng.random((sorteios, 60), dtype=np.float32), 5, axis=1)[:, :6]
    B = np.zeros((sorteios, 60), np.uint8)
    np.put_along_axis(B, s, 1, 1)
    out = {}
    for nome, jogos in pacotes.items():
        J = np.zeros((60, len(jogos)), np.float32)
        for i, j in enumerate(jogos):
            J[[x - 1 for x in j], i] = 1
        h = np.concatenate([np.rint(b.astype(np.float32) @ J).astype(np.int8) for b in np.array_split(B, max(1, sorteios // 20000))])
        q = (h >= 4).sum(1)
        out[nome] = {"jogos": len(jogos), "chance_de_ter_quadra_pct": round(100 * float((q > 0).mean()), 3), "quadras_quando_acerta": round(float(q[q > 0].mean()), 2) if (q > 0).any() else 0,
                     "quadras_por_concurso": round(float(q.mean()), 5), "concursos_com_quina": int(((h >= 5).sum(1) > 0).sum())}
    return out


def i35(C):
    from itertools import combinations
    rng = np.random.default_rng(35)
    perm = lambda: rng.permutation(60) + 1  # noqa: E731
    espalhado = [list(p[i:i + 6]) for _ in range(3) for p in [perm()] for i in range(0, 60, 6)][:28]
    g8 = sorted(int(x) for x in perm()[:8])
    acaso = [list(rng.permutation(60)[:6] + 1) for _ in range(28)]
    g7 = [list(c) for _ in range(4) for p in [perm()[:7]] for c in combinations(p, 6)]
    R = simular_pacotes({"um jogo de 8 dezenas": [list(c) for c in combinations(g8, 6)], "quatro jogos de 7 dezenas": g7, "28 jogos sorteados": acaso, "28 jogos espalhados": espalhado})
    a, b = R["um jogo de 8 dezenas"], R["28 jogos espalhados"]
    return {"veredito": "confirmada", "resumo": f"Com o mesmo gasto (28 apostas), espalhar os jogos dá {b['chance_de_ter_quadra_pct']:.2f}% de chance de quadra; um jogo de 8 dezenas dá {a['chance_de_ter_quadra_pct']:.2f}%, "
            f"mas ganha {a['quadras_quando_acerta']:.0f} quadras de uma vez. A média de prêmios é a mesma: muda só a frequência.", "numeros": {"formas": R}}


IDEIAS = {k: globals()[f"i{k}"] for k in range(16, 36)}
