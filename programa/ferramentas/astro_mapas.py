"""Mapas astronômicos das 08:00 e cruzamentos com o mapa natal da Mega (MRC 0.1.20).

Especificação: documentos/ESPEC_ASTRO_08H.md (itens B1–B11, C1–C21, C26–C27, D2, E2, E3, E7).
Tudo é calculado só com DATAS (efemérides próprias, biblioteca astronomy-engine, precisão < 0,01°):

  Mapas (B1)   natal = dia do concurso 1 às 08:00; dia = data do sorteio às 08:00; alvo = data do próximo às 08:00;
               vizinhos = dia −24 h, −2 h, +2 h, +24 h (B4/C14); progressão secundária 1 dia = 1 ano (C16).
               Fuso fixo UTC−3 (o mesmo da tabela astral existente); local = Brasília (casas, C8).
  pre_astro8_* conhecido ANTES do sorteio (só a data): longitudes em seno/cosseno (C1), velocidade e retrogradação (C5),
               declinação (C7), ascendente/MC (C8), fases sinódicas (C6), harmônicos (C2), cruzamento dia×natal (B2/C3),
               espelhos (B3/C10/C11), vizinhos e melhor deslocamento (B4/C14), distância ao natal (C21), ponto de
               melhor reflexão (B7/C20), eclipses (C9), progressão (C16), acumulado normalizado, regime e a variável
               "quântica" = acumulado relativo × fase do microperíodo lunar (B11/C26/C27).
  pos_astro8_* só depois do sorteio: engenharia reversa (B5) — dezena n ↔ ângulo (n−0,5)·6° — distância média das
               6 dezenas a cada mapa candidato, classe (B6: IGUAL, OPOSTO, ESPELHO, VIZINHO, PROPRIO, NATAL, NENHUM),
               percentil contra 500 céus falsos (E2) e signo correspondente.
  Séries de palpites ASTRO8_* (6 dezenas, walk-forward, só passado): uma por mapa candidato e ASTRO8_MARKOV, que
               escolhe o mapa pela matriz de transição das classes anteriores (C19). Entram no placar e na previsão.
  Resumo (E7/E3/D2): frequência real de cada classe × frequência esperada pelos céus falsos (qui-quadrado),
               teste do natal falso e acerto médio de cada série × 0,6 esperado ao acaso (hipergeométrica).

Saídas em <MEGA_DATA>/entradas/real/legado/: astro8_por_concurso.csv, astro8_chutes.csv, astro8_proximo.json
e <MEGA_DATA>/automatico/astro8_resumo.json. Incremental: só calcula concursos novos.
"""
from __future__ import annotations

import csv
import json
import math
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

try:
    import astronomy as ae
except ImportError:  # pragma: no cover - dependência obrigatória do motor
    ae = None

VERSAO = 1
HORA_LOCAL = 8               # 08:00 em ponto
FUSO = -3.0                  # UTC−3 fixo
LAT, LON = -15.7939, -47.8828   # Brasília
VIZINHOS_H = (-24, -2, 2, 24)
ORBE = 2.0                   # graus para "bater"/aspecto exato
ORBE_REFLEXO = 1.5
ASPECTOS = (0.0, 60.0, 90.0, 120.0, 180.0)
HARM = (2, 3, 4, 5, 7, 9, 12)
N_NULO = 500
SEMENTE = 20261218
NOMES = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu", "nod")
CLASSES = ("IGUAL", "OPOSTO", "ESPELHO", "VIZINHO", "PROPRIO", "NATAL")
PCT_NENHUM = 0.20            # se o melhor candidato não está entre os 20% melhores contra céus falsos → NENHUM


def _corpos():
    B = ae.Body
    return (B.Sun, B.Moon, B.Mercury, B.Venus, B.Mars, B.Jupiter, B.Saturn, B.Uranus, B.Neptune, B.Pluto)


def _tempo(dia: date, hora: float = HORA_LOCAL) -> "ae.Time":
    utc = datetime(dia.year, dia.month, dia.day) + timedelta(hours=hora - FUSO)
    return ae.Time.Make(utc.year, utc.month, utc.day, utc.hour, utc.minute, utc.second + utc.microsecond / 1e6)


def _lon_corpo(b, t) -> float:
    if b == ae.Body.Moon:
        return ae.EclipticGeoMoon(t).lon % 360.0
    if b == ae.Body.Sun:
        return ae.SunPosition(t).elon % 360.0
    return ae.Ecliptic(ae.GeoVector(b, t, True)).elon % 360.0


def _nodo(t) -> float:
    T = t.tt / 36525.0
    return (125.04452 - 1934.136261 * T + 0.0020708 * T * T) % 360.0


def longitudes(t) -> np.ndarray:
    return np.array([_lon_corpo(b, t) for b in _corpos()] + [_nodo(t)])


def _asc_mc(t):
    gast = ae.SiderealTime(t) * 15.0
    ramc = math.radians((gast + LON) % 360)
    eps = math.radians(23.4393 - 0.0130 * (t.tt / 36525.0))
    phi = math.radians(LAT)
    asc = math.degrees(math.atan2(math.cos(ramc), -(math.sin(ramc) * math.cos(eps) + math.tan(phi) * math.sin(eps)))) % 360
    mc = math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps))) % 360
    return asc, mc


def _dist(a, b):
    """Distância circular (0–180°), com broadcast."""
    d = np.abs((np.asarray(a) - np.asarray(b)) % 360.0)
    return np.minimum(d, 360.0 - d)


def _aspecto(d):
    """Distância (°) ao aspecto exato mais próximo de uma separação angular."""
    d = _dist(d, 0.0)
    return np.min(np.abs(d[..., None] - np.asarray(ASPECTOS)), axis=-1)


def _sc(x):
    r = math.radians(float(x))
    return round(math.sin(r), 5), round(math.cos(r), 5)


def _eclipses(ini: date, fim: date):
    out = []
    t = _tempo(ini, 0)
    tfim = _tempo(fim, 0)
    e = ae.SearchLunarEclipse(t)
    while e.peak.ut < tfim.ut:
        out.append(e.peak.ut)
        e = ae.NextLunarEclipse(e.peak)
    e = ae.SearchGlobalSolarEclipse(t)
    while e.peak.ut < tfim.ut:
        out.append(e.peak.ut)
        e = ae.NextGlobalSolarEclipse(e.peak)
    return np.array(sorted(out))


def ponto_reflexo(A: np.ndarray, B: np.ndarray):
    """B7/C20: entre os pontos médios (arco curto e longo) de cada par natal×dia, o que recebe mais aspectos exatos
    (orbe 1,5°) dos 22 corpos dos dois mapas. Empate: menor soma de orbes. Retorna (longitude, nº de aspectos)."""
    pares = []
    for a in A:
        for b in B:
            m = (a + ((b - a) % 360.0) / 2.0) % 360.0
            pares.extend((m, (m + 180.0) % 360.0))
    P = np.array(pares)
    todos = np.concatenate([A, B])
    asp = _aspecto(P[:, None] - todos[None, :])            # pontos × corpos
    ok = asp <= ORBE_REFLEXO
    n = ok.sum(axis=1)
    custo = np.where(ok, asp, 0).sum(axis=1)
    i = int(np.lexsort((custo, -n))[0])
    return float(P[i]), int(n[i])


def angulo_dezena(n):
    return ((np.asarray(n, dtype=float) - 0.5) * 6.0) % 360.0


def distancia_media(dezenas, mapa):
    """B5: distância média (°) de cada dezena-ângulo ao corpo mais próximo do mapa."""
    ang = angulo_dezena(dezenas)
    return float(_dist(ang[:, None], np.asarray(mapa)[None, :]).min(axis=1).mean())


def palpite(mapa, k=6):
    """Dezenas cujos ângulos ficam mais perto dos corpos do mapa (desempate: menor dezena)."""
    ang = angulo_dezena(np.arange(1, 61))
    d = _dist(ang[:, None], np.asarray(mapa)[None, :]).min(axis=1)
    ordem = np.lexsort((np.arange(60), d))
    return sorted(int(x) + 1 for x in ordem[:k])


def _ler_csv(p: Path):
    if not p.is_file():
        return []
    return list(csv.DictReader(p.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))


def _datas(md: Path):
    leg = md / "entradas/real/legado"
    datas = {}
    for arq in ("datas_concursos.csv", "financeiro_completo.csv"):
        for r in _ler_csv(leg / arq):
            try:
                k = int(r["concurso"])
                d = date.fromisoformat((r.get("data") or "").strip())
            except (KeyError, ValueError):
                continue
            datas.setdefault(k, d)
    return datas


def _sorteios(md: Path):
    h = {}
    for r in _ler_csv(md / "entradas/real/sorteios.csv"):
        try:
            h[int(r["concurso"])] = sorted(int(r[f"d{i}"]) for i in range(1, 7))
        except (KeyError, ValueError):
            continue
    return h


def _acumulados(md: Path):
    out = {}
    for r in _ler_csv(md / "entradas/real/legado/financeiro_completo.csv"):
        try:
            k = int(r["concurso"])
        except (KeyError, ValueError):
            continue
        try:
            v = float(r.get("valor_acumulado") or "nan")
        except ValueError:
            v = float("nan")
        out[k] = (v, (r.get("acumulou") or "").strip())
    return out


def _proxima_data(ultima: date):
    """Estimativa: próximo dia de sorteio (terça, quinta ou sábado) depois da última data conhecida."""
    d = ultima + timedelta(days=1)
    while d.weekday() not in (1, 3, 5):
        d += timedelta(days=1)
    return d


class Ceu:
    """Mapas de um dia; guarda em cache para não recalcular."""

    def __init__(self, natal_dia: date):
        self.natal_dia = natal_dia
        self.natal_t = _tempo(natal_dia)
        self.natal = longitudes(self.natal_t)
        self._eclipses = _eclipses(natal_dia - timedelta(days=400), date.today() + timedelta(days=800))

    def mapa(self, dia: date, hora=HORA_LOCAL):
        return longitudes(_tempo(dia, hora))

    def pre(self, dia: date):
        """Todas as colunas pre_astro8_* de um dia (B1–B4, B7, C1–C9, C14, C16, C21)."""
        t = _tempo(dia)
        L = longitudes(t)
        c = {}
        for nome, lon in zip(NOMES, L):
            c[f"{nome}_sen"], c[f"{nome}_cos"] = _sc(lon)
        # velocidade (°/dia) e retrogradação (C5)
        ta, tb = t.AddDays(-0.5), t.AddDays(0.5)
        La, Lb = longitudes(ta), longitudes(tb)
        vel = ((Lb - La + 180.0) % 360.0) - 180.0
        for nome, v in zip(NOMES[:10], vel[:10]):
            c[f"{nome}_vel"] = round(float(v), 5)
            if nome not in ("sol", "lua"):
                c[f"{nome}_retro"] = int(v < 0)
        c["n_retrogrados"] = int(sum(1 for v in vel[2:10] if v < 0))
        # declinação (C7)
        obs = ae.Observer(LAT, LON, 1100)
        for nome, b in zip(NOMES[:10], _corpos()):
            c[f"{nome}_dec"] = round(ae.Equator(b, t, obs, True, True).dec, 4)
        # casas (C8)
        asc, mc = _asc_mc(t)
        c["asc_sen"], c["asc_cos"] = _sc(asc)
        c["mc_sen"], c["mc_cos"] = _sc(mc)
        # fases sinódicas (C6)
        for a, b in (("lua", "sol"), ("ven", "sol"), ("mar", "sol"), ("jup", "sat"), ("mer", "sol")):
            fa = ((L[NOMES.index(a)] - L[NOMES.index(b)]) % 360.0) / 360.0
            c[f"fase_{a}_{b}"] = round(float(fa), 5)
        # harmônicos (C2)
        d_ls = L[1] - L[0]
        d_sn = L[0] - self.natal[0]
        for h in HARM:
            c[f"harm{h}_lua_sol"] = round(math.cos(math.radians(h * d_ls)), 5)
            c[f"harm{h}_sol_natal"] = round(math.cos(math.radians(h * d_sn)), 5)
        # cruzamento dia × natal, corpo a corpo (B2/C3/C15)
        D = (L - self.natal) % 360.0
        for nome, d in zip(NOMES, D):
            c[f"natal_{nome}_sen"], c[f"natal_{nome}_cos"] = _sc(d)
            c[f"natal_{nome}_orbe"] = round(float(_aspecto(d)), 4)
        X = _aspecto(L[:, None] - self.natal[None, :])      # 11 × 11 transitos × natal
        c["natal_aspectos_exatos"] = int((X <= ORBE).sum())
        c["natal_forca"] = round(float(np.clip(ORBE - X, 0, None).sum()), 4)
        c["natal_distancia_media"] = round(float(_dist(L, self.natal).mean()), 4)          # C21
        # espelhos (B3/C10/C11): o espelhado "bate" com algum corpo (orbe 2°)?
        esp = {"neg": (-L) % 360, "op": (L + 180) % 360, "ref180": (180 - L) % 360,
               "mais90": (L + 90) % 360, "menos90": (L - 90) % 360, "eixo_natal": (2 * self.natal[0] - L) % 360}
        for nome, E in esp.items():
            dd = _dist(E[:, None], L[None, :])
            np.fill_diagonal(dd, 999.0)
            c[f"espelho_{nome}_dia"] = int((dd.min(axis=1) <= ORBE).sum())
            c[f"espelho_{nome}_natal"] = int((_dist(E[:, None], self.natal[None, :]).min(axis=1) <= ORBE).sum())
        # vizinhos e melhor deslocamento (B4/C14)
        melhor, melhor_h = -1, 0
        for hh in VIZINHOS_H:
            V = self.mapa(dia, HORA_LOCAL + hh)
            n = int((_aspecto(V[:, None] - self.natal[None, :]) <= ORBE).sum())
            c[f"viz_{'m' if hh < 0 else 'p'}{abs(hh)}h_aspectos_natal"] = n
            if n > melhor:
                melhor, melhor_h = n, hh
        c["viz_melhor_deslocamento_h"] = melhor_h
        # ponto de melhor reflexão natal × dia (B7/C20)
        p, n = ponto_reflexo(self.natal, L)
        c["reflexo_sen"], c["reflexo_cos"] = _sc(p)
        c["reflexo_aspectos"] = n
        # eclipses (C9)
        if len(self._eclipses):
            u = t.ut
            antes = self._eclipses[self._eclipses <= u]
            depois = self._eclipses[self._eclipses > u]
            c["dias_desde_eclipse"] = round(float(u - antes[-1]), 2) if len(antes) else ""
            c["dias_ate_eclipse"] = round(float(depois[0] - u), 2) if len(depois) else ""
        # progressão secundária (C16): 1 dia depois do natal = 1 ano de vida da Mega
        anos = (dia - self.natal_dia).days / 365.2422
        tp = self.natal_t.AddDays(anos)
        ps, pl = _lon_corpo(ae.Body.Sun, tp), _lon_corpo(ae.Body.Moon, tp)
        c["prog_sol_sen"], c["prog_sol_cos"] = _sc(ps)
        c["prog_lua_sen"], c["prog_lua_cos"] = _sc(pl)
        c["prog_lua_aspectos_natal"] = int((_aspecto(pl - self.natal) <= ORBE).sum())
        return L, c


def candidatos(ceu: Ceu, L: np.ndarray, dia: date):
    """Mapas candidatos de B6 para um dia (todos conhecidos antes do sorteio)."""
    viz = np.concatenate([ceu.mapa(dia, HORA_LOCAL + hh) for hh in VIZINHOS_H])
    p, _ = ponto_reflexo(ceu.natal, L)
    return {"IGUAL": L, "OPOSTO": (L + 180) % 360, "ESPELHO": (-L) % 360, "VIZINHO": viz,
            "PROPRIO": np.array([p, (p + 90) % 360, (p + 180) % 360, (p + 270) % 360]), "NATAL": ceu.natal}


def _nulo(ceu: Ceu, n=N_NULO):
    """Céus falsos (E2): para cada data sorteada de 1996 a 2030 (semente fixa), os MESMOS candidatos de B6
    construídos com o céu daquela data. Cada candidato é comparado com o acaso da mesma forma e tamanho."""
    rng = np.random.default_rng(SEMENTE)
    base = date(1996, 1, 1)
    dias = [base + timedelta(days=int(x)) for x in rng.integers(0, 365 * 35, n)]
    por = {nome: [] for nome in CLASSES}
    for d in dias:
        L = ceu.mapa(d)
        for nome, M in candidatos(ceu, L, d).items():
            if nome == "NATAL":
                M = L                      # natal falso = um céu qualquer
            por[nome].append(M)
    return {nome: np.array(v) for nome, v in por.items()}


def classificar(dezenas, cands, nulo):
    """B5/B6: distância média a cada candidato; percentil contra os céus falsos (menor = mais perto que o acaso)."""
    ang = angulo_dezena(dezenas)
    out, melhor, melhor_pct = {}, None, 9.0
    for nome, M in cands.items():
        d = distancia_media(dezenas, M)
        nul = nulo[nome]
        dnn = _dist(ang[None, :, None], nul[:, None, :]).min(axis=2).mean(axis=1)
        pct = float((dnn <= d).mean())
        out[nome] = (round(d, 4), round(pct, 4))
        if pct < melhor_pct:
            melhor, melhor_pct = nome, pct
    classe = melhor if melhor_pct <= PCT_NENHUM else "NENHUM"
    return classe, out


def _markov(classes_anteriores):
    """C19: próxima classe mais provável dada a última (contagem só do passado, suavização +1)."""
    seq = [c for c in classes_anteriores if c]
    if len(seq) < 30:
        return "IGUAL"
    todas = CLASSES + ("NENHUM",)
    M = {a: {b: 1 for b in todas} for a in todas}
    for a, b in zip(seq[:-1], seq[1:]):
        M[a][b] += 1
    lin = M[seq[-1]]
    cand = max((b for b in lin if b != "NENHUM"), key=lambda b: (lin[b], -todas.index(b)))
    return cand


def calcular(md, log=print, limite_s=None):
    if ae is None:
        log("astro8: biblioteca astronomy-engine ausente")
        return {"erro": "astronomy-engine ausente"}
    t0 = time.time()
    md = Path(md)
    leg = md / "entradas/real/legado"
    leg.mkdir(parents=True, exist_ok=True)
    datas, hist, acum = _datas(md), _sorteios(md), _acumulados(md)
    concs = sorted(k for k in hist if k in datas)
    if not concs or 1 not in datas:
        log("astro8: datas indisponíveis")
        return {"erro": "datas indisponíveis"}
    arq_c, arq_s = leg / "astro8_por_concurso.csv", leg / "astro8_chutes.csv"
    antigos = {int(r["concurso"]): r for r in _ler_csv(arq_c) if r.get("pre_astro8_versao") == str(VERSAO)}
    arq_p, arq_r = leg / "astro8_proximo.json", md / "automatico/astro8_resumo.json"
    if all(k in antigos for k in concs) and arq_p.is_file() and arq_r.is_file():
        try:
            if json.loads(arq_p.read_text(encoding="utf-8")).get("concurso") == max(max(hist), concs[-1]) + 1:
                return {"novos": 0, "sem_mudanca": True}
        except (ValueError, OSError):
            pass
    ceu = Ceu(datas[1])
    ch_antigos = [r for r in _ler_csv(arq_s) if int(r["concurso"]) in antigos]
    nulo = _nulo(ceu)
    classes = {k: antigos[k].get("pos_astro8_classe", "") for k in antigos}
    novos, novos_ch = [], []
    for i, k in enumerate(concs):
        if k in antigos:
            continue
        if limite_s and time.time() - t0 > limite_s:
            log("astro8: limite de tempo; continua no próximo ciclo")
            break
        dia = datas[k]
        L, pre = ceu.pre(dia)
        linha = {"concurso": k, "pre_astro8_versao": VERSAO}
        linha.update({f"pre_astro8_{a}": v for a, v in pre.items()})
        # acumulado do concurso anterior (publicado antes) — B11/C26/C27
        ant = concs[i - 1] if i else None
        if ant is not None and ant in acum and not math.isnan(acum[ant][0]):
            v = acum[ant][0]
            janela = [acum[x][0] for x in concs[max(0, i - 51):i - 1] if x in acum and not math.isnan(acum[x][0])]
            med = float(np.median([x for x in janela if x > 0])) if any(x > 0 for x in janela) else 0.0
            rel = v / med if med > 0 else 0.0
            linha["pre_astro8_acum_log"] = round(math.log1p(max(v, 0.0)), 5)
            linha["pre_astro8_acum_rel"] = round(rel, 5)
            linha["pre_astro8_regime_acumulado"] = int(acum[ant][1] in ("1", "1.0", "sim", "True"))
            linha["pre_astro8_quantico"] = round(rel * pre["fase_lua_sol"], 5)
        # engenharia reversa e classe (só depois do sorteio)
        cands = candidatos(ceu, L, dia)
        classe, sc = classificar(hist[k], cands, nulo)
        linha["pos_astro8_classe"] = classe
        for nome in CLASSES:
            linha[f"pos_astro8_classe_{nome.lower()}"] = int(classe == nome)
            linha[f"pos_astro8_dist_{nome.lower()}"], linha[f"pos_astro8_pct_{nome.lower()}"] = sc[nome]
        linha["pos_astro8_classe_nenhum"] = int(classe == "NENHUM")
        signos = (angulo_dezena(hist[k]) // 30).astype(int)
        linha["pos_astro8_signo_resultado"] = int(np.bincount(signos, minlength=12).argmax())
        # palpites ASTRO8 (pre: dependem só da data e das classes anteriores)
        anteriores = [classes.get(x, "") for x in concs[:i]]
        escolha = _markov(anteriores)
        real = set(hist[k])
        for nome, M in list(cands.items()) + [("MARKOV", cands[escolha])]:
            p6 = palpite(M)
            novos_ch.append(f"{k};ASTRO8_{nome};" + ";".join(map(str, p6)) + f";{len(set(p6) & real)}")
        classes[k] = classe
        novos.append(linha)
    if novos:
        todas = list(antigos.values()) + [{a: str(v) for a, v in l.items()} for l in novos]
        campos = ["concurso"] + sorted({a for l in todas for a in l if a != "concurso"})
        tmp = arq_c.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=campos, delimiter=";", restval="")
            w.writeheader()
            for l in sorted(todas, key=lambda x: int(x["concurso"])):
                w.writerow(l)
        tmp.replace(arq_c)
        linhas = [f"{r['concurso']};{r['tecnica']};" + ";".join(r[f"n{j}"] for j in range(1, 7)) + f";{r['acertos']}"
                  for r in ch_antigos] + novos_ch
        linhas.sort(key=lambda s: (int(s.split(";")[0]), s.split(";")[1]))
        tmp = arq_s.with_suffix(".tmp")
        tmp.write_text("\n".join(["concurso;tecnica;n1;n2;n3;n4;n5;n6;acertos"] + linhas) + "\n", encoding="utf-8")
        tmp.replace(arq_s)
    # próximo concurso (alvo futuro, B1)
    prox_k = max(max(hist), concs[-1]) + 1
    estimada = prox_k not in datas
    dia_p = datas.get(prox_k)
    if dia_p is None:                       # 0.1.23: a Caixa já publicou a data (ex.: Mega da Virada)
        try:
            from .atualizar_resultados import proximo_oficial
        except ImportError:
            from atualizar_resultados import proximo_oficial
        k_of, d_of = proximo_oficial(md)
        if k_of == prox_k:
            dia_p, estimada = date.fromisoformat(d_of), False
    if dia_p is None:                       # avança de sorteio em sorteio a partir da última data conhecida
        ult = max(k for k in datas if k < prox_k)
        dia_p = datas[ult]
        for _ in range(prox_k - ult):
            dia_p = _proxima_data(dia_p)
    Lp, prep = ceu.pre(dia_p)
    cands = candidatos(ceu, Lp, dia_p)
    escolha = _markov([classes.get(x, "") for x in concs])
    chutes = {f"ASTRO8_{n}": palpite(M) for n, M in cands.items()}
    chutes["ASTRO8_MARKOV"] = palpite(cands[escolha])
    pools = {f"ASTRO8_{n}": {str(K): palpite(M, K) for K in (6, 12, 16, 20)} for n, M in cands.items()}
    (leg / "astro8_proximo.json").write_text(json.dumps(
        {"concurso": prox_k, "data": dia_p.isoformat(), "data_estimada": estimada, "hora": "08:00", "fuso": FUSO,
         "classe_prevista_markov": escolha, "chutes": chutes, "pools": pools,
         "pre": {a: v for a, v in prep.items() if not isinstance(v, str)}}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    resumo = resumir(md, ceu, nulo, datas, hist, concs)
    info = {"novos": len(novos), "proximo": prox_k, "data_proximo": dia_p.isoformat(), "data_estimada": estimada,
            "classe_prevista": escolha, "segundos": round(time.time() - t0, 1)}
    log(f"astro8: {info}")
    return info


def resumir(md, ceu, nulo, datas, hist, concs, n_natal_falso=12):
    """E7: frequência das classes no real × esperado pelos céus falsos (cada sorteio contra um céu falso no lugar do
    dia); E3: proporção NATAL com natais falsos; D2: acerto médio das séries × 0,6 (hipergeométrica 6 de 60)."""
    from collections import Counter
    rows = {int(r["concurso"]): r for r in _ler_csv(md / "entradas/real/legado/astro8_por_concurso.csv")}
    real = Counter(r.get("pos_astro8_classe", "") for r in rows.values())
    rng = np.random.default_rng(SEMENTE + 1)
    amostra = [k for k in concs if k in rows][:: max(1, len(rows) // 1000)]
    # E1: o resultado de cada sorteio colocado na DATA DE OUTRO SORTEIO (mesmo calendário, mesmos dias e horário);
    # se a astronomia não tem relação com o resultado, as classes saem com a mesma frequência.
    esperado = Counter()
    datas_reais = [datas[k] for k in concs]
    for k in amostra:
        dia_falso = datas_reais[int(rng.integers(len(datas_reais)))]
        while dia_falso == datas[k]:
            dia_falso = datas_reais[int(rng.integers(len(datas_reais)))]
        F = ceu.mapa(dia_falso)
        c, _ = classificar(hist[k], candidatos(ceu, F, dia_falso), nulo)
        esperado[c] += 1
    real = Counter(rows[k].get("pos_astro8_classe", "") for k in amostra)
    tot_r, tot_e = sum(real.values()) or 1, sum(esperado.values()) or 1
    classes = list(CLASSES) + ["NENHUM"]
    chi = 0.0
    tabela = {}
    for c in classes:
        o = real.get(c, 0)
        e = esperado.get(c, 0) / tot_e * tot_r
        tabela[c] = {"real": o, "real_pct": round(100 * o / tot_r, 2), "acaso_pct": round(100 * esperado.get(c, 0) / tot_e, 2)}
        if e > 0:
            chi += (o - e) ** 2 / e
    try:                                   # duas amostras (real × datas embaralhadas): tabela de contingência
        from scipy.stats import chi2_contingency
        obs = np.array([[real.get(c, 0) for c in classes], [esperado.get(c, 0) for c in classes]])
        obs = obs[:, obs.sum(axis=0) > 0]
        chi, p = (float(x) for x in chi2_contingency(obs)[:2])
    except Exception:
        p = None
    # natal falso (E3): com outro "nascimento", a classe NATAL aparece tanto quanto?
    natal_falso = []
    for j in range(n_natal_falso):
        d = date(1996, 1, 1) + timedelta(days=int(rng.integers(0, 365 * 30)))
        Nf = ceu.mapa(d)
        n = sum(1 for k in amostra if distancia_media(hist[k], Nf) <= distancia_media(hist[k], ceu.mapa(datas[k])))
        natal_falso.append(round(n / max(1, len(amostra)), 4))
    n_real = sum(1 for k in amostra if distancia_media(hist[k], ceu.natal) <= distancia_media(hist[k], ceu.mapa(datas[k])))
    # séries × acaso (D2): acerto esperado por palpite de 6 = 6·6/60 = 0,6; desvio da hipergeométrica
    series = {}
    for r in _ler_csv(md / "entradas/real/legado/astro8_chutes.csv"):
        series.setdefault(r["tecnica"], []).append(int(r["acertos"]))
    var = 6 * (6 / 60) * (54 / 60) * (54 / 59)
    placar = {}
    for s, a in sorted(series.items()):
        m = float(np.mean(a))
        z = (m - 0.6) / math.sqrt(var / len(a))
        placar[s] = {"palpites": len(a), "acerto_medio": round(m, 4), "esperado_acaso": 0.6, "z": round(z, 2),
                     "ganhou_4_ou_mais": int(sum(1 for x in a if x >= 4))}
    out = {"gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "concursos": len(rows),
           "classes": tabela, "qui_quadrado": round(chi, 3), "p_valor": p,
           "leitura": "Real × datas embaralhadas entre os próprios sorteios (mesma amostra). p < 0,05 indica que a "
                      "astronomia da data muda a classe; acima disso, a classe cai como cairia com a data de outro sorteio.",
           "natal": {"proporcao_real": round(n_real / max(1, len(amostra)), 4), "natais_falsos": natal_falso},
           "series": placar, "amostra_nulo": len(amostra), "ceus_falsos": len(nulo["IGUAL"])}
    pasta = md / "automatico"
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "astro8_resumo.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    import os
    raiz = Path(__file__).resolve().parents[1]
    print(calcular(Path(os.environ.get("MRC_MEGA_DATA", raiz / "pesquisas/MEGA_REAL"))))
