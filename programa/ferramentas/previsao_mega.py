"""Previsão do próximo concurso com registro CONGELADO e placar automático (MRC 0.1.19).

Famílias de palpite (todas só com o passado):
  séries     cada técnica/gerador (TEC, VET, Mega Formula, pêndulo, laboratórios, quântico) — 6 dezenas
  quantico   pools 6/12/16/20/36 da caminhada quântica (T = 5…100)
  ensemble   voto ponderado pelo acerto médio dos últimos 30 concursos de cada série (peso só do passado) → 6/12/16/20
  analogia   os 40 concursos com contexto prévio mais parecido (massa, regime de atraso, financeiro anterior, céu,
             Lua 20h e calendário quando a data do próximo é conhecida) → dezenas mais frequentes neles → 6/12/16/20
  faixa      faixa ótima do ranking prevista pelos concursos análogos → grupo de 20 do perfil de referência começando ali
  portfolio  menor conjunto de grupos de técnicas que mais cobriu concursos (set cover guloso) → união ≤ 20 do próximo
Registro: <MEGA_DATA>/automatico/previsoes.jsonl — uma linha por concurso, gravada ANTES do sorteio, com hash
encadeado (cada linha leva o hash da anterior). A primeira previsão de um concurso nunca é trocada.
Placar: <MEGA_DATA>/automatico/placar.json — conferido sozinho quando o concurso entra em sorteios.csv, comparado
com o acaso (6 dezenas: 0,6 acerto; grupo g: chance de conter as 6 = C(g,6)/C(60,6)). Há também um placar
RETROATIVO (walk-forward) de ensemble, analogia e faixa, separado do placar congelado.
"""
import csv
import hashlib
import json
import math
import time
from collections import Counter
from pathlib import Path

import numpy as np

ARQS = ("tecnicas_chutes.csv", "formulas_ml3_chutes.csv", "formulas_ml3_lab_chutes.csv", "quantico_chutes.csv",
        "astro8_chutes.csv", "massas_quantico_chutes.csv", "juncao_total_chutes.csv")
GRUPOS = (6, 12, 16, 20)


def _pasta(e):
    p = Path(e.MEGA_DATA) / "automatico"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _hist(e):
    rows = csv.DictReader((Path(e.MEGA_DATA) / "entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").splitlines(),
                          delimiter=";")
    h = {int(r["concurso"]): frozenset(int(r[f"d{i}"]) for i in range(1, 7)) for r in rows}
    return h, sorted(h)


def _series(e):
    leg = Path(e.MEGA_DATA) / "entradas/real/legado"
    s = {}
    for a in ARQS:
        p = leg / a
        if p.is_file():
            for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines(), delimiter=";"):
                if r["tecnica"] == "TEC_IA_COMBINADA":
                    continue                          # usa o acerto do próprio concurso (ver tecnicas_legado)
                s.setdefault(r["tecnica"], {})[int(r["concurso"])] = frozenset(int(r[f"n{i}"]) for i in range(1, 7))
    return s


def _proximos(e):
    leg = Path(e.MEGA_DATA) / "entradas/real/legado"
    out = {}
    for a in ("tecnicas_proximo.json", "formulas_ml3_proximo.json", "formulas_ml3_lab_proximo.json"):
        p = leg / a
        if p.is_file():
            d = json.loads(p.read_text(encoding="utf-8"))
            for k, v in d["chutes"].items():
                if k != "TEC_IA_COMBINADA":
                    out[k] = sorted(int(x) for x in v)
    pa = leg / "astro8_proximo.json"                       # 0.1.20: mapas das 08:00
    if pa.is_file():
        for k, v in json.loads(pa.read_text(encoding="utf-8"))["chutes"].items():
            out[k] = sorted(int(x) for x in v)
    for pm in (leg / "massas_quantico_proximo.json", leg / "juncao_total_proximo.json"):      # 0.1.22 e 0.1.24
        if not pm.is_file():
            continue
        for k, v in json.loads(pm.read_text(encoding="utf-8"))["chutes"].items():
            out[k] = sorted(int(x) for x in v)
    pq = leg / "quantico_proximo.json"
    quant = json.loads(pq.read_text(encoding="utf-8")) if pq.is_file() else None
    if quant:
        for t, pools in quant["pools"].items():
            out[t] = pools["6"]
    return out, quant


def _ensemble(series, concs, idx_alvo, chutes_alvo):
    """Peso de cada série = acerto médio nos 30 concursos anteriores ao alvo."""
    voto = Counter()
    anteriores = concs[max(0, idx_alvo - 30):idx_alvo]
    hist = _ensemble.hist
    for nome, ch in chutes_alvo.items():
        s = series.get(nome, {})
        acs = [len(s[c] & hist[c]) for c in anteriores if c in s]
        w = float(np.mean(acs)) if acs else 0.6
        for x in ch:
            voto[x] += w
    ordem = [x for x, _ in sorted(voto.items(), key=lambda kv: (-kv[1], kv[0]))]
    ordem += [x for x in range(1, 61) if x not in ordem]
    return {g: sorted(ordem[:g]) for g in GRUPOS}


def _vetores_pre(rows):
    """Contexto prévio numérico padronizado (massa, regime, financeiro anterior) + categóricos do céu/calendário."""
    num_cols = [c for c in rows[0] if c.startswith(("pre_massa_", "pre_anterior_"))] + ["pre_regime_atraso"]
    cat_cols = [c for c in rows[0] if c.startswith(("pre_setor_", "pre_lua20h_", "pre_cal_", "pre_lua_fase", "pre_dia_semana"))]
    M = np.array([[float(r[c]) if r.get(c) not in ("", None) else np.nan for c in num_cols] for r in rows])
    mu, sd = np.nanmean(M, axis=0), np.nanstd(M, axis=0)
    sd[sd == 0] = 1
    Z = np.nan_to_num((M - mu) / sd)
    C = np.array([[r.get(c, "") for c in cat_cols] for r in rows], dtype=object)
    return Z, C, num_cols, cat_cols, mu, sd


def _analogos(Z, C, z_alvo, c_alvo, limite, k=40):
    d = np.sqrt(((Z[:limite] - z_alvo) ** 2).sum(axis=1))
    if C.shape[1]:
        iguais = (C[:limite] == c_alvo).sum(axis=1)
        d = d - 0.15 * iguais
    return np.argsort(d)[:k]


def _de_analogos(rows, idx, hist):
    cont = Counter()
    for i in idx:
        cont.update(hist[int(rows[i]["concurso"])])
    ordem = [x for x, _ in sorted(cont.items(), key=lambda kv: (-kv[1], kv[0]))] + list(range(1, 61))
    ordem = list(dict.fromkeys(ordem))
    return {g: sorted(ordem[:g]) for g in GRUPOS}


def _faixa(rows, idx):
    v = [int(float(rows[i]["pos_faixa_otima20_mediana"])) for i in idx
         if rows[i].get("pos_faixa_otima20_mediana") not in ("", None, "-1")]
    if not v:
        return 20
    return int(np.median(v))


def _ranking_perfil1(e, extra=False):
    try:
        from . import mrc_duas_levas as L, dinamica_mega as dm
    except ImportError:
        import mrc_duas_levas as L
        import dinamica_mega as dm
    _, draws, ages = L.preparar_draws()
    if extra:
        draws = np.vstack([draws, np.zeros((1, 60), bool)])
        ages = np.vstack([ages, np.where(draws[-2], 0, ages[-1] + 1)])
    atr = (ages >= 10).sum(axis=1)
    a, cu, lo, reg, p = dm.PERFIS_REFERENCIA[0]
    s, _ = L.pontuar(draws, ages, atr, a, cu, lo, reg, p, p > 10, {}, {})
    return np.argsort(-s, axis=1, kind="stable") + 1        # linha i: dezenas em ordem de pontuação


def portfolio(e, max_grupos=30):
    """Set cover guloso: grupos (≤4 técnicas, união ≤20) que juntos fecham mais concursos."""
    try:
        from . import tecnicas_fechamento as tf
    except ImportError:
        import tecnicas_fechamento as tf
    ch, so = tf.carregar(Path(e.MEGA_DATA))
    # só séries que o MRC sabe calcular para o PRÓXIMO concurso (as da planilha antiga param em 2955)
    fixas = ("DATASET1_", "DATASET2_", "ESCOLTA_", "MASSAS", "CAOS", "META3IAS_", "VETORES_CONVERGENCIA", "GER_",
             "PENDULO_TRIPLO")
    ch = {k: {t: v for t, v in d.items() if not t.startswith(fixas)} for k, d in ch.items()}
    ks = sorted(k for k in ch if k in so and len(ch[k]) >= 40)
    fech = tf._por_concurso(ch, so, ks)
    cand = Counter(tuple(sorted(g["tecnicas"])) for _, _, gs in fech.values() for g in gs)
    cand = [g for g, n in cand.items() if n >= 2]
    bits = {}
    for k in ks:
        for t, s in ch[k].items():
            bits[(k, t)] = sum(1 << (x - 1) for x in s)
    alvo = {k: sum(1 << (x - 1) for x in so[k]) for k in ks}
    cobre = {}
    for g in cand:
        cs = set()
        for k in ks:
            u = 0
            ok = True
            for t in g:
                b = bits.get((k, t))
                if b is None:
                    ok = False
                    break
                u |= b
            if ok and (u & alvo[k]) == alvo[k] and bin(u).count("1") <= 20:
                cs.add(k)
        cobre[g] = cs
    escolhidos, coberto = [], set()
    for _ in range(max_grupos):
        g = max(cobre, key=lambda x: len(cobre[x] - coberto), default=None)
        if g is None or not (cobre[g] - coberto):
            break
        escolhidos.append({"tecnicas": list(g), "novos": len(cobre[g] - coberto), "total": len(cobre[g])})
        coberto |= cobre[g]
    out = {"concursos": len(ks), "cobertos": len(coberto), "grupos": escolhidos,
           "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S")}
    (_pasta(e) / "portfolio.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def _datas_sorteio(e):
    """Data de cada sorteio já feito, e a do próximo publicada pela Caixa (0.1.23)."""
    try:
        from .atualizar_resultados import proximo_oficial
    except ImportError:
        from atualizar_resultados import proximo_oficial
    p = Path(e.MEGA_DATA) / "entradas/real/legado/financeiro_completo.csv"
    d = {int(r["concurso"]): r["data"][:10] for r in csv.DictReader(p.read_text(encoding="utf-8-sig").splitlines(), delimiter=";")
         if r.get("data")} if p.is_file() else {}
    k, v = proximo_oficial(e.MEGA_DATA)
    if k:
        d.setdefault(k, v)
    return d


def _validas(regs, datas):
    """A previsão que vale para cada concurso: a última gravada ANTES do dia do sorteio. Sem data conhecida, a primeira."""
    ok, fora = {}, []
    for r in regs:
        c, dia = r["concurso"], datas.get(r["concurso"])
        if dia is None:
            ok.setdefault(c, r)
        elif r["gerado_em"][:10] < dia:
            ok[c] = r
        else:
            fora.append(r)
    return ok, [{"concurso": r["concurso"], "gerado_em": r["gerado_em"], "sorteio": datas[r["concurso"]]} for r in fora]


def _ultima_linha(arq):
    if not arq.is_file():
        return None
    linhas = [l for l in arq.read_text(encoding="utf-8").splitlines() if l.strip()]
    return json.loads(linhas[-1]) if linhas else None


def gerar(e, log=print, motor=None):
    try:
        from . import base_concursos as bc, dinamica_mega as dm
    except ImportError:
        import base_concursos as bc
        import dinamica_mega as dm
    hist, concs = _hist(e)
    prox = concs[-1] + 1
    arq = _pasta(e) / "previsoes.jsonl"
    data_alvo = _datas_sorteio(e).get(prox)
    ja = {}
    if arq.is_file():
        for l in arq.read_text(encoding="utf-8").splitlines():
            if l.strip():
                r = json.loads(l)
                ja[r["concurso"]] = r
    # 0.1.23: a Caixa publicou uma data diferente da que a previsão usou (os astros mudam) → nova versão, só antes do sorteio
    # 0.1.25: versão nova com cálculo novo também grava de novo, na mesma condição; a anterior continua no arquivo
    mudou = prox in ja and (ja[prox].get("data_alvo") != data_alvo or (motor and ja[prox].get("motor") != motor))
    revisar = mudou and data_alvo and time.strftime("%Y-%m-%d") < data_alvo
    if prox in ja and not revisar:
        log(f"previsão do {prox} já está congelada")
        return None
    series = _series(e)
    proximos, quant = _proximos(e)
    _ensemble.hist = hist
    fam = {}
    for nome, ch in proximos.items():
        fam[f"serie:{nome}"] = ch
    if quant:
        for t, pools in quant["pools"].items():
            for k, v in pools.items():
                if k != "6":
                    fam[f"quantico:{t}:{k}"] = v
    for arq_p in ("massas_quantico_proximo.json", "juncao_total_proximo.json"):
        pm = Path(e.MEGA_DATA) / "entradas/real/legado" / arq_p
        if not pm.is_file():
            continue
        for t, pools in json.loads(pm.read_text(encoding="utf-8"))["pools"].items():
            for k, v in pools.items():
                if k != "6":
                    fam[f"massas:{t}:{k}"] = v
    pi = Path(e.MEGA_DATA) / "entradas/real/legado/ideias_proximo.json"          # 0.1.25: receitas das 500 mil ideias
    if pi.is_file():
        d = json.loads(pi.read_text(encoding="utf-8"))
        if d["concurso"] == prox:
            fam.update({f"ideias:{k}": v for k, v in d["pools"].items()})
    pn = Path(e.MEGA_DATA) / "entradas/real/legado/i110_proximo.json"           # 0.1.26: motores das 110 ideias
    if pn.is_file():
        d = json.loads(pn.read_text(encoding="utf-8"))
        if d["concurso"] == prox:
            fam.update({f"i110:{k}": v for k, v in d["pools"].items()})
    pr = Path(e.MEGA_DATA) / "entradas/real/legado/rastreio_proximo.json"       # 0.1.27: comitê do rastreador automático
    if pr.is_file():
        d = json.loads(pr.read_text(encoding="utf-8"))
        if d["concurso"] == prox:
            fam.update({f"rastreio:{k}": v for k, v in d["pools"].items()})
    for g, v in _ensemble(series, concs, len(concs), {k: frozenset(v) for k, v in proximos.items()}).items():
        fam[f"ensemble:{g}"] = v
    rows = bc.carregar(e)
    rows = [r for r in rows if int(r["concurso"]) >= 301]
    Z, C, num_cols, cat_cols, mu, sd = _vetores_pre(rows)
    massa = (quant or {}).get("massa_antes", {})
    ult = rows[-1]
    z_alvo = np.array([massa.get(c, float(ult.get(c) or 0) if c.startswith("pre_massa_") else np.nan) if c.startswith("pre_massa_")
                       else np.nan for c in num_cols], float)
    z_alvo = np.nan_to_num((z_alvo - mu) / sd)
    c_alvo = np.array([""] * len(cat_cols), dtype=object)        # céu do próximo: só se a data for conhecida
    idx = _analogos(Z, C, z_alvo, c_alvo, len(rows))
    for g, v in _de_analogos(rows, idx, hist).items():
        fam[f"analogia:{g}"] = v
    s = _faixa(rows, idx)
    try:
        R = _ranking_perfil1(e, extra=True)
        fam[f"faixa:{s}:20"] = sorted(int(x) for x in R[-1][s:s + 20])
    except Exception as exc:
        log(f"faixa indisponível: {exc}")
    pf = _pasta(e) / "portfolio.json"
    if pf.is_file():
        P = json.loads(pf.read_text(encoding="utf-8"))
        for i, g in enumerate(P["grupos"][:5], 1):
            u = set()
            for t in g["tecnicas"]:
                u |= set(proximos.get(t, []))
            if u and len(u) <= 20 and all(t in proximos for t in g["tecnicas"]):
                fam[f"portfolio:{i}"] = sorted(u)
    anterior = _ultima_linha(arq)
    reg = {"concurso": prox, "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "ultimo_conhecido": concs[-1], "data_alvo": data_alvo, "motor": motor,
           "substitui": ja[prox]["hash"] if prox in ja else None,
           "familias": fam, "hash_anterior": anterior["hash"] if anterior else None}
    reg["hash"] = hashlib.sha256(json.dumps(reg, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    with arq.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(reg, ensure_ascii=False) + "\n")
    log(f"previsão congelada para o concurso {prox}: {len(fam)} palpites")
    return reg


def _chance(g):
    return math.comb(g, 6) / math.comb(60, 6) if g >= 6 else 0


def pontuar(e, log=print):
    hist, concs = _hist(e)
    arq = _pasta(e) / "previsoes.jsonl"
    regs = [json.loads(l) for l in arq.read_text(encoding="utf-8").splitlines() if l.strip()] if arq.is_file() else []
    vistos, placar = set(), {}
    conferidos = 0
    validas, fora = _validas(regs, _datas_sorteio(e))
    for r in validas.values():
        c = r["concurso"]
        if c in vistos or c not in hist:
            continue
        vistos.add(c)
        conferidos += 1
        real = hist[c]
        for nome, ds in r["familias"].items():
            g = len(ds)
            fam = nome.split(":")[0] + (":" + nome.split(":")[-1] if nome.split(":")[0] != "serie" else "")
            for chave in {nome, fam}:             # 0.1.23: ensemble e analogia eram contados em dobro
                p = placar.setdefault(chave, {"n": 0, "acertos": 0, "fechou": 0, "grupo": g})
                p["n"] += 1
                p["acertos"] += len(set(ds) & real)
                p["fechou"] += int(real <= set(ds))
    for k, p in placar.items():
        g = p["grupo"]
        esp = g * 6 / 60
        p["acerto_medio"] = round(p["acertos"] / p["n"], 4)
        p["acerto_esperado_acaso"] = esp
        p["fechamentos_esperados_acaso"] = round(p["n"] * _chance(g), 4)
    out = {"concursos_conferidos": conferidos, "previsoes_registradas": len(regs), "placar": placar,
           "atualizado_em": time.strftime("%Y-%m-%d %H:%M:%S"),
           "fora_do_prazo": fora,
           "regra": "conta uma previsão por concurso: a última gravada antes do dia do sorteio; gravada depois não conta"}
    (_pasta(e) / "placar.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"placar: {conferidos} concursos conferidos")
    return out


def retroativo(e, desde=1500, log=print):
    """Walk-forward de ensemble, analogia e faixa (calculado agora, mas cada concurso só com o passado)."""
    try:
        from . import base_concursos as bc
    except ImportError:
        import base_concursos as bc
    hist, concs = _hist(e)
    series = _series(e)
    _ensemble.hist = hist
    rows = [r for r in bc.carregar(e) if int(r["concurso"]) >= 301]
    Z, C, num_cols, cat_cols, _, _ = _vetores_pre(rows)
    pos = {int(r["concurso"]): i for i, r in enumerate(rows)}
    try:
        R = _ranking_perfil1(e)
    except Exception:
        R = None
    res = {}
    for c in concs:
        if c < desde or c not in pos:
            continue
        i_c = concs.index(c)
        real = hist[c]
        fam = {}
        chutes = {n: s[c] for n, s in series.items() if c in s}
        for g, v in _ensemble(series, concs, i_c, chutes).items():
            fam[f"ensemble:{g}"] = v
        i = pos[c]
        idx = _analogos(Z, C, Z[i], C[i], i)
        for g, v in _de_analogos(rows, idx, hist).items():
            fam[f"analogia:{g}"] = v
        if R is not None:
            s = _faixa(rows, idx)
            fam["faixa:20"] = sorted(int(x) for x in R[i_c][s:s + 20])
        for nome, ds in fam.items():
            p = res.setdefault(nome, {"n": 0, "acertos": 0, "fechou": 0, "grupo": len(ds)})
            p["n"] += 1
            p["acertos"] += len(set(ds) & real)
            p["fechou"] += int(real <= set(ds))
    for p in res.values():
        g = p["grupo"]
        p["acerto_medio"] = round(p["acertos"] / p["n"], 4)
        p["acerto_esperado_acaso"] = g * 6 / 60
        p["fechamentos_esperados_acaso"] = round(p["n"] * _chance(g), 4)
        sd = math.sqrt(p["n"] * 6 * g / 60 * (1 - g / 60) * (60 - 6) / 59)
        p["z_acertos"] = round((p["acertos"] - p["n"] * g * 6 / 60) / sd, 2) if sd else None
    out = {"desde": desde, "placar_retroativo": res, "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"),
           "aviso": "retroativo walk-forward: cada concurso só com o passado; não substitui o placar congelado"}
    (_pasta(e) / "placar_retroativo.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    log("placar retroativo atualizado")
    return out
