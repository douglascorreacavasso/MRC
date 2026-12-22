"""Fórmulas livres da Mega (MRC 0.1.21) — operação "formula" da área de importação.

Qualquer arquivo JSON pode trazer fórmulas novas, sem o MRC conhecê-las antes:
  {"formulas": [{"nome": "atrasada com frequência", "expressao": "atraso * media(30) - 0.5*sorteada(1)",
                 "grupo": [6, 12, 16, 20], "faixa": [0, 10]}]}
ou, dentro de "calculos", itens com "operacao": "formula" (ou só com "expressao"/"formula"). Parâmetros podem vir em
"parametros" (valores fixos) ou "grade" (cada combinação vira um cálculo): {"expressao": "atraso*a + freq(n)",
"grade": {"a": [1, 2], "n": [10, 30]}}.

A expressão dá uma NOTA para cada dezena (1–60) em cada concurso, usando só informação ANTERIOR ao sorteio.
O MRC ordena as dezenas pela nota, pega o grupo (a partir da faixa do ranking) e confere com o sorteio:
fechamentos (as 6 dentro do grupo), acerto médio × esperado ao acaso, CONTROLE (a mesma ordenação contra o sorteio
977 concursos adiante), z, p, e estabilidade (1ª metade × 2ª metade). Retrospectivo — não é previsão garantida.

Variáveis (matriz concurso × dezena): atraso, dezena, linha, coluna, par, concurso, atrasadas, soma_ant,
  angulo (= (dezena − 0,5)·6°)
Funções de histórico: freq(n), media(n), sorteada(k), atraso_max(n)
Funções astrais (data do sorteio, 08:00 Brasília): lon('sol'), setor('lua'), dist_ang('mar')  — astros: sol lua mer ven
  mar jup sat ura net plu nod_n nod_s lil asc dsc mc fc ver
Matemática: abs sqrt log exp sin cos tan floor ceil sign min max clip where mod rad deg; operadores + - * / // % **
  comparações (< <= > >= == !=), and/or/not, x if c else y
"""
from __future__ import annotations

import ast
import csv
import math
import os
import threading
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

AQUECIMENTO = 300
DESLOCAMENTO_CONTROLE = 977
MAX_EXPRESSAO = 4000
MAX_JANELA = 3000
ASTROS_BASE = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")
ASTROS_EXTRA = ("nod_n", "nod_s", "lil", "asc", "dsc", "mc", "fc", "ver")
ASTROS = ASTROS_BASE + ASTROS_EXTRA
SINONIMOS_ASTRO = {"nod": "nod_n", "nodo": "nod_n", "nodo_norte": "nod_n", "nodo_sul": "nod_s", "lilith": "lil",
                   "ascendente": "asc", "descendente": "dsc", "meio_do_ceu": "mc", "fundo_do_ceu": "fc",
                   "ic": "fc", "vertex": "ver", "vertice": "ver", "sun": "sol", "moon": "lua"}
SEM_EFEMERIDE = {"qui": "Quíron", "quiron": "Quíron", "chiron": "Quíron"}
GRUPOS_PADRAO = [6, 12, 16, 20]

VARIAVEIS = ("atraso", "dezena", "linha", "coluna", "par", "concurso", "atrasadas", "soma_ant", "angulo")
FUNCOES_HIST = ("freq", "media", "sorteada", "atraso_max")
FUNCOES_ASTRO = ("lon", "setor", "dist_ang")
FUNCOES_MAT = {
    "abs": np.abs, "sqrt": lambda x: np.sqrt(np.maximum(x, 0)), "log": lambda x: np.log(np.maximum(x, 1e-12)),
    "exp": lambda x: np.exp(np.minimum(x, 700)), "sin": np.sin, "cos": np.cos, "tan": np.tan, "floor": np.floor,
    "ceil": np.ceil, "sign": np.sign, "rad": np.radians, "deg": np.degrees,
    "min": lambda *a: _reduz(np.minimum, a), "max": lambda *a: _reduz(np.maximum, a),
    "clip": lambda x, lo, hi: np.clip(x, lo, hi), "where": lambda c, a, b: np.where(c, a, b),
    "mod": lambda a, b: np.mod(a, np.where(b == 0, np.nan, b)),
}
_BIN = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply,
        ast.Div: lambda a, b: np.divide(a, np.where(b == 0, np.nan, b)),
        ast.FloorDiv: lambda a, b: np.floor_divide(a, np.where(b == 0, np.nan, b)),
        ast.Mod: lambda a, b: np.mod(a, np.where(b == 0, np.nan, b)),
        ast.Pow: lambda a, b: np.power(np.asarray(a, float), np.clip(b, -20, 20))}
_CMP = {ast.Lt: np.less, ast.LtE: np.less_equal, ast.Gt: np.greater, ast.GtE: np.greater_equal,
        ast.Eq: np.equal, ast.NotEq: np.not_equal}


def _reduz(f, a):
    if len(a) < 2:
        raise ValueError("min/max precisam de 2 ou mais argumentos")
    out = a[0]
    for x in a[1:]:
        out = f(out, x)
    return out


def astro_nome(a):
    a = str(a).strip().casefold()
    return SINONIMOS_ASTRO.get(a, a)


# ------------------------------------------------------------------ efemérides extras (mesmas convenções de astro_mapas)
def longitudes_extras(datas, nomes):
    """Longitudes (0–360) às 08:00 de Brasília para nós, Lilith média, ângulos da casa e vértice; NaN sem data."""
    try:
        from . import astro_mapas as am
    except ImportError:
        import astro_mapas as am
    out = {n: np.full(len(datas), np.nan) for n in nomes}
    for i, d in enumerate(datas):
        if d is None:
            continue
        t = am._tempo(d)
        T = t.tt / 36525.0
        nodo = am._nodo(t)
        gast = am.ae.SiderealTime(t) * 15.0
        th = math.radians((gast + am.LON) % 360)
        eps = math.radians(23.4393 - 0.0130 * T)
        ph = math.radians(am.LAT)
        asc, mc = am._asc_mc(t)
        # Vértice: cruzamento do primeiro vertical com a eclíptica, lado OESTE (cálculo vetorial; o mesmo método
        # reproduz exatamente o ascendente do MRC quando se usa o horizonte no lugar do primeiro vertical)
        Z = np.array([math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph)])
        L = np.array([-math.sin(th), math.cos(th), 0.0])
        K = np.array([0.0, -math.sin(eps), math.cos(eps)])
        v = np.cross(np.cross(Z, L), K)
        v = v if v @ L < 0 else -v
        ver = math.degrees(math.atan2(v[1] * math.cos(eps) + v[2] * math.sin(eps), v[0])) % 360
        # Lilith média (apogeu lunar médio = perigeu médio de Meeus + 180°)
        lil = (83.3532465 + 4069.0137287 * T - 0.0103200 * T * T - T ** 3 / 80053 + T ** 4 / 18999000 + 180.0) % 360
        val = {"nod_n": nodo, "nod_s": (nodo + 180) % 360, "lil": lil, "asc": asc, "dsc": (asc + 180) % 360,
               "mc": mc, "fc": (mc + 180) % 360, "ver": ver}
        for n in nomes:
            out[n][i] = val[n]
    return out


# ------------------------------------------------------------------ base (carregada uma vez por processo)
_BASE = {}
_TRAVA = threading.Lock()


def _datas_concursos(md: Path):
    datas = {}
    for rel in ("entradas/real/legado/datas_concursos.csv", "entradas/real/legado/financeiro_completo.csv",
                "entradas/real/sorteios.csv"):
        p = md / rel
        if not p.is_file():
            continue
        for r in csv.DictReader(p.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"):
            try:
                k = int(r["concurso"])
                v = (r.get("data") or "").strip()
                d = date.fromisoformat(v) if "-" in v else datetime.strptime(v, "%d/%m/%Y").date()
            except (KeyError, ValueError):
                continue
            datas.setdefault(k, d)
    return datas


def base(e):
    with _TRAVA:
        if _BASE:
            return _BASE
        os.environ.setdefault("MRC_PROGRAM_ROOT", str(e.ROOT))
        os.environ.setdefault("MRC_MEGA_DATA", str(e.MEGA_DATA))
        try:
            from . import mrc_duas_levas as legacy
        except ImportError:
            import mrc_duas_levas as legacy
        digest, draws, ages = legacy.preparar_draws()
        ids = [int(r["concurso"]) for r in csv.DictReader(
            legacy.DRAWS.read_text(encoding="utf-8-sig").splitlines(), delimiter=";")]
        n = len(draws)
        prefix = np.vstack([np.zeros((1, 60), np.int32), np.cumsum(draws, axis=0, dtype=np.int32)])
        dez = np.arange(1, 61, dtype=float)[None, :]
        numeros = np.where(draws, np.arange(1, 61), 0).sum(axis=1).astype(float)
        soma_ant = np.r_[0.0, numeros[:-1]]
        datas_map = _datas_concursos(Path(e.MEGA_DATA))
        _BASE.update(
            digest=digest, draws=draws, ages=ages.astype(float), ids=ids, n=n, prefix=prefix,
            datas=[datas_map.get(k) for k in ids], cache={},
            vars={"atraso": ages.astype(float), "dezena": np.broadcast_to(dez, (n, 60)),
                  "linha": np.broadcast_to((dez - 1) // 10, (n, 60)), "coluna": np.broadcast_to((dez - 1) % 10, (n, 60)),
                  "par": np.broadcast_to(dez % 2 == 0, (n, 60)).astype(float),
                  "concurso": np.broadcast_to(np.arange(n, dtype=float)[:, None], (n, 60)),
                  "atrasadas": np.broadcast_to((ages >= 10).sum(axis=1).astype(float)[:, None], (n, 60)),
                  "soma_ant": np.broadcast_to(soma_ant[:, None], (n, 60)),
                  "angulo": np.broadcast_to((dez - 0.5) * 6.0, (n, 60))})
        return _BASE


def _lon_astro(b, nome):
    nome = astro_nome(nome)
    if nome in SEM_EFEMERIDE:
        raise ValueError(f"{SEM_EFEMERIDE[nome]} não tem efeméride no motor (sem dado confiável)")
    if nome not in ASTROS:
        raise ValueError(f"astro desconhecido: {nome}")
    chave = ("lon", nome)
    if chave not in b["cache"]:
        b["cache"][chave] = lon_datas(nome, b["datas"])
    return b["cache"][chave]


def lon_datas(nome, datas):
    if nome in ASTROS_BASE:
        try:
            from . import astro_mapas as am
        except ImportError:
            import astro_mapas as am
        corpo = am._corpos()[ASTROS_BASE.index(nome)]
        return np.array([np.nan if d is None else am._lon_corpo(corpo, am._tempo(d)) for d in datas])
    return longitudes_extras(datas, [nome])[nome]


def proxima_data(b):
    try:
        from . import astro_mapas as am
    except ImportError:
        import astro_mapas as am
    try:
        from .atualizar_resultados import proximo_oficial
    except ImportError:
        from atualizar_resultados import proximo_oficial
    k, d = proximo_oficial(os.environ.get("MRC_MEGA_DATA", ""))        # 0.1.23: data publicada pela Caixa
    if k == b["ids"][-1] + 1:
        return date.fromisoformat(d)
    ultima = next((d for d in reversed(b["datas"]) if d is not None), None)
    return am._proxima_data(ultima) if ultima else None


# ------------------------------------------------------------------ avaliação segura da expressão
def _nomes_usados(arvore):
    return {n.id for n in ast.walk(arvore) if isinstance(n, ast.Name)}


def compilar(expr, parametros):
    if not isinstance(expr, str) or not expr.strip() or len(expr) > MAX_EXPRESSAO:
        raise ValueError(f"expressao: texto de 1 a {MAX_EXPRESSAO} caracteres")
    try:
        arvore = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"expressão inválida: {exc.msg}") from None
    permitidos = set(VARIAVEIS) | set(FUNCOES_HIST) | set(FUNCOES_ASTRO) | set(FUNCOES_MAT) | set(parametros)
    for no in ast.walk(arvore):
        if isinstance(no, ast.Name) and no.id not in permitidos:
            raise ValueError(f"nome desconhecido na expressão: {no.id}")
        if isinstance(no, ast.Call) and not (isinstance(no.func, ast.Name) and no.func.id in
                                             set(FUNCOES_HIST) | set(FUNCOES_ASTRO) | set(FUNCOES_MAT)):
            raise ValueError("só funções da lista do MRC podem ser chamadas")
        if isinstance(no, (ast.Attribute, ast.Subscript, ast.Lambda, ast.ListComp, ast.DictComp, ast.SetComp,
                           ast.GeneratorExp, ast.Starred, ast.NamedExpr, ast.JoinedStr)):
            raise ValueError("construção não permitida na expressão")
        if isinstance(no, ast.Call) and no.keywords:
            raise ValueError("funções sem argumentos nomeados")
    return arvore


def _avaliar(no, b, par):
    if isinstance(no, ast.Expression):
        return _avaliar(no.body, b, par)
    if isinstance(no, ast.Constant):
        if isinstance(no.value, (int, float)) and not isinstance(no.value, bool):
            return float(no.value)
        if isinstance(no.value, str):
            return no.value
        raise ValueError("constante inválida")
    if isinstance(no, ast.Name):
        if no.id in par:
            return float(par[no.id])
        return b["vars"][no.id]
    if isinstance(no, ast.UnaryOp):
        v = _avaliar(no.operand, b, par)
        if isinstance(no.op, ast.USub):
            return -np.asarray(v, float)
        if isinstance(no.op, ast.UAdd):
            return v
        if isinstance(no.op, ast.Not):
            return np.logical_not(v).astype(float)
    if isinstance(no, ast.BinOp) and type(no.op) in _BIN:
        return _BIN[type(no.op)](np.asarray(_avaliar(no.left, b, par), float), np.asarray(_avaliar(no.right, b, par), float))
    if isinstance(no, ast.BoolOp):
        vals = [np.asarray(_avaliar(v, b, par), float) != 0 for v in no.values]
        f = np.logical_and if isinstance(no.op, ast.And) else np.logical_or
        return _reduz(f, vals).astype(float) if len(vals) > 1 else vals[0].astype(float)
    if isinstance(no, ast.Compare):
        esq = np.asarray(_avaliar(no.left, b, par), float)
        out = None
        for op, dir_ in zip(no.ops, no.comparators):
            d = np.asarray(_avaliar(dir_, b, par), float)
            r = _CMP[type(op)](esq, d)
            out = r if out is None else np.logical_and(out, r)
            esq = d
        return out.astype(float)
    if isinstance(no, ast.IfExp):
        return np.where(np.asarray(_avaliar(no.test, b, par), float) != 0,
                        _avaliar(no.body, b, par), _avaliar(no.orelse, b, par))
    if isinstance(no, ast.Call):
        nome = no.func.id
        args = [_avaliar(a, b, par) for a in no.args]
        if nome in FUNCOES_HIST:
            return _historico(b, nome, args)
        if nome in FUNCOES_ASTRO:
            if len(args) != 1 or not isinstance(args[0], str):
                raise ValueError(f"{nome}('astro') pede o nome do astro entre aspas")
            lon = _lon_astro(b, args[0])
            if nome == "lon":
                return np.broadcast_to(lon[:, None], (b["n"], 60))
            if nome == "setor":
                return np.broadcast_to(np.floor(lon / 30)[:, None], (b["n"], 60))
            d = np.abs(((b["vars"]["angulo"] - lon[:, None]) + 180) % 360 - 180)
            return d
        if any(isinstance(a, str) for a in args):
            raise ValueError(f"{nome}() recebe números")
        return FUNCOES_MAT[nome](*[np.asarray(a, float) for a in args])
    raise ValueError(f"construção não permitida: {type(no).__name__}")


def _janela(args, nome):
    if len(args) != 1 or isinstance(args[0], str) or np.ndim(args[0]) or not float(args[0]).is_integer():
        raise ValueError(f"{nome}(n) pede um número inteiro fixo")
    n = int(args[0])
    if not 1 <= n <= MAX_JANELA:
        raise ValueError(f"{nome}(n): n entre 1 e {MAX_JANELA}")
    return n


def _historico(b, nome, args):
    w = _janela(args, nome)
    chave = (nome, w)
    if chave in b["cache"]:
        return b["cache"][chave]
    n, prefix, i = b["n"], b["prefix"], np.arange(b["n"])
    if nome in ("freq", "media"):
        c = (prefix[i] - prefix[np.maximum(i - w, 0)]).astype(float)       # só concursos ANTERIORES a t
        v = c / w if nome == "media" else c
    elif nome == "sorteada":
        v = np.zeros((n, 60))
        v[w:] = b["draws"][:-w]
    else:  # atraso_max: maior atraso de cada dezena nos últimos w concursos (só passado)
        a = np.vstack([np.full((w - 1, 60), -np.inf), b["ages"]])
        v = np.lib.stride_tricks.sliding_window_view(a, w, axis=0).max(axis=-1)
    b["cache"][chave] = v
    return v


# ------------------------------------------------------------------ operação "formula"
def _lista_int(v, nome, lo, hi, padrao):
    if v is None:
        return padrao
    v = v if isinstance(v, list) else [v]
    if not v or any(type(x) is not int or not lo <= x <= hi for x in v) or len(set(v)) != len(v):
        raise ValueError(f"{nome}: inteiros entre {lo} e {hi}, sem repetição")
    return v


def validar(t):
    chaves = {"operacao", "nome", "expressao", "parametros", "grupo", "faixa", "ordem", "descricao", "observacao"}
    if set(t) - chaves:
        raise ValueError(f"campos desconhecidos na fórmula: {set(t) - chaves}")
    par = t.get("parametros") or {}
    if not isinstance(par, dict) or any(not k.isidentifier() or type(v) not in (int, float) or not math.isfinite(v)
                                        for k, v in par.items()):
        raise ValueError("parametros: nomes simples com valores numéricos")
    if set(par) & (set(VARIAVEIS) | set(FUNCOES_HIST) | set(FUNCOES_ASTRO) | set(FUNCOES_MAT)):
        raise ValueError("parâmetro com nome reservado do MRC")
    compilar(t.get("expressao"), par)
    grupos = _lista_int(t.get("grupo"), "grupo", 1, 60, GRUPOS_PADRAO)
    faixas = _lista_int(t.get("faixa"), "faixa", 0, 59, [0])
    if max(faixas) + max(grupos) > 60:
        raise ValueError("faixa + grupo não pode passar de 60")
    if t.get("ordem", "maior") not in ("maior", "menor"):
        raise ValueError("ordem: 'maior' (nota alta primeiro) ou 'menor'")
    return t


def avaliar(e, t):
    b = base(e)
    par = {k: float(v) for k, v in (t.get("parametros") or {}).items()}
    s = np.asarray(_avaliar(compilar(t["expressao"], par), b, par), float)
    s = np.broadcast_to(s, (b["n"], 60)).copy()
    if t.get("ordem", "maior") == "menor":
        s = -s
    validos = np.isfinite(s)
    s[~validos] = -np.inf
    s = s[AQUECIMENTO:]
    teste = b["draws"][AQUECIMENTO:]
    controle = np.roll(teste, DESLOCAMENTO_CONTROLE, axis=0)
    ids = b["ids"][AQUECIMENTO:]
    n = len(teste)
    ordem = np.argsort(-s, axis=1, kind="stable")
    zero = np.zeros((n, 1), np.int16)
    h = np.hstack((zero, np.cumsum(np.take_along_axis(teste, ordem, axis=1), axis=1, dtype=np.int16)))
    hc = np.hstack((zero, np.cumsum(np.take_along_axis(controle, ordem, axis=1), axis=1, dtype=np.int16)))
    metade = n // 2
    grupos = t.get("grupo") or GRUPOS_PADRAO
    grupos = grupos if isinstance(grupos, list) else [grupos]
    faixas = t.get("faixa") or [0]
    faixas = faixas if isinstance(faixas, list) else [faixas]
    res = []
    for off in faixas:
        for g in grupos:
            ac = (h[:, off + g] - h[:, off]).astype(float)
            acc = (hc[:, off + g] - hc[:, off]).astype(float)
            fecha = ac == 6
            esperado = 6 * g / 60
            var = 6 * (g / 60) * (1 - g / 60) * (60 - 6) / 59        # hipergeométrica
            z = (ac.mean() - esperado) / math.sqrt(var / n) if var else 0.0
            p = 0.5 * math.erfc(z / math.sqrt(2))
            res.append({"faixa": off, "grupo": g, "concursos_avaliados": n,
                        "fechamentos": int(fecha.sum()), "fechamentos_controle": int((acc == 6).sum()),
                        "concursos_fechados": [ids[i] for i in np.flatnonzero(fecha)[:300].tolist()],
                        "acerto_medio": round(float(ac.mean()), 5), "acerto_medio_controle": round(float(acc.mean()), 5),
                        "acerto_esperado_acaso": round(esperado, 5), "z": round(z, 3), "p_unilateral": p,
                        "acerto_1a_metade": round(float(ac[:metade].mean()), 5),
                        "acerto_2a_metade": round(float(ac[metade:].mean()), 5),
                        "estavel": bool((ac[:metade].mean() - esperado) * (ac[metade:].mean() - esperado) > 0)})
    melhor = max(res, key=lambda r: (r["z"], r["fechamentos"]))
    proximo = np.argsort(-np.asarray(_proxima_nota(e, t, b, par)), kind="stable")[:max(grupos)] + 1
    prox_data = proxima_data(b)
    return {"resultados": res, "melhor": {k: melhor[k] for k in ("faixa", "grupo", "z", "p_unilateral",
                                                                    "fechamentos", "fechamentos_controle", "estavel")},
            "notas_invalidas_pct": round(100 * float((~validos).mean()), 3),
            "ranking_proximo_concurso": proximo.tolist(),
            "proximo_concurso": {"concurso": b["ids"][-1] + 1, "data_estimada": prox_data.isoformat() if prox_data else None},
            "status_cientifico": "retrospectivo; z/p sem correção para múltiplas fórmulas — compare com o controle"}


def _proxima_nota(e, t, b, par):
    """Nota da fórmula para o PRÓXIMO concurso (estado após o último sorteio); astros usam a última data conhecida."""
    draws, ages = b["draws"], b["ages"]
    ext = dict(b)
    ext_draws = np.vstack([draws, np.zeros((1, 60), bool)])
    ext_ages = np.vstack([ages, np.where(draws[-1], 0, ages[-1] + 1)])
    n = len(ext_draws)
    prefix = np.vstack([np.zeros((1, 60), np.int32), np.cumsum(ext_draws, axis=0, dtype=np.int32)])
    dez = np.arange(1, 61, dtype=float)[None, :]
    numeros = np.where(draws[-1], np.arange(1, 61), 0).sum()
    v = {k: np.vstack([x, x[-1:]]) for k, x in b["vars"].items()}
    v["atraso"] = ext_ages
    v["concurso"] = np.broadcast_to(np.arange(n, dtype=float)[:, None], (n, 60))
    v["atrasadas"] = np.broadcast_to((ext_ages >= 10).sum(axis=1)[:, None].astype(float), (n, 60))
    v["soma_ant"] = np.vstack([b["vars"]["soma_ant"], np.full((1, 60), float(numeros))])
    prox = proxima_data(b)                                    # data provável do próximo sorteio (calendário da Mega)
    cache = {k: np.r_[x, lon_datas(k[1], [prox])] for k, x in b["cache"].items() if k[0] == "lon"}
    ext.update(draws=ext_draws, ages=ext_ages, n=n, prefix=prefix, vars=v, cache=cache, datas=b["datas"] + [prox])
    s = np.asarray(_avaliar(compilar(t["expressao"], par), ext, par), float)
    s = np.broadcast_to(s, (n, 60))[-1].copy()
    if t.get("ordem", "maior") == "menor":
        s = -s
    s[~np.isfinite(s)] = -np.inf
    return s
