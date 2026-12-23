"""Massas × quântico × acúmulo × períodos (MRC 0.1.22).

Hipótese do Douglas: a movimentação das massas (o povo que aposta e a massa das dezenas), induzida pelos astros e
puxada pelo prêmio ACUMULADO, direciona o resultado quântico mais provável, em períodos, miniperíodos e microperíodos.
Aqui a hipótese vira conta, sempre só com o que se sabe ANTES de cada sorteio, sempre com controle.

1. MASSA DE PESSOAS (financeiro da Caixa, concursos anteriores)
   volume       dinheiro apostado: rateio da quadra (ganhadores × prêmio) sobre a mediana dos 30 concursos anteriores
   popularidade prêmio da quadra baixo = muita gente nas mesmas dezenas; vira um MAPA DO POVO (peso de cada dezena,
                regressão recursiva só com o passado)
   pressão      valor acumulado do concurso anterior, em percentil dos 200 anteriores; e a sequência de acumulados
   movimento    volume em microperíodo (3), miniperíodo (12), período (60) e longo (240): diferença entre as escalas
2. CAMINHADA QUÂNTICA DIRIGIDA (ciclo de 60 dezenas, moeda e fase)
   semente  = de onde a massa parte: último sorteio, massa das dezenas, atraso, povo, antipovo (na janela do período)
   moeda    = o acúmulo gira a moeda (theta) e o movimento das massas inclina o sentido inicial
   fase     = o astro cria um potencial no círculo: cos(ângulo da dezena − longitude do astro)
   T        = nº de passos. A probabilidade final ordena as 60 dezenas.
   Com acúmulo 0 e sem astro sobra a caminhada de Hadamard comum: é a referência.
3. LEVA (tipo "catalogo_massas_quantico"): grade de todos os eixos, faixas do ranking e grupos, contra os concursos-alvo
   e contra TODOS os concursos, com controle (mesmo ranking contra o sorteio de 977 concursos adiante), conta de rankings
   distintos, melhores rankings escolhidos nos 70% antigos e conferidos nos 30% finais.
4. CRUZAMENTOS (hipoteses): cada hipótese tem teste, controle, correção por múltiplos testes (FDR) e reserva.
Nada disto é previsão garantida: cobertura retroativa cresce com a quantidade de rankings; o que vale é real × controle.
"""
import contextlib
import csv
import hashlib
import json
import math
import os
import shutil
import sqlite3
import time
from datetime import date
from itertools import product
from pathlib import Path

import numpy as np

TIPO = "catalogo_massas_quantico"
WARMUP = 300
CONTROLE = 977
FRACAO = 0.7
ASTROS = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")
ASTROS_EXTRA = ("nod_n", "nod_s", "lil", "asc", "dsc", "mc", "fc", "ver")
FONTES = ("sorteio", "massa", "atraso", "povo", "antipovo")
ESCALAS = {"micro": 3, "mini": 12, "periodo": 60, "longo": 240}
EIXOS = ("fonte", "janela", "astro", "forca", "acumulo", "passos")
LIMITES = {"janela": (1, 1000), "forca": (0, 100), "acumulo": (0, 20), "passos": (1, 200)}
SEMENTES_ALVO = 50
# séries fixas que entram no placar, no ensemble e na previsão congelada (fonte, janela, astro, forca, acumulo, passos)
SERIES = {"MQ_ACUMULO": ("massa", 60, "nenhum", 0, 8, 12), "MQ_ASTROS": ("massa", 60, "todos", 5, 0, 12),
          "MQ_POVO": ("povo", 60, "nenhum", 0, 8, 12), "MQ_ANTIPOVO": ("antipovo", 60, "nenhum", 0, 8, 12),
          "MQ_MICRO": ("massa", 3, "lua", 5, 8, 5), "MQ_MINI": ("massa", 12, "lua", 5, 8, 12),
          "MQ_PERIODO": ("massa", 240, "sol", 5, 8, 30), "MQ_TOTAL": ("antipovo", 12, "todos", 5, 8, 12)}


def _imp(nome):
    try:
        return __import__(f"{__package__}.{nome}", fromlist=[nome]) if __package__ else __import__(nome)
    except ImportError:
        return __import__(nome)


# ------------------------------------------------------------------ dados
def _csv(p):
    p = Path(p)
    return list(csv.DictReader(p.read_text(encoding="utf-8-sig").splitlines(), delimiter=";")) if p.is_file() else []


def _f(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else np.nan
    except (TypeError, ValueError):
        return np.nan


def _mediana_ant(x, w, minimo=8):
    """Mediana dos w valores ANTERIORES a cada posição."""
    out = np.full(len(x), np.nan)
    for i in range(len(x)):
        j = x[max(0, i - w):i]
        j = j[np.isfinite(j)]
        if len(j) >= minimo:
            out[i] = np.median(j)
    return out


def _media_ate(x, w):
    """Média dos últimos w valores conhecidos, INCLUINDO a posição (sem dado = nan)."""
    ok = np.isfinite(x)
    s, c = np.r_[0, np.cumsum(np.where(ok, x, 0))], np.r_[0, np.cumsum(ok)]
    i = np.arange(1, len(x) + 1)
    a = np.maximum(i - w, 0)
    n = c[i] - c[a]
    return np.where(n > 0, (s[i] - s[a]) / np.maximum(n, 1), np.nan)


def _atrasar(x):
    """Valor do concurso anterior, com uma posição a mais no fim (o próximo concurso)."""
    return np.r_[np.nan, x]


def mapa_do_povo(D, popular):
    """Regressão recursiva (ridge) da popularidade nas dezenas sorteadas; a linha i só usa concursos anteriores."""
    n = len(D)
    A, b = np.eye(60) * 40.0, np.zeros(60)
    povo = np.zeros((n + 1, 60))
    vistos = 0
    w = np.zeros(60)
    for i in range(n):
        povo[i] = w
        if np.isfinite(popular[i]):
            x = D[i] - 0.1
            A += np.outer(x, x)
            b += x * popular[i]
            vistos += 1
            if vistos >= 100 and vistos % 10 == 0:
                w = np.linalg.solve(A, b)
    povo[n] = w
    return povo


def contexto(mega_data, ate=None):
    """Tudo por concurso; as matrizes têm n+1 linhas: a última é o PRÓXIMO concurso. Só passado em cada linha."""
    md = Path(mega_data)
    leg = md / "entradas/real/legado"
    rows = _csv(md / "entradas/real/sorteios.csv")
    if ate:
        rows = [r for r in rows if int(r["concurso"]) <= int(ate)]
    ids = [int(r["concurso"]) for r in rows]
    n = len(ids)
    D = np.zeros((n, 60), np.int8)
    for i, r in enumerate(rows):
        D[i, [int(r[f"d{j}"]) - 1 for j in range(1, 7)]] = 1
    fin = {int(r["concurso"]): r for r in _csv(leg / "financeiro_completo.csv")}

    def col(c):
        return np.array([_f(fin.get(k, {}).get(c)) for k in ids], float)
    g4, p4, g6 = col("ganhadores_4"), col("premio_4"), col("ganhadores_6")
    rateio = g4 * p4                                         # proporcional ao dinheiro apostado
    lv = np.where(rateio > 0, np.log(np.where(rateio > 0, rateio, 1)), np.nan)
    volume = np.clip(lv - _mediana_ant(lv, 30), -3, 3)
    lp = np.where(p4 > 0, -np.log(np.where(p4 > 0, p4, 1)), np.nan)
    popular = np.clip(lp - _mediana_ant(lp, 100, 20), -2, 2)
    acum = col("valor_acumulado")
    acumulou = col("acumulou")
    acumulou = np.where(np.isfinite(acumulou), acumulou, np.where(np.isfinite(g6), (g6 == 0).astype(float), np.nan))
    seq = np.zeros(n)
    for i in range(n):
        seq[i] = (seq[i - 1] if i else 0) + 1 if acumulou[i] == 1 else 0
    pressao = np.full(n, np.nan)
    for i in range(n):
        j = acum[max(0, i - 200):i + 1]
        j = j[np.isfinite(j)]
        if np.isfinite(acum[i]) and len(j) >= 20:
            pressao[i] = ((j < acum[i]).sum() + 0.5 * (j == acum[i]).sum()) / len(j)
    povo = mapa_do_povo(D, popular)
    esc = {k: _media_ate(volume, v) for k, v in ESCALAS.items()}
    datas = _datas(md, ids)
    idade = np.zeros((n + 1, 60), np.int32)
    for i in range(1, n + 1):
        idade[i] = np.where(D[i - 1] == 1, 0, idade[i - 1] + 1)
    mov = {"mov_micro": esc["micro"] - esc["mini"], "mov_mini": esc["mini"] - esc["periodo"],
           "mov_periodo": esc["periodo"] - esc["longo"]}
    C = {"ids": ids, "n": n, "D": D, "datas": datas, "idade": idade, "povo": povo,
         "S": np.vstack([np.zeros((1, 60), np.int32), np.cumsum(D, axis=0, dtype=np.int32)]),
         "pressao": _atrasar(pressao), "sequencia": _atrasar(seq), "volume_ant": _atrasar(volume),
         "popular_ant": _atrasar(popular), "volume": volume, "popular": popular, "acumulou": acumulou, "ganhadores_6": g6,
         "log_acum": _atrasar(np.log1p(np.where(np.isfinite(acum), acum, np.nan))), "lon": {},
         **{k: _atrasar(v) for k, v in mov.items()}}
    C["movimento"] = np.tanh(2 * np.nan_to_num(C["mov_mini"]))
    return C


def _datas(md, ids):
    """Datas conhecidas; a que faltar é estimada pelo calendário de sorteios (terça, quinta e sábado)."""
    am = _imp("astro_mapas")
    d = {}
    leg = md / "entradas/real/legado"
    for arq in ("datas_concursos.csv", "financeiro_completo.csv"):
        for r in _csv(leg / arq):
            with contextlib.suppress(ValueError, TypeError, KeyError):
                d.setdefault(int(r["concurso"]), date.fromisoformat(r["data"]))
    k_of, d_of = _imp("atualizar_resultados").proximo_oficial(md)
    if k_of:
        d.setdefault(k_of, date.fromisoformat(d_of))
    out = []
    for k in ids + [ids[-1] + 1]:
        v = d.get(k)
        if v is None and out and out[-1]:
            v = am._proxima_data(out[-1])
        out.append(v)
    return out


def longitude(C, astro):
    if astro not in C["lon"]:
        C["lon"][astro] = np.nan_to_num(_imp("formulas_livres").lon_datas(astro, C["datas"]))
    return C["lon"][astro]


def potencial(C, astro):
    """cos(ângulo da dezena − longitude do astro), n+1 × 60. "todos" = soma dos dez, normalizada."""
    ang = (np.arange(60) + 0.5) * 6.0
    if astro == "nenhum":
        return None
    nomes = ASTROS if astro == "todos" else (astro,)
    V = sum(np.cos(np.radians(ang[None, :] - longitude(C, a)[:, None])) for a in nomes)
    return (V / math.sqrt(len(nomes))).astype(np.float32)


def semente(C, fonte, janela):
    n = C["n"]
    i = np.arange(n + 1)
    a = np.maximum(i - janela, 0)
    freq = (C["S"][i] - C["S"][a]).astype(float)
    if fonte == "sorteio":                      # sorteios da janela com peso caindo pela idade
        m = np.zeros((n + 1, 60))
        q = 1 - 1 / max(1.0, janela)
        for t in range(1, n + 1):
            m[t] = m[t - 1] * q + C["D"][t - 1]
    elif fonte == "massa":
        m = freq
    elif fonte == "atraso":
        m = np.minimum(C["idade"], janela).astype(float)
    else:
        s = 1.0 if fonte == "povo" else -1.0
        z = C["povo"] / np.maximum(C["povo"].std(axis=1, keepdims=True), 1e-9)
        m = np.exp(s * np.clip(z, -3, 3)) * (freq + 0.1 * janela)
    m = m + 1e-3
    return m / m.sum(axis=1, keepdims=True)


def caminhada(C, fonte, janela, astro, forca, acumulo, passos, cache=None):
    """Probabilidade final das 60 dezenas em cada concurso, para cada T de `passos` (lista)."""
    cache = {} if cache is None else cache
    ks, kv = ("s", fonte, janela), ("v", astro)
    if ks not in cache:
        cache[ks] = np.sqrt(semente(C, fonte, janela)).astype(np.complex64)
    if kv not in cache:
        cache[kv] = potencial(C, astro)
    amp, V = cache[ks], cache[kv]
    k = acumulo / 10.0
    p = np.where(np.isfinite(C["pressao"]), C["pressao"], 0.5)
    th = (np.pi / 4 * (1 + k * (2 * p - 1) * 0.9)).astype(np.float32)
    ini = (np.pi / 4 * (1 + 0.8 * k * C["movimento"])).astype(np.float32)
    c, s = np.cos(th)[:, None], np.sin(th)[:, None]
    u, v = amp * np.cos(ini)[:, None], 1j * amp * np.sin(ini)[:, None]
    fase = None if V is None or not forca else np.exp(1j * (forca / 10.0) * V).astype(np.complex64)
    out, alvo = {}, set(passos)
    for t in range(1, max(passos) + 1):
        a, b = c * u + s * v, s * u - c * v
        if fase is not None:
            a, b = a * fase, b * fase
        u, v = np.roll(a, 1, axis=1), np.roll(b, -1, axis=1)
        if t in alvo:
            out[t] = (u.real ** 2 + u.imag ** 2 + v.real ** 2 + v.imag ** 2)
    return out


def ordem(prob):
    """Ranking das dezenas (0..59), arredondado para que ruído numérico não invente ordem; empate = menor dezena."""
    return np.argsort(-np.round(prob, 7), axis=1, kind="stable").astype(np.int8)


# ------------------------------------------------------------------ leva
def _lista(doc, k):
    v = (doc.get("eixos") or {}).get(k)
    if not isinstance(v, list) or not v or len(set(map(str, v))) != len(v):
        raise ValueError(f"eixo {k}: lista não vazia e sem repetição")
    if k == "fonte":
        ok = all(x in FONTES for x in v)
    elif k == "astro":
        ok = all(x in ("nenhum", "todos") + ASTROS + ASTROS_EXTRA for x in v)
    else:
        lo, hi = LIMITES[k]
        ok = all(type(x) is int and lo <= x <= hi for x in v)
    if not ok:
        raise ValueError(f"eixo {k}: valor que o motor não calcula")
    return v


def execucoes(doc):
    """Caminhadas distintas: sem astro (ou força 0) a fase não existe, então conta uma vez só."""
    ax = {k: _lista(doc, k) for k in EIXOS}
    out, vistos = [], set()
    for f, j, a, w, ac in product(*(ax[k] for k in EIXOS[:-1])):
        if a == "nenhum" or w == 0:
            a, w = "nenhum", 0
        r = (f, j, a, w, ac)
        if r not in vistos:
            vistos.add(r)
            out.append(r)
    return out, ax["passos"]


def total_de(doc):
    ex, T = execucoes(doc)
    return len(ex) * len(T) * len(doc["faixa_ranking"]) * len(doc["grupo"])


def validar(doc):
    if not isinstance(doc, dict) or doc.get("tipo") != TIPO:
        raise ValueError("manifesto de massas × quântico inválido")
    gr, fx = doc.get("grupo"), doc.get("faixa_ranking")
    for nome, v, lo, hi in (("grupo", gr, 6, 60), ("faixa_ranking", fx, 0, 54)):
        if not isinstance(v, list) or not v or len(set(v)) != len(v) or any(type(x) is not int or not lo <= x <= hi for x in v):
            raise ValueError(f"{nome}: inteiros entre {lo} e {hi}, sem repetição")
    if max(gr) + max(fx) > 60:
        raise ValueError("faixa + grupo não pode passar de 60")
    if any(type(x) is not int for x in doc.get("alvo", [])):
        raise ValueError("alvo: lista de concursos")
    if type(doc.get("inicio")) is not int or doc["inicio"] < 1:
        raise ValueError("inicio inválido")
    if type(doc.get("ultimo_concurso")) is not int:
        raise ValueError("ultimo_concurso: até qual concurso a leva avalia")
    t = total_de(doc)
    if doc.get("total") != t:
        raise ValueError(f"total declarado {doc.get('total')} difere do produto dos eixos ({t})")
    return doc


def completar(e, doc):
    """Preenche o que o arquivo não trouxe: grupo, faixa, alvo (concursos abertos), leva, inicio, total."""
    d = dict(doc)
    d.setdefault("versao", 1)
    d.setdefault("grupo", [12, 16, 20])
    d.setdefault("faixa_ranking", [f for f in range(0, 41, 5) if f + max(d["grupo"]) <= 60])
    jobs = e.jobs("mega")
    d.setdefault("leva", max([5] + [int(float(s.get("leva") or 0)) for s in jobs]) + 1)
    d.setdefault("inicio", 3_000_000_001)
    rows = _csv(Path(e.MEGA_DATA) / "entradas/real/sorteios.csv")
    d.setdefault("ultimo_concurso", int(rows[-1]["concurso"]))
    if "alvo" not in d:
        with contextlib.suppress(OSError):
            d["alvo"] = abertos(e)
    d["total"] = total_de(d)
    return d


def abertos(e):
    rows = _imp("base_concursos").carregar(e)
    return [int(r["concurso"]) for r in rows if 301 <= int(r["concurso"]) <= 3096 and r.get("pos_fechado_qualquer") != "1"]


def submit(e, project, doc):
    if project != "mega":
        raise ValueError("a leva de massas × quântico usa a base Mega; selecione o projeto mega")
    sha = hashlib.sha256(e.canonical(doc).encode()).hexdigest()
    for s in e.jobs("mega"):                     # mesmo arquivo = mesmo trabalho
        with contextlib.suppress(Exception):
            if json.loads(s.get("manifesto") or "{}").get("origem_sha256") == sha:
                return s["id"]
    d = validar({**completar(e, doc), "origem_sha256": sha})
    return _imp("catalogos_mrc").init_job(e, project, d, d["total"], "cobertura",
                                          {"leva": d["leva"], "manifesto": json.dumps(d)})


def eh(doc):
    return isinstance(doc, dict) and doc.get("tipo") == TIPO


def receita(doc, rid):
    ex, T = execucoes(doc)
    k = rid - doc["inicio"]
    if not 0 <= k < doc["total"]:
        raise ValueError("id fora do catálogo")
    k, gi = divmod(k, len(doc["grupo"]))
    k, fi = divmod(k, len(doc["faixa_ranking"]))
    xi, ti = divmod(k, len(T))
    return {"operacao": "massas_quantico_v1", **dict(zip(EIXOS, ex[xi] + (T[ti],))),
            "inicio_ranking": doc["faixa_ranking"][fi], "grupo": doc["grupo"][gi]}


_G = {}


def _iniciar(mega_data, root, ate, passos, faixas, grupos):
    os.environ["MRC_PROGRAM_ROOT"], os.environ["MRC_MEGA_DATA"] = root, mega_data
    C = contexto(mega_data, ate)
    teste = C["D"][WARMUP:]
    _G.update(C=C, passos=passos, faixas=faixas, grupos=grupos, teste=teste, cache={},
              controle=np.roll(teste, CONTROLE, axis=0))


def _executar(args):
    xi, ex = args
    g = _G
    if len(g["cache"]) > 60:
        g["cache"].clear()
    probs = caminhada(g["C"], *ex, g["passos"], cache=g["cache"])
    n = len(g["teste"])
    zero = np.zeros((n, 1), np.int8)
    res = []
    for T in g["passos"]:
        o = ordem(probs[T][WARMUP:-1])
        h = np.hstack((zero, np.cumsum(np.take_along_axis(g["teste"], o.astype(np.intp), 1), axis=1, dtype=np.int8)))
        hc = np.hstack((zero, np.cumsum(np.take_along_axis(g["controle"], o.astype(np.intp), 1), axis=1, dtype=np.int8)))
        ini = np.array([f for f in g["faixas"] for _ in g["grupos"]])
        fim = np.array([f + gr for f in g["faixas"] for gr in g["grupos"]])
        fecha = (h[:, fim] - h[:, ini]) == 6
        fechac = (hc[:, fim] - hc[:, ini]) == 6
        res.append((hashlib.blake2b(o.tobytes(), digest_size=8).digest(), fecha.T, fechac.T, h[:, 20].copy(), hc[:, 20].copy()))
    return xi, res


def _tabelas(db):
    for sql in ("cobertura(concurso INTEGER, grupo INTEGER, receitas INTEGER, controle INTEGER, PRIMARY KEY(concurso,grupo))",
                "fechos_alvo(id INTEGER PRIMARY KEY, grupo INTEGER, concursos TEXT)",
                "resumo_param(eixo TEXT, valor TEXT, grupo INTEGER, n INTEGER, fech INTEGER, fech_controle INTEGER, "
                "fech_alvo INTEGER, PRIMARY KEY(eixo,valor,grupo))",
                "rankings(id INTEGER PRIMARY KEY, hash BLOB, desc20 INTEGER, desc20_c INTEGER, res20 INTEGER, res20_c INTEGER)",
                "somas(eixo TEXT, valor TEXT, n INTEGER, real BLOB, controle BLOB, PRIMARY KEY(eixo,valor))"):
        db.execute("CREATE TABLE IF NOT EXISTS " + sql)


def process(e, job, doc):
    """Mesmo contrato da leva de cobertura: trava, checkpoint, pausa, memória, retomada."""
    import multiprocessing as mp
    cm = _imp("cobertura_mega")
    folder = e.job_path(job)
    with e.worker_lock(folder) as own:
        if not own:
            return
        with contextlib.closing(e.connect(folder / "job.sqlite")) as db:
            if e.meta(db)["state"] == "concluido":
                return
            try:
                validar(doc)
                ex, T = execucoes(doc)
                faixas, grupos = doc["faixa_ranking"], doc["grupo"]
                FG = [(f, g) for f in faixas for g in grupos]
                por_exec = len(T) * len(FG)
                with db:
                    _tabelas(db)
                    e.put(db, state="executando", fase="preparando", backend="CPU (processos)", pid=os.getpid(),
                          updated=time.time(), error="")
                x0 = int(e.meta(db)["finished"]) // por_exec
                _iniciar(str(e.MEGA_DATA), str(e.ROOT), doc["ultimo_concurso"], T, faixas, grupos)
                ids = np.array(_G["C"]["ids"][WARMUP:])
                n = len(ids)
                corte = int(n * FRACAO)
                alvo = set(doc.get("alvo") or [])
                am = np.isin(ids, list(alvo))
                gi = {g: i for i, g in enumerate(grupos)}
                pos = {int(k): i for i, k in enumerate(ids)}
                cont, ctrl = np.zeros((len(grupos), n), np.int64), np.zeros((len(grupos), n), np.int64)
                for k, g, r, c in db.execute("SELECT concurso,grupo,receitas,controle FROM cobertura"):
                    cont[gi[g], pos[k]], ctrl[gi[g], pos[k]] = r, c
                stats = {(a, v, g): list(r) for a, v, g, *r in db.execute("SELECT * FROM resumo_param")}
                somas = {(a, v): [m, np.frombuffer(r, np.int64).copy(), np.frombuffer(c, np.int64).copy()]
                         for a, v, m, r, c in db.execute("SELECT * FROM somas")}
                por_alvo = {}
                for (cs,) in db.execute("SELECT concursos FROM fechos_alvo"):
                    for k in json.loads(cs):
                        por_alvo[k] = por_alvo.get(k, 0) + 1
                maximo = int(doc.get("max_receitas_por_concurso", SEMENTES_ALVO))
                novos, ranks = [], []

                def gravar(feitos, estado, fase):
                    db.executemany("INSERT OR REPLACE INTO cobertura VALUES (?,?,?,?)",
                                   [(int(ids[j]), g, int(cont[i, j]), int(ctrl[i, j])) for i, g in enumerate(grupos)
                                    for j in np.flatnonzero(cont[i] | ctrl[i])])
                    db.executemany("INSERT OR REPLACE INTO resumo_param VALUES (?,?,?,?,?,?,?)", [(*k, *v) for k, v in stats.items()])
                    db.executemany("INSERT OR REPLACE INTO somas VALUES (?,?,?,?,?)",
                                   [(*k, v[0], v[1].tobytes(), v[2].tobytes()) for k, v in somas.items()])
                    db.executemany("INSERT OR IGNORE INTO fechos_alvo VALUES (?,?,?)", novos)
                    db.executemany("INSERT OR REPLACE INTO rankings VALUES (?,?,?,?,?,?)", ranks)
                    e.put(db, finished=feitos * por_exec, state=estado, fase=fase, updated=time.time())
                    db.commit()
                    novos.clear()
                    ranks.clear()

                nproc = max(1, min(cm.processos_seguros(int(doc.get("processos", 99))), len(ex) - x0 or 1))
                feitos, ultimo = x0, time.monotonic()
                with db:
                    e.put(db, fase=f"calculando com {nproc} processo(s)", processos=nproc)
                with mp.get_context("spawn").Pool(nproc, initializer=_iniciar, initargs=(
                        str(e.MEGA_DATA), str(e.ROOT), doc["ultimo_concurso"], T, faixas, grupos)) as pool:
                    for xi, res in pool.imap(_executar, ((i, ex[i]) for i in range(x0, len(ex))), chunksize=1):
                        for ti, (h, fecha, fechac, a20, c20) in enumerate(res):
                            chave = list(zip(EIXOS, ex[xi] + (T[ti],)))
                            rk = xi * len(T) + ti
                            ranks.append((rk, h, int(a20[:corte].sum()), int(c20[:corte].sum()), int(a20[corte:].sum()),
                                          int(c20[corte:].sum())))
                            for a, v in chave + [("todos", "todos")]:
                                s = somas.setdefault((a, str(v)), [0, np.zeros(n, np.int64), np.zeros(n, np.int64)])
                                s[0] += 1
                                s[1] += a20
                                s[2] += c20
                            for q, (f, g) in enumerate(FG):
                                cont[gi[g]] += fecha[q]
                                ctrl[gi[g]] += fechac[q]
                                fa = np.flatnonzero(fecha[q] & am)
                                fe, fc = int(fecha[q].sum()), int(fechac[q].sum())
                                for a, v in chave + [("inicio_ranking", f)]:
                                    st = stats.setdefault((a, str(v), g), [0, 0, 0, 0])
                                    st[0] += 1
                                    st[1] += fe
                                    st[2] += fc
                                    st[3] += len(fa)
                                if len(fa):
                                    ks = [int(ids[j]) for j in fa]
                                    if any(por_alvo.get(k, 0) < maximo for k in ks):
                                        for k in ks:
                                            por_alvo[k] = por_alvo.get(k, 0) + 1
                                        novos.append((doc["inicio"] + rk * len(FG) + q, g, json.dumps(ks)))
                        feitos = xi + 1
                        cobertos = sum(1 for k in alvo if por_alvo.get(k))
                        fase = f"caminhada {feitos}/{len(ex)} · alvos cobertos {cobertos}/{len(alvo)}"
                        fim = feitos == len(ex) or bool(doc.get("parar_quando_cobrir") and alvo and cobertos == len(alvo))
                        livre = cm.ram_livre_gb()
                        baixa = livre is not None and livre < cm.RAM_MINIMA_GB
                        if fim:
                            gravar(feitos, "executando", "cruzando estados, períodos e hipóteses")
                            break
                        if baixa or time.monotonic() - ultimo >= 2:
                            if shutil.disk_usage(folder).free < max(e.RESERVE_BYTES, 512 * 1024 ** 2):
                                raise ValueError("Espaço insuficiente; checkpoint preservado")
                            pausa = e.meta(db).get("pause") == "1"
                            gravar(feitos, "pausado" if pausa or baixa else "executando", "pausado: memória livre baixa; retoma "
                                   "sozinho" if baixa else "pausado" if pausa else fase)
                            ultimo = time.monotonic()
                            if pausa or baixa:
                                pool.terminate()
                                return
                an = analisar(e, job, doc, _G["C"])
                (folder / "massas_quantico.json").write_text(json.dumps(an, ensure_ascii=False, indent=1), encoding="utf-8")
                with db:
                    e.put(db, state="concluido", fase="concluído", updated=time.time())
            except Exception as exc:
                db.rollback()
                with db:
                    e.put(db, state="erro", error=str(exc)[:500], updated=time.time())
                raise


# ------------------------------------------------------------------ estados e testes
def estados(C):
    """Estado de cada concurso ANTES do sorteio (posições 0..n; -1 = sem dado)."""
    def quintil(x):
        r = np.full(len(x), -1)
        base = x[WARMUP:WARMUP + int((C["n"] - WARMUP) * FRACAO)]
        base = base[np.isfinite(base)]
        if len(base) < 100:
            return r
        ok = np.isfinite(x)
        r[ok] = np.searchsorted(np.unique(np.quantile(base, [.2, .4, .6, .8])), x[ok], side="right")
        return r

    def sinal(x):
        return np.where(np.isfinite(x), (x > 0).astype(int), -1)
    sm = [sinal(C[k]) for k in ("mov_micro", "mov_mini", "mov_periodo")]
    E = {"pressao_acumulo": quintil(C["pressao"]),
         "acumulados_seguidos": np.where(np.isfinite(C["sequencia"]), np.minimum(np.nan_to_num(C["sequencia"]), 8), -1).astype(int),
         "volume_anterior": quintil(C["volume_ant"]), "povo_anterior": quintil(C["popular_ant"]),
         "microperiodo_massas": sm[0], "miniperiodo_massas": sm[1], "periodo_massas": sm[2],
         "alinhamento_dos_periodos": np.where(np.min(sm, axis=0) < 0, -1, sum(np.maximum(s, 0) for s in sm)),
         "dia_da_semana": np.array([-1 if d is None else d.weekday() for d in C["datas"]])}
    for a in ASTROS[:7]:
        E["setor_" + a] = (longitude(C, a) // 30).astype(int) % 12
    E["fase_da_lua"] = (((longitude(C, "lua") - longitude(C, "sol")) % 360) // 45).astype(int)
    alto = np.where(E["pressao_acumulo"] < 0, -1, (E["pressao_acumulo"] >= 3).astype(int))
    for nome in ("microperiodo_massas", "miniperiodo_massas", "periodo_massas", "fase_da_lua", "setor_sol", "setor_lua"):
        b = E[nome]
        E["acumulo_alto_x_" + nome] = np.where((alto < 0) | (b < 0), -1, b * 2 + alto)
    return E


def _bh(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    q = np.empty(len(p))
    m = 1.0
    for r in range(len(p), 0, -1):
        m = min(m, p[o[r - 1]] * len(p) / r)
        q[o[r - 1]] = m
    return q


def _p2(z):
    return math.erfc(abs(z) / math.sqrt(2))


def _z_grupo(x, dentro, ok):
    a, b = x[ok & dentro], x[ok & ~dentro]
    if len(a) < 10 or len(b) < 10:
        return None
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / se) if se else 0.0


def _folga(x, dentro, ok, deslocamentos=60):
    """Quanto o z varia só por deslocar a série no tempo (≥ 1). Séries com épocas inflam o z; isto desconta."""
    n = len(x)
    zs = [_z_grupo(np.roll(x, d), dentro, np.roll(np.isfinite(x), d) & ok) for d in np.linspace(20, n - 20, deslocamentos).astype(int)]
    zs = np.array([z for z in zs if z is not None])
    return max(1.0, float(np.sqrt((zs ** 2).mean()))) if len(zs) else 1.0


def cruzar_estados(E, series, corte, minimo=40, epocas=False):
    """Média da série em cada valor de cada estado × resto, nos 70% antigos; o que passa no FDR é conferido na reserva.
    epocas=True: desconta a dependência no tempo (deslocamento circular) — necessário para apostas e planetas lentos."""
    testes = []
    for (nome_s, x), (nome_e, est) in product(series.items(), E.items()):
        est = est[WARMUP:WARMUP + len(x)]
        ok = np.isfinite(x) & (est >= 0)
        for v in np.unique(est[ok]):
            r = []
            for a, b in ((0, corte), (corte, len(x))):
                s, o = ok[a:b], est[a:b] == v
                dentro, fora = x[a:b][s & o], x[a:b][s & ~o]
                if len(dentro) < 10 or len(fora) < 10:
                    r.append((len(dentro), None, 0.0))
                    continue
                se = math.sqrt(dentro.var(ddof=1) / len(dentro) + fora.var(ddof=1) / len(fora))
                r.append((len(dentro), float(dentro.mean() - fora.mean()), float((dentro.mean() - fora.mean()) / se) if se else 0.0))
            if r[0][0] >= minimo and r[0][1] is not None:
                if epocas:
                    for q, (a, b) in enumerate(((0, corte), (corte, len(x)))):
                        if r[q][1] is not None:
                            fg = _folga(x[a:b], est[a:b] == v, est[a:b] >= 0)
                            r[q] = (r[q][0], r[q][1], r[q][2] / fg)
                testes.append({"serie": nome_s, "estado": nome_e, "valor": int(v), "n": r[0][0], "diferenca": round(r[0][1], 5),
                               "z": round(r[0][2], 3), "p": _p2(r[0][2]), "n_reserva": r[1][0],
                               "diferenca_reserva": None if r[1][1] is None else round(r[1][1], 5), "z_reserva": round(r[1][2], 3)})
    for t, q in zip(testes, _bh([t["p"] for t in testes])):
        t["q"] = float(q)
        t["passou"] = bool(q < 0.05)
        t["confirmou_na_reserva"] = bool(q < 0.05 and t["z"] * t["z_reserva"] > 0 and abs(t["z_reserva"]) > 1.645)
    return sorted(testes, key=lambda t: t["p"])


def _resumo_testes(ts, quantos=15):
    return {"testes": len(ts), "passaram_fdr": sum(t["passou"] for t in ts),
            "confirmados_na_reserva": sum(t["confirmou_na_reserva"] for t in ts), "melhores": ts[:quantos]}


def _corr(x, y, corte):
    out = {}
    for nome, a, b in (("descoberta", 0, corte), ("reserva", corte, len(x))):
        ok = np.isfinite(x[a:b]) & np.isfinite(y[a:b])
        n = int(ok.sum())
        if n < 30 or np.std(x[a:b][ok]) == 0 or np.std(y[a:b][ok]) == 0:
            out[nome] = {"n": n}
            continue
        r = float(np.corrcoef(x[a:b][ok], y[a:b][ok])[0, 1])
        out[nome] = {"n": n, "r": round(r, 4), "z": round(math.atanh(max(-.999, min(.999, r))) * math.sqrt(n - 3), 2)}
    return out


def _veredito(c):
    d, r = c["descoberta"].get("z", 0), c["reserva"].get("z", 0)
    if abs(d) > 3 and abs(r) > 1.96 and d * r > 0:
        return "confirmada"
    return "não confirmada na reserva" if abs(d) > 3 else "sem sinal"


def hipoteses(e, log=print):
    """As hipóteses fixas, refeitas quando entra concurso novo. Grava automatico/massas_quantico.json."""
    t0 = time.time()
    C = contexto(e.MEGA_DATA)
    n = C["n"]
    fim = slice(WARMUP, n)
    N = n - WARMUP
    corte = int(N * FRACAO)
    E = estados(C)
    D = C["D"].astype(float)
    num = np.arange(1, 61)
    povo = C["povo"][:n]
    zp = (povo - povo.mean(axis=1, keepdims=True)) / np.maximum(povo.std(axis=1, keepdims=True), 1e-9)
    pop_sorteadas = (D * zp).sum(axis=1) / 6
    pop_sorteadas[~(np.abs(povo).sum(axis=1) > 0)] = np.nan
    vol, pop = C["volume"], C["popular"]
    H = {}

    def corr(chave, texto, x, y):
        c = _corr(np.asarray(x, float)[fim], np.asarray(y, float)[fim], corte)
        H[chave] = {"hipotese": texto, **c, "veredito": _veredito(c)}
    corr("H1_acumulo_move_as_massas", "Prêmio acumulado maior leva mais gente a apostar", C["pressao"][:n], vol)
    corr("H2_sequencia_move_as_massas", "Mais concursos acumulados seguidos levam mais gente a apostar", C["sequencia"][:n], vol)
    corr("H3_mais_massa_menos_acumulo", "Mais gente apostando faz o prêmio acumular menos", vol, C["acumulou"])
    corr("H4_mapa_do_povo", "O mapa do povo (só passado) prevê se o sorteio seguinte terá dezenas populares", pop_sorteadas, pop)
    dt = np.where(np.arange(60) < 31, 1.0, 0.0)
    corr("H5_povo_joga_datas", "Dezenas de 1 a 31 (datas) saem para mais apostadores", D @ dt, pop)
    soma, centro = D @ num, np.abs(D @ num - 183)
    corr("H6_acumulo_direciona_soma", "O acúmulo desloca a soma das dezenas sorteadas", C["pressao"][:n], soma)
    corr("H7_acumulo_direciona_extremos", "O acúmulo empurra o resultado para longe do centro", C["pressao"][:n], centro)
    corr("H8_acumulo_foge_do_povo", "Com acúmulo alto o resultado foge das dezenas do povo", C["pressao"][:n], pop_sorteadas)
    corr("H9_massas_direcionam_soma", "Mais gente apostando desloca a soma do MESMO sorteio", vol, soma)
    # o que os astros e os períodos fazem com as massas, já descontado o que acúmulo, sequência e dia explicam
    X = np.column_stack([np.ones(n), np.nan_to_num(C["pressao"][:n], nan=.5), np.nan_to_num(C["sequencia"][:n]),
                         np.nan_to_num(C["sequencia"][:n]) ** 2] + [E["dia_da_semana"][:n] == d for d in range(6)]
                        + [[d is not None and d.month == 12 and d.day >= 29 for d in C["datas"][:n]]]).astype(float)
    ok = np.isfinite(vol) & (np.arange(n) >= WARMUP) & (np.arange(n) < WARMUP + corte)
    beta = np.linalg.solve(X[ok].T @ X[ok] + np.eye(X.shape[1]), X[ok].T @ vol[ok])
    resid = np.where(np.isfinite(vol), vol - X @ beta, np.nan)
    ceu = {k: v for k, v in E.items() if k.startswith("setor_") or k in ("fase_da_lua", "microperiodo_massas",
                                                                             "miniperiodo_massas", "periodo_massas")}
    t = cruzar_estados(ceu, {"volume_sem_acumulo": resid[fim], "povo_nas_dezenas": pop[fim]}, corte, epocas=True)
    ast = [x for x in t if x["estado"].startswith(("setor_", "fase_"))]
    per = [x for x in t if not x["estado"].startswith(("setor_", "fase_"))]
    H["H10_astros_induzem_as_massas"] = {"hipotese": "Signo dos astros e fase da Lua mudam quanto e no que o povo aposta, "
                                         "descontado acúmulo e dia", **_resumo_testes(ast)}
    H["H11_periodos_movem_as_massas"] = {"hipotese": "Micro, mini e período de alta continuam no concurso seguinte", **_resumo_testes(per)}
    sr = {"soma": soma[fim], "distancia_do_centro": centro[fim].astype(float), "povo_nas_sorteadas": pop_sorteadas[fim],
          "pares": (D @ (num % 2 == 0))[fim], "baixas_1_30": (D @ (num <= 30))[fim]}
    H["H12_estado_direciona_resultado"] = {"hipotese": "Acúmulo, massas, períodos e astros (sozinhos e cruzados) direcionam o resultado",
                                           **_resumo_testes(cruzar_estados(E, sr, corte))}
    # quanto rende fugir do povo: prêmio da quadra (relativo à época) quando saem dezenas pouco jogadas × muito jogadas
    y, z = np.exp(-pop[fim][corte:]), pop_sorteadas[fim][corte:]
    ok = np.isfinite(y) & np.isfinite(z)
    if ok.sum() > 100:
        q1, q4 = np.quantile(z[ok], [.2, .8])
        a, b = float(np.median(y[ok & (z <= q1)])), float(np.median(y[ok & (z >= q4)]))
        H["H15_fugir_do_povo_rende_mais"] = {"hipotese": "Dezenas que o povo não joga pagam mais quando saem (reserva, 30% finais)",
                                             "premio_quadra_dezenas_sem_povo": round(a, 3), "premio_quadra_dezenas_do_povo": round(b, 3),
                                             "ganho_pct": round(100 * (a / b - 1), 1), "aviso": "muda o tamanho do prêmio, não a chance de acertar"}
    # séries quânticas dirigidas, no geral e por estado
    cache, S, mets = {}, {}, {}
    for nome, cfg in SERIES.items():
        o = ordem(caminhada(C, *cfg[:5], [cfg[5]], cache=cache)[cfg[5]])
        S[nome] = o
        h = np.take_along_axis(C["D"], o[:n].astype(np.intp), 1).cumsum(axis=1)[fim]
        hc = np.take_along_axis(np.roll(C["D"][fim], CONTROLE, axis=0), o[fim].astype(np.intp), 1).cumsum(axis=1)
        mets[nome] = {}
        for g in (6, 12, 16, 20):
            q = g / 60
            sd = math.sqrt(6 * q * (1 - q) * 54 / 59)
            mets[nome][str(g)] = {"acerto_medio": round(float(h[:, g - 1].mean()), 4), "controle": round(float(hc[:, g - 1].mean()), 4),
                                  "acaso": 6 * q, "z": round(float((h[:, g - 1].mean() - 6 * q) / (sd / math.sqrt(N))), 2),
                                  "z_reserva": round(float((h[corte:, g - 1].mean() - 6 * q) / (sd / math.sqrt(N - corte))), 2),
                                  "fechou": int((h[:, g - 1] == 6).sum()), "fechou_controle": int((hc[:, g - 1] == 6).sum())}
        S[nome + "_h20"] = h[:, 19].astype(float)
    H["H13_quantico_dirigido"] = {"hipotese": "A caminhada quântica dirigida por acúmulo, povo, astros e períodos acerta mais que o acaso",
                                  "series": mets, "maior_z": max(m["20"]["z"] for m in mets.values())}
    t = cruzar_estados(E, {k: S[k + "_h20"] for k in SERIES}, corte)
    H["H14_quantico_por_estado"] = {"hipotese": "Em certos estados (acúmulo × período × astro) o quântico dirigido acerta mais", **_resumo_testes(t)}
    saida = {"gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "concursos": N, "ultimo": C["ids"][-1],
             "descoberta_ate": C["ids"][WARMUP + corte - 1], "hipoteses": H,
             "regra": "confirmada = |z| > 3 (ou FDR 5%) nos 70% antigos e mesmo sentido, com significância, nos 30% finais"}
    _gravar_series(e, C, S, E, log)
    p = Path(e.MEGA_DATA) / "automatico/massas_quantico.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    _texto(p, json.dumps(saida, ensure_ascii=False, indent=1))
    log(f"massas × quântico: {len(H)} hipóteses em {time.time() - t0:.1f} s")
    return {"hipoteses": len(H), "confirmadas": [k for k, h in H.items() if h.get("veredito") == "confirmada" or h.get("confirmados_na_reserva")],
            "maior_z_quantico": H["H13_quantico_dirigido"]["maior_z"], "segundos": round(time.time() - t0, 1)}


def _texto(p, t):
    if p.is_file() and p.read_text(encoding="utf-8") == t:
        return                                   # não muda a data do arquivo à toa (o ciclo olha a data)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(t, encoding="utf-8")
    tmp.replace(p)


def _gravar_series(e, C, S, E, log):
    """Chutes de 6 (placar, ensemble, previsão), pools do próximo e colunas pre_/pos_ da base única."""
    leg = Path(e.MEGA_DATA) / "entradas/real/legado"
    n, ids = C["n"], C["ids"]
    L = ["concurso;tecnica;n1;n2;n3;n4;n5;n6;acertos"]
    for nome in SERIES:
        o6 = np.sort(S[nome][:, :6], axis=1) + 1
        ac = np.take_along_axis(C["D"], S[nome][:n, :6].astype(np.intp), 1).sum(axis=1)
        L += [f"{ids[i]};{nome};" + ";".join(map(str, o6[i])) + f";{ac[i]}" for i in range(WARMUP, n)]
    _texto(leg / "massas_quantico_chutes.csv", "\n".join(L) + "\n")
    _texto(leg / "massas_quantico_proximo.json", json.dumps(
        {"concurso": ids[-1] + 1, "chutes": {k: sorted(int(x) + 1 for x in S[k][n, :6]) for k in SERIES},
         "pools": {k: {str(g): sorted(int(x) + 1 for x in S[k][n, :g]) for g in (6, 12, 16, 20)} for k in SERIES}}, indent=1))
    campos = {"pre_mq_" + k: v for k, v in E.items() if not k.startswith(("setor_", "dia_"))}
    contin = {"pre_mq_pressao": C["pressao"], "pre_mq_volume_ant": C["volume_ant"], "pre_mq_mov_micro": C["mov_micro"],
              "pre_mq_mov_mini": C["mov_mini"], "pre_mq_mov_periodo": C["mov_periodo"]}
    L = ["concurso;" + ";".join([*campos, *contin, "pos_mq_massa_alta", "pos_mq_povo_alto"])]
    bit = lambda x: "" if not np.isfinite(x) else str(int(x > 0))  # noqa: E731
    for i in range(n):
        L.append(";".join([str(ids[i])] + ["" if v[i] < 0 else str(int(v[i])) for v in campos.values()]
                          + ["" if not np.isfinite(v[i]) else f"{v[i]:.4f}" for v in contin.values()]
                          + [bit(C["volume"][i]), bit(C["popular"][i])]))
    _texto(leg / "massas_quantico_por_concurso.csv", "\n".join(L) + "\n")


# ------------------------------------------------------------------ leitura da leva
def analisar(e, job, doc, C=None):
    """Depois da leva: melhores rankings (escolhidos no passado, conferidos na reserva), efeito dos eixos e estados."""
    C = C or contexto(e.MEGA_DATA, doc["ultimo_concurso"])
    ex, T = execucoes(doc)
    N = C["n"] - WARMUP
    corte = int(N * FRACAO)
    sd = math.sqrt(2 * (2 / 3) * 54 / 59)
    path = e.job_path(job) / "job.sqlite"
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        R = db.execute("SELECT id,desc20,desc20_c,res20,res20_c FROM rankings").fetchall()
        distintos = db.execute("SELECT COUNT(DISTINCT hash) FROM rankings").fetchone()[0]
        somas = {(a, v): (m, np.frombuffer(r, np.int64), np.frombuffer(c, np.int64)) for a, v, m, r, c in db.execute("SELECT * FROM somas")}
    if not R:
        return {"rankings": 0}
    R = np.array(R, float)

    def z(s, m):
        return (s / m - 2) / (sd / math.sqrt(m))
    zd, zdc, zr, zrc = z(R[:, 1], corte), z(R[:, 2], corte), z(R[:, 3], N - corte), z(R[:, 4], N - corte)
    top, topc = np.argsort(-zd)[:20], np.argsort(-zdc)[:20]
    melhores = [{**dict(zip(EIXOS, ex[int(R[i, 0]) // len(T)] + (T[int(R[i, 0]) % len(T)],))), "z_descoberta": round(float(zd[i]), 2),
                 "z_reserva": round(float(zr[i]), 2)} for i in top]
    series = {f"{a}={v}": r / m - c / m for (a, v), (m, r, c) in somas.items() if m}
    eixos = [{"eixo": a, "valor": v, "rankings": m, "acerto_real": round(float(r.mean() / m), 4), "acerto_controle": round(float(c.mean() / m), 4)}
             for (a, v), (m, r, c) in sorted(somas.items())]
    cruz = cruzar_estados(estados(C), series, corte)
    return {"rankings": len(R), "rankings_distintos": distintos, "z_medio_reserva": round(float(zr.mean()), 3),
            "top20_descoberta": melhores, "top20_z_medio_na_reserva": round(float(zr[top].mean()), 3),
            "top20_controle_z_medio_na_reserva": round(float(zrc[topc].mean()), 3),
            "eixos": eixos, "estados_periodos_astros": _resumo_testes(cruz, 30),
            "leitura": "grupo de 20 do topo do ranking; acaso = 2,0 acertos. top20 escolhido nos 70% antigos só vale se a média "
                       "na reserva ficar claramente acima de 0 e acima do controle."}


def resultados(e, job, doc):
    path = e.job_path(job) / "job.sqlite"
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='fechos_alvo'").fetchone():
            return
        for rid, g, cs in db.execute("SELECT id, grupo, concursos FROM fechos_alvo ORDER BY id"):
            ks = json.loads(cs)
            yield {"id": rid, "calculo": receita(doc, rid),
                   "resultado": {"grupo": g, "fechamentos": len(ks), "fechamentos_alvo": len(ks), "casos_seis": ks,
                                 "status_cientifico": "retrospectivo; leva de massas × quântico"}}


def leva_padrao(alvo=None):
    """Grade ampla: fontes de massa × períodos × astros × força × acúmulo × passos."""
    d = {"versao": 1, "tipo": TIPO, "eixos": {
        "fonte": list(FONTES), "janela": [3, 12, 30, 60, 120, 240], "astro": ["nenhum", "todos", *ASTROS, *ASTROS_EXTRA],
        "forca": [2, 5, 10], "acumulo": [0, 4, 8], "passos": [3, 5, 12, 20, 30, 60]},
        "grupo": [6, 12, 16, 20], "faixa_ranking": list(range(0, 41, 5)), "parar_quando_cobrir": False,
        "max_receitas_por_concurso": SEMENTES_ALVO,
        "objetivo": "capturar os concursos ainda abertos e medir massas × quântico × acúmulo × períodos × astros"}
    if alvo is not None:
        d["alvo"] = alvo
    return d


def proxima(e, job, log=print):
    """Leva terminada com alvos ainda abertos: adensa os eixos numéricos (valores no meio) e tenta só o que falta."""
    doc = json.loads(e.status(job)["manifesto"])
    alvo = abertos(e)
    if not alvo or int(doc.get("geracao", 0)) >= 3:
        return None
    ax = {k: list(v) for k, v in doc["eixos"].items()}
    for k, (lo, hi) in LIMITES.items():
        vs = sorted(ax[k])
        meio = [(a + b) // 2 for a, b in zip(vs, vs[1:])] + [min(hi, vs[-1] + max(1, vs[-1] // 2))]
        ax[k] = sorted({x for x in meio if lo <= x <= hi and x not in vs}) or vs
    d = completar(e, {"versao": 1, "tipo": TIPO, "eixos": ax, "grupo": doc["grupo"], "faixa_ranking": doc["faixa_ranking"],
                      "alvo": alvo, "parar_quando_cobrir": True, "geracao": int(doc.get("geracao", 0)) + 1,
                      "inicio": doc["inicio"] + doc["total"] + 1, "origem": f"continuação da leva {doc['leva']}"})
    nome = f"MRC_LEVA_{d['leva']}_MASSAS_QUANTICO.json"
    pasta = Path(e.MEGA_DATA) / "proximas_levas"
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / nome).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    novo = submit(e, "mega", d)
    with contextlib.suppress(Exception):
        _imp("calculos_servidor").record_filename(novo, nome)
    log(f"massas × quântico: {nome} para {len(alvo)} alvos abertos")
    return novo, nome


def segurar_antigas(e, log=print):
    """Uma única vez: as levas de cobertura antigas esperam (pausa com checkpoint). Continuam na lista; Calcular retoma."""
    n = []
    for s in e.jobs("mega"):
        if s.get("kind") == "cobertura" and s["state"] != "concluido" and not eh(json.loads(s.get("manifesto") or "{}")):
            with contextlib.closing(e.connect(e.job_path(s["id"]) / "job.sqlite")) as db, db:
                e.put(db, pause="1", pausa_motivo="prioridade_massas_quantico")
            n.append(int(float(s.get("leva") or 0)))
    log(f"massas × quântico: levas antigas em espera: {sorted(n)}")
    return sorted(n)


def liberar_antigas(e, log=print):
    """0.1.25: terminada a leva de massas × quântico, devolve à fila as que foram postas em espera por causa dela.
    Ficam de fora as de grupo 6 ainda não iniciadas (mesmos eixos das LEVA_8 e LEVA_9, que o Douglas mandou não refazer)."""
    jobs = [(s, json.loads(s.get("manifesto") or "{}")) for s in e.jobs("mega") if s.get("kind") == "cobertura"]
    if not any(eh(d) for _, d in jobs) or any(eh(d) and s["state"] != "concluido" for s, d in jobs):
        return []
    n = []
    for s, d in jobs:
        if s.get("pausa_motivo") != "prioridade_massas_quantico" or s["state"] == "concluido":
            continue
        if d.get("grupo") == [6] and int(s["finished"]) == 0:
            continue
        with contextlib.closing(e.connect(e.job_path(s["id"]) / "job.sqlite")) as db, db:
            e.put(db, pause="0", pausa_motivo="")
        n.append(int(float(s.get("leva") or 0)))
    log(f"massas × quântico: levas de volta à fila: {sorted(n)}")
    return sorted(n)


def garantir_leva(e, log=print):
    """Coloca a leva de massas × quântico na lista uma única vez (depois disso a pessoa decide)."""
    marca = Path(e.MEGA_DATA) / "automatico/massas_quantico_leva.json"
    if marca.is_file():
        return json.loads(marca.read_text(encoding="utf-8"))
    for s in e.jobs("mega"):
        if eh(json.loads(s.get("manifesto") or "{}")):
            return {"id": s["id"], "total": s["total"]}
    segurar = segurar_antigas(e, log)
    d = completar(e, leva_padrao())
    pasta = Path(e.MEGA_DATA) / "proximas_levas"
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f"MRC_LEVA_{d['leva']}_MASSAS_QUANTICO.json"
    (pasta / nome).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    job = submit(e, "mega", d)
    with contextlib.suppress(Exception):
        _imp("calculos_servidor").record_filename(job, nome)
    with contextlib.suppress(Exception):
        e.queue_add("mega", job)
    info = {"id": job, "arquivo": nome, "total": d["total"], "alvos": len(d.get("alvo", [])), "em_espera": segurar}
    marca.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    log(f"massas × quântico: {nome} na lista ({d['total']} receitas)")
    return info
