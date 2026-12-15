# -*- coding: utf-8 -*-
"""TRIÂNGULO DE RASTREIO ASTRAL (método explicado pelo doug em 06/12/2026). Claude.
Para cada sorteio:
  1) o mapa do sorteio dá o SIGNO DO SORTEIO (vértice T) — variantes: signo do Sol / signo do Ascendente;
  2) cruzar com os outros 11 signos NAQUELE DIA e achar o de maior valor POSITIVO (vértice P);
  3) achar o de maior valor NEGATIVO (vértice N);
  4) terceiro elemento (pode ou não existir): os NÚMEROS ASTRONÔMICOS desses signos, postos em fórmula, batem com as dezenas sorteadas?
Valor do signo s no dia = f[distância de s até o signo do sorteio] + 0,5 × Σ natureza dos planetas que estão em s
  f = geometria dos signos (trígono +1, sextil +0,7, quadratura −1, oposição −1, resto 0); natureza: Júpiter +3, Vênus +2, Sol +1, Lua +1, Urano −1, Marte −2, Saturno −2, Plutão −2.
Números astronômicos: dezena do grau (ceil(longitude/6), 1..60), grau dentro do signo (1..30), dezena da regente tradicional do signo, índice do signo.
HIGIENE: o mapa usa só data/hora/cidade; as fórmulas e as definições estão FIXAS no código; a escolha de qualquer fórmula nos testes cegos usa SÓ o passado;
a régua do acaso desloca os sorteios em círculo contra os mapas e REFAZ a escolha (inclui as ~1.200 hipóteses)."""
import csv, itertools, json, math, os
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
L = list(csv.DictReader(open(os.path.join(AQUI, "mapas_sorte.csv"), encoding="utf-8"), delimiter=";"))
C = len(L)
NOM = ["Áries", "Touro", "Gêmeos", "Câncer", "Leão", "Virgem", "Libra", "Escorpião", "Sagitário", "Capricórnio", "Aquário", "Peixes"]
conc = np.array([int(r["concurso"]) for r in L])
tem = np.array([int(r["d1"]) > 0 for r in L])
S = np.zeros((C, 61), np.int8)
for i, r in enumerate(L):
    for k in range(1, 7):
        S[i, int(r["d%d" % k])] = 1
PL = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")
lon = {k: np.array([float(r[k + "_lon"]) for r in L]) for k in PL + ("nod", "asc", "mc", "parte_fortuna")}
NAT = {"jup": 3.0, "ven": 2.0, "sol": 1.0, "lua": 1.0, "mer": 0.0, "mar": -2.0, "sat": -2.0, "ura": -1.0, "net": 0.0, "plu": -2.0}
REG = ["mar", "ven", "mer", "lua", "sol", "mer", "ven", "mar", "jup", "sat", "sat", "jup"]            # regentes tradicionais
F = [0, 0, 0.7, -1, 1, 0, -1, 0, 1, -1, 0.7, 0]
dez = lambda x: int(x // 6) + 1                                                                      # 1..60
sgn = lambda x: int(x // 30) % 12


def triangulo(i, ancora):
    t = sgn(lon[ancora][i])
    ocup = {s: [] for s in range(12)}
    for p in PL:
        ocup[sgn(lon[p][i])].append(p)
    val = {}
    for s in range(12):
        if s == t:
            continue
        val[s] = F[(s - t) % 12] + 0.5 * sum(NAT[p] for p in ocup[s])
    P = max(val, key=lambda s: (val[s], -s))
    N = min(val, key=lambda s: (val[s], s))
    return t, P, N, ocup


def numeros_do_signo(i, s, ocup):
    """números astronômicos do signo s no dia: dezena e grau dos planetas que estão nele, dezena do regente, índice do signo."""
    oc = ocup[s]
    dz = sorted({dez(lon[p][i]) for p in oc})
    gr = sorted({int(lon[p][i] % 30) + 1 for p in oc})
    reg = dez(lon[REG[s]][i])
    if oc:
        pr = max(oc, key=lambda p: (abs(NAT[p]), p))
        main_deg, main_dez = int(lon[pr][i] % 30) + 1, dez(lon[pr][i])
        dsum = (sum(int(lon[p][i] % 30) + 1 for p in oc) % 60) or 60
    else:
        main_deg = main_dez = dsum = 0
    return dict(dz=dz, gr=gr, reg=reg, idx=s + 1, main_deg=main_deg, main_dez=main_dez, dsum=dsum)


def construir(ancora):
    """devolve (nomes das hipóteses, matriz de dezenas definidas por fórmula (NF,C), máscaras de conjuntos (NS,C,61), nomes dos conjuntos, info dos triângulos)"""
    feats = {}
    sets = {}
    info = []
    for i in range(C):
        t, P, N, ocup = triangulo(i, ancora)
        nt, nP, nN = (numeros_do_signo(i, s, ocup) for s in (t, P, N))
        f = {}
        for r, nn in (("T", nt), ("P", nP), ("N", nN)):
            f[r + "_idx"], f[r + "_reg"], f[r + "_dsum"], f[r + "_gr1"], f[r + "_dez1"] = nn["idx"], nn["reg"], nn["dsum"], nn["main_deg"], nn["main_dez"]
        for k in ("sol", "lua", "asc", "mc", "parte_fortuna"):
            f["anc_" + k] = dez(lon[k][i])
        for k, v in f.items():
            feats.setdefault(k, np.zeros(C, int))[i] = v
        for r, nn in (("T", nt), ("P", nP), ("N", nN)):
            sets.setdefault(r + "_dezenas", []).append(sorted(set(nn["dz"] + [nn["reg"]])))
            sets.setdefault(r + "_graus", []).append(sorted(set(nn["gr"])))
        sets.setdefault("PN_dezenas", []).append(sorted(set(nP["dz"] + [nP["reg"]] + nN["dz"] + [nN["reg"]])))
        sets.setdefault("PN_graus", []).append(sorted(set(nP["gr"] + nN["gr"])))
        sets.setdefault("TPN_dezenas", []).append(sorted(set(nt["dz"] + [nt["reg"]] + nP["dz"] + [nP["reg"]] + nN["dz"] + [nN["reg"]])))
        sets.setdefault("TPN_graus", []).append(sorted(set(nt["gr"] + nP["gr"] + nN["gr"])))
        info.append((t, P, N, nt, nP, nN))
    nomes_f, mats = [], []
    ks = list(feats)
    for k in ks:
        nomes_f.append(k)
        mats.append(feats[k])
    for a, b in itertools.combinations(ks, 2):
        x, y = feats[a], feats[b]
        ok = (x > 0) & (y > 0)
        s_ = (x + y) % 60
        s_ = np.where(s_ == 0, 60, s_)
        m_ = (x * y) % 60
        m_ = np.where(m_ == 0, 60, m_)
        d_ = np.abs(x - y)
        nomes_f += [f"{a}+{b}", f"{a}×{b}", f"|{a}−{b}|"]
        mats += [np.where(ok, s_, 0), np.where(ok, m_, 0), np.where(ok, d_, 0)]
    Fm = np.array(mats)
    nomes_s, masks = [], []
    for k, lst in sets.items():
        m = np.zeros((C, 61), np.int8)
        for i, r in enumerate(lst):
            for x in r:
                if 1 <= x <= 60:
                    m[i, x] = 1
        nomes_s.append(k)
        masks.append(m)
    return nomes_f, Fm, nomes_s, np.array(masks), info


def hits(Fm, masks, Sx):
    """acertos por hipótese e concurso: fórmulas = a dezena definida está sorteada; conjuntos = quantas das dezenas do conjunto foram sorteadas"""
    cc = np.arange(Sx.shape[0])[None, :]
    hf = np.where(Fm > 0, Sx[cc, np.clip(Fm, 0, 60)], 0).astype(float)
    hs = np.einsum("hcn,cn->hc", masks, Sx).astype(float)
    return np.vstack([hf, hs])


def mu_var(Fm, masks):
    d = (Fm > 0).astype(float)
    n = masks.sum(2).astype(float)
    mu = np.vstack([0.1 * d, n / 10.0])
    var = np.vstack([0.09 * d, n * (6 / 60) * (54 / 60) * (60 - n) / 59])
    return mu, var


res = {}
for ancora in ("sol", "asc"):
    nf, Fm, ns, masks, info = construir(ancora)
    idx = np.flatnonzero(tem)
    Fi, Mi, Si = Fm[:, idx], masks[:, idx], S[idx]
    names = nf + ns
    NH = len(names)
    mu, var = mu_var(Fi, Mi)
    H = hits(Fi, Mi, Si)
    cx = conc[idx]
    N = len(idx)
    T0 = int(np.searchsorted(cx, 1800))
    ok_h = var.sum(1) > 0
    zt = np.where(ok_h, (H - mu).sum(1) / np.sqrt(np.where(var.sum(1) > 0, var.sum(1), 1)), 0)
    ztr = np.where(var[:, :T0].sum(1) > 0, (H[:, :T0] - mu[:, :T0]).sum(1) / np.sqrt(np.where(var[:, :T0].sum(1) > 0, var[:, :T0].sum(1), 1)), 0)
    zte = np.where(var[:, T0:].sum(1) > 0, (H[:, T0:] - mu[:, T0:]).sum(1) / np.sqrt(np.where(var[:, T0:].sum(1) > 0, var[:, T0:].sum(1), 1)), 0)

    def andada(h, so_positivo, janela=10, inicio=1800):
        cd = np.cumsum(h - mu, axis=1)
        cv = np.cumsum(var, axis=1)
        a0 = int(np.searchsorted(cx, inicio)) + 1
        tot, vt, por = 0.0, 0.0, []
        for a in range(a0, N - janela + 1, janela):
            z = np.where(cv[:, a - 1] > 0, cd[:, a - 1] / np.sqrt(np.where(cv[:, a - 1] > 0, cv[:, a - 1], 1)), 0)
            j = int(np.argmax(z if so_positivo else np.abs(z)))
            sg = 1 if (so_positivo or z[j] >= 0) else -1
            d = sg * (h[j, a:a + janela] - mu[j, a:a + janela]).sum()
            v = var[j, a:a + janela].sum()
            tot += d
            vt += v
            por.append((int(cx[a]), names[j], float(h[j, a:a + janela].sum()), float(mu[j, a:a + janela].sum())))
        return tot / math.sqrt(vt), por

    rng = np.random.default_rng(6)
    NS = 200
    mx, an_pos, an_abs = [], [], []
    for _ in range(NS):
        s = int(rng.integers(60, N - 60))
        h = hits(Fi, Mi, np.roll(Si, s, axis=0))
        zz = np.where(ok_h, (h - mu).sum(1) / np.sqrt(np.where(var.sum(1) > 0, var.sum(1), 1)), 0)
        mx.append(float(np.abs(zz).max()))
        an_pos.append(andada(h, True)[0])
    mx, an_pos = np.array(mx), np.array(an_pos)
    zmax = float(np.abs(zt).max())
    za_pos, por_pos = andada(H, True)
    za_abs, por_abs = andada(H, False)
    ordem = np.argsort(-np.abs(zt))
    # últimos 10 sem olhar, escolha só com o passado (<=3084), direção positiva
    a = N - 10
    zp = np.where(var[:, :a].sum(1) > 0, (H[:, :a] - mu[:, :a]).sum(1) / np.sqrt(np.where(var[:, :a].sum(1) > 0, var[:, :a].sum(1), 1)), 0)
    j = int(np.argmax(zp))
    u10 = dict(regra=names[j], z_no_passado=round(float(zp[j]), 2), concursos=[int(x) for x in cx[a:]], acertos=[int(x) for x in H[j, a:]], esperado=round(float(mu[j, a:].sum()), 2),
               z=round(float((H[j, a:] - mu[j, a:]).sum() / math.sqrt(var[j, a:].sum())), 2))
    # a mesma tabela em cada sorteio: o triângulo do 2926, 2927, 3094 e 3095
    exemplos = {}
    for c in (2926, 2927, 3094, 3095):
        i = int(np.flatnonzero(conc == c)[0])
        t, P, Ng, nt, nP, nN = info[i]
        exemplos[str(c)] = dict(signo_do_sorteio=NOM[t], positivo=NOM[P], negativo=NOM[Ng], numeros_P=dict(dezenas=nP["dz"], regente=nP["reg"], graus=nP["gr"]), numeros_N=dict(dezenas=nN["dz"], regente=nN["reg"], graus=nN["gr"]),
                                numeros_T=dict(dezenas=nt["dz"], regente=nt["reg"], graus=nt["gr"]), sorteadas=[int(x) for x in np.flatnonzero(S[i])] if tem[i] else None)
    # prova futura: melhor hipótese positiva com todo o passado, aplicada ao 3095
    zall = np.where(ok_h, (H - mu).sum(1) / np.sqrt(np.where(var.sum(1) > 0, var.sum(1), 1)), 0)
    jf = int(np.argmax(zall))
    i95 = int(np.flatnonzero(conc == 3095)[0])
    if jf < len(nf):
        val95 = int(Fm[jf, i95])
        previsto = [val95] if val95 > 0 else []
    else:
        previsto = [int(x) for x in np.flatnonzero(masks[jf - len(nf), i95])]
    # contagem de triângulos: P/N repetem?
    cnt = {}
    for t, P, Ng, *_ in info:
        cnt[(NOM[P], NOM[Ng])] = cnt.get((NOM[P], NOM[Ng]), 0) + 1
    res[ancora] = dict(
        hipoteses=NH, formulas=len(nf), conjuntos=len(ns), concursos=int(N),
        maximo=dict(z=round(zmax, 2), nulo_media=round(float(mx.mean()), 2), nulo_p95=round(float(np.percentile(mx, 95)), 2), chance=round(float((np.sum(mx >= zmax) + 1) / (NS + 1)), 3)),
        andada_positiva=dict(z=round(float(za_pos), 2), janelas=len(por_pos), nulo_media=round(float(an_pos.mean()), 2), nulo_dp=round(float(an_pos.std()), 2),
                             chance=round(float((np.sum(an_pos >= za_pos) + 1) / (NS + 1)), 3), acertos=int(sum(p[2] for p in por_pos)), esperado=round(float(sum(p[3] for p in por_pos)), 1)),
        andada_com_sentido_z=round(float(za_abs), 2),
        ultimos_10=u10,
        top=[dict(nome=names[h], z_total=round(float(zt[h]), 2), z_treino=round(float(ztr[h]), 2), z_teste=round(float(zte[h]), 2), media=round(float(H[h].mean()), 4), esperado=round(float(mu[h].mean()), 4)) for h in ordem[:12]],
        conjuntos_diretos=[dict(nome=names[len(nf) + k], z_total=round(float(zt[len(nf) + k]), 2), z_teste=round(float(zte[len(nf) + k]), 2), media=round(float(H[len(nf) + k].mean()), 4), esperado=round(float(mu[len(nf) + k].mean()), 4)) for k in range(len(ns))],
        exemplos=exemplos, congelado_3095=dict(regra=names[jf], z_no_passado=round(float(zall[jf]), 2), dezenas=previsto),
        triangulos_mais_comuns=sorted(([f"{a_}/{b_}", c_] for (a_, b_), c_ in cnt.items()), key=lambda x: -x[1])[:5])
    print(ancora, "hipóteses", NH, "| máx", res[ancora]["maximo"], "| andada+", res[ancora]["andada_positiva"], "| com sentido z", res[ancora]["andada_com_sentido_z"])
    print("   últimos 10:", u10["regra"], u10["acertos"], "esp", u10["esperado"], "z", u10["z"], "| congelado 3095:", res[ancora]["congelado_3095"])
    for r in res[ancora]["top"][:5]:
        print("   ", r)
    for r in res[ancora]["conjuntos_diretos"]:
        print("   conj", r)
json.dump(res, open(os.path.join(AQUI, "triangulo_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=int)
