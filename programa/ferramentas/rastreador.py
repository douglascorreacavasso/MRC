"""Rastreador automático de padrões (MRC 0.1.27): cria as próprias hipóteses, refina as melhores e conta tudo o que tentou.

Cada padrão é uma receita em JSON que vira uma nota por dezena usando só o que se sabia antes do sorteio. Tipos:
  eco      o sorteio de k concursos atrás reaparece deslocado, multiplicado ou espelhado (1.020 transformações × 400 distâncias)
  par      a dezena x sai e, k concursos depois, sai a dezena y
  trio     duas dezenas saem (juntas ou em concursos diferentes) e depois sai uma terceira
  relogio  a dezena prefere uma posição de um ciclo de m concursos
  conta    soma ou diferença entre as dezenas de dois sorteios anteriores
  sinal    um sinal do MRC (massa, atraso, povo, quântico, astros) que só valeria em certas situações
  dezena   uma dezena que só reagiria em certas situações
  formula  fórmulas novas com os sinais, criadas e melhoradas por seleção
Depois disso, os melhores de cada tipo são refinados: procura-se a situação em que ficam mais fortes.

Três trechos fixos: descoberta (procura), validação (escolhe) e reserva (julga). Os concursos a partir de 3100 nunca entram
na procura: servem de prova final. Cada rodada tem uma rodada gêmea com sorteios inventados, para saber quanto o acaso faz.
A rodada 1 é completa; as seguintes abrem combinações novas, sem repetir. Estado em automatico/rastreador.json.
"""
import gc
import json
import math
import time
from pathlib import Path

import numpy as np

try:
    from .ideias_nucleo import _imp, carregar, fdr, z_acertos, acertos
except ImportError:
    from ideias_nucleo import _imp, carregar, fdr, z_acertos, acertos

INICIO, FIM_BUSCA = 400, 3099
DISTANCIAS = 400
POR_TIPO, FINAIS_REFINADOS, COFRE = 40, 100, 200
RODADAS_POR_CONCURSO = 60
FATOR_V = .1 * 54 / 59                                       # variância de uma soma de 6 sorteadas sem reposição entre 60
P2 = np.array([math.gcd(a, 60) == 1 for a in range(60)])
I2 = np.triu_indices(60, 1)
OPS = ("+", "-", "×", "menor", "maior", "se alto")


# ------------------------------------------------------------------ números
def _cauda(z):
    from scipy.stats import norm
    return norm.sf(z)


def _z_de_p(p):
    from scipy.stats import norm
    return norm.isf(np.clip(p, 1e-300, 1 - 1e-16))


def _z_bin(k, n, minimo=8, corte=2.0):
    """z equivalente do binomial exato (chance 0,1), com sinal. Só calcula onde pode interessar; o resto fica em 0."""
    from scipy.stats import binom
    k, n = np.broadcast_arrays(np.rint(np.asarray(k, float)), np.rint(np.asarray(n, float)))   # são contagens: 2,9999 é 3
    out = np.zeros(k.shape)
    with np.errstate(divide="ignore", invalid="ignore"):
        a = np.where(n >= minimo, (k - .1 * n) / np.sqrt(.09 * n), 0)
    s = a > corte
    out[s] = np.maximum(_z_de_p(binom.sf(k[s] - 1, n[s], .1)), 0)
    s = a < -corte
    out[s] = -np.maximum(_z_de_p(binom.cdf(k[s], n[s], .1)), 0)
    return out


def trechos(n, ids):
    """Limites fixos por número do concurso: 60% descoberta, 20% validação, 20% reserva, até o 3099."""
    fim = int(np.searchsorted(ids, FIM_BUSCA, side="right"))
    a, tam = INICIO, fim - INICIO
    return a, a + int(tam * .6), a + int(tam * .8), fim


# ------------------------------------------------------------------ o que se sabe antes de cada sorteio
def _faixas(x, corte, q=(.2, .4, .6, .8)):
    x = np.asarray(x, float)
    r = np.full(len(x), -1)
    ok = np.isfinite(x)
    b = x[INICIO:corte]
    b = b[np.isfinite(b)]
    if len(b) > 100:
        r[ok] = np.searchsorted(np.unique(np.quantile(b, q)), x[ok], side="right")
    return r


def situacoes(C, corte):
    """{nome: valor em cada concurso, -1 = sem dado}: dinheiro, povo, céu, calendário e o desenho dos sorteios anteriores."""
    mq = _imp("massas_quantico")
    n, D = C["n"], C["D"]
    E = {k: np.asarray(v) for k, v in mq.estados(C).items() if not k.startswith("acumulo_alto_x_")}   # os pares são feitos aqui
    for a in mq.ASTROS[7:]:
        E["setor_" + a] = (mq.longitude(C, a) // 30).astype(int) % 12
    d = C["datas"]
    E["mes"] = np.array([x.month if x else -1 for x in d])
    E["semana_do_mes"] = np.array([(x.day - 1) // 7 if x else -1 for x in d])
    E["soma_dos_algarismos_da_data"] = np.array([sum(map(int, x.strftime("%d%m%Y"))) % 9 if x else -1 for x in d])
    c = np.array(list(C["ids"]) + [C["ids"][-1] + 1])
    E["final_do_concurso"] = c % 10
    dz = np.sort(np.argsort(-D, axis=1, kind="stable")[:, :6], axis=1) + 1
    antes = lambda v: np.concatenate([[-1], v]).astype(int)  # noqa: E731
    E["soma_do_ultimo"] = antes(_faixas(dz.sum(1), corte))
    E["impares_do_ultimo"] = antes((dz % 2).sum(1))
    E["altas_do_ultimo"] = antes((dz > 30).sum(1))
    E["seguidas_no_ultimo"] = antes(np.minimum((np.diff(dz, axis=1) == 1).sum(1), 2))
    E["amplitude_do_ultimo"] = antes(_faixas(dz[:, 5] - dz[:, 0], corte))
    E["maior_buraco_do_ultimo"] = antes(_faixas(np.diff(dz, axis=1).max(1), corte))
    E["finais_iguais_no_ultimo"] = antes(6 - np.array([len(set(x % 10)) for x in dz]))
    E["linhas_do_ultimo"] = antes(np.array([len(set((x - 1) // 10)) for x in dz]))
    rep = np.array([0] + [int((D[i] & D[i - 1]).sum()) for i in range(1, n)])
    E["repetidas_no_ultimo"] = antes(np.minimum(rep, 2))
    cs = np.concatenate([[0], np.cumsum(dz.sum(1))])
    for w in (5, 20):
        x = np.full(n + 1, np.nan)
        x[w:] = (cs[w:] - cs[:-w]) / w
        E[f"soma_media_{w}"] = _faixas(x, corte)
    ida = C["idade"][np.arange(n), :]
    velha = np.array([np.sort(ida[i][D[i] > 0])[-1] for i in range(n)])
    E["atraso_da_mais_atrasada_que_saiu"] = antes(_faixas(velha, corte))
    return E


def mascaras(E, a, b, minimo=40):
    nomes, L = [], []
    for k, v in E.items():
        for x in np.unique(v[a:b]):
            m = v == x
            if x >= 0 and minimo <= m[a:b].sum() <= .9 * (b - a):
                nomes.append((k, int(x)))
                L.append(m)
    return nomes, np.array(L).T


def sinais(C, externos=True):
    """{nome: nota n+1 × 60, padronizada em cada concurso}. Tudo só com o passado."""
    n, D, S = C["n"], C["D"], C["S"]
    i = np.arange(n + 1)
    fr = lambda w: (S[i] - S[np.maximum(i - w, 0)]) / w  # noqa: E731
    F = {f"saídas em {w}": fr(w) for w in (3, 5, 8, 12, 20, 26, 40, 60, 104, 156, 240, 312, 400)}
    F["atraso"] = np.log1p(C["idade"].astype(float))
    F["perto do atraso médio"] = -np.abs(C["idade"] - 10.0)
    for a, b in ((5, 20), (12, 60), (26, 104), (60, 240), (104, 400)):
        F[f"aceleração {a}/{b}"] = fr(a) - fr(b)
    F["mudança de rumo"] = fr(12) - (S[np.maximum(i - 12, 0)] - S[np.maximum(i - 24, 0)]) / 12
    for w in (12, 60, 240):
        x = fr(w)
        F[f"vizinhas quentes {w}"] = np.roll(x, 1, 1) + np.roll(x, -1, 1)
        F[f"mesmo final quente {w}"] = sum(np.roll(x, 10 * j, 1) for j in range(1, 6))
        F[f"mesma linha quente {w}"] = np.repeat(x.reshape(-1, 6, 10).sum(2), 10, 1) - x
        F[f"espelho quente {w}"] = x[:, ::-1]
    # atraso de agora comparado com o atraso típico da própria dezena
    m, m2, q = np.zeros((n + 1, 60)), np.zeros((n + 1, 60)), np.zeros((n + 1, 60))
    for t in range(n):
        s = D[t] > 0
        g = C["idade"][t] + 1.0
        m[t + 1], m2[t + 1], q[t + 1] = m[t] + s * g, m2[t] + s * g * g, q[t] + s
    md = m / np.maximum(q, 1)
    dp = np.sqrt(np.maximum(m2 / np.maximum(q, 1) - md ** 2, 1))
    F["ritmo próprio da dezena"] = (C["idade"] - md) / dp
    F["na hora do ritmo próprio"] = -np.abs((C["idade"] - md) / dp)
    r5 = _imp("ideias_500mil")
    for w in (120, 600):
        F[f"retorno {w}"] = r5._retorno(C, w)
    wd = np.array([x.weekday() if x else -1 for x in C["datas"]])
    x = np.zeros((n + 1, 60))
    for k in range(7):
        ix = np.flatnonzero(wd == k)
        s = np.vstack([np.zeros((1, 60)), np.cumsum(D[ix[ix < n]], 0)])
        for j, t in enumerate(ix):
            x[t] = s[min(j, len(s) - 1)] - s[max(0, min(j, len(s) - 1) - 40)]
    F["quente no mesmo dia da semana"] = x
    if externos:
        mq = _imp("massas_quantico")
        F["dezenas do povo"] = C["povo"]
        F["quentes que o povo não joga"] = fr(60) * 10 - C["povo"]
        for nome, (f, w, a, fo, ac, t) in {"quântico curto": ("massa", 12, "nenhum", 0, 8, 12), "quântico longo": ("massa", 60, "nenhum", 0, 8, 12),
                                           "quântico com a Lua": ("massa", 60, "lua", 5, 8, 5), "quântico contra o povo": ("antipovo", 60, "nenhum", 0, 8, 12)}.items():
            F[nome] = np.log(mq.caminhada(C, f, w, a, fo, ac, [t])[t] + 1e-6)
        ang = (np.arange(60) + .5) * 6
        for a in mq.ASTROS:
            F["céu " + a] = np.cos(np.radians(ang[None] - mq.longitude(C, a)[:, None]))
            F["céu 90° " + a] = np.sin(np.radians(ang[None] - mq.longitude(C, a)[:, None]))
    return {k: _padrao(v) for k, v in F.items()}


def _padrao(x):
    x = np.asarray(x, np.float32)
    x = x - x.mean(1, keepdims=True)
    s = x.std(1, keepdims=True)
    return np.where(s > 1e-6, x / np.maximum(s, 1e-6), 0).astype(np.float32)


# ------------------------------------------------------------------ receitas
def _transformacoes():
    """Destino de cada dezena (0–59) em cada transformação: a·x+b em 60 casas, e a·x em 61 (inclui o espelho 61−x)."""
    x = np.arange(60)
    T = [((60, a, b), (a * x + b) % 60) for a in np.flatnonzero(P2) for b in range(60)]
    T += [((61, a, 0), a * (x + 1) % 61 - 1) for a in range(2, 61)]
    return [t[0] for t in T], np.array([t[1] for t in T])


NOMES_T, MAPA_T = _transformacoes()
QUAL_T = {k: i for i, k in enumerate(NOMES_T)}


def _atras(D, k):
    """D de k concursos atrás alinhado ao concurso atual, n+1 linhas."""
    x = np.zeros((len(D) + 1, 60), np.float32)
    x[k:] = D[:len(D) + 1 - k]
    return x


def _valor(a, G):
    if isinstance(a, str):
        return G[a]
    o, x, y = a[0], _valor(a[1], G), _valor(a[2], G)
    return (x + y if o == "+" else x - y if o == "-" else np.clip(x, -4, 4) * np.clip(y, -4, 4) if o == "×" else np.minimum(x, y) if o == "menor"
            else np.maximum(x, y) if o == "maior" else np.where(y > 0, x, 0))


class Mesa:
    """Tudo o que uma rodada precisa: sorteios, situações, sinais e os três trechos."""

    def __init__(self, C, D=None, externos=True):
        if D is not None:                                    # sorteios inventados: refaz o que depende das dezenas
            C = {**C, "D": D, "S": np.vstack([np.zeros((1, 60), np.int32), np.cumsum(D, axis=0, dtype=np.int32)])}
            C["idade"] = np.zeros((len(D) + 1, 60), np.int32)
            for i in range(1, len(D) + 1):
                C["idade"][i] = np.where(D[i - 1] == 1, 0, C["idade"][i - 1] + 1)
        self.C, self.D, self.n, self.ids = C, C["D"].astype(np.float32), C["n"], np.array(C["ids"])
        self.a, self.b, self.c, self.fim = trechos(self.n, self.ids)
        self.E = situacoes(C, self.b)
        self.nomes, self.M = mascaras(self.E, self.a, self.b)
        self.G = sinais(C, externos)
        self.num = np.append(self.ids, self.ids[-1] + 1)

    def quando(self, r):
        m = np.ones(self.n + 1, bool)
        for k, v in r.get("se", []):
            m &= self.E[k] == v
        return m

    def gatilho(self, r):
        """Receitas de uma dezena só: em que concursos ela é apontada."""
        t, z = r["tipo"], lambda x, k: _atras(self.D, k)[:, x - 1] > 0
        m = self.quando(r)
        if t == "par":
            m &= z(r["x"], r["k"])
        elif t == "trio":
            m &= z(r["x"], r["k"]) & z(r["x2"], r.get("k2", r["k"]))
        elif t == "relogio":
            m &= self.num % r["m"] == r["r"]
        return m

    def nota(self, r):
        """Nota de cada dezena em cada concurso, já com a direção (positiva = apontada)."""
        if "y" in r:
            x = np.zeros((self.n + 1, 60), np.float32)
            x[self.gatilho(r), r["y"] - 1] = 1
        elif r["tipo"] == "eco":
            x = np.zeros((self.n + 1, 60), np.float32)
            x[:, MAPA_T[QUAL_T[tuple(r["t"])]]] = _atras(self.D, r["k"])
        elif r["tipo"] == "conta":
            x = np.roll(_juntar(_atras(self.D, r["i"]), _atras(self.D, r["j"]), r["op"]), r["s"], 1)
        else:
            x = _padrao(_valor(r["formula"], self.G)) if r["tipo"] == "formula" else self.G[r["sinal"]]
        x = x * self.quando(r)[:, None]
        return r["direcao"] * (x - x.mean(1, keepdims=True))

    def parcelas(self, r):
        """(acerto acima do esperado, variância) de cada concurso; a soma dividida pela raiz da variância é o z."""
        if "y" in r:
            m = self.gatilho(r)[:self.n]
            return r["direcao"] * np.where(m, self.D[:, r["y"] - 1] - .1, 0), .09 * m
        x = self.nota(r)[:self.n]
        return (x * self.D).sum(1), FATOR_V * (x ** 2).sum(1)

    def medir(self, r, g=None, V=None):
        if g is None:
            g, V = self.parcelas(r)
        out = {}
        for nome, a, b in (("descoberta", self.a, self.b), ("validacao", self.b, self.c), ("reserva", self.c, self.fim), ("depois", self.fim, self.n)):
            out[nome] = _z_trecho(r, g[a:b], V[a:b])
        return out


def _z_trecho(r, g, V):
    v = float(V.sum())
    if v <= 0:
        return 0.0
    if "y" in r:                                             # contagem de uma dezena: binomial exato, sem aproximar
        n = int(round(v / .09))
        k = int(round(float(g.sum()) * r["direcao"] + .1 * n))
        return round(float(r["direcao"] * _z_bin([k], [n], 1, 0)[0]), 3)
    return round(float(g.sum()) / math.sqrt(v), 3)


def _juntar(A, B, op):
    """Quantas vezes cada resto (0–59) aparece em x+y ou x−y, com x em A e y em B (dezenas de 1 a 60)."""
    a, b = np.fft.rfft(A, axis=1), np.fft.rfft(B, axis=1)
    return np.rint(np.fft.irfft(a * (b if op == "+" else np.conj(b)), 60, axis=1)).astype(np.float32)


# ------------------------------------------------------------------ busca
class Melhores:
    """Guarda os mais fortes de um tipo e conta todas as tentativas."""

    def __init__(self, quantos=POR_TIPO):
        self.q, self.L, self.testes = quantos, [], 0

    def juntar(self, Z, fazer, testes=None):
        Z = np.asarray(Z)
        self.testes += Z.size if testes is None else testes
        a = np.abs(Z).ravel()
        k = min(self.q, a.size)
        for j in np.argpartition(-a, k - 1)[:k]:
            if a[j] > 0:
                z = float(Z.ravel()[j])
                self.L.append((abs(z), {**fazer(*np.unravel_index(j, Z.shape)), "direcao": 1 if z > 0 else -1}))
        self.L = sorted(self.L, key=lambda t: -t[0])[:self.q]


def _ecos_e_pares(T):
    a, b, D = T.a, T.b, T.D
    N = b - a
    eco, par = Melhores(), Melhores()
    x = np.arange(60)
    for k in range(1, DISTANCIAS + 1):
        J = D[a - k:b - k].T @ D[a:b]
        eco.juntar((J[x, MAPA_T].sum(1) - .6 * N) / math.sqrt(FATOR_V * 5.4 * N), lambda i, k=k: {"tipo": "eco", "k": k, "t": list(map(int, NOMES_T[i]))})
        par.juntar(_z_bin(J, D[a - k:b - k].sum(0)[:, None], corte=2.5), lambda i, j, k=k: {"tipo": "par", "x": int(i) + 1, "y": int(j) + 1, "k": k})
    return {"eco": eco, "par": par}


def _trios(T, ks=range(1, 21), mistos=()):
    a, b, D = T.a, T.b, T.D
    m = Melhores()
    P = D[:, I2[0]] * D[:, I2[1]]
    for k in ks:
        Q = P[a - k:b - k]
        m.juntar(_z_bin(Q.T @ D[a:b], Q.sum(0)[:, None], corte=3.5),
                 lambda i, j, k=k: {"tipo": "trio", "x": int(I2[0][i]) + 1, "x2": int(I2[1][i]) + 1, "y": int(j) + 1, "k": k})
    for k, k2 in mistos:
        Q = (D[a - k:b - k, :, None] * D[a - k2:b - k2, None, :]).reshape(b - a, 3600)
        m.juntar(_z_bin(Q.T @ D[a:b], Q.sum(0)[:, None], corte=3.5),
                 lambda i, j, k=k, k2=k2: {"tipo": "trio", "x": int(i) // 60 + 1, "x2": int(i) % 60 + 1, "y": int(j) + 1, "k": int(k), "k2": int(k2)})
    return m


def _relogios(T, ms):
    a, b = T.a, T.b
    m = Melhores()
    num = T.num[a:b]
    for c in ms:
        r = num % c
        K = np.zeros((c, 60))
        np.add.at(K, r, T.D[a:b])
        m.juntar(_z_bin(K, np.bincount(r, minlength=c)[:, None], corte=2.5), lambda i, j, c=c: {"tipo": "relogio", "m": int(c), "r": int(i), "y": int(j) + 1})
    return m


def _contas(T, pares):
    a, b = T.a, T.b
    m = Melhores()
    fd = np.fft.rfft(T.D[a:b], axis=1)
    for i, j in pares:
        for op in "+-":
            h = _juntar(T.D[a - i:b - i], T.D[a - j:b - j], op)
            h = h - h.mean(1, keepdims=True)
            c = np.fft.irfft((fd * np.conj(np.fft.rfft(h, axis=1))).sum(0), 60)
            m.juntar(c / math.sqrt(FATOR_V * (h ** 2).sum()), lambda s, i=i, j=j, op=op: {"tipo": "conta", "i": int(i), "j": int(j), "op": op, "s": int(s)})
    return m


def _grupos(T, rng=None, triplas=0):
    """Situações sozinhas e aos pares (rodada 1) ou trios sorteados (rodadas seguintes), em blocos."""
    q = len(T.nomes)
    if triplas:
        L = np.unique(np.sort(rng.integers(0, q, (triplas, 3)), 1), axis=0)
        L = [tuple(x) for x in L if len({T.nomes[i][0] for i in x}) == 3]
    else:
        L = [(i,) for i in range(q)] + [(i, j) for i in range(q) for j in range(i + 1, q) if T.nomes[i][0] != T.nomes[j][0]]
    M = T.M[T.a:T.b]
    for s in range(0, len(L), 4000):
        bl = L[s:s + 4000]
        x = np.ones((len(M), len(bl)), bool)
        for p in range(max(map(len, bl))):
            ix = np.array([t[p] if p < len(t) else -1 for t in bl])
            x[:, ix >= 0] &= M[:, ix[ix >= 0]]
        yield bl, x.astype(np.float32)


def _se(T, t):
    return [list(T.nomes[i]) for i in t]


def _condicionais(T, rng=None, triplas=0):
    a, b = T.a, T.b
    ns = list(T.G)
    g = np.array([(T.G[k][a:b] * T.D[a:b]).sum(1) for k in ns])
    V = np.array([FATOR_V * (T.G[k][a:b] ** 2).sum(1) for k in ns])
    sin, dez = Melhores(), Melhores()
    for bl, X in _grupos(T, rng, triplas):
        n = X.sum(0)
        ok = n >= 25
        with np.errstate(divide="ignore", invalid="ignore"):
            z = np.where(ok, (g @ X) / np.sqrt(np.maximum(V @ X, 1e-9)), 0)
        sin.juntar(z, lambda i, j, bl=bl: {"tipo": "sinal", "sinal": ns[i], "se": _se(T, bl[j])}, int(ok.sum()) * len(ns))
        dez.juntar(_z_bin(T.D[a:b].T @ X, n[None], corte=3), lambda i, j, bl=bl: {"tipo": "dezena", "y": int(i) + 1, "se": _se(T, bl[j])})
    return {"sinal": sin, "dezena": dez}


def _formulas(T, rng, populacao=400, geracoes=5):
    a, b = T.a, T.b
    G = {k: v[a:b] for k, v in T.G.items()}
    D, ns, memo = T.D[a:b], list(G), {}

    def nova(p):
        return str(rng.choice(ns)) if p == 0 or rng.random() < .2 else [str(rng.choice(OPS)), nova(p - 1), nova(p - 1)]

    def trocar(x, y):
        if isinstance(x, str) or rng.random() < .3:
            return y
        k = 1 + int(rng.integers(2))
        return [trocar(v, y) if i == k else v for i, v in enumerate(x)]

    def pedaco(x):
        return x if isinstance(x, str) or rng.random() < .4 else pedaco(x[1 + int(rng.integers(2))])

    def z(f):
        k = json.dumps(f)
        if k not in memo:
            x = _padrao(_valor(f, G))
            v = float((x ** 2).sum()) * FATOR_V
            memo[k] = (float((x * D).sum()) / math.sqrt(v) if v > 0 else 0.0, f)
        return memo[k][0]
    pop = [nova(int(rng.integers(1, 3))) for _ in range(populacao)]
    for _ in range(geracoes):
        pop = sorted({json.dumps(f): f for f in pop}.values(), key=lambda f: -abs(z(f)))[:populacao // 4]
        filhos = []
        while len(filhos) < populacao // 2:
            f = trocar(pop[int(rng.integers(len(pop)))], pedaco(pop[int(rng.integers(len(pop)))]) if rng.random() < .6 else nova(1))
            if json.dumps(f).count('"') <= 26:               # até 7 sinais e 6 operações
                filhos.append(f)
        pop += filhos
    for f in pop:
        z(f)
    m, L = Melhores(), list(memo.values())
    m.juntar([x[0] for x in L], lambda i: {"tipo": "formula", "formula": L[i][1]})
    return m


def _refinar(T, base):
    """Em que situação, sozinha ou aos pares, cada finalista fica mais forte."""
    m = Melhores(FINAIS_REFINADOS)
    base = [r for r in base if len(r.get("se", [])) < 3]
    A = [T.parcelas(r) for r in base]
    M = T.M[T.a:T.b].astype(np.float32)
    g, V = (np.array([x[q][T.a:T.b] for x in A], np.float32) for q in (0, 1))
    uma = np.array(["y" in r for r in base])
    dire = np.array([r["direcao"] for r in base])

    def nota(s, v):
        z = np.where(v > (FATOR_V * 60 * 25), s / np.sqrt(np.maximum(v, 1e-9)), 0)
        n = np.rint(v / .09)
        z[uma] = (_z_bin((s * dire[:, None] + .1 * n)[uma], n[uma], 12, 2.5) * dire[uma][:, None])
        return z

    def fazer(i, *js):
        r = base[i]
        return {**{k: v for k, v in r.items() if k != "direcao"}, "se": r.get("se", []) + _se(T, js), "_d": r["direcao"]}
    m.juntar(nota(g @ M, V @ M), lambda i, j: fazer(i, j))
    ordem = np.argsort(-np.abs(nota(g @ M, V @ M)).max(0))[:60]          # pares só entre as situações que mais ajudaram alguém
    for p, j in enumerate(ordem):
        X = M[:, ordem[p + 1:]] * M[:, [j]]
        if X.shape[1]:
            m.juntar(nota(g @ X, V @ X), lambda i, q, j=j, p=p: fazer(i, j, ordem[p + 1 + q]))
    L = []
    for z, r in m.L:
        r["direcao"] *= r.pop("_d")
        k = [s[0] for s in r["se"]]
        if len(set(k)) == len(k):
            L.append((z, r))
    m.L = L
    return m


def buscar(T, rodada, rng):
    """Uma rodada: procura na descoberta, refina, escolhe na validação e julga na reserva."""
    if rodada == 1:
        B = {**_ecos_e_pares(T), "trio": _trios(T), "relogio": _relogios(T, range(2, 201)),
             "conta": _contas(T, [(i, j) for i in range(1, 21) for j in range(i, 21)]), **_condicionais(T), "formula": _formulas(T, rng)}
    else:
        ks = [tuple(sorted(rng.choice(np.arange(1, 121), 2, replace=False))) for _ in range(40)]
        cs = [tuple(sorted(rng.integers(1, 201, 2))) for _ in range(300)]
        B = {"trio": _trios(T, (), ks), "relogio": _relogios(T, rng.choice(np.arange(201, 1200), 100, replace=False)), "conta": _contas(T, cs),
             **_condicionais(T, rng, 100000), "formula": _formulas(T, rng, 1000, 8)}
    B["refinado"] = _refinar(T, [r for m in B.values() for _, r in m.L])
    vistos, L = set(), []
    for tipo, m in B.items():
        for _, r in m.L:
            k = chave(r)
            if k in vistos:
                continue
            vistos.add(k)
            L.append({"receita": r, "origem": tipo, "z": T.medir(r)})
    q = fdr(_cauda(np.array([x["z"]["validacao"] for x in L])))
    for x, v in zip(L, q):
        x["q_validacao"] = round(float(v), 4)
        x["passou_validacao"] = bool(v < .1)
    return L, {k: {"tentativas": int(m.testes), "melhor_z": round(m.L[0][0], 2) if m.L else 0} for k, m in B.items()}


def chave(r):
    return json.dumps({k: sorted(v) if k == "se" else v for k, v in r.items() if k != "se" or v}, sort_keys=True, ensure_ascii=False)


def forca(x):
    """Força fora da procura: só a validação, porque o z da descoberta foi escolhido a dedo."""
    return x["z"]["validacao"]


def comite(T, L, quantos=60):
    """Junta os que mais se sustentaram na validação em uma nota só."""
    nota, usados = np.zeros((T.n + 1, 60), np.float32), 0
    for x in sorted(L, key=lambda x: -forca(x))[:quantos]:
        if forca(x) <= 0:
            break
        m = T.nota(x["receita"])
        nota += forca(x) * m / max(float(np.sqrt((m[T.a:T.b] ** 2).sum(1).mean())), 1e-6)
        usados += 1
    return nota, usados


def medir_comite(T, nota, a, b):
    x = nota[:T.n]
    x = x - x.mean(1, keepdims=True)
    v = FATOR_V * float((x[a:b] ** 2).sum())
    out = {"concursos": b - a, "z": round(float((x[a:b] * T.D[a:b]).sum()) / math.sqrt(v), 2) if v else 0.0}
    for k in (12, 20):
        h = acertos(x[:b], T.D[:b], k, a)
        out[f"acertos_em_{k}"], out[f"z_{k}"] = round(float(h.mean()), 4), round(z_acertos(h, k), 2)
    return out


def inventar(n, rng):
    D = np.zeros((n, 60), np.int8)
    np.put_along_axis(D, np.argsort(rng.random((n, 60)), 1)[:, :6], 1, 1)
    return D


# ------------------------------------------------------------------ texto
ASTRO = {"sol": "Sol", "lua": "Lua", "mer": "Mercúrio", "ven": "Vênus", "mar": "Marte", "jup": "Júpiter", "sat": "Saturno", "ura": "Urano", "net": "Netuno", "plu": "Plutão"}
FASE = "nova,crescente fina,quarto crescente,quase cheia,cheia,minguando,quarto minguante,minguante fina".split(",")
POR_FAIXA = {"pressao_acumulo": "prêmio acumulado", "volume_anterior": "apostas do concurso anterior", "povo_anterior": "popularidade do último resultado",
             "soma_do_ultimo": "soma do último sorteio", "amplitude_do_ultimo": "distância entre a menor e a maior do último", "maior_buraco_do_ultimo": "maior buraco do último sorteio",
             "soma_media_5": "soma média dos últimos 5", "soma_media_20": "soma média dos últimos 20", "atraso_da_mais_atrasada_que_saiu": "atraso da mais atrasada que saiu"}


def _situacao(k, v):
    dias = "segunda terça quarta quinta sexta sábado domingo".split()
    s = "Áries Touro Gêmeos Câncer Leão Virgem Libra Escorpião Sagitário Capricórnio Aquário Peixes".split()
    if k == "dia_da_semana":
        return f"o sorteio cai em {dias[v]}"
    if k.startswith("setor_"):
        return f"{ASTRO[k[6:]]} em {s[v]}"
    if k == "fase_da_lua":
        return f"a Lua está {FASE[v]}"
    if k in POR_FAIXA:
        return f"{POR_FAIXA[k]} na faixa {v + 1} de 5"
    if k in ("microperiodo_massas", "miniperiodo_massas", "periodo_massas"):
        return f"as apostas {'sobem' if v else 'caem'} no {k.split('_')[0].replace('periodo', 'período')}"
    return f"{k.replace('_', ' ')} = {v}"


def _formula_txt(f):
    if isinstance(f, str):
        a = f.split(" ")
        return " ".join(a[:-1] + [ASTRO[a[-1]]]) if a[0] == "céu" else f
    return f"({_formula_txt(f[1])} {f[0]} {_formula_txt(f[2])})"


def descrever(r):
    t, sim = r["tipo"], r["direcao"] > 0
    y = f"a {r['y']:02d} sai {'mais' if sim else 'menos'}" if "y" in r else ""
    atras = lambda k: "no concurso anterior" if k == 1 else f"{k} concursos antes"  # noqa: E731
    if t == "eco":
        m, a, b = r["t"]
        q = ("as mesmas dezenas" if (a, b) == (1, 0) else "o espelho (61 − dezena)" if (m, a) == (61, 60) else f"cada dezena somada a {b}" if a == 1
             else f"cada dezena × {a}" + (f" + {(1 - a + b) % 60}" if m == 60 else "") + f" (volta em {m})")
        s = f"{q} do sorteio de {r['k']} concurso(s) atrás {('reaparecem' if sim else 'são evitadas') if (a, b) == (1, 0) else 'reaparece' if sim else 'é evitada'}"
    elif t == "par":
        s = f"se a {r['x']:02d} saiu {atras(r['k'])}, {y}"
    elif t == "trio":
        k2 = r.get("k2", r["k"])
        s = (f"se a {r['x']:02d} e a {r['x2']:02d} saíram juntas {atras(r['k'])}, {y}" if k2 == r["k"]
             else f"se a {r['x']:02d} saiu {atras(r['k'])} e a {r['x2']:02d} {atras(k2)}, {y}")
    elif t == "relogio":
        s = f"em ciclo de {r['m']} concursos, na posição {r['r']}, {y}"
    elif t == "dezena":
        s = y
    elif t == "conta":
        s = (f"{'soma' if r['op'] == '+' else 'diferença'} entre as dezenas de {r['i']} e {r['j']} concurso(s) atrás, mais {(r['s'] + (-1 if r['op'] == '+' else 1)) % 60}, "
             f"{'aponta' if sim else 'evita'} as próximas")
    else:
        n = _formula_txt(r["sinal"] if t == "sinal" else r["formula"])
        s = f"{'maior' if sim else 'menor'} nota em “{n}”"
    return s + (", quando " + " e ".join(_situacao(*x) for x in r["se"]) if r.get("se") else "")


# ------------------------------------------------------------------ programa
def _arq(e):
    p = Path(e.MEGA_DATA) / "automatico"
    p.mkdir(parents=True, exist_ok=True)
    return p / "rastreador.json"


def estado(e):
    try:
        return json.loads(_arq(e).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"rodadas": 0, "tentativas": 0, "por_tipo": {}, "cofre": [], "historico": [], "controles": [], "julgados_na_reserva": 0}


def _gravar(p, x):
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps(x, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    t.replace(p)


def _balanco(T, L):
    nota, usados = comite(T, L)
    v = sorted((x["z"]["validacao"] for x in L), reverse=True)
    return nota, {"finalistas": len(L), "passaram_validacao": sum(x["passou_validacao"] for x in L), "melhor_validacao": round(v[0], 2),
                  "media_validacao": round(float(np.mean(v)), 3), "media_reserva": round(float(np.mean([x["z"]["reserva"] for x in L])), 3),
                  "comite": {"padroes": usados, **medir_comite(T, nota, T.c, T.fim)}}


def rodada(e, log=print):
    """Uma rodada com os sorteios reais e a gêmea com sorteios inventados. Devolve o resumo."""
    t0 = time.time()
    st = estado(e)
    r = st["rodadas"] + 1
    C = carregar(e)
    T = Mesa(C)
    L, tipos = buscar(T, r, np.random.default_rng(1000 + r))
    _, bal = _balanco(T, L)
    ate = int(C["ids"][-1])
    for x in L:
        x.update(rodada=r, criado_no=ate, texto=descrever(x["receita"]))
    st["julgados_na_reserva"] += bal["passaram_validacao"]
    for x in st["cofre"]:                                    # quem já estava no cofre é medido de novo com os concursos novos
        x["z"] = T.medir(x["receita"])
    todos = {chave(x["receita"]): x for x in L + st["cofre"]}
    st["cofre"] = sorted(todos.values(), key=lambda x: (-x["passou_validacao"], -forca(x)))[:COFRE]
    lim = .05 / max(st["julgados_na_reserva"], 1)            # a reserva cobra por todos que já chegaram até ela
    for x in st["cofre"]:
        x["candidata"] = bool(x["passou_validacao"] and _cauda(x["z"]["reserva"]) < lim)
        g, V = T.parcelas(x["receita"])
        novos = T.ids > x["criado_no"]
        x["depois_de_criado"] = {"concursos": int((novos & (V > 0)).sum()), "z": _z_trecho(x["receita"], g[novos], V[novos])}
    nota, usados = comite(T, st["cofre"])
    o = np.argsort(-nota[-1], kind="stable")
    prox = {"concurso": ate + 1, "pools": {f"comite:{k}": sorted(int(v) + 1 for v in o[:k]) for k in (6, 12, 16, 20)}}
    _gravar(Path(e.MEGA_DATA) / "entradas/real/legado/rastreio_proximo.json", prox)
    st["comite"] = {"padroes": usados, **medir_comite(T, nota, T.c, T.fim), "proximo": prox}
    st["trechos"] = {k: [int(T.ids[a]), int(T.ids[b - 1])] for k, a, b in (("descoberta", T.a, T.b), ("validacao", T.b, T.c), ("reserva", T.c, T.fim))}
    del T
    gc.collect()
    X = Mesa(C, inventar(C["n"], np.random.default_rng(9000 + r)))
    Lx, _ = buscar(X, r, np.random.default_rng(1000 + r))
    st["controles"] = (st["controles"] + [{"rodada": r, **_balanco(X, Lx)[1]}])[-200:]
    for k, v in tipos.items():
        a = st["por_tipo"].setdefault(k, {"tentativas": 0, "melhor_z": 0})
        a.update(tentativas=a["tentativas"] + v["tentativas"], melhor_z=max(a["melhor_z"], v["melhor_z"]))
    soma = sum(v["tentativas"] for v in tipos.values())
    st["tentativas"] += soma
    st["historico"] = (st["historico"] + [{"rodada": r, "tentativas": soma, "ate": ate, "segundos": round(time.time() - t0, 1), **bal}])[-200:]
    st.update(rodadas=r, ate=ate, feito_em=time.strftime("%Y-%m-%d %H:%M:%S"), resumo=_frase(st, bal))
    _gravar(_arq(e), st)
    log(f"rastreador: rodada {r}, {soma} tentativas em {time.time() - t0:.0f} s")
    return {"rodada": r, "tentativas": soma, "passaram_validacao": bal["passaram_validacao"], "candidatas": sum(x["candidata"] for x in st["cofre"])}


def _frase(st, bal):
    mil = lambda x: f"{x:,}".replace(",", ".")  # noqa: E731
    v = lambda x: f"{x:.2f}".replace(".", ",")  # noqa: E731
    pr, pc = (sum(h["passaram_validacao"] for h in st[k]) for k in ("historico", "controles"))
    c = sum(x["candidata"] for x in st["cofre"])
    return (f"{mil(st['tentativas'])} padrões testados em {st.get('rodadas', 0) + 1} rodada(s). Passaram na validação: {pr} "
            f"nos sorteios reais e {pc} nos sorteios inventados. Candidatas na reserva: {c}. O comitê dos melhores acertou "
            f"{v(st['comite']['acertos_em_20'])} dezenas em 20 na reserva (acaso 2,00).")


def pode_rodar(e, ate):
    """Limite por concurso: depois dele, mais rodadas só gastariam a mesma reserva."""
    st = estado(e)
    return sum(h["ate"] == ate for h in st["historico"]) < RODADAS_POR_CONCURSO


def resumo(e):
    st = estado(e)
    return {k: st.get(k) for k in ("rodadas", "tentativas", "resumo", "feito_em", "por_tipo", "comite", "trechos", "julgados_na_reserva")} | {
        "cofre": [{k: x.get(k) for k in ("texto", "origem", "z", "passou_validacao", "candidata", "depois_de_criado", "rodada")} for x in st["cofre"][:40]],
        "historico": st["historico"][-10:], "controles": st["controles"][-10:]}
