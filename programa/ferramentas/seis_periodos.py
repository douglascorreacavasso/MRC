"""Fórmulas que capturam os 6 números, agrupadas por período e microperíodo (MRC 0.1.16).

Para os resultados de um cálculo concluído:
  1. Seleciona as fórmulas (receitas) que fecharam os 6 números em grupos pequenos (até 20 dezenas por padrão;
     24 opcional) e recupera os concursos exatos de cada fechamento:
       - catálogo de períodos astrais (leva 4): direto dos bits gravados no resultado;
       - catálogos de perfis (levas 2 e 3): recalcula a fórmula com o mesmo motor da leva e confere
         a contagem com a gravada (fórmula que não bate é descartada e informada).
  2. Agrupa:
       - por fórmula (parâmetros, grupo, concursos fechados);
       - por período e microperíodo da fórmula (leva 4) e pelo período de atraso do concurso
         (regime 0/1/2 e microperíodo do regime, nas levas 2 e 3);
       - por contexto do concurso: setor (signo de 30°) de cada um dos 10 astros, fase da lua,
         regime de atraso, mês, e dados financeiros quando existem (acumulou, arrecadação, prêmios);
       - por concurso: quantas fórmulas fecharam aquele concurso (consenso) e seu contexto.
  3. Para cada contexto, compara a fração de fechamentos com a fração de concursos naquele contexto
     (razão "lift" e teste binomial com FDR de Benjamini-Hochberg).
"""
import csv
import math
from collections import Counter, defaultdict

import numpy as np

try:
    from . import periodos_mega as periodos
except ImportError:
    import periodos_mega as periodos

GRUPOS_PADRAO = (12, 16, 20)
MAX_FORMULAS_RECALCULO = 20000
MIN_FECHAMENTOS = {6: 1, 12: 1, 16: 2, 20: 3, 24: 10}


def _legacy():
    try:
        from . import mrc_duas_levas as legacy
    except ImportError:
        import mrc_duas_levas as legacy
    return legacy


SIGNOS = 12
CALDEU = ["Saturno", "Júpiter", "Marte", "Sol", "Vênus", "Mercúrio", "Lua"]
REGENTE_DIA = {"domingo": "Sol", "segunda": "Lua", "terça": "Marte", "terca": "Marte", "quarta": "Mercúrio",
               "quinta": "Júpiter", "sexta": "Vênus", "sábado": "Saturno", "sabado": "Saturno"}
LAT_SP, LON_SP = -23.55, -46.63     # local de referência: São Paulo (sorteios históricos variaram de cidade)


def _asc_mc(jd_ut, lat=LAT_SP, lon=LON_SP):
    """Ascendente e Meio do Céu (graus eclípticos) pelo tempo sidéreo local."""
    t = jd_ut - 2451545.0
    gmst = (280.46061837 + 360.98564736629 * t) % 360
    ramc = math.radians((gmst + lon) % 360)
    eps = math.radians(23.4393 - 0.0000004 * t)
    phi = math.radians(lat)
    asc = math.degrees(math.atan2(math.cos(ramc), -(math.sin(ramc) * math.cos(eps) + math.tan(phi) * math.sin(eps)))) % 360
    mc = math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps))) % 360
    return asc, mc


def _horarios(e, ctx):
    """Signos ao longo do dia do sorteio: ascendente/MC na hora do sorteio, ascendente em cada hora do dia,
    regente do dia e da hora planetária (aproximada: nascer do sol às 6h, horas iguais)."""
    path = periodos.source_path(e, "astral_mega_tabela.csv", "pesquisas/ASTRAL_X_MEGA/entrada_astral/astral_mega_tabela.csv")
    if not path:
        return
    for row in csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"):
        try:
            k = int(row["concurso"])
            jd = float(row["jd_ut"])
            fuso = float(row.get("fuso_usado") or -3)
            hh, mm = (int(x) for x in row.get("hora_usada", "20:00").split(":"))
        except (KeyError, ValueError):
            continue
        c = ctx.get(k)
        if c is None:
            continue
        asc, mc = _asc_mc(jd)
        c["ascendente_signo"] = int(asc // 30)
        c["ascendente_decanato"] = int(asc // 10) % 3
        c["mc_signo"] = int(mc // 30)
        meia_noite_local = jd - (hh + mm / 60) / 24
        for h in range(0, 24, 2):
            a, _ = _asc_mc(meia_noite_local + h / 24)
            c[f"asc_{h:02d}h"] = int(a // 30)
        dia = (row.get("dia_semana") or "").strip().lower()
        regente = REGENTE_DIA.get(dia)
        if regente:
            c["regente_dia"] = regente
            horas_desde_nascer = (hh + mm / 60) - 6
            idx = (CALDEU.index(regente) + int(horas_desde_nascer)) % 7
            c["regente_hora_aprox"] = CALDEU[idx]
        c["dia_semana"] = dia
    # MRC 0.1.17: concursos depois da tabela astral (2930+) usam a data do legado, 20:00 de São Paulo (UTC-3)
    import datetime as _dt
    dias = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
    for k, r in _ler_legado(e, "datas_concursos.csv").items():
        c = ctx.get(k)
        if c is None or "ascendente_signo" in c or not r.get("data"):
            continue
        d = _dt.date.fromisoformat(r["data"])
        jd = d.toordinal() + 1721424.5 + 23 / 24          # 20:00 em SP = 23:00 UT
        asc, mc = _asc_mc(jd)
        c["ascendente_signo"] = int(asc // 30)
        c["ascendente_decanato"] = int(asc // 10) % 3
        c["mc_signo"] = int(mc // 30)
        for h in range(0, 24, 2):
            a, _ = _asc_mc(jd - 20 / 24 + h / 24)
            c[f"asc_{h:02d}h"] = int(a // 30)
        dia = dias[d.weekday()]
        regente = REGENTE_DIA[dia]
        c["regente_dia"] = regente
        c["regente_hora_aprox"] = CALDEU[(CALDEU.index(regente) + 14) % 7]
        c["dia_semana"] = dia


def contexto(e):
    """Contexto de cada concurso avaliável: astros (setor de 30°), regime de atraso, lua, mês, financeiro."""
    legacy = _legacy()
    ids, draws, ages, atrasadas, regimes, sectors, events, meta = periodos.read_source(
        e, legacy, {k: r["data"] for k, r in _ler_legado(e, "datas_concursos.csv").items() if r.get("data")})      # 0.1.26
    ctx = {}
    for i, ev in enumerate(events):
        if not ev["avaliavel"]:
            continue
        c = {"regime_atraso": ev["regime_atraso"], "atrasadas_10+": int(atrasadas[i])}
        for astro, s in ev["setores"].items():
            c[f"setor_{astro}"] = s
        ca = ev.get("contexto_astral") or {}
        for k in ("lua_fase", "lua_fase_angulo", "lua_signo", "sol_signo"):
            if k in ca:
                c[k] = ca[k]
        if ev.get("data"):
            c["mes"] = int(str(ev["data"])[5:7])
        # todos os detalhes astrológicos do dia (signo, grau, retrógrado, dignidade, aspectos, lua, calendários)
        for col, val in ca.items():
            if col == "concurso" or val in (None, ""):
                continue
            if col.endswith(("_lon", "_vel")):
                continue
            if col.endswith("_grau"):
                try:
                    c[col.replace("_grau", "_decanato")] = int(float(val) // 10)
                except ValueError:
                    pass
                continue
            c[col] = val
        d = draws[i]
        dez = np.flatnonzero(d) + 1
        c["soma_faixa_20"] = int(dez.sum() // 20)
        c["pares"] = int((dez % 2 == 0).sum())
        c["baixas_1_30"] = int((dez <= 30).sum())
        c["consecutivas"] = int((np.diff(dez) == 1).sum())
        c["finais_distintos"] = len(set(int(x) % 10 for x in dez))
        ctx[ev["concurso"]] = c
    _horarios(e, ctx)
    if not _legado(e, ctx):
        fin = e.MEGA_DATA / "entradas/real/sorteios_caixa_detalhe.csv"
        if fin.is_file():
            for row in csv.DictReader(fin.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"):
                k = int(row["concurso"])
                if k in ctx:
                    c = ctx[k]
                    c["acumulou"] = int(row["acumulou"])
                    for col in ("arrecadado", "premio_5", "premio_4", "ganhadores_5", "ganhadores_4"):
                        try:
                            c[col] = float(row[col])
                        except (TypeError, ValueError):
                            pass
    return ids, draws, ages, atrasadas, ctx


# ---- MRC 0.1.17: dados da pasta antiga do Mega (financeiro completo, ordem de saída, Lua 20h SP, calendário, técnicas)
def _ler_legado(e, nome):
    p = e.MEGA_DATA / "entradas/real/legado" / nome
    if not p.is_file():
        return {}
    return {int(r["concurso"]): r for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines(), delimiter=";")}


def _f(x):
    try:
        v = float(str(x).replace(",", "."))
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _quintil(valores):
    """Devolve função valor -> faixa 1..5 pelos quintis de todos os concursos com dado."""
    vs = sorted(v for v in valores if v is not None)
    if len(vs) < 50:
        return lambda v: None
    cortes = [vs[int(len(vs) * q / 5)] for q in range(1, 5)]
    return lambda v: None if v is None else 1 + sum(v > c for c in cortes)


def _legado(e, ctx):
    fin = _ler_legado(e, "financeiro_completo.csv")
    if not fin:
        return False
    ks = list(ctx)
    q = {col: _quintil(_f(fin[k].get(col)) for k in fin) for col in ("arrecadado", "valor_acumulado", "estimativa_proximo", "premio_5", "premio_4")}
    for k in ks:
        r = fin.get(k)
        if not r:
            continue
        c = ctx[k]
        ac = _f(r.get("acumulou"))
        if ac is not None:
            c["acumulou"] = int(ac)
        g6 = _f(r.get("ganhadores_6"))
        if g6 is not None:
            c["fin_ganhadores_6"] = min(int(g6), 2)          # 0, 1, 2 = dois ou mais
        seg = _f(r.get("acumulados_seguidos"))
        if seg is not None:
            c["fin_acumulados_seguidos"] = int(seg) if seg < 3 else (3 if seg < 6 else 6)
        for col, qf in q.items():
            v = _f(r.get(col))
            if v is not None:
                c[col] = v                                     # valor bruto (fica fora dos testes de categoria)
                c[f"fin_{col}_quintil"] = qf(v)
        for col in ("local_sorteio", "cidade_sorteio"):
            if r.get(col):
                c[f"fin_{col}"] = r[col].strip().upper()
        uf = (r.get("uf_ganhador") or "").split("|")[0].strip().upper()
        if uf:
            c["fin_uf_ganhador"] = uf
        ordem = [int(x) for x in (r.get("ordem_saida") or "").split()]
        if len(ordem) == 6:
            c["ordem_1a_bola_dezena"] = (ordem[0] - 1) // 10       # 0..5 = linha do volante
            c["ordem_6a_bola_dezena"] = (ordem[-1] - 1) // 10
            c["ordem_subidas"] = sum(b > a for a, b in zip(ordem, ordem[1:]))
            c["ordem_1a_bola_par"] = int(ordem[0] % 2 == 0)
    lua = _ler_legado(e, "lua_sp_20h.csv")
    dist_q = _quintil(_f(r.get("lua_distancia_km")) for r in lua.values())
    for k in ks:
        r = lua.get(k)
        if not r or not r.get("lua_altitude"):
            continue
        c = ctx[k]
        alt, az, il = _f(r["lua_altitude"]), _f(r.get("lua_azimute")), _f(r.get("lua_iluminacao"))
        if alt is not None:
            c["lua20h_acima_horizonte"] = int(alt > 0)
            c["lua20h_altitude_faixa30"] = int((alt + 90) // 30)
        if az is not None:
            c["lua20h_azimute_setor45"] = int(az % 360 // 45)
        if il is not None:
            c["lua20h_iluminacao_faixa25"] = min(int(il // 25), 3)
        c["lua20h_distancia_quintil"] = dist_q(_f(r.get("lua_distancia_km")))
        for col in ("lua_estado_orbital", "lua_fase_detalhada", "lua_signo_20h"):
            if r.get(col):
                c[col.replace("lua_", "lua20h_", 1)] = r[col]
    cal = _ler_legado(e, "calendario_doug.csv")
    for k in ks:
        r = cal.get(k)
        if not r or not r.get("data"):
            continue
        c = ctx[k]
        for col, v in r.items():
            if col in ("concurso", "data", "dia_do_ano", "semana_iso") or v in (None, ""):
                continue
            c["cal_" + col] = v
    tec = _ler_legado(e, "tecnicas_cn.csv")
    for k in ks:
        r = tec.get(k)
        if not r:
            continue
        acertos = [int(float(v)) for col, v in r.items() if col.startswith("c_") and v not in ("", None)]
        if acertos:
            c = ctx[k]
            n3 = sum(a >= 3 for a in acertos)
            c["tecnicas_com_3_ou_mais"] = n3 if n3 < 3 else 3
            c["tecnicas_melhor_acerto"] = max(acertos)
    return True


def _bits(raw, n):
    import base64
    import zlib
    b = np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(raw)), dtype=np.uint8), bitorder="little")
    return b[:n].astype(bool)


def selecionar(rows, grupos=GRUPOS_PADRAO, minimo=None, limite=MAX_FORMULAS_RECALCULO):
    """Fórmulas com fechamento em grupos pequenos, das que mais fecharam para as que menos."""
    minimo = {**MIN_FECHAMENTOS, **(minimo or {})}
    sel = []
    for row in rows:
        c, r = row.get("calculo") or {}, row.get("resultado") or {}
        g = c.get("grupo")
        f = r.get("fechamentos", 0)
        if g in grupos and f >= minimo.get(g, 1):
            sel.append({"id": row.get("id"), "calculo": c, "grupo": g, "fechamentos": f,
                        "fechamentos_controle": r.get("fechamentos_controle"),
                        "bits": r.get("fechamentos_bits"), "inicio": r.get("inicio_concurso"),
                        "casos": r.get("casos_seis")})
    sel.sort(key=lambda x: (-x["fechamentos"] / max(1, math.comb(x["grupo"], 6)), x["grupo"]))
    return sel[:limite]


def concursos_fechados(sel, ids, draws, ages, atrasadas, progress=None):
    """Concursos exatos em que cada fórmula fechou os 6. Recalcula levas 2/3; lê bits da leva 4."""
    legacy = _legacy()
    warm = 300
    eval_ids = np.asarray(ids[warm:])
    desenhos = draws[warm:]
    por_chave = defaultdict(list)
    for s in sel:
        if s.get("bits") is not None:
            n = len(eval_ids)
            mask = _bits(s["bits"], n)
            s["concursos"] = [int(k) for k in eval_ids[mask]]
            continue
        if s.get("casos"):
            s["concursos"] = list(s["casos"])
            continue
        c = s["calculo"]
        chave = (c["ausencia"], c["janela_curta"], c["janela_longa"], c["regularizacao"], c["peso"])
        por_chave[chave].append(s)
    bases, cache = {}, {}
    descartadas = 0
    for i, (chave, itens) in enumerate(sorted(por_chave.items())):
        a, curta, longa, reg, peso = chave
        third = peso > 10
        score, _ = legacy.pontuar(draws, ages, atrasadas, a, curta, longa, reg, peso, third, bases, cache)
        ordem = np.argsort(-score[warm:], axis=1, kind="stable")[:, :44]
        hits = np.cumsum(np.take_along_axis(desenhos, ordem, axis=1), axis=1, dtype=np.int16)
        for s in itens:
            fech = hits[:, s["grupo"] - 1] == 6
            if int(fech.sum()) != s["fechamentos"]:
                s["concursos"] = None
                descartadas += 1
                continue
            s["concursos"] = [int(k) for k in eval_ids[fech]]
        if progress and i % 200 == 0:
            progress(f"recalculando fórmulas: {i}/{len(por_chave)}")
    return descartadas


def _bh(items):
    m = len(items)
    order = sorted(range(m), key=lambda i: items[i]["p"])
    prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        prev = min(prev, items[i]["p"] * m / rank)
        items[i]["q_fdr"] = prev
    return items


def _binom_sf(k, n, p):
    from scipy.stats import binom
    return float(binom.sf(k - 1, n, p))


def agrupar(sel, ctx):
    validas = [s for s in sel if s.get("concursos")]
    eventos = Counter()
    formulas_por_concurso = defaultdict(list)
    por_grupo = Counter()
    for s in validas:
        for k in s["concursos"]:
            if k in ctx:
                eventos[k] += 1
                formulas_por_concurso[k].append(s["id"])
        por_grupo[s["grupo"]] += 1
    total_ev = sum(eventos.values())
    concursos = list(ctx)
    # contexto x fechamentos (ponderado por fórmula e também por concurso distinto)
    dims = _dims(ctx)
    testes = []
    for d in dims:
        valores = Counter(ctx[k].get(d) for k in concursos if ctx[k].get(d) is not None)
        base_n = sum(valores.values())
        if base_n == 0 or len(valores) > 40:
            continue
        distintos = [k for k in eventos if ctx[k].get(d) is not None]
        n_dist = len(distintos)
        for v, cnt in valores.items():
            frac_base = cnt / base_n
            obs_dist = sum(1 for k in distintos if ctx[k][d] == v)
            obs_pond = sum(eventos[k] for k in distintos if ctx[k][d] == v)
            if n_dist < 5:
                continue
            p = _binom_sf(obs_dist, n_dist, frac_base) if obs_dist / n_dist > frac_base else 1.0
            testes.append({"contexto": d, "valor": v, "concursos_no_contexto": cnt, "fracao_base": round(frac_base, 4),
                           "concursos_fechados_no_contexto": obs_dist, "fracao_fechados": round(obs_dist / n_dist, 4),
                           "lift": round((obs_dist / n_dist) / frac_base, 3) if frac_base else None,
                           "fechamentos_ponderados": obs_pond, "p": p})
    _bh(testes)
    testes.sort(key=lambda t: (t["p"], -(t["lift"] or 0)))
    # financeiro (só concursos com dado): média nos fechados vs geral
    fin = {}
    for col in ("arrecadado", "premio_5", "premio_4", "ganhadores_5", "ganhadores_4", "acumulou"):
        geral = [ctx[k][col] for k in concursos if col in ctx[k]]
        fech = [ctx[k][col] for k in eventos if col in ctx[k]]
        if len(geral) >= 20:
            fin[col] = {"concursos_com_dado": len(geral), "fechados_com_dado": len(fech),
                        "media_geral": float(np.mean(geral)), "media_nos_fechados": float(np.mean(fech)) if fech else None}
    consenso = [{"concurso": k, "formulas": n, "contexto": ctx[k]} for k, n in eventos.most_common(30)]
    formulas = [{"id": s["id"], "grupo": s["grupo"], "fechamentos": s["fechamentos"], "controle": s.get("fechamentos_controle"),
                 "formula": {k: v for k, v in s["calculo"].items() if k not in ("grupo", "operacao")},
                 "concursos": s["concursos"]} for s in validas[:500]]
    # períodos e microperíodos da própria fórmula (catálogo de períodos astrais)
    por_periodo = defaultdict(lambda: {"formulas": 0, "fechamentos": 0})
    for s in validas:
        c = s["calculo"]
        if "periodo" in c and "microperiodo" in c:
            key = f"{c.get('astro')}|periodo {c['periodo']}|micro {c['microperiodo']}|grupo {s['grupo']}"
            por_periodo[key]["formulas"] += 1
            por_periodo[key]["fechamentos"] += s["fechamentos"]
    periodo_rank = sorted(({"chave": k, **v} for k, v in por_periodo.items()), key=lambda x: -x["fechamentos"])[:60]
    # agrupamento das fórmulas pelos concursos que fecham (fórmulas "irmãs")
    familias = defaultdict(list)
    for s in validas:
        familias[tuple(s["concursos"])].append(s["id"])
    fam = sorted(({"concursos": list(k), "formulas": len(v), "exemplos": v[:5]} for k, v in familias.items()), key=lambda x: -x["formulas"])[:40]
    return {"formulas_selecionadas": len(sel), "formulas_validas": len(validas), "por_grupo": dict(por_grupo),
            "concursos_com_fechamento": len(eventos), "fechamentos_totais": total_ev,
            "formulas": formulas, "familias_por_concursos": fam, "consenso_por_concurso": consenso,
            "por_periodo_microperiodo": periodo_rank,
            "contextos": {"testes": len(testes), "significativos_fdr_5pct": sum(t["q_fdr"] <= 0.05 for t in testes), "melhores": testes[:60]},
            "financeiro": fin}


CONTEXTO_IGNORAR = ("arrecadado", "premio_5", "premio_4", "ganhadores_5", "ganhadores_4", "lua_fase_angulo", "atrasadas_10+",
                    "valor_acumulado", "estimativa_proximo")
PARAMS = ("ausencia", "janela_curta", "janela_longa", "regularizacao", "peso", "astro", "periodo", "microperiodo", "intensidade", "grupo")


def _dims(ctx):
    return sorted({d for c in ctx.values() for d in c if d not in CONTEXTO_IGNORAR})


def _comuns(ks, ctx, dims):
    n = 0
    for d in dims:
        vals = [ctx[k].get(d) for k in ks]
        if None not in vals and len(set(vals)) == 1:
            n += 1
    return n


def _base_deslocada(ks, ctx, dims, amostras=120, seed=11):
    """Quantos detalhes em comum têm concursos com a MESMA distância entre si, em outro ponto do histórico.
    Corrige o efeito dos astros lentos (concursos vizinhos sempre se parecem)."""
    rng = np.random.default_rng(seed)
    todos = sorted(ctx)
    lo, hi = todos[0], todos[-1]
    span = max(ks) - min(ks)
    vals = []
    tent = 0
    while len(vals) < amostras and tent < amostras * 4:
        tent += 1
        inicio = int(rng.integers(lo, max(lo + 1, hi - span)))
        sh = [k - min(ks) + inicio for k in ks]
        if all(x in ctx for x in sh) and tuple(sh) != tuple(ks):
            vals.append(_comuns(sh, ctx, dims))
    if len(vals) < 20:
        return None
    return float(np.mean(vals)), float(np.std(vals)) or 1.0


def assinaturas(validas, ctx, limite=40):
    """Famílias que fecham 2+ concursos: o que os dias têm em comum (assinatura) e o que difere,
    comparado com o esperado para dias quaisquer (soma das frações ao quadrado de cada valor)."""
    dims = _dims(ctx)
    freq = {}
    for d in dims:
        cnt = Counter(c.get(d) for c in ctx.values() if c.get(d) is not None)
        tot = sum(cnt.values())
        freq[d] = {v: n / tot for v, n in cnt.items()}
    familias = defaultdict(list)
    for s in validas:
        ks = tuple(k for k in s["concursos"] if k in ctx)
        if len(ks) >= 2:
            familias[ks].append(s)
    out = []
    for ks, fs in familias.items():
        comuns, difs, esperado = {}, {}, 0.0
        for d in dims:
            vals = [ctx[k].get(d) for k in ks]
            if any(v is None for v in vals):
                continue
            p_all = sum(p ** len(ks) for p in freq[d].values())
            esperado += p_all
            if len(set(vals)) == 1:
                comuns[d] = vals[0]
            else:
                difs[d] = vals
        n = len(comuns)
        base = _base_deslocada(ks, ctx, dims)
        if base:
            esperado = base[0]
            z = (n - base[0]) / base[1] if base[1] > 0 else 0.0
        else:
            z = 0.0
        params = defaultdict(Counter)
        for s in fs:
            for k, v in s["calculo"].items():
                if k in PARAMS:
                    params[k][v] += 1
        fixos = {k: next(iter(c)) for k, c in params.items() if len(c) == 1}
        out.append({"concursos": list(ks), "formulas": len(fs), "detalhes_em_comum": n, "esperado_mesma_distancia": round(esperado, 2),
                    "z": round(z, 2), "assinatura_do_dia": comuns, "diferenciais": {d: v for d, v in list(difs.items())[:40]},
                    "parametros_fixos_da_familia": fixos})
    out.sort(key=lambda x: (-x["z"], -x["formulas"]))
    return out[:limite]


def validar_assinaturas(validas, ctx):
    """Deixa um concurso de fora: a assinatura dos outros concursos da família 'acerta' o dia que ficou de fora
    mais do que acertaria um dia qualquer? (razão observado/esperado e z agregado)."""
    dims = _dims(ctx)
    freq = {}
    for d in dims:
        cnt = Counter(c.get(d) for c in ctx.values() if c.get(d) is not None)
        tot = sum(cnt.values())
        freq[d] = {v: n / tot for v, n in cnt.items()}
    familias = {tuple(k for k in s["concursos"] if k in ctx) for s in validas}
    obs = esp = var = 0.0
    casos = 0
    for ks in familias:
        if len(ks) < 3:
            continue
        for fora in ks:
            resto = [k for k in ks if k != fora]
            for d in dims:
                vals = {ctx[k].get(d) for k in resto}
                if len(vals) != 1 or None in vals:
                    continue
                v = vals.pop()
                if ctx[fora].get(d) is None:
                    continue
                pv = freq[d].get(v, 0.0)
                obs += ctx[fora][d] == v
                esp += pv
                var += pv * (1 - pv)
            casos += 1
    if not casos:
        return {"estado": "nenhuma família com 3 ou mais concursos", "casos": 0}
    # base justa: as mesmas famílias deslocadas no tempo (mesmas distâncias entre concursos)
    todos = sorted(ctx)
    rng = np.random.default_rng(5)
    nulos = []
    fams3 = [ks for ks in familias if len(ks) >= 3]
    for _ in range(40):
        acertos = 0
        for ks in fams3:
            span = max(ks) - min(ks)
            ini = int(rng.integers(todos[0], max(todos[0] + 1, todos[-1] - span)))
            sh = [k - min(ks) + ini for k in ks]
            if not all(x in ctx for x in sh):
                continue
            for fora in sh:
                resto = [k for k in sh if k != fora]
                for d in dims:
                    vals = {ctx[k].get(d) for k in resto}
                    if len(vals) == 1 and None not in vals and ctx[fora].get(d) is not None:
                        acertos += ctx[fora][d] == next(iter(vals))
        nulos.append(acertos)
    m, sd = float(np.mean(nulos)), float(np.std(nulos)) or 1.0
    return {"estado": "ok", "casos_deixados_de_fora": casos, "detalhes_previstos_que_bateram": int(obs),
            "esperado_mesmas_distancias_em_outro_trecho": round(m, 1), "razao": round(obs / m, 3) if m else None,
            "z": round((obs - m) / sd, 2),
            "leitura": "assinatura se repete além do esperado" if (obs - m) / sd > 3 else "assinatura não se repete além do esperado para concursos à mesma distância"}


def formula_x_dia(validas, ctx, permutacoes=200, limite=60):
    """Qual valor de parâmetro da fórmula combina com qual detalhe do dia.
    Por concurso: valor dominante de cada parâmetro entre as fórmulas que o fecharam;
    depois associação (V de Cramér) entre esse valor e cada detalhe do dia, com p por permutação de concursos."""
    por_concurso = defaultdict(lambda: defaultdict(Counter))
    for s in validas:
        for k in s["concursos"]:
            if k in ctx:
                for p, v in s["calculo"].items():
                    if p in PARAMS:
                        por_concurso[k][p][v] += 1
    ks = sorted(por_concurso)
    if len(ks) < 8:
        return {"estado": "poucos concursos fechados para associar", "concursos": len(ks), "achados": []}
    rng = np.random.default_rng(17)
    dims = _dims(ctx)
    achados = []
    for p in PARAMS:
        y = [por_concurso[k][p].most_common(1)[0][0] if por_concurso[k][p] else None for k in ks]
        if sum(v is not None for v in y) < 8 or len(set(y)) < 2:
            continue
        for d in dims:
            x = [ctx[k].get(d) for k in ks]
            pares = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
            if len(pares) < 8:
                continue
            xs, ys = zip(*pares)
            if len(set(xs)) < 2 or len(set(xs)) > 15:
                continue
            v = _cramer(xs, ys)
            ys_l = list(ys)
            ge = 0
            for _ in range(permutacoes):
                rng.shuffle(ys_l)
                if _cramer(xs, ys_l) >= v:
                    ge += 1
            tab = Counter(pares)
            exemplo = [{"dia": a, "parametro": b, "concursos": n} for (a, b), n in tab.most_common(4)]
            achados.append({"parametro": p, "detalhe_do_dia": d, "cramer_v": round(v, 3), "concursos": len(pares),
                            "p": (ge + 1) / (permutacoes + 1), "combinacoes_mais_frequentes": exemplo})
    _bh(achados)
    achados.sort(key=lambda a: (a["p"], -a["cramer_v"]))
    return {"estado": "ok", "concursos": len(ks), "testes": len(achados),
            "significativos_fdr_5pct": sum(a["q_fdr"] <= 0.05 for a in achados), "achados": achados[:limite]}


def _cramer(xs, ys):
    tab = Counter(zip(xs, ys))
    rx, ry = Counter(xs), Counter(ys)
    n = len(xs)
    chi = 0.0
    for a in rx:
        for b in ry:
            e = rx[a] * ry[b] / n
            chi += (tab.get((a, b), 0) - e) ** 2 / e
    k = min(len(rx), len(ry)) - 1
    return math.sqrt(chi / (n * k)) if k > 0 else 0.0


def rotas_multiplas(validas, ctx, limite=30):
    """Fórmulas diferentes que chegam ao mesmo concurso: quantas rotas distintas
    (ausência, janelas e, na leva 4, astro/período/microperíodo) e o que é comum a todas elas."""
    por_concurso = defaultdict(list)
    for s in validas:
        for k in s["concursos"]:
            por_concurso[k].append(s["calculo"])
    out = []
    for k, cs in por_concurso.items():
        if len(cs) < 2:
            continue
        rota = lambda c: tuple((p, c[p]) for p in ("ausencia", "janela_curta", "janela_longa", "astro", "periodo", "microperiodo") if p in c)
        rotas = Counter(rota(c) for c in cs)
        comum = {}
        for p in PARAMS:
            vals = {c.get(p) for c in cs if p in c}
            if len(vals) == 1:
                comum[p] = vals.pop()
        faixas = {}
        for p in PARAMS:
            vals = [c[p] for c in cs if p in c and isinstance(c[p], (int, float))]
            if vals and p not in comum:
                faixas[p] = [min(vals), max(vals)]
        out.append({"concurso": k, "formulas": len(cs), "rotas_distintas": len(rotas),
                    "rotas_principais": [{"rota": dict(r), "formulas": n} for r, n in rotas.most_common(5)],
                    "parametro_comum_a_todas": comum, "faixas_dos_demais": faixas,
                    "dia": {d: ctx[k][d] for d in ("regime_atraso", "dia_semana", "ascendente_signo", "regente_hora_aprox", "lua_fase", "sol_signo") if k in ctx and d in ctx[k]}})
    out.sort(key=lambda x: (-x["rotas_distintas"], -x["formulas"]))
    return out[:limite]


def analisar(e, rows, grupos=GRUPOS_PADRAO, progress=None):
    ids, draws, ages, atrasadas, ctx = contexto(e)
    sel = selecionar(rows, grupos)
    if progress:
        progress(f"{len(sel)} fórmulas com fechamento selecionadas")
    descartadas = concursos_fechados(sel, ids, draws, ages, atrasadas, progress)
    out = agrupar(sel, ctx)
    validas = [x for x in sel if x.get("concursos")]
    if progress:
        progress("assinatura do dia, fórmula × dia e rotas múltiplas")
    out["assinaturas_das_familias"] = assinaturas(validas, ctx)
    out["formula_x_dia"] = formula_x_dia(validas, ctx)
    out["rotas_multiplas"] = rotas_multiplas(validas, ctx)
    out["validacao_assinaturas"] = validar_assinaturas(validas, ctx)
    out["detalhes_do_dia_usados"] = len(_dims(ctx))
    out["observacao_horarios"] = ("ascendente/MC e signo ascendente a cada 2 h calculados para São Paulo na hora registrada da tabela (20h); "
                                  "hora planetária aproximada (nascer do sol às 6h, horas iguais)")
    out["descartadas_por_divergencia"] = descartadas
    out["grupos_analisados"] = list(grupos)
    return out
