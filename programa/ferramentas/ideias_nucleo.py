"""Peças comuns das 110 ideias (MRC 0.1.26): dados por concurso, julgamento igual para todas e controles embaralhados.

Julgamento de uma nota de dezenas (matriz n+1 × 60, cada linha só com o passado): as 20 maiores contra o acaso exato
(hipergeométrica), em 70% dos concursos (descoberta) e nos 30% finais (reserva). Nada é "confirmado" sem passar nos dois.
"""
import math
import re
from pathlib import Path

import numpy as np

INICIO = 400
N_SENA = math.comb(60, 6)
P_QUADRA = math.comb(6, 4) * math.comb(54, 2) / N_SENA
P_QUINA = 6 * 54 / N_SENA
P_SENA = 1 / N_SENA


def _imp(nome):
    try:
        return __import__(f"{__package__}.{nome}", fromlist=[nome]) if __package__ else __import__(nome)
    except ImportError:
        return __import__(nome)


MILHAR = "\x1f"


def mil(x):
    """Inteiro com separador de milhar marcado; portugues() troca a marca por ponto e o ponto decimal por vírgula."""
    return f"{x:,.0f}".replace(",", MILHAR)


def portugues(t):
    return re.sub(r"(?<=\d)\.(?=\d)", ",", t).replace(MILHAR, ".")


def p2(z):
    return math.erfc(abs(z) / math.sqrt(2))


def fdr(ps):
    """Valores q (Benjamini-Hochberg) na ordem recebida."""
    p = np.asarray(ps, float)
    if not len(p):
        return p
    o = np.argsort(p)
    q = np.minimum.accumulate((p[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    out = np.empty_like(p)
    out[o] = np.minimum(q, 1)
    return out


def acertos(nota, D, k=20, inicio=INICIO):
    """Acertos das k maiores notas em cada concurso. Empate gira com o concurso para não favorecer dezena."""
    n = len(D)
    p = _imp("ideias_500mil")._pos(np.asarray(nota, float)[:n])
    return ((p < k) & (D > 0)).sum(1)[inicio:]


def z_acertos(h, k=20):
    if len(h) < 2:
        return 0.0
    v = 6 * (k / 60) * (1 - k / 60) * (54 / 59)
    return float((np.mean(h) - k / 10) / math.sqrt(v / len(h)))


def julgar(notas, D, k=20, inicio=INICIO):
    """{nome: nota} → tabela com z na descoberta e na reserva, q (FDR entre todas) e quem confirmou."""
    linhas = []
    for nome, x in notas.items():
        h = acertos(x, D, k, inicio)
        c = int(len(h) * 0.7)
        linhas.append({"nome": nome, "grupo": k, "acertos": round(float(h.mean()), 4), "acaso": k / 10, "concursos": len(h),
                       "z_descoberta": round(z_acertos(h[:c], k), 2), "z_reserva": round(z_acertos(h[c:], k), 2), "z": round(z_acertos(h, k), 2)})
    for r, q in zip(linhas, fdr([p2(r["z_descoberta"]) for r in linhas])):
        r["q"] = round(float(q), 4)
        r["confirmou"] = bool(q < 0.05 and r["z_descoberta"] > 0 and r["z_reserva"] > 1.645)
    return sorted(linhas, key=lambda r: -r["z_descoberta"])


def veredito(linhas):
    c = [r for r in linhas if r["confirmou"]]
    return "candidata" if c else "igual ao acaso"            # nas dezenas, só o placar gravado antes confirma


def frase(linhas, assunto):
    m = linhas[0]
    c = sum(r["confirmou"] for r in linhas)
    return (f"{assunto}: {len(linhas)} variante(s). A melhor na descoberta ({m['nome']}) fez {m['acertos']:.3f} acertos em {m['grupo']} "
            f"(acaso {m['acaso']:g}) e z {m['z_reserva']:+.2f} na reserva. Confirmadas: {c}.")


def ols(X, y, ridge=1e-6):
    X = np.column_stack([np.ones(len(X)), X])
    A = X.T @ X + np.eye(X.shape[1]) * ridge
    w = np.linalg.solve(A, X.T @ y)
    r = y - X @ w
    s2 = r @ r / max(len(y) - X.shape[1], 1)
    ep = np.sqrt(np.diag(np.linalg.inv(A)) * s2)
    return w, w / ep, r


def r2(y, p, base):
    return float(1 - ((y - p) ** 2).sum() / ((y - base) ** 2).sum())


# ------------------------------------------------------------------ dados
def carregar(e):
    """contexto() do MRC mais dinheiro, apostas, prêmios, ordem de saída e lugar, alinhados por concurso."""
    mq = _imp("massas_quantico")
    md = Path(e.MEGA_DATA)
    C = mq.contexto(md)
    fin = {int(r["concurso"]): r for r in mq._csv(md / "entradas/real/legado/financeiro_completo.csv")}
    ids = C["ids"]
    num = lambda c: np.array([mq._f(fin.get(k, {}).get(c)) for k in ids], float)  # noqa: E731
    txt = lambda c: [" ".join(str(fin.get(k, {}).get(c) or "").upper().split()) for k in ids]  # noqa: E731
    F = {c: num(c) for c in ("arrecadado", "valor_acumulado", "estimativa_proximo", "acumulado_virada", "ganhadores_6", "premio_6",
                             "ganhadores_5", "premio_5", "ganhadores_4", "premio_4")}
    F["arrecadado"][F["arrecadado"] <= 0] = np.nan
    F.update({c: txt(c) for c in ("uf_ganhador", "cidade_ganhador", "local_sorteio", "cidade_sorteio")})
    F["ordem"] = np.zeros((C["n"], 6), int)
    for i, k in enumerate(ids):
        o = str(fin.get(k, {}).get("ordem_saida") or "").split()
        if len(o) == 6 and all(x.isdigit() for x in o) and {int(x) - 1 for x in o} == set(np.flatnonzero(C["D"][i])):
            F["ordem"][i] = [int(x) for x in o]
    C["F"], C["e"], C["md"] = F, e, md
    C["preco"] = precos(C)
    C["apostas"] = F["arrecadado"] / C["preco"]
    with np.errstate(divide="ignore", invalid="ignore"):
        r = F["ganhadores_4"] / (C["apostas"] * P_QUADRA)
        C["repartir"] = np.where((r > 0.2) & (r < 5), np.log(np.where(r > 0, r, 1)), np.nan)      # log(quem acertou a quadra ÷ esperado)
        C["premio_real"] = np.log(np.where(F["premio_4"] > 0, F["premio_4"], np.nan))
    C["dez"] = np.array([np.flatnonzero(d) + 1 for d in C["D"]])
    return C


PRECOS = (1.0, 1.5, 1.75, 2.0, 2.5, 3.5, 4.5, 5.0, 6.0)


def precos(C):
    """Preço da aposta simples em cada concurso, tirado dos próprios dados.

    O dinheiro arrecadado é sempre múltiplo exato do preço, e dinheiro ÷ (quadras ÷ chance da quadra) dá o preço
    aproximado. Escolhe-se a sequência de preços que nunca diminui e melhor atende aos dois (programação dinâmica).
    """
    F = C["F"]
    a = F["arrecadado"]
    with np.errstate(divide="ignore", invalid="ignore"):
        x = np.log(a / (F["ganhadores_4"] / P_QUADRA))
    n, m = len(a), len(PRECOS)
    pr = np.array(PRECOS)
    custo = np.zeros((n + 1, m))
    volta = np.zeros((n + 1, m), int)
    for i in range(n):
        c = np.zeros(m)
        if np.isfinite(a[i]):
            c += np.abs(a[i] / pr - np.round(a[i] / pr)) > 1e-6
        if np.isfinite(x[i]):
            c += 0.5 * np.minimum(np.abs(x[i] - np.log(pr)), 1)
        for j in range(m):
            k = int(np.argmin(custo[i, :j + 1] + 2 * (np.arange(j + 1) < j)))
            custo[i + 1, j] = custo[i, k] + 2 * (k < j) + c[j]
            volta[i + 1, j] = k
    j = int(np.argmin(custo[n]))
    out = np.zeros(n)
    for i in range(n, 0, -1):
        out[i - 1] = pr[j]
        j = volta[i, j]
    return out
