"""Ideias 87 a 92: fechamentos com garantia matemática, conferida caso a caso (MRC 0.1.26).

Garantia "g se 6 em v": se as seis sorteadas estiverem dentro das suas v dezenas, pelo menos um jogo tem g acertos.
A busca é gulosa (o próximo jogo é o que cobre mais casos descobertos) e depois tira jogos que sobraram. O resultado é
válido sempre, porque todos os casos são contados; mas é o menor que a busca achou, não o menor que existe.
"""
import json
import math
import time
from itertools import combinations
from pathlib import Path

import numpy as np

try:
    from .ideias_nucleo import N_SENA, P_QUADRA, _imp, mil
except ImportError:
    from ideias_nucleo import N_SENA, P_QUADRA, _imp, mil

PEDIDOS = ((12, 4), (16, 4), (20, 4), (36, 4), (12, 5), (16, 5), (20, 5))


def _tabelas(v):
    return np.array([[math.comb(i, j) for j in range(7)] for i in range(v)], np.int64)


def _indices(jogos, T):
    """Número do caso (posição combinatória) de sextetos em ordem crescente, dezenas a partir de 0."""
    s = 0
    for j in range(6):
        s = s + T[jogos[..., j], j + 1]
    return s


class Cobertor:
    """Enumera os casos cobertos por um jogo sem comparar com todos os outros."""

    def __init__(self, v, g):
        self.v, self.g, self.T = v, g, _tabelas(v)
        self.partes = [(np.array(list(combinations(range(6), k)), int), np.array(list(combinations(range(v - 6), 6 - k)), int).reshape(math.comb(v - 6, 6 - k), 6 - k)) for k in range(g, 7) if v - 6 >= 6 - k]

    def cobertos(self, jogo):
        jogo = np.asarray(jogo, int)
        fora = np.setdiff1d(np.arange(self.v), jogo)
        out = []
        for a, b in self.partes:
            x = np.concatenate([np.repeat(jogo[a], len(b), 0), np.tile(fora[b], (len(a), 1))], 1)
            x.sort(1)
            out.append(_indices(x, self.T))
        return np.concatenate(out)


def _sexteto(i, v, T):
    out = []
    for j in range(6, 0, -1):
        k = int(np.searchsorted(T[:, j], i, side="right")) - 1
        out.append(k)
        i -= int(T[k, j])
    return out[::-1]


def construir(v, g, semente=0, candidatos=60, limite_s=60):
    """Lista de jogos (0..v-1) com a garantia. None se o tempo acabar antes."""
    t0 = time.time()
    rng = np.random.default_rng(semente)
    K = Cobertor(v, g)
    total = math.comb(v, 6)
    vezes = np.zeros(total, np.int32)
    jogos, faltam = [], np.arange(total)
    while True:
        faltam = faltam[vezes[faltam] == 0]
        if not len(faltam):
            break
        if time.time() - t0 > limite_s:
            return None
        melhor, ganho = None, -1
        for i in rng.choice(faltam, min(candidatos, len(faltam)), replace=False):
            j = _sexteto(int(i), v, K.T)
            c = K.cobertos(j)
            n = int((vezes[c] == 0).sum())
            if n > ganho:
                melhor, ganho, cob = j, n, c
        # melhora local: troca uma dezena enquanto aumentar
        for _ in range(6 if len(faltam) > 200 else 0):
            j = list(melhor)
            j[int(rng.integers(6))] = int(rng.choice(np.setdiff1d(np.arange(v), melhor)))
            j.sort()
            c = K.cobertos(j)
            n = int((vezes[c] == 0).sum())
            if n > ganho:
                melhor, ganho, cob = j, n, c
        vezes[cob] += 1
        jogos.append(melhor)
    for i in rng.permutation(len(jogos)):                    # tira os que ficaram sobrando
        c = K.cobertos(jogos[i])
        if (vezes[c] > 1).all():
            vezes[c] -= 1
            jogos[i] = None
    return [j for j in jogos if j is not None]


def conferir(jogos, v, g):
    """Conta de novo, por outro caminho, quantos casos ficam sem a garantia (0 = garantia válida)."""
    J = np.array([sum(1 << int(x) for x in j) for j in jogos], np.uint64)
    casos = np.fromiter((x for c in combinations(range(v), 6) for x in c), np.uint64).reshape(-1, 6)
    A = np.bitwise_or.reduce(np.uint64(1) << casos, axis=1)
    falta = np.ones(len(A), bool)
    for j in J:
        falta[np.flatnonzero(falta)[np.bitwise_count(A[falta] & j) >= g]] = False
    return int(falta.sum())


def minimo_teorico(v, g):
    um = sum(math.comb(6, k) * math.comb(v - 6, 6 - k) for k in range(g, 7) if v - 6 >= 6 - k)
    return math.ceil(math.comb(v, 6) / um)


def catalogo(pasta, limite_s=90, log=print):
    """Todos os fechamentos pedidos, guardados em disco (a conta é feita uma vez)."""
    arq = Path(pasta) / "fechamentos.json"
    cat = json.loads(arq.read_text(encoding="utf-8")) if arq.is_file() else {}
    for v, g in PEDIDOS:
        k = f"{v}:{g}"
        if k in cat:
            continue
        melhor = None
        for s in range(12 if v <= 16 else 3 if g == 4 and v == 20 else 1):
            j = construir(v, g, s, candidatos=20 if v == 36 else 60, limite_s=limite_s)
            if j and (melhor is None or len(j) < len(melhor)):
                melhor = j
        if melhor is None:
            continue
        falhas = conferir(melhor, v, g)
        if falhas:
            raise ValueError(f"fechamento {k} com {falhas} casos sem garantia")
        cat[k] = {"dezenas": v, "garante": g, "jogos": melhor, "minimo_teorico": minimo_teorico(v, g)}
        arq.parent.mkdir(parents=True, exist_ok=True)
        _imp("massas_quantico")._texto(arq, json.dumps(cat))
        log(f"fechamento {k}: {len(melhor)} jogos")
    return cat


def aplicar(cat, dezenas, g):
    d = sorted({int(x) for x in dezenas})
    if d and (d[0] < 1 or d[-1] > 60):
        raise ValueError("Dezenas de 1 a 60")
    k = f"{len(d)}:{g}"
    if k not in cat:
        raise ValueError("Fechamento disponível para " + ", ".join(f"{c['dezenas']} dezenas (garante {c['garante']})" for c in cat.values()))
    return [[d[x] for x in j] for j in cat[k]["jogos"]]


def _pasta(C):
    return C["md"] / "automatico"


def _cat(C):
    return catalogo(_pasta(C), log=lambda m: None)


def _preco(C):
    return float(C["preco"][-1])


def _brl(x):
    return "R$ " + mil(x)


def i87(C):
    c = _cat(C)["20:4"]
    n = len(c["jogos"])
    return {"veredito": "garantia conferida", "resumo": f"{n} jogos ({_brl(n * _preco(C))}) garantem a quadra se as seis saírem no seu grupo de 20. Os {mil(math.comb(20, 6))} casos foram conferidos. "
            f"O limite teórico é {c['minimo_teorico']}. As seis caem em 20 escolhidas uma vez a cada {mil(N_SENA / math.comb(20, 6))} concursos.",
            "numeros": {"jogos": n, "custo": n * _preco(C), "minimo_teorico": c["minimo_teorico"]}}


def i88(C):
    L = [{"dezenas": c["dezenas"], "garante": {4: "quadra", 5: "quina"}[c["garante"]], "jogos": len(c["jogos"]), "minimo_teorico": c["minimo_teorico"]} for c in _cat(C).values()]
    return {"veredito": "garantia conferida", "resumo": "Jogos necessários: " + "; ".join(f"{x['garante']} em {x['dezenas']}: {x['jogos']}" for x in L) + ". A quina em 36 exigiria mais de 10 mil jogos e não foi montada.", "numeros": {"fechamentos": L}}


def i89(C):
    P, L = _preco(C), []
    for c in _cat(C).values():
        n, v = len(c["jogos"]), c["dezenas"]
        L.append({"dezenas": v, "garante": c["garante"], "jogos": n, "custo": n * P, "seis_no_grupo_1_em": round(N_SENA / math.comb(v, 6)),
                  "quadras_esperadas_por_concurso": round(n * P_QUADRA, 4), "todos_os_jogos_do_grupo": math.comb(v, 6)})
    a, b = (next(x for x in L if x["dezenas"] == v and x["garante"] == 4) for v in (12, 36))
    return {"veredito": "garantia conferida", "resumo": f"Do mais barato ({_brl(a['custo'])}, 12 dezenas, as seis caem nelas 1 vez em {mil(a['seis_no_grupo_1_em'])}) ao maior ({_brl(b['custo'])}, 36 dezenas, 1 vez em {b['seis_no_grupo_1_em']}). "
            "O fechamento organiza os prêmios; não aumenta o retorno por real.", "numeros": {"preco_da_aposta": P, "tabela": L}}


def i90(C):
    pr = _imp("ideias_premio")
    P = pr.povo(C)
    cat, out = _cat(C), {}
    ref = float(np.median(P.ref))
    for v in (12, 16, 20):
        d = sorted(int(x) + 1 for x in np.argsort(P.w[:60])[:v])
        j = aplicar(cat, d, 4)
        out[str(v)] = {"dezenas": d, "jogos": len(j), "custo": len(j) * _preco(C), "divide_com": round(float(np.exp(P.prever(j).mean() - ref)), 2), "lista": j}
    x = out["12"]
    return {"veredito": "confirmada", "resumo": f"Fechamentos montados com as dezenas menos jogadas: neles, cada prêmio seria dividido com {x['divide_com']:.2f} vez a gente de um jogo típico.", "numeros": out}


def orcamento(C, reais, semente=0):
    """91: com este dinheiro, o pacote que mais vezes dá quadra, com dezenas pouco jogadas e jogos bem diferentes."""
    n = int(float(reais) // _preco(C))
    if not 1 <= n <= 500:
        raise ValueError(f"Valor entre R$ {_preco(C):.0f} e R$ {500 * _preco(C):.0f}")
    J = _imp("ideias_premio").povo(C).gerar(n, semente, max_iguais=1 if n <= 40 else 2)
    if len(J) < n:
        J += [j for j in _imp("ideias_premio").povo(C).gerar(n, semente + 1, max_iguais=3) if j not in J][:n - len(J)]
    return {"jogos": J, "custo": len(J) * _preco(C), "chance_maxima_de_quadra_pct": round(100 * min(1, n * P_QUADRA), 2)}


def i91(C):
    sim = _imp("ideias_premio").simular_pacotes
    rng = np.random.default_rng(91)
    out = {}
    for r in (30, 60, 120, 300, 600):
        o = orcamento(C, r)
        g = sorted(int(x) for x in rng.permutation(60)[:8] + 1)
        k = min(len(o["jogos"]), 28)
        s = sim({"espalhado": o["jogos"], "concentrado em 8 dezenas": [list(c) for c in combinations(g, 6)][:k]}, 100000)
        out[f"R$ {r}"] = {**{a: b["chance_de_ter_quadra_pct"] for a, b in s.items()}, "jogos": len(o["jogos"])}
    x = out["R$ 60"]
    return {"veredito": "ferramenta pronta", "resumo": f"Digite o valor no painel e o MRC monta o pacote. Com R$ 60: {x['espalhado']:.2f}% de chance de quadra espalhando, {x['concentrado em 8 dezenas']:.2f}% concentrando.", "numeros": out}


def i92(C):
    sim = _imp("ideias_premio").simular_pacotes
    P = _imp("ideias_premio").povo(C)
    R = sim({f"até {k} dezenas iguais": P.gerar(20, 92, max_iguais=k) for k in (1, 2, 4, 5)})
    a, b = R["até 1 dezenas iguais"], R["até 5 dezenas iguais"]
    return {"veredito": "confirmada", "resumo": f"Em 20 jogos, limitar a 1 dezena repetida entre dois jogos dá {a['chance_de_ter_quadra_pct']:.2f}% de chance de quadra; sem limite, {b['chance_de_ter_quadra_pct']:.2f}%. O gerador já aplica o limite.", "numeros": R}


IDEIAS = {k: globals()[f"i{k}"] for k in range(87, 93)}
