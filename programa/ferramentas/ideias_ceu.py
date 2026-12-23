"""Ideias 56 a 74: astros com o controle certo, calendários e física do sorteio (MRC 0.1.26).

Em todas as contas de céu aparece ao lado o "céu falso": os mesmos sorteios em ordem embaralhada contra o céu verdadeiro.
"""
import json
import math
import urllib.request
from datetime import date, timedelta
from itertools import combinations

import numpy as np

try:
    from .ideias_campo import _chi_grupos, freq, locais
    from .ideias_nucleo import _imp, fdr, julgar, mil, p2
except ImportError:
    from ideias_campo import _chi_grupos, freq, locais
    from ideias_nucleo import _imp, fdr, julgar, mil, p2

ASTROS = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")
NOME = dict(zip(ASTROS, ("Sol", "Lua", "Mercúrio", "Vênus", "Marte", "Júpiter", "Saturno", "Urano", "Netuno", "Plutão")))
ANG = (np.arange(60) + 0.5) * 6
VOLTAS = 300


def ceu(C, hora=20.0):
    """n+1 × 10 longitudes na hora pedida (Brasília)."""
    k = ("ceu", hora)
    if k not in C:
        am = _imp("astro_mapas")
        C[k] = np.array([[am._lon_corpo(b, am._tempo(d, hora)) for b in am._corpos()] if d else [np.nan] * 10 for d in C["datas"]])
        C[k] = np.nan_to_num(C[k])
    return C[k]


def velocidade(C):
    if "vel" not in C:
        C["vel"] = (ceu(C, 32.0) - ceu(C, 20.0) + 180) % 360 - 180
        C["vel"] = C["vel"] * 2
    return C["vel"]


def _onda(C, lon, h=1):
    """Força da ligação entre o ângulo das dezenas sorteadas e o de um ponto do céu (Rayleigh), por concurso: seno e cosseno."""
    n = C["n"]
    d = np.radians(ANG[None] * h - np.asarray(lon)[:n, None])
    y = C["D"] - 0.1
    return (y * np.cos(d)).sum(1), (y * np.sin(d)).sum(1)


def _forca(a, b, m):
    s = lambda x: float(x[m].sum() / math.sqrt(max((x[m] ** 2).sum(), 1e-9)))  # noqa: E731
    return s(a) ** 2 + s(b) ** 2                             # qui-quadrado com 2 graus


def _varrer(C, pontos, rng, harmonicos=(1,), rotulo="combinações"):
    """Cada ponto do céu contra as dezenas, na descoberta e na reserva, e o maior valor do céu falso (sorteios embaralhados)."""
    n = C["n"]
    i = np.arange(n)
    c = int(n * 0.7)
    L, U = [], []
    for nome, lon in pontos.items():
        for h in harmonicos:
            lonh = np.asarray(lon)[:n] * (h if h > 1 else 1)
            a, b = _onda(C, lonh, h)
            L.append({"nome": nome + (f" (harmônico {h})" if h > 1 else ""), "qui2_descoberta": round(_forca(a, b, i < c), 2), "qui2_reserva": round(_forca(a, b, i >= c), 2)})
            U.append(np.radians(lonh))
    U = np.array(U)
    hs = np.array([h for _ in pontos for h in harmonicos])
    # céu falso: a soma sobre dezenas só depende do sorteio; embaralhar = trocar qual sorteio cai em qual céu
    Zh = {h: ((C["D"] - 0.1) @ np.exp(1j * np.radians(ANG * h))) for h in harmonicos}
    maior = []
    for _ in range(VOLTAS):
        o = rng.permutation(n)
        v = 0.0
        for h in harmonicos:
            w = Zh[h][o][None, :c] * np.exp(-1j * U[hs == h][:, :c])
            q = w.real.sum(1) ** 2 / (w.real ** 2).sum(1) + w.imag.sum(1) ** 2 / (w.imag ** 2).sum(1)
            v = max(v, float(q.max()))
        maior.append(v)
    maior = np.array(maior)
    for r in L:
        r["p"] = round(float((1 + (maior >= r["qui2_descoberta"]).sum()) / (VOLTAS + 1)), 4)      # já corrigido pelo número de testes
        r["confirmou"] = bool(r["p"] < 0.05 and r["qui2_reserva"] > 5.99)
    L.sort(key=lambda r: -r["qui2_descoberta"])
    k = sum(r["confirmou"] for r in L)
    return {"veredito": "confirmada" if k else "igual ao acaso",
            "resumo": f"{len(L)} {rotulo}. A mais forte foi {L[0]['nome']} ({L[0]['qui2_descoberta']:.1f}); o céu falso chega a {maior.mean():.1f} em média, e p = {L[0]['p']:.2f}. Confirmadas: {k}.",
            "numeros": {"testes": len(L), "maiores": L[:15], "ceu_falso_maior_medio": round(float(maior.mean()), 2), "ceu_falso_maior_95": round(float(np.quantile(maior, .95)), 2)}}


def _tabela(C, grupos, rng, rotulo):
    """Vários calendários: em cada um, as dezenas mudam de frequência conforme a casa do calendário?"""
    out, L = {}, []
    for nome, g in grupos.items():
        r = _chi_grupos(C["D"], np.array([str(x) for x in g])[:C["n"]], rng, VOLTAS)
        out[nome] = r
        L.append((nome, r["p"], r["z"]))
    q = fdr([p for _, p, _ in L])
    a = [f"{n} (p {p:.3f})" for (n, p, _), x in zip(L, q) if x < 0.05]
    m = min(L, key=lambda x: x[1])
    return {"veredito": "sinal a acompanhar" if a else "igual ao acaso",
            "resumo": f"{rotulo}: " + ("fora do normal em " + ", ".join(a) if a else f"nenhum muda as dezenas além do embaralhamento (o mais forte, {m[0]}, tem p {m[1]:.2f} antes de corrigir por {len(L)} testes)") + ".", "numeros": out}


def i56(C):
    ac = _imp("astral_continuo")
    d = [C["datas"][C["n"] - 1], C["datas"][C["n"]]]
    x = ac.linha(C["ids"][-1] + 1, d[1])
    return {"veredito": "ferramenta pronta", "resumo": f"A tabela astral agora é calculada sozinha para concursos novos. Próximo ({C['ids'][-1] + 1}, {d[1].strftime('%d/%m/%Y')}): Sol em {float(x['sol_lon']):.1f}°, Lua em {float(x['lua_lon']):.1f}°. "
            "Seis colunas de mapa natal, a mansão lunar e o tarô do Sol ficam vazias, porque a regra original não está registrada.", "numeros": {"proximo": {k: v for k, v in x.items() if not k.startswith("asp_")}}}


def i57(C):
    return _varrer(C, {NOME[a]: ceu(C)[:, j] for j, a in enumerate(ASTROS)}, np.random.default_rng(57), (1, 2, 3, 4, 5, 6, 12), "testes de astro e harmônico refeitos com embaralhamento")


def i58(C):
    L = {}
    for h in (8.0, 20.0, 21.0):
        r = _varrer(C, {f"{NOME[a]} às {h:.0f}h": ceu(C, h)[:, j] for j, a in enumerate(ASTROS)}, np.random.default_rng(58))
        L[f"{h:.0f}h"] = r["numeros"]
    m = {k: v["maiores"][0] for k, v in L.items()}
    ok = any(x["confirmou"] for x in m.values())
    return {"veredito": "confirmada" if ok else "igual ao acaso", "resumo": "Nos horários usados pelo sorteio (20h e 21h) e às 8h: " + "; ".join(f"{k} p {v['p']:.2f}" for k, v in m.items()) + ". O horário exato de cada sorteio antigo não está nos dados; as três horas cobrem os possíveis.", "numeros": L}


CAPITAIS = dict(SP=(-23.5, -46.6), MG=(-19.9, -43.9), RJ=(-22.9, -43.2), BA=(-13.0, -38.5), PR=(-25.4, -49.3), RS=(-30.0, -51.2), PE=(-8.1, -34.9), CE=(-3.7, -38.5),
                PA=(-1.5, -48.5), SC=(-27.6, -48.5), GO=(-16.7, -49.3), MA=(-2.5, -44.3), PB=(-7.1, -34.9), AM=(-3.1, -60.0), ES=(-20.3, -40.3), MT=(-15.6, -56.1),
                RN=(-5.8, -35.2), PI=(-5.1, -42.8), AL=(-9.7, -35.7), DF=(-15.8, -47.9), MS=(-20.5, -54.6), SE=(-10.9, -37.1), RO=(-8.8, -63.9), TO=(-10.2, -48.3),
                AC=(-10.0, -67.8), AP=(0.0, -51.1), RR=(2.8, -60.7))


def i59(C):
    sp = _imp("seis_periodos")
    n = C["n"]
    asc, mc, usados = np.zeros(n + 1), np.zeros(n + 1), 0
    for i in range(n + 1):
        t = C["F"]["cidade_sorteio"][i] if i < n else "SÃO PAULO, SP"
        uf = t.replace(".", "").replace("/", " ").split()[-1] if t else "SP"
        usados += uf in CAPITAIS and bool(t)
        lat, lon = CAPITAIS.get(uf, CAPITAIS["SP"])
        d = C["datas"][i]
        if d:
            asc[i], mc[i] = sp._asc_mc(d.toordinal() + 1721424.5 + 23 / 24, lat, lon)
    r = _varrer(C, {"Ascendente local": asc, "Meio do Céu local": mc, "Descendente e Ascendente": asc * 2}, np.random.default_rng(59), (1, 2, 3), "testes com o céu do estado do sorteio")
    r["resumo"] += f" Cidade conhecida em {usados - 1} concursos; usei a capital do estado, e São Paulo quando falta."
    return r


def _lua_km(C):
    if "lua_km" not in C:
        am = _imp("astro_mapas")
        f = lambda d: am.ae.GeoMoon(am._tempo(d, 20.0)).Length() * 149597870.7  # noqa: E731
        C["lua_km"] = np.array([f(d) if d else 384400.0 for d in C["datas"]])
    return C["lua_km"]


def i60(C):
    pr = _imp("ideias_premio")
    r = pr._resid_volume(C).copy()
    n = C["n"]
    ok = np.flatnonzero(np.isfinite(r))
    X = pr._calendario(C)[ok]
    X = np.column_stack([X, np.log(C["preco"][ok]), ok / n, (ok / n) ** 2])
    y = r[ok] - X @ np.linalg.lstsq(X, r[ok], rcond=None)[0]
    L = []
    for j, a in enumerate(ASTROS):
        for h in (1, 2):
            t = np.radians(ceu(C)[ok, j] * h)
            F = np.column_stack([np.cos(t), np.sin(t)])
            L.append((f"{NOME[a]}{' x2' if h == 2 else ''}", F))
    f = np.radians((ceu(C)[ok, 1] - ceu(C)[ok, 0]) % 360)
    L += [("fase da Lua", np.column_stack([np.cos(f), np.sin(f)])), ("distância da Lua", np.column_stack([_lua_km(C)[ok], _lua_km(C)[ok] ** 2]))]
    c = int(len(ok) * 0.7)
    rng = np.random.default_rng(60)
    Q, fora = [], []
    for nome, F in L:                                        # tira de cada astro o que o calendário já explica
        F = (F - F.mean(0)) / (F.std(0) + 1e-9)
        F = F - X @ np.linalg.lstsq(X, F, rcond=None)[0]
        Q.append(np.linalg.qr(F[:c])[0])
        w = np.linalg.lstsq(F[:c], y[:c], rcond=None)[0]
        fora.append(float(np.corrcoef(F[c:] @ w, y[c:])[0, 1]) if (F[c:] @ w).std() > 0 else 0.0)
    v = lambda t: np.array([((q.T @ t) ** 2).sum() for q in Q]) / (t @ t)  # noqa: E731
    real = v(y[:c])
    b = c // 25
    ref = []
    for _ in range(VOLTAS):                                  # troca blocos de 25 concursos: o dinheiro tem memória
        o = np.concatenate([np.arange(k * 25, k * 25 + 25) for k in rng.permutation(b)] + [np.arange(b * 25, c)])
        ref.append(v(y[:c][o]).max())
    ref = np.array(ref)
    # um ciclo lento (Júpiter, Saturno) se confunde com qualquer sobe e desce de anos: compara com ciclos inventados de duração parecida
    dia = np.array([C["datas"][i].toordinal() for i in ok], float)
    ano = {"Sol": 1, "Lua": 0.0748, "Mercúrio": 1, "Vênus": 1, "Marte": 1.88, "Júpiter": 11.86, "Saturno": 29.5, "Urano": 84, "Netuno": 165, "Plutão": 248}
    inventado = []
    for nome, _ in L:
        T0 = ano.get(nome.replace(" x2", ""), 0.0808) / (2 if "x2" in nome else 1)
        k = 0
        for f_ in np.linspace(0.6, 1.6, 101):
            t = 2 * np.pi * dia / (365.25 * T0 * f_)
            F = np.column_stack([np.cos(t), np.sin(t)])
            F = F - X @ np.linalg.lstsq(X, F, rcond=None)[0]
            k += ((np.linalg.qr(F[:c])[0].T @ y[:c]) ** 2).sum() / (y[:c] @ y[:c]) >= real[len(inventado)]
        inventado.append((1 + k) / 102)
    T = [{"nome": n_, "p_ciclo_inventado": round(iv, 3), "explica_pct": round(100 * float(a), 2), "p": round(float((1 + (ref >= a).sum()) / (VOLTAS + 1)), 4), "correlacao_reserva": round(g, 3)} for (n_, _), a, g, iv in zip(L, real, fora, inventado)]
    for t in T:
        periodo = ano.get(t["nome"].replace(" x2", ""), 0.0808) / (2 if "x2" in t["nome"] else 1)
        t["voltas_no_historico"] = round((dia[-1] - dia[0]) / 365.25 / periodo, 1)      # com menos de 5 voltas não há repetição para confirmar
        t["confirmou"] = bool(t["voltas_no_historico"] >= 5 and t["p"] < 0.05 and t["p_ciclo_inventado"] < 0.05 and t["correlacao_reserva"] > 0.1)
    T.sort(key=lambda t: t["p"])
    k = sum(t["confirmou"] for t in T)
    return {"veredito": "confirmada" if k else "sem efeito", "resumo": f"{len(T)} testes de astro sobre o dinheiro apostado, já descontados prêmio, calendário, preço e tendência. O mais forte ({T[0]['nome']}) explica {T[0]['explica_pct']:.1f}% e tem p {T[0]['p']:.3f}, mas {100 * T[0]['p_ciclo_inventado']:.0f}% dos ciclos inventados de duração parecida explicam o mesmo ou mais e ele só deu {T[0]['voltas_no_historico']:.1f} voltas no período. Confirmados: {k}.", "numeros": {"testes": T}}


def i61(C):
    L = ceu(C)
    P = {}
    for a, b, c in combinations(range(10), 3):               # um astro no ponto médio dos outros dois
        for x, y, z in ((a, b, c), (a, c, b), (b, c, a)):
            P[f"{NOME[ASTROS[x]]} + {NOME[ASTROS[y]]} − {NOME[ASTROS[z]]}"] = L[:, x] + L[:, y] - L[:, z]
    return _varrer(C, P, np.random.default_rng(61), (1,), "combinações de três astros")


def i62(C):
    V, n = velocidade(C), C["n"]
    G = {}
    for j, a in enumerate(ASTROS[2:], 2):
        G[f"{NOME[a]} retrógrado"] = ["sim" if v < 0 else "não" for v in V[:n, j]]
        lim = np.quantile(np.abs(V[:n, j]), 0.1)
        G[f"{NOME[a]} parado"] = ["sim" if abs(v) <= lim else "não" for v in V[:n, j]]
    q = np.quantile(V[:n, 1], [1 / 3, 2 / 3])
    G["velocidade da Lua"] = np.searchsorted(q, V[:n, 1]).astype(str)
    return _tabela(C, G, np.random.default_rng(62), "Movimento dos planetas")


def i63(C):
    km, n = _lua_km(C), C["n"]
    f = np.radians((ceu(C)[:, 1] - ceu(C)[:, 0]) % 360)
    mare = (384400 / km) ** 3 * (1 + 0.46 * np.cos(2 * f))   # força da maré: Lua perto e alinhada com o Sol
    G = {"distância da Lua": np.searchsorted(np.quantile(km[:n], [.25, .5, .75]), km[:n]).astype(str), "maré": np.searchsorted(np.quantile(mare[:n], [.25, .5, .75]), mare[:n]).astype(str),
         "fase da Lua": (np.degrees(f[:n]) // 45).astype(int).astype(str)}
    r = _tabela(C, G, np.random.default_rng(63), "Lua e marés")
    x = (mare - mare[:n].mean()) / mare[:n].std()
    r["numeros"]["quentes_na_mare_alta"] = julgar({"quentes na maré alta, frias na baixa": (freq(C, 60) - .1) * x[:, None]}, C["D"])
    return r


def hebraico(d):
    """Mês e dia do calendário hebraico (contas de molad e adiamentos)."""
    def dias(a):
        m = (235 * a - 234) // 19
        p = 12084 + 13753 * m
        x = m * 29 + p // 25920
        return x + (1 if (3 * (x + 1)) % 7 < 3 else 0)

    def ano_novo(a):
        y0, y1, y2 = dias(a - 1), dias(a), dias(a + 1)
        return -1373427 - 1 + y1 + (2 if y2 - y1 == 356 else 1 if y1 - y0 == 382 else 0) + 1
    o = d.toordinal()
    a = d.year + 3761
    while ano_novo(a) > o:
        a -= 1
    dia = o - ano_novo(a)
    tam = ano_novo(a + 1) - ano_novo(a)
    bis = (7 * a + 1) % 19 < 7
    meses = [30, 30 if tam % 10 == 5 else 29, 29 if tam % 10 == 3 else 30, 29, 30] + ([30, 29] if bis else [29]) + [30, 29, 30, 29, 30, 29]
    for i, t in enumerate(meses):
        if dia < t:
            return i + 1, dia + 1
        dia -= t
    return len(meses), 30


def i64(C):
    n = C["n"]
    ac = _imp("astral_continuo")
    d = C["datas"][:n]
    L = ceu(C)[:n]
    o = [x.toordinal() for x in d]
    heb = [hebraico(x) for x in d]
    G = {"dia lunar chinês (metades de 5)": [str(int(((b - a) % 360) // 60)) for a, b in L[:, :2]], "mês solar chinês": [str(int(((a - 315) % 360) // 30)) for a in L[:, 0]],
         "tronco do dia": [str((x + 4) % 10) for x in o], "ramo do dia": [str((x + 2) % 12) for x in o], "mês hebraico": [str(a) for a, _ in heb], "terço do mês hebraico": [str((b - 1) // 10) for _, b in heb],
         "selo maia (20)": [str((x + 1) % 20) for x in o], "tom maia (13)": [str((x + 9) % 13) for x in o], "ano chinês (12)": [str((x.year - 4 - (x.month == 1)) % 12) for x in d]}
    assert ac                                               # as mesmas contas da tabela astral
    return _tabela(C, G, np.random.default_rng(64), "Calendários chinês, hebraico e maia")


# ------------------------------------------------------------------ dados públicos de fora (guardados no PC)
def _baixar(C, nome, url, dias=30, tempo=40):
    """GET simples de dado público, sem nada do usuário. Guarda uma cópia e só repete depois de `dias`."""
    p = C["md"] / "automatico/dados_publicos" / nome
    if p.is_file() and (date.today() - date.fromtimestamp(p.stat().st_mtime)).days < dias:
        return p.read_text(encoding="utf-8")
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=tempo) as r:
            t = r.read().decode("utf-8", "replace")
    except Exception as exc:
        if p.is_file():
            return p.read_text(encoding="utf-8")
        raise SemDado(f"não consegui baixar de {url.split('/')[2]}: {exc}") from exc
    p.write_text(t, encoding="utf-8")
    return t


class SemDado(Exception):
    """Falta um dado que o MRC não tem; a ideia fica na fila e tenta de novo depois."""


def ler_solar(texto):
    out = {}
    for x in texto.splitlines():
        c = x.split()
        if len(c) >= 27 and c[0].isdigit() and len(c[0]) == 4:
            ap, sn, fl = float(c[23]), float(c[24]), float(c[25])
            out[date(int(c[0]), int(c[1]), int(c[2]))] = (ap if ap >= 0 else np.nan, sn if sn >= 0 else np.nan, fl if fl > 0 else np.nan)
    return out


def _quartis(x):
    x = np.asarray(x, float)
    ok = np.isfinite(x)
    g = np.full(len(x), "", object)
    if ok.sum() > 200:
        g[ok] = np.searchsorted(np.quantile(x[ok], [.25, .5, .75]), x[ok]).astype(str)
    return g.astype(str)


def i65(C):
    S = ler_solar(_baixar(C, "atividade_solar.txt", "https://kp.gfz.de/app/files/Kp_ap_Ap_SN_F107_since_1932.txt"))
    if len(S) < 5000:
        raise SemDado("arquivo de atividade solar em formato diferente do esperado")
    V = np.array([S.get(d - timedelta(days=1), (np.nan,) * 3) if d else (np.nan,) * 3 for d in C["datas"][:C["n"]]])
    return _tabela(C, {n: _quartis(V[:, j]) for j, n in enumerate(("índice geomagnético Ap da véspera", "manchas solares da véspera", "fluxo solar da véspera"))}, np.random.default_rng(65), "Atividade solar e geomagnética")


def i66(C):
    d = [x for x in C["datas"][:C["n"]] if x]
    fim = min(max(d), date.today() - timedelta(days=6))
    t = _baixar(C, "clima_sao_paulo.json", "https://archive-api.open-meteo.com/v1/archive?latitude=-23.55&longitude=-46.63&start_date=1996-03-11"
                f"&end_date={fim.isoformat()}&hourly=temperature_2m,relative_humidity_2m,surface_pressure&timezone=America%2FSao_Paulo", tempo=120)
    j = json.loads(t).get("hourly") or {}
    if not j.get("time"):
        raise SemDado("clima em formato diferente do esperado")
    ix = {h: i for i, h in enumerate(j["time"])}
    L = locais(C)
    cid = C["F"]["cidade_sorteio"]
    V = np.full((C["n"], 3), np.nan)
    for i, x in enumerate(C["datas"][:C["n"]]):
        k = ix.get(f"{x.isoformat()}T20:00") if x else None
        if k is not None and (cid[i].endswith("SP") or not cid[i]):
            V[i] = [np.nan if j[c][k] is None else j[c][k] for c in ("temperature_2m", "relative_humidity_2m", "surface_pressure")]
    assert len(L) == C["n"]
    return _tabela(C, {n: _quartis(V[:, k]) for k, n in enumerate(("temperatura às 20h", "umidade às 20h", "pressão às 20h"))}, np.random.default_rng(66), "Clima de São Paulo na hora do sorteio")


def i67(C):
    rng = np.random.default_rng(67)
    n = C["n"]
    o = rng.permutation(n + 1)
    F = ceu(C)[o]
    a, b = i57(C)["numeros"], _varrer(C, {NOME[x]: F[:, j] for j, x in enumerate(ASTROS)}, rng, (1, 2, 3, 4, 5, 6, 12), "testes no céu falso")["numeros"]
    return {"veredito": "ferramenta pronta", "resumo": f"Todas as contas de céu (57 a 66) já mostram o céu falso ao lado. Exemplo com dez astros: maior valor {a['maiores'][0]['qui2_descoberta']:.1f} no céu verdadeiro e {b['maiores'][0]['qui2_descoberta']:.1f} em um céu sorteado.",
            "numeros": {"verdadeiro": a["maiores"][:5], "falso": b["maiores"][:5], "limite_de_95": a["ceu_falso_maior_95"]}}


# ------------------------------------------------------------------ física do sorteio
def i68(C):
    D, n = C["D"].astype(float), C["n"]
    rng = np.random.default_rng(68)
    L = []

    def q(X):
        return float(((X.sum(0) - len(X) * .1) ** 2).sum() / (len(X) * .1 * .9 * 60 / 59))      # segue ~qui² com 59 graus
    for nome, a, b in [("todos", 0, n)] + [(f"{C['ids'][a]} a {C['ids'][min(a + 500, n) - 1]}", a, min(a + 500, n)) for a in range(0, n - 250, 500)]:
        ref = np.array([q(np.eye(60)[np.argpartition(rng.random((b - a, 60)), 5, 1)[:, :6]].sum(1)) for _ in range(2000 if nome == "todos" else 300)])
        v = q(D[a:b])
        L.append({"trecho": nome, "qui2": round(v, 1), "esperado": round(float(ref.mean()), 1), "p": round(float((1 + (ref >= v).sum()) / (len(ref) + 1)), 4)})
    f = D.sum(0)
    f1, f2 = D[:n // 2].sum(0), D[n // 2:].sum(0)
    r = float(np.corrcoef(f1, f2)[0, 1])                     # defeito físico se repetiria nas duas metades
    zr = math.atanh(r) * math.sqrt(57)
    g = freq(C, 10 ** 6) * 10 ** 6 / np.maximum(np.arange(n + 1), 1)[:, None]
    ap = julgar({"apostar nas mais sorteadas de sempre": g}, C["D"])[0]
    fora = L[0]["p"] < .05
    return {"veredito": "sinal a acompanhar" if fora or min(x["p"] for x in L[1:]) * (len(L) - 1) < .05 else "igual ao acaso",
            "resumo": f"No histórico todo, a diferença entre as bolas tem p {L[0]['p']:.3f}" + (", fora do comum" if fora else ", normal") + f": a {int(np.argmax(f)) + 1} saiu {int(f.max())} vezes e a {int(np.argmin(f)) + 1}, {int(f.min())}, para {n / 10:.0f} esperadas. "
            f"Entre a primeira e a segunda metade do histórico, a semelhança é {r:+.2f} (z {zr:+.1f}). Apostar sempre nas mais sorteadas até ali fez {ap['acertos']:.3f} acertos em 20 (acaso 2).",
            "numeros": {"trechos": L, "semelhanca_entre_metades": round(r, 3), "z": round(zr, 2), "aposta": ap, "vezes": {str(i + 1): int(x) for i, x in enumerate(f)}}}


def i69(C):
    O = C["F"]["ordem"]
    O = O[O[:, 0] > 0] - 1
    m = len(O)
    M = np.array([np.bincount(O[:, j], minlength=60) for j in range(6)], float)
    E = M.sum(0) / 6
    rng = np.random.default_rng(69)
    q = lambda X: float(((X - X.sum(0) / 6) ** 2 / np.maximum(X.sum(0) / 6, 1e-9)).sum())  # noqa: E731
    v = q(M)
    ref = np.array([q(np.array([np.bincount(Y[:, j], minlength=60) for j in range(6)], float)) for Y in (np.take_along_axis(O, np.argsort(rng.random(O.shape), 1), 1) for _ in range(300))])
    z = (M[0] - E) / np.sqrt(E * 5 / 6)
    b = int(np.argmax(z))
    p1 = 1 - (1 - p2(z[b]) / 2) ** 60
    p = float((1 + (ref >= v).sum()) / 301)
    return {"veredito": "sinal a acompanhar" if p < .05 else "igual ao acaso", "resumo": f"{m} sorteios com ordem. As posições de saída são {'desiguais' if p < .05 else 'equilibradas'} (p {p:.2f}). A bola que mais saiu primeiro foi a {b + 1} ({int(M[0, b])} vezes, esperado {E[b]:.0f}); a chance de alguma das 60 chegar a isso por sorte é {100 * p1:.0f}%.",
            "numeros": {"p": round(p, 4), "primeira_bola": [{"bola": int(i) + 1, "vezes": int(M[0, i]), "esperado": round(float(E[i]), 1)} for i in np.argsort(-z)[:10]]}}


def i70(C):
    g = locais(C)
    D = C["D"].astype(float)
    L = []
    ult = None
    for i in range(1, C["n"]):
        a, b = g[max(0, i - 30):i], g[i:i + 30]
        if (a != "").sum() < 20 or (b != "").sum() < 20 or (ult is not None and i - ult < 60):
            continue
        ma, mb = (max(set(x[x != ""].tolist()), key=x.tolist().count) for x in (a, b))
        if ma != mb and g[i] == mb and (a == ma).sum() >= 20 and (b == mb).sum() >= 20:
            w = min(200, i, C["n"] - i)
            x, y = D[i - w:i].mean(0), D[i:i + w].mean(0)
            q = float(((x - y) ** 2 / (2 * .09 / w)).sum() * 59 / 60)
            L.append({"concurso": C["ids"][i], "data": str(C["datas"][i]), "de": ma, "para": mb, "qui2": round(q, 1), "z": round((q - 59) / math.sqrt(118), 2), "concursos_de_cada_lado": w})
            ult = i
    q = fdr([p2(max(x["z"], 0)) for x in L])
    k = sum(v < .05 for v in q)
    return {"veredito": "sinal a acompanhar" if k else "igual ao acaso", "resumo": f"{len(L)} trocas claras de lugar do sorteio; em {k} a frequência das bolas mudou além do acaso. Troca de lugar é o sinal mais próximo de troca de equipamento que existe nos dados.", "numeros": {"trocas": L}}


def i71(C):
    return {"veredito": "precisa de dado", "resumo": "Peso, tamanho e conjunto de bolas de cada sorteio não estão nos dados que a Caixa publica junto com o resultado. Se você tiver um laudo ou planilha, o MRC pode cruzar.", "numeros": {}}


def simular_globo(desvio, sorteios=1200, semente=73, passos=260):
    """Globo simplificado em 3D: 60 bolas agitadas, a que chega ao fundo sai. Dez bolas têm massa (1 + desvio)."""
    rng = np.random.default_rng(semente)
    m = np.ones(60)
    m[:10] += desvio
    cont = np.zeros(60)
    lote = 200
    for _ in range(sorteios // lote):
        x = rng.normal(0, .4, (lote, 60, 3))
        v = np.zeros_like(x)
        dentro = np.ones((lote, 60), bool)
        saem = 0
        for t in range(10 ** 4):
            ar = rng.normal(0, 1, x.shape) * 9 / m[None, :, None]            # o mesmo empurrão move menos a bola pesada
            v += 0.03 * (ar - np.array([0, 0, 6.0]) - 1.5 * v / m[None, :, None])
            x += 0.03 * v
            r = np.linalg.norm(x, axis=2, keepdims=True)
            fora = r > 1
            u = x / np.maximum(r, 1e-9)
            vr = (v * u).sum(2, keepdims=True)
            v = np.where(fora & (vr > 0), v - 1.7 * vr * u, v)
            x = np.where(fora, u, x)
            if t > passos and (t - passos) % 25 == 0:
                h = np.where(dentro, x[:, :, 2] + 0.6 * np.hypot(x[:, :, 0], x[:, :, 1]), 9)
                j = h.argmin(1)
                dentro[np.arange(lote), j] = False
                np.add.at(cont, j, 1)
                saem += 1
                if saem == 6:
                    break
    tot = sorteios // lote * lote
    return cont[:10].mean() / tot, cont[10:].mean() / tot


def i73(C):
    n = C["n"]
    L = []
    for d in (0.01, 0.03, 0.10, 0.30):
        a, b = simular_globo(d)
        L.append({"massa_a_mais_pct": round(100 * d), "chance_bola_pesada": round(float(a), 4), "chance_bola_normal": round(float(b), 4)})
    poder = []
    for vies in (0.02, 0.05, 0.10, 0.20, 0.30):               # uma bola com chance 0,1 × (1 + viés)
        d = 0.1 * vies
        poder.append({"vies_pct": round(100 * vies), "concursos_necessarios": math.ceil((3.3 * math.sqrt(.09) + 0.84 * math.sqrt(.09)) ** 2 / d ** 2)})
    x = next(p for p in poder if p["vies_pct"] == 10)
    vis = 100 * 4.14 * .3 / math.sqrt(n) / .1
    return {"veredito": "ferramenta pronta", "resumo": f"Uma bola com 10% mais chance que as outras só seria percebida depois de {mil(x['concursos_necessarios'])} concursos; com os {mil(n)} atuais, só um desvio acima de {vis:.0f}% apareceria. "
            f"No globo simulado, dez bolas {L[-1]['massa_a_mais_pct']}% mais pesadas saíram em {100 * L[-1]['chance_bola_pesada']:.1f}% dos sorteios, contra {100 * L[-1]['chance_bola_normal']:.1f}% das outras. É um globo simplificado, não o da Caixa.",
            "numeros": {"globo_simulado": L, "concursos_para_notar": poder}}


def i74(C):
    return {"veredito": "precisa de dado", "resumo": "Medir o tempo entre as bolas exige os vídeos dos sorteios, que não estão no PC. O MRC já lê vídeo; faltam os arquivos.", "numeros": {}}


def i72(C):
    return _imp("ideias_prova").i98(C, fisica=True)


IDEIAS = {k: globals()[f"i{k}"] for k in range(56, 75)}
