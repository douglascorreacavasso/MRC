# -*- coding: utf-8 -*-
"""MÉTODO ASTRAL DA MEGA (explicado de novo pelo doug em 06/12/2026, 16:07). Claude.
 - Mapa natal da MEGA: o dia do 1º sorteio (11/03/1996), com horário (20:00 de Brasília; ASSUNÇÃO: o horário real do 1º sorteio não está nos dados).
 - Mapas dos 12 signos: nascidos no mesmo ano (1996) e no mesmo lugar (Brasília), Sol a ~15° de cada signo, ao meio-dia.
 - Para CADA sorteio (data e hora, trânsitos do céu daquele momento), área FINANCEIRA (Júpiter, Vênus, Sol, Parte da Fortuna, casas 2 e 8, Meio do Céu):
     A = signo CRUZADO com a Mega (sinastria + trânsitos sobre o mapa composto) de MELHOR resultado financeiro
     B = signo SOZINHO de melhor resultado financeiro (trânsitos sobre o mapa do signo)
     C = signo cruzado PIOR       D = signo sozinho PIOR
     E = números astronômicos/astrológicos/numerologia de A, B, C, D, postos em fórmulas DINÂMICAS (biblioteca grande de receitas) que reproduzam as dezenas.
 - Compara A–E, aplica em todos os concursos e cruza com períodos micro (2–13) e grandes (25, 100, 125).
HIGIENE: o mapa só usa data/hora/cidade; definições e receitas FIXAS no código; escolha de receita nos testes cegos usa SÓ o passado; a régua do acaso
desloca os sorteios em círculo contra os mapas e REFAZ toda a procura (inclusive a escolha e a busca de períodos)."""
import csv, itertools, json, math, os, sys
import numpy as np

sys.path.insert(0, r"E:/PROJETOS/ASTRAL/PROGRAMA_V1")
from astral import efemerides as E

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
TR = np.array([[float(r[p + "_lon"]) for p in PL] for r in L])                          # trânsitos (C,10)
NATV = np.array([1.0, 1.0, 0.5, 2.0, -2.0, 3.0, -2.0, -1.0, -0.5, -2.0])               # natureza financeira dos planetas
dez = lambda x: np.floor(np.asarray(x) / 6).astype(int) % 60 + 1                         # 1..60
LAT, LON = -15.7801, -47.9292                                                           # Brasília
Q = ["jup", "ven", "sol", "pf", "c2", "c8", "mc"]
WQ = np.array([2.0, 2.0, 1.0, 1.5, 1.5, 1.0, 1.0])


def mapa(ano, mes, dia, hora_local):
    fu, _ = E.fuso_brasil(ano, mes, dia, hora_local)
    jd = E.jd_de(ano, mes, dia, hora_local - fu)
    pos = E.posicoes(jd)
    cs = E.casas(jd, LAT, LON)
    diurno = E.casa_de(pos["sol"][0], cs["cuspides"]) >= 7
    pf = (cs["asc"] + pos["lua"][0] - pos["sol"][0]) % 360 if diurno else (cs["asc"] + pos["sol"][0] - pos["lua"][0]) % 360
    pl = np.array([pos[p][0] for p in PL])
    pts = np.array([pos["jup"][0], pos["ven"][0], pos["sol"][0], pf, cs["cuspides"][1], cs["cuspides"][7], cs["mc"]])
    return pl, pts, cs["asc"]


MEGA_PL, MEGA_Q, MEGA_ASC = mapa(1996, 3, 11, 20.0)
SIG_PL, SIG_Q = [], []
import datetime
for s in range(12):
    alvo = 30 * s + 15
    melhor = None
    d0 = datetime.date(1996, 1, 1)
    for k in range(366):
        d = d0 + datetime.timedelta(days=k)
        if d.year != 1996:
            break
        sol = E.posicoes(E.jd_de(d.year, d.month, d.day, 15.0))["sol"][0]
        dif = abs((sol - alvo + 180) % 360 - 180)
        if melhor is None or dif < melhor[0]:
            melhor = (dif, d)
    d = melhor[1]
    pl, pts, _ = mapa(d.year, d.month, d.day, 12.0)
    SIG_PL.append(pl)
    SIG_Q.append(pts)
SIG_PL, SIG_Q = np.array(SIG_PL), np.array(SIG_Q)                                       # (12,10), (12,7)


def mid(a, b):
    return (a + ((b - a + 180) % 360 - 180) / 2) % 360


COMP = np.array([[mid(MEGA_Q[q], SIG_Q[s, q]) for q in range(7)] for s in range(12)])   # mapa composto financeiro (12,7)
ANG = np.array([0, 60, 90, 120, 180.0])


def score(trl, pts):
    """trl (M,10) planetas que transitam; pts (M,7) pontos financeiros; devolve (M,): soma assinada ponderada de aspectos (orbe 6°)"""
    dev = np.abs((trl[:, :, None] - pts[:, None, :] + 180) % 360 - 180)                  # (M,10,7)
    d = np.abs(dev[..., None] - ANG)                                                    # (M,10,7,5)
    k = d.argmin(-1)
    forca = np.maximum(0, 1 - d.min(-1) / 6.0)
    nat = NATV[None, :, None]
    contrib = np.where(k == 0, nat, np.where((k == 1) | (k == 3), 0.7 * nat, -np.abs(nat) * np.where(nat < 0, 1.0, 0.5)))
    return (forca * contrib * WQ[None, None, :]).sum((1, 2))


SYN = np.array([score(np.repeat(SIG_PL[s][None], 1, 0), MEGA_Q[None])[0] for s in range(12)])   # sinastria estática (os planetas do signo sobre os pontos da Mega)
SOLO = np.stack([score(TR, np.repeat(SIG_Q[s][None], C, 0)) for s in range(12)], 1)             # (C,12)
CRUZ = np.stack([SYN[s] + score(TR, np.repeat(COMP[s][None], C, 0)) for s in range(12)], 1)
papeis = {"A": CRUZ.argmax(1), "B": SOLO.argmax(1), "C": CRUZ.argmin(1), "D": SOLO.argmin(1)}
# ---------------- números astronômicos de cada papel
SDZ = dez(SIG_PL[:, [0, 1, 5, 3]])                                                    # (12,4): dezena do Sol, Lua, Júpiter, Vênus do mapa do signo
CDZ = dez(COMP[:, [0, 1]])                                                            # (12,2): dezena de Júpiter e Vênus no mapa composto
feats = {}
conj = {}
for r, ix in papeis.items():
    feats[r + "_idx"] = ix + 1
    for j, nm in enumerate(("sol", "lua", "jup", "ven")):
        feats[f"{r}_{nm}"] = SDZ[ix, j]
    feats[r + "_cjup"] = CDZ[ix, 0]
    feats[r + "_cven"] = CDZ[ix, 1]
    conj[r] = np.concatenate([SDZ[ix], CDZ[ix]], 1)                                  # (C,6) dezenas "diretas" do papel
for nm, k in (("sol", 0), ("lua", 1), ("jup", 5), ("ven", 3), ("mar", 4), ("sat", 6)):
    feats["dia_" + nm] = dez(TR[:, k])
feats["dia_asc"] = dez(np.array([float(r["asc_lon"]) for r in L]))
feats["dia_mc"] = dez(np.array([float(r["mc_lon"]) for r in L]))
feats["dia_pf"] = dez(np.array([float(r["parte_fortuna_lon"]) for r in L]))
dd = [datetime.date.fromisoformat(r["data"]) for r in L]
raiz = lambda n: 1 + (n - 1) % 9
feats["num_dia"] = np.array([x.day for x in dd])
feats["num_mes"] = np.array([x.month for x in dd])
feats["num_raiz"] = np.array([raiz(int(x.strftime("%Y%m%d")[:4]) + x.month + x.day) for x in dd])
feats["mega_sol"] = np.full(C, int(dez(MEGA_Q[2])))
feats["mega_asc"] = np.full(C, int(dez(MEGA_ASC)))
nomes_f, mats = [], []
ks = list(feats)
for k in ks:
    nomes_f.append(k)
    mats.append(np.asarray(feats[k], int))
for a, b in itertools.combinations(ks, 2):
    x, y = np.asarray(feats[a], int), np.asarray(feats[b], int)
    s_ = (x + y) % 60
    m_ = (x * y) % 60
    nomes_f += [f"{a}+{b}", f"{a}×{b}", f"|{a}−{b}|"]
    mats += [np.where(s_ == 0, 60, s_), np.where(m_ == 0, 60, m_), np.abs(x - y)]
Fm = np.array(mats)
Fm[Fm > 60] = 0
nomes_s, masks = [], []
pares = [("A",), ("B",), ("C",), ("D",)] + list(itertools.combinations("ABCD", 2)) + [("A", "B", "C", "D")]
for pr in pares:
    m = np.zeros((C, 61), np.int8)
    for r in pr:
        for k in range(6):
            m[np.arange(C), conj[r][:, k]] = 1
    nomes_s.append("conj_" + "∪".join(pr))
    masks.append(m)
masks = np.array(masks)
idx = np.flatnonzero(tem)
Fi, Mi, Si, cx = Fm[:, idx], masks[:, idx], S[idx], conc[idx]
N = len(idx)
names = nomes_f + nomes_s
NH = len(names)


def hits(Fx, Mx, Sx):
    cc = np.arange(Sx.shape[0])[None, :]
    hf = np.where(Fx > 0, Sx[cc, np.clip(Fx, 0, 60)], 0).astype(np.float32)
    hs = np.einsum("hcn,cn->hc", Mx, Sx).astype(np.float32)
    return np.vstack([hf, hs])


n = Mi.sum(2).astype(float)
mu = np.vstack([0.1 * (Fi > 0), n / 10.0]).astype(np.float32)
var = np.vstack([0.09 * (Fi > 0), n * (6 / 60) * (54 / 60) * (60 - n) / 59]).astype(np.float32)
VS = var.sum(1)
ok = VS > 0
zf = lambda h: np.where(ok, (h - mu).sum(1) / np.sqrt(np.where(ok, VS, 1)), 0)
H = hits(Fi, Mi, Si)
zt = zf(H)
T0 = int(np.searchsorted(cx, 1800))
vtr, vte = var[:, :T0].sum(1), var[:, T0:].sum(1)
ztr = np.where(vtr > 0, (H[:, :T0] - mu[:, :T0]).sum(1) / np.sqrt(np.where(vtr > 0, vtr, 1)), 0)
zte = np.where(vte > 0, (H[:, T0:] - mu[:, T0:]).sum(1) / np.sqrt(np.where(vte > 0, vte, 1)), 0)
# ---- períodos: micro 2..13 e grandes 25, 100, 125 (força máxima de uma onda na série de acertos de cada receita)
PER = list(range(2, 14)) + [25, 100, 125]
tt = np.arange(N)
BAS = np.concatenate([np.cos(2 * np.pi * tt[:, None] / np.array(PER)[None]), np.sin(2 * np.pi * tt[:, None] / np.array(PER)[None])], 1).astype(np.float32)


def per_stat(h):
    r = (h - mu) / np.sqrt(np.where(var > 0, var, 1))
    r = np.where(var > 0, r, 0)
    pw = (r @ BAS)
    np_ = len(PER)
    p = (pw[:, :np_] ** 2 + pw[:, np_:] ** 2) / np.maximum((r ** 2).sum(1, keepdims=True), 1e-9) * 1.0
    return p.max(1), np.array(PER)[p.argmax(1)]


pk, pp = per_stat(H)


def andada(h, positivo, janela=10, inicio=1800):
    cd = np.cumsum(h - mu, axis=1)
    cv = np.cumsum(var, axis=1)
    a0 = int(np.searchsorted(cx, inicio)) + 1
    tot, vt, por = 0.0, 0.0, []
    for a in range(a0, N - janela + 1, janela):
        z = np.where(cv[:, a - 1] > 0, cd[:, a - 1] / np.sqrt(np.where(cv[:, a - 1] > 0, cv[:, a - 1], 1)), 0)
        j = int(np.argmax(z if positivo else np.abs(z)))
        sg = 1 if (positivo or z[j] >= 0) else -1
        tot += sg * (h[j, a:a + janela] - mu[j, a:a + janela]).sum()
        vt += var[j, a:a + janela].sum()
        por.append((int(cx[a]), names[j], float(h[j, a:a + janela].sum()), float(mu[j, a:a + janela].sum())))
    return tot / math.sqrt(vt), por


rng = np.random.default_rng(6)
NS = 100
mx, an, pkm = [], [], []
for _ in range(NS):
    s = int(rng.integers(60, N - 60))
    h = hits(Fi, Mi, np.roll(Si, s, axis=0))
    mx.append(float(np.abs(zf(h)).max()))
    an.append(andada(h, True)[0])
    pkm.append(float(per_stat(h)[0].max()))
mx, an, pkm = np.array(mx), np.array(an), np.array(pkm)
za, por = andada(H, True)
zab, _ = andada(H, False)
ordem = np.argsort(-np.abs(zt))
a = N - 10
zp = np.where(var[:, :a].sum(1) > 0, (H[:, :a] - mu[:, :a]).sum(1) / np.sqrt(np.where(var[:, :a].sum(1) > 0, var[:, :a].sum(1), 1)), 0)
j = int(np.argmax(zp))
u10 = dict(regra=names[j], z_no_passado=round(float(zp[j]), 2), concursos=[int(x) for x in cx[a:]], acertos=[int(x) for x in H[j, a:]], esperado=round(float(mu[j, a:].sum()), 2),
           z=round(float((H[j, a:] - mu[j, a:]).sum() / math.sqrt(var[j, a:].sum())), 2))


def melhor_papel(r):
    ok_ = [h for h in range(NH) if (r + "_" in names[h] or names[h].startswith("conj_") and r in names[h])]
    h = max(ok_, key=lambda x: abs(zt[x]))
    return dict(papel=r, nome=names[h], z_total=round(float(zt[h]), 2), z_teste=round(float(zte[h]), 2), receitas=len(ok_))


papel = [melhor_papel(r) for r in "ABCD"]
# E: receitas só com números do dia e numerologia (sem papéis) = controle "sem signos"
sem = [h for h in range(NH) if not any(r + "_" in names[h] for r in "ABCD") and not names[h].startswith("conj_")]
hs = max(sem, key=lambda x: abs(zt[x]))
papel.append(dict(papel="sem signos (só céu do dia e numerologia)", nome=names[hs], z_total=round(float(zt[hs]), 2), z_teste=round(float(zte[hs]), 2), receitas=len(sem)))
exemplos = {}
for c in (2926, 2927, 3094, 3095):
    i = int(np.flatnonzero(conc == c)[0])
    exemplos[str(c)] = {r: dict(signo=NOM[int(papeis[r][i])], dezenas_diretas=[int(x) for x in conj[r][i]]) for r in "ABCD"}
    exemplos[str(c)]["sorteadas"] = [int(x) for x in np.flatnonzero(S[i])] if tem[i] else None
zall = zf(H)
jf = int(np.argmax(zall))
i95 = int(np.flatnonzero(conc == 3095)[0])
if jf < len(nomes_f):
    prev = [int(Fm[jf, i95])] if Fm[jf, i95] > 0 else []
else:
    prev = [int(x) for x in np.flatnonzero(masks[jf - len(nomes_f), i95])]
cont = {}
for r in "ABCD":
    for s in range(12):
        cont[f"{r}_{NOM[s]}"] = int((papeis[r][idx] == s).sum())
res = dict(
    mega_natal=dict(data="1996-03-11 20:00 (Brasília; horário assumido)", lon=[round(float(x), 2) for x in MEGA_PL], asc=round(float(MEGA_ASC), 2)),
    sinastria_estatica={NOM[s]: round(float(SYN[s]), 2) for s in range(12)},
    hipoteses=NH, formulas=len(nomes_f), conjuntos=len(nomes_s), concursos=int(N),
    maximo=dict(z=round(float(np.abs(zt).max()), 2), nulo_media=round(float(mx.mean()), 2), nulo_p95=round(float(np.percentile(mx, 95)), 2), chance=round(float((np.sum(mx >= np.abs(zt).max()) + 1) / (NS + 1)), 3)),
    andada_positiva=dict(z=round(float(za), 2), janelas=len(por), nulo_media=round(float(an.mean()), 2), nulo_dp=round(float(an.std()), 2), chance=round(float((np.sum(an >= za) + 1) / (NS + 1)), 3),
                         acertos=int(sum(p[2] for p in por)), esperado=round(float(sum(p[3] for p in por)), 1)),
    andada_com_sentido_z=round(float(zab), 2), ultimos_10=u10,
    top=[dict(nome=names[h], z_total=round(float(zt[h]), 2), z_treino=round(float(ztr[h]), 2), z_teste=round(float(zte[h]), 2), media=round(float(H[h].mean()), 4), esperado=round(float(mu[h].mean()), 4)) for h in ordem[:12]],
    conjuntos_diretos=[dict(nome=names[len(nomes_f) + k], z_total=round(float(zt[len(nomes_f) + k]), 2), z_teste=round(float(zte[len(nomes_f) + k]), 2), media=round(float(H[len(nomes_f) + k].mean()), 3), esperado=round(float(mu[len(nomes_f) + k].mean()), 3)) for k in range(len(nomes_s))],
    por_papel=papel,
    periodos=dict(maior_forca=round(float(pk.max()), 3), receita=names[int(pk.argmax())], periodo=int(pp[int(pk.argmax())]), nulo_media=round(float(pkm.mean()), 3), nulo_p95=round(float(np.percentile(pkm, 95)), 3),
                  chance=round(float((np.sum(pkm >= pk.max()) + 1) / (NS + 1)), 3), periodos_testados=PER),
    exemplos=exemplos, congelado_3095=dict(regra=names[jf], z_no_passado=round(float(zall[jf]), 2), dezenas=prev),
    papel_mais_frequente={r: max((s for s in range(12)), key=lambda s: (papeis[r][idx] == s).sum()) for r in "ABCD"})
res["papel_mais_frequente"] = {r: NOM[s] for r, s in res["papel_mais_frequente"].items()}
json.dump(res, open(os.path.join(AQUI, "sinastria_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=int)
print("Mega natal", res["mega_natal"])
print("sinastria", res["sinastria_estatica"])
print("hipóteses", NH, "max", res["maximo"])
print("andada+", res["andada_positiva"], "| com sentido", res["andada_com_sentido_z"])
print("últimos 10", u10)
print("períodos", res["periodos"])
print("por papel", *papel, sep="\n  ")
print("congelado 3095", res["congelado_3095"])
for r in res["top"][:6]:
    print("  ", r)
for r in res["conjuntos_diretos"]:
    print("  conj", r)
