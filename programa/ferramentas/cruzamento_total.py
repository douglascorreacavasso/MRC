"""Cruzamento total (MRC 0.1.15): cruza os resultados de um cálculo concluído com tudo o que o MRC tem.

Para um job concluído, em fluxo (sem carregar o catálogo inteiro na RAM):
  A. Efeitos de cada parâmetro e de pares de parâmetros sobre cada métrica (z aproximado, FDR de Benjamini-Hochberg).
  B. Correlação entre métricas (ex.: ganho de acertos × ganho de fechamentos).
  C. Série por concurso dos eventos do job (ex.: concursos fechados) cruzada com todas as colunas numéricas
     das bases (sorteios, céu detalhado, tabela astral) em várias transformações e atrasos SÓ do passado
     (identidade, posto, diferença, valor absoluto da diferença, seno/cosseno de ângulos, curvatura local,
     resíduo da reta), com controle por deslocamento circular para os melhores.
  D. Cruzamento com os outros cálculos concluídos do projeto que compartilham parâmetros.
  E. Teste das hipóteses do projeto que são computáveis com estes dados; as demais ficam marcadas como não testáveis.
Tudo é retrospectivo e exploratório: correlação não é causa e nada aqui é previsão garantida.
"""
import contextlib
import csv
import hashlib
import json
import math
import time
from collections import Counter, defaultdict

import numpy as np

MAX_AXIS_VALUES = 200
MAX_METRICS = 24
MAX_PAIR_AXES = 8
MAX_JOIN_KEYS = 2_000_000
LAGS = (0, 1, 2, 3)
SHIFTS = 60


def _iter_rows(e, job):
    s = e.status(job)
    kind = s.get("kind")
    if kind == "periodos_astrais":
        try:
            from . import periodos_mega as periodos
        except ImportError:
            import periodos_mega as periodos
        yield from periodos.results(e, job)
    elif kind == "cobertura":
        try:
            from . import cobertura_mega as cobertura
        except ImportError:
            import cobertura_mega as cobertura
        yield from cobertura.results(e, job)
    elif kind == "perfis":
        try:
            from . import catalogos_mrc as catalogos
        except ImportError:
            import catalogos_mrc as catalogos
        yield from catalogos.results(e, int(s["leva"]))
    else:
        with contextlib.closing(e.connect(e.job_path(job) / "job.sqlite")) as db:
            for row in db.execute("SELECT id,spec,result FROM tasks WHERE result IS NOT NULL ORDER BY id"):
                yield {"id": row["id"], "calculo": json.loads(row["spec"]), "resultado": json.loads(row["result"])}


def _flatten(prefix, obj, out, depth=0):
    """Parâmetros do cálculo: escalares numéricos (e booleanos) de até 3 níveis."""
    if not isinstance(obj, dict) or depth > 2:
        return
    for k, v in obj.items():
        if isinstance(v, dict):
            _flatten(f"{prefix}{k}.", v, out, depth + 1)
        elif isinstance(v, bool):
            out[prefix + k] = int(v)
        elif isinstance(v, (int, float)) and math.isfinite(v):
            out[prefix + k] = v


def _metrics(res):
    out = {}
    if isinstance(res, dict):
        for k, v in res.items():
            if isinstance(v, bool):
                out[k] = float(v)
            elif isinstance(v, (int, float)) and math.isfinite(v):
                out[k] = float(v)
            elif isinstance(v, dict):
                for k2, v2 in v.items():
                    if isinstance(v2, (int, float)) and not isinstance(v2, bool) and math.isfinite(v2):
                        out[f"{k}.{k2}"] = float(v2)
        for k in list(out):
            ctrl = k + "_controle"
            if ctrl in out:
                out["ganho_" + k] = out[k] - out[ctrl]
    return out


def _events(res):
    """Listas de concursos (ex.: casos_seis) presentes no resultado."""
    found = []
    if isinstance(res, dict):
        for k, v in res.items():
            if isinstance(v, list) and v and all(isinstance(x, int) and not isinstance(x, bool) for x in v[:50]) and ("caso" in k or "concurso" in k):
                found.extend(v)
    return found


class Acc:
    __slots__ = ("n", "s", "q")

    def __init__(self):
        self.n = 0
        self.s = 0.0
        self.q = 0.0

    def add(self, x):
        self.n += 1
        self.s += x
        self.q += x * x

    def mean(self):
        return self.s / self.n if self.n else float("nan")

    def var(self):
        if self.n < 2:
            return float("nan")
        return max(0.0, (self.q - self.s * self.s / self.n) / (self.n - 1))


def _norm_p(z):
    return math.erfc(abs(z) / math.sqrt(2))


def _bh(items, key="p"):
    m = len(items)
    order = sorted(range(m), key=lambda i: items[i][key])
    prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        q = min(prev, items[i][key] * m / rank)
        items[i]["q_fdr"] = q
        prev = q
    return items


# ---------------------------------------------------------------- bases por concurso
def _num(x):
    try:
        v = float(str(x).replace(",", "."))
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _load_columns(e):
    """Todas as colunas numéricas por concurso: sorteios (derivadas), céu detalhado, tabela astral e dados do legado."""
    try:
        from . import periodos_mega as periodos
    except ImportError:
        import periodos_mega as periodos
    cols = defaultdict(dict)
    origem = {}
    draws_path = e.MEGA_DATA / "entradas/real/sorteios.csv" if hasattr(e, "MEGA_DATA") else None
    if draws_path and draws_path.is_file():
        primes = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59}
        for row in csv.DictReader(draws_path.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"):
            k = int(row["concurso"])
            d = sorted(int(row[f"d{i}"]) for i in range(1, 7))
            feats = {"soma": sum(d), "pares": sum(x % 2 == 0 for x in d), "amplitude": d[-1] - d[0],
                     "primos": sum(x in primes for x in d), "baixas_1_30": sum(x <= 30 for x in d),
                     "consecutivas": sum(b - a == 1 for a, b in zip(d, d[1:])), "media_gap": (d[-1] - d[0]) / 5,
                     "dezenas_final_0_4": sum(x % 10 <= 4 for x in d)}
            for i, x in enumerate(d, 1):
                feats[f"d{i}_ordenada"] = x
            for name, v in feats.items():
                cols["sorteio." + name][k] = float(v)
                origem["sorteio." + name] = "sorteios"
    for name, rel, tag in (("astral_mega_detalhado.csv", "pesquisas/RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv", "ceu"),
                           ("astral_mega_tabela.csv", "pesquisas/ASTRAL_X_MEGA/entrada_astral/astral_mega_tabela.csv", "astral")):
        path = periodos.source_path(e, name, rel)
        if not path:
            continue
        for row in csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"):
            k = _num(row.get("concurso"))
            if k is None:
                continue
            for col, raw in row.items():
                if col in ("concurso", None):
                    continue
                v = _num(raw)
                if v is not None:
                    cols[f"{tag}.{col}"][int(k)] = v
                    origem[f"{tag}.{col}"] = name
    # MRC 0.1.17: dados trazidos da pasta antiga do Mega (financeiro, ordem de saída, Lua 20h, calendário, técnicas)
    legado = e.MEGA_DATA / "entradas/real/legado" if hasattr(e, "MEGA_DATA") else None
    for arq in sorted(legado.glob("*.csv")) if legado and legado.is_dir() else []:
        if arq.name in ("tecnicas_chutes.csv", "geradores_ger.csv", "datas_concursos.csv"):
            continue                                   # formato longo/texto; as técnicas entram por tecnicas_cn.csv
        tag = "legado." + arq.stem
        for row in csv.DictReader(arq.read_text(encoding="utf-8").splitlines(), delimiter=";"):
            k = _num(row.get("concurso"))
            if k is None:
                continue
            for col, raw in row.items():
                if col in ("concurso", None) or col.startswith("n_") or col in ("d1", "d2", "d3", "d4", "d5", "d6"):
                    continue
                v = _num(raw)
                if v is not None:
                    cols[f"{tag}.{col}"][int(k)] = v
                    origem[f"{tag}.{col}"] = arq.name
    # descarta colunas constantes ou muito curtas
    keep = {}
    for c, m in cols.items():
        if len(m) >= 200 and len(set(m.values())) > 2:
            keep[c] = m
    return keep, origem


def _transforms(name, x):
    """Variações matemáticas da coluna: identidade, posto, diferenças, ângulo, curvatura e resíduo da reta."""
    out = {"identidade": x}
    finite = np.isfinite(x)
    if finite.sum() < 50:
        return out
    order = np.argsort(np.argsort(np.where(finite, x, np.nanmedian(x))))
    out["posto"] = order.astype(float)
    d1 = np.diff(x, prepend=np.nan)
    out["diferenca"] = d1
    out["abs_diferenca"] = np.abs(d1)
    d2 = np.diff(d1, prepend=np.nan)
    out["curvatura_local"] = d2                       # 2ª diferença: curvatura discreta da série
    out["curvatura_normalizada"] = d2 / np.power(1 + d1 * d1, 1.5)   # curvatura de gráfico y(x)
    idx = np.arange(len(x), dtype=float)
    ok = np.isfinite(x)
    if ok.sum() > 3:
        a, b = np.polyfit(idx[ok], x[ok], 1)
        out["residuo_da_reta"] = x - (a * idx + b)     # curva convertida em desvio da reta ajustada
        c = np.polyfit(idx[ok], x[ok], 2)
        out["residuo_da_parabola"] = x - np.polyval(c, idx)
    if name.endswith(("_lon", "_lon_sen", "_angulo", "lua_fase_angulo")) or "_lon" in name:
        rad = np.deg2rad(x)
        out["seno"] = np.sin(rad)
        out["cosseno"] = np.cos(rad)
        out["setor_30"] = np.floor(np.mod(x, 360) / 30)
    if np.nanmin(x) > 0:
        out["log"] = np.log(x)
    return out


def _corr(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    n = int(ok.sum())
    if n < 30:
        return None, n
    a, b = a[ok], b[ok]
    sa, sb = a.std(), b.std()
    if sa == 0 or sb == 0:
        return None, n
    return float(((a - a.mean()) * (b - b.mean())).mean() / (sa * sb)), n


def _cross_series(e, counts, progress):
    cols, origem = _load_columns(e)
    if not counts:
        return {"estado": "sem eventos por concurso neste resultado", "testes": 0, "achados": []}
    # Só o intervalo em que o cálculo avaliou concursos (evita confundir aquecimento/fim sem dados com padrão).
    lo, hi = min(counts), max(counts)
    axis = np.arange(lo, hi + 1)
    y = np.array([counts.get(int(k), 0) for k in axis], dtype=float)
    tests = []
    total = len(cols)
    for i, (name, m) in enumerate(sorted(cols.items())):
        x = np.array([m.get(int(k), np.nan) for k in axis], dtype=float)
        for tname, tx in _transforms(name, x).items():
            for lag in LAGS:
                xs = np.roll(tx, lag)
                if lag:
                    xs[:lag] = np.nan          # só informação anterior ao concurso
                r, n = _corr(xs, y)
                if r is None or abs(r) >= 1:
                    continue
                z = math.atanh(r) * math.sqrt(max(1, n - 3))
                tests.append({"coluna": name, "fonte": origem.get(name), "transformacao": tname, "atraso": lag,
                              "r": round(r, 5), "n": n, "z": round(z, 3), "p": _norm_p(z)})
        if progress and i % 20 == 0:
            progress(f"cruzando com as bases: {i}/{total} colunas")
    _bh(tests)
    tests.sort(key=lambda t: t["p"])
    top = tests[:40]
    rng = np.random.default_rng(20261216)
    for t in top[:20]:
        # controle por deslocamento circular: preserva autocorrelação das duas séries
        m = cols[t["coluna"]]
        x = np.array([m.get(int(k), np.nan) for k in axis], dtype=float)
        tx = _transforms(t["coluna"], x)[t["transformacao"]]
        xs = np.roll(tx, t["atraso"])
        if t["atraso"]:
            xs[:t["atraso"]] = np.nan
        obs = abs(t["r"])
        ge = 0
        shifts = rng.integers(30, max(31, len(y) - 30), SHIFTS)
        for s in shifts:
            r, _ = _corr(xs, np.roll(y, int(s)))
            if r is not None and abs(r) >= obs:
                ge += 1
        t["p_deslocamento_sem_correcao"] = round((ge + 1) / (SHIFTS + 1), 4)
    return {"estado": "ok", "colunas": len(cols), "testes": len(tests),
            "transformacoes": sorted({t["transformacao"] for t in tests}), "atrasos": list(LAGS),
            "concursos": [lo, hi], "eventos_total": int(y.sum()),
            "significativos_fdr_5pct": sum(t["q_fdr"] <= 0.05 for t in tests), "achados": top}


# ---------------------------------------------------------------- execução principal
def run(e, project, job, progress=None):
    s = e.status(job)
    if s.get("project") != project:
        raise ValueError("Cálculo não pertence ao projeto")
    if s.get("state") != "concluido":
        raise ValueError("Conclua o cálculo antes do cruzamento total")
    t0 = time.time()
    overall = defaultdict(Acc)
    by_axis = defaultdict(lambda: defaultdict(Acc))          # (axis,metric) -> value -> Acc
    by_pair = defaultdict(lambda: defaultdict(Acc))          # (a1,a2) -> (v1,v2) -> Acc on primary metric
    prod = defaultdict(float)
    counts = Counter()
    seen_sets = Counter()
    axis_values = defaultdict(set)
    join = {}
    primary = None
    n = 0
    for row in _iter_rows(e, job):
        calc = {}
        _flatten("", row.get("calculo") or {}, calc)
        raw_calc = row.get("calculo") or {}
        for k, v in raw_calc.items():
            if isinstance(v, str) and len(v) <= 40:
                calc[k] = v
        mets = _metrics(row.get("resultado"))
        if not mets:
            continue
        if primary is None:
            gains = [k for k in mets if k.startswith("ganho_")]
            primary = gains[0] if gains else sorted(mets)[0]
        names = sorted(mets)[:MAX_METRICS]
        for m in names:
            overall[m].add(mets[m])
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                prod[(a, b)] += mets[a] * mets[b]
        axes = [k for k in sorted(calc) if k not in ("id",)]
        for a in axes:
            v = calc[a]
            if len(axis_values[a]) < MAX_AXIS_VALUES or v in axis_values[a]:
                axis_values[a].add(v)
                for m in names:
                    by_axis[(a, m)][v].add(mets[m])
        if primary in mets:
            pa = axes[:MAX_PAIR_AXES]
            for i, a in enumerate(pa):
                for b in pa[i + 1:]:
                    if calc[a] in axis_values[a] and calc[b] in axis_values[b]:
                        by_pair[(a, b)][(calc[a], calc[b])].add(mets[primary])
            key = tuple((k, calc[k]) for k in axes if k in ("ausencia", "janela_curta", "curta", "janela_longa", "longa", "regularizacao", "peso", "grupo"))
            if key and len(join) < MAX_JOIN_KEYS:
                acc = join.get(key)
                if acc is None:
                    acc = join[key] = Acc()
                acc.add(mets[primary])
        ev = _events(row.get("resultado"))
        if ev:
            counts.update(ev)
            seen_sets[hashlib.blake2b(json.dumps(sorted(ev)).encode(), digest_size=8).digest()] += 1
        n += 1
        if progress and n % 200_000 == 0:
            progress(f"lendo resultados: {n:,}".replace(",", "."))
    if not n:
        raise ValueError("Nada a cruzar: este cálculo não guardou nenhum resultado (a leva não fechou nenhum concurso-alvo)")

    # A. efeitos de parâmetros
    effects = []
    for (a, m), groups in by_axis.items():
        if len(groups) < 2:
            continue
        g = overall[m]
        sd = math.sqrt(g.var()) if g.n > 1 else 0
        if not sd:
            continue
        for v, acc in groups.items():
            if acc.n < 5 or acc.n == g.n:
                continue
            z = (acc.mean() - g.mean()) / (sd / math.sqrt(acc.n)) * math.sqrt(1 - acc.n / g.n)
            effects.append({"parametro": a, "valor": v, "metrica": m, "n": acc.n, "media": acc.mean(),
                            "media_geral": g.mean(), "z": round(z, 3), "p": _norm_p(z)})
    _bh(effects)
    effects.sort(key=lambda x: x["p"])
    pairs = []
    g = overall[primary]
    sdp = math.sqrt(g.var()) if g.n > 1 else 0
    if sdp:
        for (a, b), cells in by_pair.items():
            for (va, vb), acc in cells.items():
                if acc.n < 5:
                    continue
                z = (acc.mean() - g.mean()) / (sdp / math.sqrt(acc.n))
                pairs.append({"parametros": [a, b], "valores": [va, vb], "metrica": primary, "n": acc.n,
                              "media": acc.mean(), "z": round(z, 3), "p": _norm_p(z)})
    _bh(pairs)
    pairs.sort(key=lambda x: x["p"])

    # B. correlação entre métricas
    corr = []
    for (a, b), sp in prod.items():
        A, B = overall[a], overall[b]
        if A.n == B.n and A.n > 2 and A.var() > 0 and B.var() > 0:
            cov = (sp - A.s * B.s / A.n) / (A.n - 1)
            r = cov / math.sqrt(A.var() * B.var())
            corr.append({"a": a, "b": b, "r": round(r, 5), "n": A.n})
    corr.sort(key=lambda x: -abs(x["r"]))

    # C. série por concurso × todas as bases
    if progress:
        progress("cruzando eventos por concurso com todas as bases")
    series = _cross_series(e, counts, progress)

    # D. outros cálculos do projeto com parâmetros em comum
    others = []
    if join:
        for other in e.jobs(project):
            if other["id"] == job or other.get("state") != "concluido":
                continue
            o_join = {}
            o_primary = None
            for k, row in enumerate(_iter_rows(e, other["id"])):
                if k >= 3_000_000:
                    break
                calc = {}
                _flatten("", row.get("calculo") or {}, calc)
                mets = _metrics(row.get("resultado"))
                if not mets:
                    continue
                if o_primary is None:
                    gains = [x for x in mets if x.startswith("ganho_")]
                    o_primary = gains[0] if gains else sorted(mets)[0]
                key = tuple((x, calc[x]) for x in sorted(calc) if x in ("ausencia", "janela_curta", "curta", "janela_longa", "longa", "regularizacao", "peso", "grupo"))
                if key in join and o_primary in mets:
                    o_join.setdefault(key, Acc()).add(mets[o_primary])
            common = [k for k in o_join if k in join]
            if len(common) >= 30:
                a = np.array([join[k].mean() for k in common])
                b = np.array([o_join[k].mean() for k in common])
                r, nn = _corr(a, b)
                if r is not None:
                    others.append({"outro_calculo": other.get("filename") or other["id"][:12], "id": other["id"],
                                   "chaves_em_comum": nn, "metrica_deste": primary, "metrica_do_outro": o_primary, "r": round(r, 4)})

    # F. fórmulas que capturam os 6 por período/microperíodo, com contexto astral e financeiro
    seis = None
    if s.get("kind") in ("perfis", "periodos_astrais", "cobertura"):
        if progress:
            progress("identificando fórmulas que capturam os 6 por período e microperíodo")
        try:
            try:
                from . import seis_periodos
            except ImportError:
                import seis_periodos
            seis = seis_periodos.analisar(e, _iter_rows(e, job), progress=progress)
        except Exception as exc:
            seis = {"erro": str(exc)[:400]}

    # G. MRC 0.1.17: grupos de técnicas da Machine_Learning_3 que fecham os 6, por período/microperíodo
    tecnicas = None
    if s.get("kind") in ("perfis", "periodos_astrais", "cobertura"):
        if progress:
            progress("técnicas da Machine_Learning_3: grupos que fecham os 6")
        try:
            try:
                from . import seis_periodos as _sp, tecnicas_legado as _tl, tecnicas_fechamento as _tf
            except ImportError:
                import seis_periodos as _sp, tecnicas_legado as _tl, tecnicas_fechamento as _tf
            _tl.calcular(e.MEGA_DATA, log=lambda *_: None)          # incremental: só concursos novos
            try:
                from . import formulas_ml3 as _fm, formulas_ml3_lab as _fl
            except ImportError:
                import formulas_ml3 as _fm, formulas_ml3_lab as _fl
            _fl.calcular(e.MEGA_DATA, log=lambda *_: None)
            _fm.calcular(e.MEGA_DATA, log=lambda *_: None)
            tecnicas = _tf.analisar(e.MEGA_DATA, _sp.contexto(e)[4],
                                    progress=(lambda m: progress(m)) if progress else None)
        except Exception as exc:
            tecnicas = {"erro": str(exc)[:400]}

    # E. hipóteses computáveis
    hyp = []
    try:
        rep = e.autoquest.report(e, project)
        props = rep.get("propostas", [])
    except Exception:
        props = []
    by_pm = {(x["parametro"], x["metrica"]): x for x in effects}

    def best(param):
        xs = [x for x in effects if x["parametro"] == param and x["metrica"] == primary]
        return xs[0] if xs else None
    conflict = next((c for c in corr if {"ganho_acertos", "ganho_fechamentos"} <= {c["a"], c["b"]}), None)
    dup = sum(c - 1 for c in seen_sets.values() if c > 1)
    for h in props:
        hid = h.get("id", "")
        res = None
        if hid.endswith("metrica_conflito") and conflict:
            res = {"teste": "correlação entre ganho de acertos e ganho de fechamentos", "r": conflict["r"],
                   "leitura": "conflito sustentado" if conflict["r"] < 0 else "sem conflito: tendem a andar juntos"}
        elif hid.endswith("macro_micro"):
            res = {"teste": "efeito de período e microperíodo na métrica principal", "periodo": best("periodo"), "microperiodo": best("microperiodo")}
        elif hid.endswith("astro_incremental"):
            res = {"teste": "efeito do astro e da intensidade na métrica principal", "astro": best("astro"), "intensidade": best("intensidade")}
        elif hid.endswith("redundancia") and seen_sets:
            res = {"teste": "receitas distintas com o mesmo conjunto de concursos fechados", "receitas_redundantes": dup,
                   "conjuntos_distintos": len(seen_sets)}
        elif hid.endswith("seis_evento") and seis and "contextos" in seis:
            res = {"teste": "fórmulas que fecharam os 6 × contexto dos concursos (período de atraso, astros, lua, mês, financeiro)",
                   "formulas": seis["formulas_validas"], "concursos": seis["concursos_com_fechamento"],
                   "contextos_significativos_fdr_5pct": seis["contextos"]["significativos_fdr_5pct"],
                   "melhores": seis["contextos"]["melhores"][:5]}
        elif hid.endswith("periodo_futuro") or hid.endswith("dif_astro") or hid.endswith("seis_evento"):
            top = series.get("achados", [])[:3]
            res = {"teste": "eventos por concurso × colunas das bases (só passado)", "melhores": top} if top else None
        hyp.append({"id": hid, "hipotese": h.get("hipotese"), "testada": res is not None,
                    "resultado": res if res is not None else "não computável com os dados deste cálculo"})

    report = {
        "versao": 1, "projeto": project, "calculo": job, "arquivo": s.get("filename"), "linhas_lidas": n,
        "metrica_principal": primary, "metricas": sorted(overall)[:MAX_METRICS],
        "parametros": {k: len(v) for k, v in axis_values.items()},
        "efeitos_parametros": {"testes": len(effects), "significativos_fdr_5pct": sum(x["q_fdr"] <= .05 for x in effects), "melhores": effects[:40]},
        "efeitos_pares": {"testes": len(pairs), "significativos_fdr_5pct": sum(x["q_fdr"] <= .05 for x in pairs), "melhores": pairs[:40]},
        "correlacao_entre_metricas": corr[:40],
        "eventos_por_concurso_x_bases": series,
        "outros_calculos_do_projeto": others,
        "hipoteses": hyp,
        "seis_por_periodo": seis,
        "tecnicas_legado": tecnicas,
        "segundos": round(time.time() - t0, 1),
        "status_cientifico": "retrospectivo e exploratório; correlação não prova causa. Use q_fdr (Benjamini-Hochberg) como critério; o p por deslocamento circular de cada achado não está corrigido pela escolha dos melhores. Achado só vale depois de confirmado em concursos futuros.",
    }
    return report
