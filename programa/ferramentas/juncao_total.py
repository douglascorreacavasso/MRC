"""Junção total (MRC 0.1.24): todas as camadas no MESMO modelo, em vez de duas a duas.

Dezenas: para cada concurso e dezena juntam-se a massa das dezenas (janelas 3, 12, 60, 240 e atraso), o mapa do povo,
os dez astros (seno e cosseno em relação ao ângulo da dezena) e as oito caminhadas quânticas; e tudo isso multiplicado
pelo estado do momento: acúmulo, movimento das massas de pessoas, micro/mini/período, Lua, e acúmulo × período.
  - o modelo (regressão ridge) é refeito a cada BLOCO concursos só com o passado e aposta nos seguintes;
  - cada camada é medida sozinha e na junção completa;
  - controle: o mesmo cálculo com os resultados embaralhados entre os concursos. Deslocar no tempo não serve aqui: um
    ciclo regular (Lua, Sol) continua lá, só com outra fase, e o modelo o reaprende, escondendo um efeito verdadeiro.
Pessoas: quanto do dinheiro apostado se explica por acúmulo, massas, períodos, calendário e astros, na reserva; o ganho
dos astros e da Lua sobre o calendário é testado em trechos seguidos de 25 concursos, porque o dinheiro tem memória.
A junção completa vira a série JUNCAO_TOTAL (placar, ensemble e previsão congelada).
"""
import json
import time
from pathlib import Path

import numpy as np

VERSAO = 1
SERIE = "JUNCAO_TOTAL"
INICIO = 500             # primeiro concurso apostado; as escalas também usam só o que vem antes dele
BLOCO = 100
CONTROLES = 400
RIDGE = 0.05
SEMENTE = 24
ESTADOS = {"acumulo": ("pressao", "sequencia"), "movimento das massas": ("volume_ant", "popular_ant"),
           "micro, mini e periodo": ("mov_micro", "mov_mini", "mov_periodo"), "lua": ("lua_cos", "lua_sen")}


def _imp(nome):
    try:
        return __import__(f"{__package__}.{nome}", fromlist=[nome]) if __package__ else __import__(nome)
    except ImportError:
        return __import__(nome)


def _padroniza(x, corte):
    if x.ndim == 2:
        x = x - x.mean(axis=1, keepdims=True)
        media = 0.0
    else:
        media = x[:corte].mean()
    dp = x[:corte].std()
    return np.clip((x - media) / (dp if dp > 1e-6 else max(x.std(), 1e-6)), -6, 6).astype(np.float32)


def camadas(C):
    """(base n+1 × 60 × b, estados n+1 × s, blocos de colunas por camada, lista das colunas: (base, estado, estado))."""
    mq = _imp("massas_quantico")
    n = C["n"]
    ang = np.radians((np.arange(60) + 0.5) * 6)
    i = np.arange(n + 1)
    B, nomes = [], []

    def add(camada, x):
        B.append(_padroniza(np.asarray(x, float), INICIO))
        nomes.append(camada)
    for j in (3, 12, 60, 240):
        add("massa das dezenas", C["S"][i] - C["S"][np.maximum(i - j, 0)])
    add("massa das dezenas", np.minimum(C["idade"], 60))
    add("mapa do povo", C["povo"])
    for a in mq.ASTROS:
        d = ang[None] - np.radians(mq.longitude(C, a))[:, None]
        add("astros", np.cos(d))
        add("astros", np.sin(d))
    cache = {}
    for s in mq.SERIES.values():
        add("quantico", np.log(mq.caminhada(C, *s[:5], [s[5]], cache)[s[5]] + 1e-6))
    fase = np.radians(mq.longitude(C, "lua") - mq.longitude(C, "sol"))
    est = {"lua_cos": np.cos(fase), "lua_sen": np.sin(fase)}
    est.update({k: np.nan_to_num(np.asarray(C[k], float)) for g in ESTADOS.values() for k in g if k in C})
    chaves = [k for g in ESTADOS.values() for k in g]
    S = np.stack([_padroniza(est[k], INICIO) for k in chaves], axis=1)
    cols = [(b, -1, -1) for b in range(len(B))]
    grupo = list(nomes)
    for g, ks in ESTADOS.items():
        for k in ks:
            cols += [(b, chaves.index(k), -1) for b in range(len(B))]
            grupo += ["tudo x " + g] * len(B)
    for k in ESTADOS["micro, mini e periodo"]:
        cols += [(b, chaves.index("pressao"), chaves.index(k)) for b in range(len(B))]
        grupo += ["tudo x acumulo x periodos"] * len(B)
    grupo = np.array(grupo)
    blocos = {g: np.flatnonzero(grupo == g) for g in dict.fromkeys(grupo)}
    blocos["JUNCAO COMPLETA"] = np.arange(len(cols))
    return np.stack(B, axis=-1), S, blocos, cols


def _colunas(B, S, a, b):
    """Matriz (b-a) × 60 × colunas do trecho, montada por partes para caber em pouca memória."""
    s = np.concatenate([np.ones((b - a, 1), np.float32), S[a:b]], axis=1)
    base = B[a:b]
    k = S.shape[1]
    ch = [k_ for g in ESTADOS.values() for k_ in g]
    pr = 1 + ch.index("pressao")
    fatores = [s[:, 0]] + [s[:, 1 + j] for j in range(k)] + [s[:, pr] * s[:, 1 + ch.index(x)]
                                                             for x in ESTADOS["micro, mini e periodo"]]
    return np.concatenate([base * f[:, None, None] for f in fatores], axis=2)


def dezenas(C, controles=CONTROLES):
    """Aposta concurso a concurso (só passado) de cada camada, no real e nos controles. Devolve resumo e o ranking real."""
    n = C["n"]
    B, S, blocos, cols = camadas(C)
    p = len(cols)
    rng = np.random.default_rng(SEMENTE)
    ordens = [np.arange(n)] + [rng.permutation(n) for _ in range(controles)]
    Y = (C["D"] - 0.1).astype(np.float32)
    XX, XY = np.zeros((p, p)), np.zeros((p, len(ordens)))
    acertos = {g: np.zeros((n - INICIO, len(ordens)), np.float32) for g in blocos}
    rank = np.zeros((n + 1, 60), np.int8)
    pos = 0
    for a in range(INICIO, n + 1, BLOCO):
        for i in range(pos, a, BLOCO):                       # aprende tudo o que veio antes do bloco
            f = min(i + BLOCO, a)
            X = _colunas(B, S, i, f).reshape(-1, p)
            XX += X.T @ X
            XY += X.T @ np.stack([Y[o[i:f]].reshape(-1) for o in ordens], axis=1)
        pos = a
        b = min(a + BLOCO, n + 1)
        X = _colunas(B, S, a, b)
        for g, ix in blocos.items():
            w = np.linalg.solve(XX[np.ix_(ix, ix)] + np.eye(len(ix)) * RIDGE * a * 60, XY[ix])
            q = X[:, :, ix] @ w.astype(np.float32)           # trecho × 60 × controles
            if g == "JUNCAO COMPLETA":
                rank[a:b] = np.argsort(-np.round(q[:, :, 0], 7), axis=1, kind="stable")
            m = min(b, n) - a
            if m <= 0:
                continue
            top = np.argpartition(-q[:m], 19, axis=1)[:, :20]
            for j, o in enumerate(ordens):
                y = C["D"][o[a:a + m]]
                acertos[g][a - INICIO:a - INICIO + m, j] = np.take_along_axis(y, top[:, :, j], 1).sum(axis=1)
    corte = int((n - INICIO) * 0.7)
    out = {}
    for g, h in acertos.items():
        r = {"variaveis": len(blocos[g])}
        for nome, trecho in (("tudo", h), ("reserva", h[corte:])):
            m = trecho.mean(axis=0)
            r[nome] = {"concursos": len(trecho), "acertos_em_20": round(float(m[0]), 4), "controle": round(float(m[1:].mean()), 4),
                       "z": round(float((m[0] - m[1:].mean()) / max(m[1:].std(), 1e-9)), 2),
                       "p": round(float((1 + (m[1:] >= m[0]).sum()) / len(m)), 5)}
        r["confirmou"] = bool(r["tudo"]["p"] * len(acertos) < 0.05 and r["reserva"]["p"] < 0.05)
        out[g] = r
    return out, rank


def pessoas(C):
    """Quanto do dinheiro apostado (volume) cada camada explica na reserva de 30% (R², ridge)."""
    mq = _imp("massas_quantico")
    n = C["n"]
    v = C["volume"]
    v_ok = np.isfinite(v)
    i = np.arange(n)
    c = INICIO + int((n - INICIO) * 0.7)
    tr, te = v_ok & (i >= 300) & (i < c), v_ok & (i >= c)
    if tr.sum() < 300 or te.sum() < 100:
        return {}
    ant = {k: np.nan_to_num(np.asarray(C[k][:n], float)) for g in list(ESTADOS)[:3] for k in ESTADOS[g]}
    pr = ant["pressao"]
    dias = np.array([[d.weekday(), d.month, int((d.month, d.day) >= (12, 30))] if d else [-1, 0, 0] for d in C["datas"][:n]])
    cal = [(dias[:, 0] == x).astype(float) for x in range(7)] + [(dias[:, 1] == x).astype(float) for x in range(1, 13)] + [dias[:, 2].astype(float)]
    ast = [f(np.radians(mq.longitude(C, a)[:n])) for a in mq.ASTROS[1:] for f in (np.sin, np.cos)]

    def erro(F):
        X = np.stack(F, axis=1)
        mu, sd = X[tr].mean(axis=0), X[tr].std(axis=0) + 1e-9
        X = np.clip((X - mu) / sd, -6, 6)
        w = np.linalg.solve(X[tr].T @ X[tr] + np.eye(X.shape[1]) * 0.02 * tr.sum(), X[tr].T @ (v[tr] - v[tr].mean()))
        return (v[te] - v[tr].mean() - X[te] @ w) ** 2

    def ganho(a, b, trecho=25):                              # z do ganho médio de b sobre a, por trechos seguidos
        g = a - b
        g = g[:len(g) // trecho * trecho].reshape(-1, trecho).mean(axis=1)
        return round(float(g.mean() / (g.std(ddof=1) / len(g) ** 0.5 + 1e-12)), 2)
    f1 = [pr, pr ** 2, pr ** 4, ant["sequencia"], np.minimum(ant["sequencia"], 3)]
    f2 = f1 + [ant["volume_ant"], ant["popular_ant"]]
    f3 = f2 + [ant[k] for k in ESTADOS["micro, mini e periodo"]]
    f4 = f3 + cal
    fase = np.radians(mq.longitude(C, "lua") - mq.longitude(C, "sol"))[:n]
    es = {"acumulo": erro(f1), "+ massas": erro(f2), "+ periodos": erro(f3), "+ calendario": erro(f4),
          "+ calendario e fase da lua": erro(f4 + [f(m * fase) for m in (1, 2) for f in (np.sin, np.cos)]),
          "+ calendario e astros": erro(f4 + ast)}
    out = {k: round(float(1 - x.mean() / v[te].var()), 3) for k, x in es.items()}
    out["z_lua_sobre_calendario"] = ganho(es["+ calendario"], es["+ calendario e fase da lua"])
    out["z_astros_sobre_calendario"] = ganho(es["+ calendario"], es["+ calendario e astros"])
    return out


def calcular(e, log=print, controles=CONTROLES):
    t0 = time.time()
    mq = _imp("massas_quantico")
    md = Path(e.MEGA_DATA)
    leg, saida = md / "entradas/real/legado", md / "automatico/juncao_total.json"
    C = mq.contexto(md)
    chave = f"{VERSAO}:{C['ids'][-1]}:{C['datas'][-1]}:{int(np.isfinite(C['volume']).sum())}"
    if saida.is_file() and (leg / "juncao_total_proximo.json").is_file():
        ja = json.loads(saida.read_text(encoding="utf-8"))
        if ja.get("chave") == chave:
            return {"sem_mudanca": True, "confirmadas": ja["confirmadas"]}
    D, rank = dezenas(C, controles)
    P = pessoas(C)
    n, ids = C["n"], C["ids"]
    L = ["concurso;tecnica;n1;n2;n3;n4;n5;n6;acertos"]
    for i in range(INICIO, n):
        o = rank[i, :6].astype(int)
        L.append(f"{ids[i]};{SERIE};" + ";".join(str(x + 1) for x in sorted(o)) + f";{int(C['D'][i, o].sum())}")
    mq._texto(leg / "juncao_total_chutes.csv", "\n".join(L) + "\n")
    pools = {str(g): sorted(int(x) + 1 for x in rank[n, :g]) for g in (6, 12, 16, 20)}
    mq._texto(leg / "juncao_total_proximo.json", json.dumps({"concurso": ids[-1] + 1, "chutes": {SERIE: pools["6"]},
                                                             "pools": {SERIE: pools}}, indent=1))
    conf = [g for g, r in D.items() if r["confirmou"]]
    saida.parent.mkdir(parents=True, exist_ok=True)
    mq._texto(saida, json.dumps({"chave": chave, "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "ultimo_concurso": ids[-1],
                                 "dezenas": D, "confirmadas": conf, "dinheiro_apostado_r2": P,
                                 "leitura": "grupo de 20 dezenas, acaso = 2,0. Confirma só se vencer os controles embaralhados no "
                                            "total (p corrigido pelo número de camadas) e também nos 30% finais."},
                                ensure_ascii=False, indent=1))
    info = {"camadas": len(D), "confirmadas": conf, "completa_acertos_em_20": D["JUNCAO COMPLETA"]["tudo"]["acertos_em_20"],
            "completa_p": D["JUNCAO COMPLETA"]["tudo"]["p"], "segundos": round(time.time() - t0, 1)}
    log(f"junção total: {info}")
    return info
