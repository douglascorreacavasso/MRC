"""Cruzamentos automáticos sobre a base única (MRC 0.1.19). Tudo com controle e correção por múltiplos testes.

Divide os concursos avaliáveis em DESCOBERTA (70% mais antigos) e RESERVA (30% finais). Procura na descoberta,
confere na reserva e registra na base de descobertas (descobertas.py), que depois confere nos concursos futuros.

Cruzamentos:
  regra1   "se <detalhe conhecido antes do sorteio> então <alvo>" (lift, binomial, FDR)
  regra2   pares de detalhes (entre os 60 mais fortes de cada alvo)
  mi       informação mútua detalhe × alvo, com 30 embaralhamentos como controle
  recorrencia  alvo no concurso c → alvo em c+k (k = 1..10)
  motivo   sequências de 3–6 concursos de um alvo que se repetem mais que o esperado
  regime   mudança de nível em séries (massa, taxas de fechamento) — segmentação binária com embaralhamento
  dificeis perfil dos concursos que nada fechou (é regra1/regra2 com o alvo "não fechado")
Alvos: fechado por qualquer fonte / pelas levas / por ≤3 técnicas, cabe em 20 nos perfis de referência, faixa ótima do
ranking, quântico T30 pool 36, acumulou e cada uma das 60 dezenas.
Também grava o relatório completo (inclusive o que NÃO passou) em automatico/padroes_ultimo.json.
"""
import json
import math
import time
from pathlib import Path

import numpy as np

FRACAO_DESCOBERTA = 0.7
SUPORTE_MIN = 25
INICIO_AVALIAVEL = 301


def _bh(p):
    p = np.asarray(p, float)
    n = len(p)
    if not n:
        return p
    o = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for r in range(n, 0, -1):
        i = o[r - 1]
        prev = min(prev, p[i] * n / r)
        q[i] = prev
    return q


def _binom_p(k, n, p, sentido):
    from scipy.stats import binom
    k, n = np.asarray(k), np.asarray(n)
    if sentido > 0:
        return binom.sf(k - 1, n, p)
    return binom.cdf(k, n, p)


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def preparar(rows):
    """Matriz de preditores (one-hot de detalhes pre_) e alvos (pos_). Numéricos viram quintis."""
    rows = [r for r in rows if int(r["concurso"]) >= INICIO_AVALIAVEL]
    ks = np.array([int(r["concurso"]) for r in rows])
    n = len(rows)
    corte = int(n * FRACAO_DESCOBERTA)
    cols = [c for c in rows[0] if c.startswith("pre_")]
    feats, nomes, defin = [], [], []
    for c in cols:
        vals = [r.get(c, "") for r in rows]
        nums = [_num(v) for v in vals]
        ok = [x for x in nums if x is not None]
        distintos = len(set(vals) - {""})
        if distintos < 2:
            continue
        if len(ok) > 0.5 * n and distintos > 12:
            base = np.array([x for x in nums[:corte] if x is not None])
            if len(base) < 50:
                continue
            cortes = np.unique(np.quantile(base, [0.2, 0.4, 0.6, 0.8]))
            arr = np.array([np.nan if x is None else x for x in nums])
            faixa = np.where(np.isnan(arr), -1, np.searchsorted(cortes, arr, side="right"))
            for b in range(len(cortes) + 1):
                m = faixa == b
                if m[:corte].sum() >= SUPORTE_MIN:
                    feats.append(m)
                    lo = -math.inf if b == 0 else float(cortes[b - 1])
                    hi = math.inf if b == len(cortes) else float(cortes[b])
                    nomes.append(f"{c} em quintil {b + 1}")
                    defin.append({"col": c, "min": lo, "max": hi})
        else:
            for v in sorted(set(vals) - {""}):
                m = np.array([x == v for x in vals])
                if m[:corte].sum() >= SUPORTE_MIN and (~m[:corte]).sum() >= SUPORTE_MIN:
                    feats.append(m)
                    nomes.append(f"{c} = {v}")
                    defin.append({"col": c, "igual": v})
    X = np.array(feats, dtype=bool).T if feats else np.zeros((n, 0), bool)

    def col(c):
        return [r.get(c, "") for r in rows]
    alvos = {}
    alvos["fechado_qualquer"] = np.array([v == "1" for v in col("pos_fechado_qualquer")])
    alvos["nao_fechado"] = ~alvos["fechado_qualquer"]
    alvos["fechado_levas"] = np.array([v == "1" for v in col("pos_fechado_levas")])
    alvos["fechado_ate_3_tecnicas"] = np.array([(_num(v) or 9) <= 3 for v in col("pos_tecnicas_k_min")])
    alvos["cabe_em_20_algum_perfil"] = np.array([(_num(v) or 0) > 0 for v in col("pos_cabe_em_20_perfis")])
    fx = [_num(v) for v in col("pos_faixa_otima20_mediana")]
    for lo, hi in ((0, 9), (10, 19), (20, 29), (30, 40)):
        alvos[f"faixa_otima_{lo}_{hi}"] = np.array([x is not None and lo <= x <= hi for x in fx])
    alvos["quantico_T30_pool36"] = np.array([v == "1" for v in col("pos_quant_T30_fecha_36")])
    alvos["acumulou"] = np.array([v in ("1", "1.0") for v in col("pos_acumulou")])
    # 0.1.22: o povo como alvo (o que astros, calendário e períodos fazem com as massas) e os abertos de antes da leva nova
    alvos["massa_alta"] = np.array([v == "1" for v in col("pos_mq_massa_alta")])
    alvos["povo_alto"] = np.array([v == "1" for v in col("pos_mq_povo_alto")])
    alvos["nao_fechado_sem_mq"] = np.array([v == "0" for v in col("pos_fechado_sem_mq")])
    for d in range(1, 61):
        alvos[f"dezena_{d:02d}"] = np.array([v == "1" for v in col(f"pos_dezena_{d:02d}")])
    alvos = {k: v for k, v in alvos.items() if 10 <= v[:corte].sum() <= corte - 10}
    alvo_def = {k: k for k in alvos}
    return {"ks": ks, "corte": corte, "X": X, "nomes": nomes, "defin": defin, "alvos": alvos, "alvo_def": alvo_def}


def _regras1(P):
    X, corte = P["X"], P["corte"]
    Xd, Xr = X[:corte], X[corte:]
    sd, sr = Xd.sum(axis=0), Xr.sum(axis=0)
    testes = []
    for nome, y in P["alvos"].items():
        yd, yr = y[:corte], y[corte:]
        pd_, pr = yd.mean(), yr.mean() if len(yr) else 0
        kd = (Xd & yd[:, None]).sum(axis=0)
        kr = (Xr & yr[:, None]).sum(axis=0)
        lift = (kd / np.maximum(sd, 1)) / max(pd_, 1e-9)
        sentido = np.where(lift >= 1, 1, -1)
        p = np.where(sentido > 0, _binom_p(kd, sd, pd_, 1), _binom_p(kd, sd, pd_, -1))
        for j in range(X.shape[1]):
            testes.append({"alvo": nome, "j": j, "n": int(sd[j]), "k": int(kd[j]), "base": float(pd_), "lift": float(lift[j]),
                           "sentido": int(sentido[j]), "p": float(min(1.0, 2 * p[j])),
                           "nr": int(sr[j]), "kr": int(kr[j]), "base_r": float(pr)})
    return testes


def _regras2(P, testes1, top=40):
    X, corte = P["X"], P["corte"]
    por_alvo = {}
    for t in testes1:
        por_alvo.setdefault(t["alvo"], []).append(t)
    testes = []
    for nome, ts in por_alvo.items():
        if nome.startswith("dezena_"):
            continue
        y = P["alvos"][nome]
        yd, yr = y[:corte], y[corte:]
        pd_, pr = yd.mean(), yr.mean() if len(yr) else 0
        js = [t["j"] for t in sorted(ts, key=lambda t: t["p"])[:top]]
        lift1 = {t["j"]: t["lift"] for t in ts}
        for a in range(len(js)):
            for b in range(a + 1, len(js)):
                ja, jb = js[a], js[b]
                if P["defin"][ja]["col"] == P["defin"][jb]["col"]:
                    continue
                m = X[:, ja] & X[:, jb]
                n = int(m[:corte].sum())
                if n < SUPORTE_MIN:
                    continue
                k = int((m[:corte] & yd).sum())
                lift = (k / n) / max(pd_, 1e-9)
                s = 1 if lift >= 1 else -1
                # só interessa o par que vai além de cada detalhe sozinho (senão é a regra de 1 repetida)
                if s > 0 and lift <= max(lift1[ja], lift1[jb]) * 1.05:
                    continue
                if s < 0 and lift >= min(lift1[ja], lift1[jb]) * 0.95:
                    continue
                p = float(min(1.0, 2 * _binom_p(k, n, pd_, s)))
                testes.append({"alvo": nome, "j": (ja, jb), "n": n, "k": k, "base": float(pd_), "lift": lift, "sentido": s,
                               "p": p, "nr": int(m[corte:].sum()), "kr": int((m[corte:] & yr).sum()), "base_r": float(pr)})
    return testes


def _mi(a, b):
    n = len(a)
    ua, ia = np.unique(a, return_inverse=True)
    ub, ib = np.unique(b, return_inverse=True)
    t = np.zeros((len(ua), len(ub)))
    np.add.at(t, (ia, ib), 1)
    p = t / n
    pa, pb = p.sum(1, keepdims=True), p.sum(0, keepdims=True)
    nz = p > 0
    return float((p[nz] * np.log(p[nz] / (pa @ pb)[nz])).sum())


def _mutua(P, rows_cols, rng):
    corte = P["corte"]
    res = []
    alvos = {k: v for k, v in P["alvos"].items() if not k.startswith("dezena_")}
    for c, arr in rows_cols.items():
        for nome, y in alvos.items():
            obs = _mi(arr[:corte], y[:corte])
            ctrl = [_mi(rng.permutation(arr[:corte]), y[:corte]) for _ in range(30)]
            p = (1 + sum(x >= obs for x in ctrl)) / 31
            res.append({"col": c, "alvo": nome, "mi": obs, "controle": float(np.mean(ctrl)), "p": p,
                        "mi_reserva": _mi(arr[corte:], y[corte:]) if len(y) > corte else None})
    return res


def _recorrencia(P):
    res = []
    corte = P["corte"]
    for nome, y in P["alvos"].items():
        if nome.startswith("dezena_"):
            continue
        yd = y[:corte]
        p = yd.mean()
        for k in range(1, 11):
            a, b = yd[:-k], yd[k:]
            n = int(a.sum())
            if n < SUPORTE_MIN:
                continue
            h = int((a & b).sum())
            lift = (h / n) / max(p, 1e-9)
            s = 1 if lift >= 1 else -1
            pv = float(min(1.0, 2 * _binom_p(h, n, p, s)))
            yr = y[corte:]
            nr = int(yr[:-k].sum()) if len(yr) > k else 0
            hr = int((yr[:-k] & yr[k:]).sum()) if len(yr) > k else 0
            res.append({"alvo": nome, "k": k, "n": n, "h": h, "lift": lift, "p": pv, "sentido": s, "nr": nr, "hr": hr,
                        "base_r": float(yr.mean()) if len(yr) else 0})
    return res


def _motivos(P):
    from scipy.stats import poisson
    res = []
    corte = P["corte"]
    for nome in ("fechado_qualquer", "fechado_levas", "fechado_ate_3_tecnicas", "cabe_em_20_algum_perfil", "acumulou"):
        y = P["alvos"].get(nome)
        if y is None:
            continue
        yd = y[:corte].astype(int)
        p1 = yd.mean()
        for L in range(3, 7):
            cont = {}
            for i in range(len(yd) - L + 1):
                t = tuple(yd[i:i + L])
                cont[t] = cont.get(t, 0) + 1
            tot = len(yd) - L + 1
            for t, c in cont.items():
                esp = tot * np.prod([p1 if x else 1 - p1 for x in t])
                pv = float(poisson.sf(c - 1, esp)) if c > esp else float(poisson.cdf(c, esp))
                res.append({"alvo": nome, "motivo": "".join(map(str, t)), "obs": c, "esperado": round(float(esp), 2),
                            "p": min(1.0, 2 * pv)})
    return res


def _regime(series, rng, maxcp=4):
    """Segmentação binária pela maior mudança de média; p por 200 embaralhamentos."""
    out = []

    def melhor(x):
        n = len(x)
        if n < 60:
            return None, 0
        c = np.cumsum(x)
        tot = c[-1]
        i = np.arange(20, n - 20)
        esq = c[i - 1] / i
        dir_ = (tot - c[i - 1]) / (n - i)
        stat = np.abs(esq - dir_) * np.sqrt(i * (n - i) / n)
        j = int(np.argmax(stat))
        return int(i[j]), float(stat[j])
    for nome, x in series.items():
        x = np.asarray(x, float)
        if np.nanstd(x) == 0:
            continue
        segs = [(0, len(x))]
        for _ in range(maxcp):
            novo = []
            achou = False
            for a, b in segs:
                pos, st = melhor(x[a:b])
                if pos is None:
                    novo.append((a, b))
                    continue
                ctrl = [melhor(rng.permutation(x[a:b]))[1] for _ in range(200)]
                p = (1 + sum(c >= st for c in ctrl)) / 201
                if p < 0.01:
                    out.append({"serie": nome, "indice": a + pos, "estatistica": st, "p": p,
                                "media_antes": float(x[a:a + pos].mean()), "media_depois": float(x[a + pos:b].mean())})
                    novo += [(a, a + pos), (a + pos, b)]
                    achou = True
                else:
                    novo.append((a, b))
            segs = novo
            if not achou:
                break
    return out


def rodar(e, log=print):
    t0 = time.time()
    try:
        from . import base_concursos as bc, descobertas as dc
    except ImportError:
        import base_concursos as bc
        import descobertas as dc
    rows = bc.carregar(e)
    P = preparar(rows)
    ks, corte = P["ks"], P["corte"]
    ultimo = int(ks[-1])
    rng = np.random.default_rng(19)
    achados, relatorio = [], {"concursos": len(ks), "descoberta_ate": int(ks[corte - 1]), "reserva_de": int(ks[corte]),
                              "preditores": len(P["nomes"]), "alvos": len(P["alvos"])}

    def estado_por_reserva(nr, kr, base_r, sentido):
        if nr < 10:
            return "candidata", None
        pr = float(_binom_p(kr, nr, base_r, sentido))
        ok = (kr / nr - base_r) * sentido > 0
        return ("confirmada_reserva" if ok and pr < 0.05 else "candidata" if ok else "caiu"), pr

    # regras de 1 e 2 detalhes
    t1 = _regras1(P)
    t2 = _regras2(P, t1)
    todos = t1 + t2
    q = _bh([t["p"] for t in todos])
    for t, qq in zip(todos, q):
        t["q"] = float(qq)
    relatorio["regras_testadas"] = len(todos)
    relatorio["regras_fdr_5pct"] = int((q < 0.05).sum())
    for t in sorted(todos, key=lambda t: t["q"]):
        if t["q"] >= 0.05:
            break
        js = t["j"] if isinstance(t["j"], tuple) else (t["j"],)
        se = [P["defin"][j] for j in js]
        estado, pr = estado_por_reserva(t["nr"], t["kr"], t["base_r"], t["sentido"])
        achados.append({"tipo": "regra2" if len(js) == 2 else "regra1",
                        "descricao": f"se {' e '.join(P['nomes'][j] for j in js)} → {t['alvo']} "
                                     f"{'mais' if t['sentido'] > 0 else 'menos'} frequente (lift {t['lift']:.2f})",
                        "regra": {"se": se, "alvo": t["alvo"], "sentido": t["sentido"], "base": t["base"]},
                        "descoberta": {"n": t["n"], "k": t["k"], "lift": round(t["lift"], 3), "p": t["p"], "q": t["q"]},
                        "reserva": {"n": t["nr"], "k": t["kr"], "base": t["base_r"], "p": pr}, "estado": estado})
    relatorio["melhores_regras_mesmo_sem_passar"] = [
        {"se": " e ".join(P["nomes"][j] for j in (t["j"] if isinstance(t["j"], tuple) else (t["j"],))), "alvo": t["alvo"],
         "lift": round(t["lift"], 3), "n": t["n"], "p": t["p"], "q": t["q"]} for t in sorted(todos, key=lambda t: t["p"])[:40]]
    # informação mútua (detalhes categóricos/quintis por coluna)
    cols = {}
    for j, d in enumerate(P["defin"]):
        cols.setdefault(d["col"], np.zeros(len(ks), int))
        cols[d["col"]][P["X"][:, j]] = j + 1
    mi = _mutua(P, cols, rng)
    qm = _bh([m["p"] for m in mi])
    relatorio["mi_testes"] = len(mi)
    relatorio["mi_fdr_5pct"] = int((qm < 0.05).sum())
    for m, qq in zip(mi, qm):
        if qq < 0.05:
            achados.append({"tipo": "mi", "descricao": f"{m['col']} carrega informação sobre {m['alvo']} (MI {m['mi']:.4f} vs controle {m['controle']:.4f})",
                            "regra": {"mi_col": m["col"], "alvo": m["alvo"]}, "descoberta": {**m, "q": float(qq)},
                            "reserva": {"mi": m["mi_reserva"]}, "estado": "candidata"})
    relatorio["melhores_mi"] = sorted(mi, key=lambda m: m["p"])[:20]
    # recorrência
    rec = _recorrencia(P)
    qr = _bh([r["p"] for r in rec])
    for r, qq in zip(rec, qr):
        if qq < 0.05:
            estado, pr = estado_por_reserva(r["nr"], r["hr"], r["base_r"], r["sentido"])
            achados.append({"tipo": "recorrencia", "descricao": f"{r['alvo']} em c → {r['alvo']} em c+{r['k']} (lift {r['lift']:.2f})",
                            "regra": {"recorrencia": r["alvo"], "k": r["k"], "sentido": r["sentido"]},
                            "descoberta": {**r, "q": float(qq)}, "reserva": {"p": pr}, "estado": estado})
    relatorio["recorrencia_testes"] = len(rec)
    relatorio["recorrencia_fdr_5pct"] = int((qr < 0.05).sum())
    # motivos
    mot = _motivos(P)
    qmo = _bh([m["p"] for m in mot])
    relatorio["motivos_testes"] = len(mot)
    relatorio["motivos_fdr_5pct"] = int((qmo < 0.05).sum())
    for m, qq in zip(mot, qmo):
        if qq < 0.05:
            achados.append({"tipo": "motivo", "descricao": f"sequência {m['motivo']} de {m['alvo']}: {m['obs']} vezes (esperado {m['esperado']})",
                            "regra": {"motivo": m["motivo"], "alvo": m["alvo"]}, "descoberta": {**m, "q": float(qq)},
                            "reserva": None, "estado": "candidata"})
    # regimes: só nas séries concurso a concurso (sem médias móveis), onde o embaralhamento é um controle válido
    series = {}
    for nome in ("fechado_qualquer", "fechado_ate_3_tecnicas", "cabe_em_20_algum_perfil", "acumulou", "quantico_T30_pool36"):
        if nome in P["alvos"]:
            series[nome] = P["alvos"][nome].astype(float)
    reg = _regime(series, rng)
    for r in reg:
        r["concurso"] = int(ks[min(r["indice"], len(ks) - 1)])
        achados.append({"tipo": "regime", "descricao": f"{r['serie']} muda de nível no concurso {r['concurso']} "
                                                       f"({r['media_antes']:.3f} → {r['media_depois']:.3f})",
                        "regra": {"regime": r["serie"], "concurso": r["concurso"]}, "descoberta": r, "reserva": None,
                        "estado": "candidata"})
    relatorio["regimes"] = reg
    novos = dc.registrar(e, achados, ultimo)
    mudou = dc.reavaliar(e, lambda regra, depois: avaliar_regra(P, rows, regra, depois))
    relatorio.update({"achados": len(achados), "novos_registrados": novos, "mudaram_de_estado": mudou,
                      "segundos": round(time.time() - t0, 1), "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S")})
    pasta = Path(e.MEGA_DATA) / "automatico"
    (pasta / "padroes_ultimo.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    log(f"cruzamentos automáticos: {len(achados)} achados ({novos} novos), {mudou} mudaram de estado")
    return relatorio


def _casa(defin, r):
    v = r.get(defin["col"], "")
    if "igual" in defin:
        return v == defin["igual"]
    x = _num(v)
    return x is not None and defin["min"] < x <= defin["max"] if defin["min"] != -math.inf else (x is not None and x <= defin["max"])


def avaliar_regra(P, rows, regra, depois_de):
    """Mede a regra só nos concursos POSTERIORES ao registro."""
    fut = [r for r in rows if int(r["concurso"]) > int(depois_de)]
    if not fut or "se" not in regra:
        return None
    alvo = regra["alvo"]

    def y(r):
        if alvo.startswith("dezena_"):
            return r.get("pos_dezena_" + alvo.split("_")[1]) == "1"
        m = {"fechado_qualquer": lambda r: r.get("pos_fechado_qualquer") == "1",
             "nao_fechado": lambda r: r.get("pos_fechado_qualquer") != "1",
             "fechado_levas": lambda r: r.get("pos_fechado_levas") == "1",
             "fechado_ate_3_tecnicas": lambda r: (_num(r.get("pos_tecnicas_k_min")) or 9) <= 3,
             "cabe_em_20_algum_perfil": lambda r: (_num(r.get("pos_cabe_em_20_perfis")) or 0) > 0,
             "quantico_T30_pool36": lambda r: r.get("pos_quant_T30_fecha_36") == "1",
             "acumulou": lambda r: r.get("pos_acumulou") in ("1", "1.0"),
             "massa_alta": lambda r: r.get("pos_mq_massa_alta") == "1",
             "povo_alto": lambda r: r.get("pos_mq_povo_alto") == "1",
             "nao_fechado_sem_mq": lambda r: r.get("pos_fechado_sem_mq") == "0"}
        if alvo in m:
            return m[alvo](r)
        if alvo.startswith("faixa_otima_"):
            lo, hi = map(int, alvo.split("_")[2:4])
            x = _num(r.get("pos_faixa_otima20_mediana"))
            return x is not None and lo <= x <= hi
        return False
    sel = [r for r in fut if all(_casa(d, r) for d in regra["se"])]
    n = len(sel)
    if not n:
        return {"n": 0, "acertos": 0, "p": 1.0, "sentido_ok": True}
    k = sum(1 for r in sel if y(r))
    base = regra.get("base", 0.5)
    s = regra.get("sentido", 1)
    p = float(_binom_p(k, n, base, s))
    return {"n": n, "acertos": k, "taxa": k / n, "taxa_base": base, "p": p, "sentido_ok": (k / n - base) * s >= 0}
