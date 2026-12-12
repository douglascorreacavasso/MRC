# -*- coding: utf-8 -*-
"""Ideia do doug (06/12/2026): para cada sorteio, o mapa astral do dia e hora, o signo de MAIOR SORTE, os números desse signo, e a correlação com os
sorteados; padrão histórico; teste cego nos 10 concursos seguintes sem olhar. Claude.
REGRAS DE HIGIENE (nada de contaminação inventada nem escondida):
  - o mapa usa só data/hora/cidade (gerar_mapas.py); nenhuma dezena entra nele;
  - as definições de 'signo de sorte' e de 'números do signo' estão FIXAS no código ANTES de olhar qualquer resultado (listas DEFS e MAPAS);
  - cada escolha de regra usa só concursos ANTERIORES ao que está sendo testado (andada para frente);
  - a régua do acaso refaz TUDO (inclusive a escolha da melhor regra) com os sorteios deslocados em círculo contra os mapas.
Um conjunto de n dezenas acerta h ~ hipergeométrica(60, n, 6): média n/10; variância n(6/60)(54/60)(60-n)/59."""
import csv, json, math, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
L = list(csv.DictReader(open(os.path.join(AQUI, "mapas_sorte.csv"), encoding="utf-8"), delimiter=";"))
NOMES = ["Áries", "Touro", "Gêmeos", "Câncer", "Leão", "Virgem", "Libra", "Escorpião", "Sagitário", "Capricórnio", "Aquário", "Peixes"]
conc = np.array([int(r["concurso"]) for r in L])
tem = np.array([int(r["d1"]) > 0 for r in L])
D = np.array([[int(r["d%d" % i]) for i in range(1, 7)] for r in L])
S = np.zeros((len(L), 61), np.int8)
for i in range(len(L)):
    for x in D[i]:
        S[i, x] = 1
lon = {k[:-4]: np.array([float(r[k]) for r in L]) for k in L[0] if k.endswith("_lon")}
dia = np.array([int(r["dia_semana"]) for r in L])
sg = {k: (v // 30).astype(int) % 12 for k, v in lon.items()}

# ---- definições (FIXAS) de "signo de maior sorte" -> (signo, ponto do céu usado para a posição exata)
REG_DIA = {0: "lua", 1: "mar", 2: "mer", 3: "jup", 4: "ven", 5: "sat", 6: "sol"}          # regente tradicional do dia da semana
PESOS = {"jup": 3.0, "ven": 2.0, "parte_fortuna": 2.0, "sol": 1.0, "lua": 1.0, "asc": 1.0}      # benéficos e pontos de sorte


def def_signo(nome, i):
    if nome == "jupiter":
        return sg["jup"][i], "jup"
    if nome == "parte_fortuna":
        return sg["parte_fortuna"][i], "parte_fortuna"
    if nome == "ascendente":
        return sg["asc"][i], "asc"
    if nome == "meio_ceu":
        return sg["mc"][i], "mc"
    if nome == "sol":
        return sg["sol"][i], "sol"
    if nome == "lua":
        return sg["lua"][i], "lua"
    if nome == "venus":
        return sg["ven"][i], "ven"
    if nome == "nodo_norte":
        return sg["nod"][i], "nod"
    if nome == "regente_do_dia":
        p = REG_DIA[int(dia[i])]
        return sg[p][i], p
    if nome == "mais_pontos_de_sorte":
        sc = np.zeros(12)
        best = {}
        for p, w in PESOS.items():
            sc[sg[p][i]] += w
            best[sg[p][i]] = max(best.get(sg[p][i], (0, p)), (w, p))
        s = int(np.argmax(sc))                                  # empate: o primeiro signo da roda; sem aleatoriedade
        return s, best[s][1]


DEFS = ["jupiter", "parte_fortuna", "ascendente", "meio_ceu", "sol", "lua", "venus", "nodo_norte", "regente_do_dia", "mais_pontos_de_sorte"]


# ---- "números do signo" (FIXOS)
def numeros(mapa, s, ponto_lon):
    if mapa == "bloco":                                        # 360°/60 = 6° por dezena: o signo (30°) tem exatamente 5 dezenas seguidas
        return [5 * s + k for k in range(1, 6)]
    if mapa == "resto12":                                      # dezenas que deixam resto s+1 na divisão por 12 (5 por signo)
        return [x for x in range(1, 61) if (x - 1) % 12 == s]
    if mapa == "raiz_digital":                                 # numerologia: dezenas de raiz digital (s mod 9)+1 (6 ou 7 por signo)
        return [x for x in range(1, 61) if (x - 1) % 9 == s % 9]
    if mapa == "grau_exato":                                   # a dezena do grau do próprio ponto do céu (6° por dezena)
        return [int(ponto_lon // 6) + 1]


MAPAS = ["bloco", "resto12", "raiz_digital", "grau_exato"]
pontos = dict(lon)
hip = []
M = []
for dn in DEFS:
    for mp in MAPAS:
        if mp == "grau_exato" and dn == "mais_pontos_de_sorte":
            pass
        rows = []
        for i in range(len(L)):
            s, p = def_signo(dn, i)
            rows.append(numeros(mp, s, pontos[p][i]))
        hip.append((dn, mp))
        m = np.zeros((len(L), 61), np.int8)
        for i, r in enumerate(rows):
            m[i, r] = 1
        M.append(m)
M = np.array(M)                                                # (H, C, 61)
NH = len(hip)
n = M.sum(2).astype(float)                                     # dezenas do conjunto por concurso
MU = n / 10.0
VAR = n * (6 / 60) * (54 / 60) * (60 - n) / 59


def hits(Sx):
    return np.einsum("hcn,cn->hc", M, Sx.astype(np.int8))


H = hits(S)
idx = np.flatnonzero(tem)                                      # só concursos já sorteados
T0 = int(np.searchsorted(conc[idx], 1800))                     # treino 1..1800 (como na prova de 29/11), teste 1801..


def zs(h, a, b):
    d = (h[:, a:b] - MU[:, a:b]).sum(1)
    v = VAR[:, a:b].sum(1)
    return d / np.sqrt(v)


def andada(h, janela=10, inicio=1800, direcao=True):
    """Em cada janela de 'janela' concursos: escolhe a regra de maior |z| usando SÓ o que veio antes; mede a regra escolhida na janela.
    Devolve (z total, lista por janela) com o desvio (h−média) na DIREÇÃO observada no passado."""
    cd = np.cumsum(h - MU, axis=1)
    cv = np.cumsum(VAR, axis=1)
    a0 = int(np.searchsorted(conc[idx], inicio)) + 1
    tot, vt = 0.0, 0.0
    por = []
    for a in range(a0, len(idx) - janela + 1, janela):
        z = cd[:, a - 1] / np.sqrt(cv[:, a - 1])
        j = int(np.argmax(np.abs(z)))
        sg_ = 1 if z[j] >= 0 else -1
        d = sg_ * (h[j, a:a + janela] - MU[j, a:a + janela]).sum()
        v = VAR[j, a:a + janela].sum()
        tot += d
        vt += v
        por.append((int(conc[idx][a]), hip[j], float(d), float(v)))
    return tot / math.sqrt(vt), por


hh = H[:, idx]
MU, VAR = MU[:, idx], VAR[:, idx]                              # a partir daqui só concursos com sorteio
Mfull = M
M = M[:, idx]
Sx = S[idx]
cx = conc[idx]
z_tot = zs(hh, 0, len(idx))
z_tr = zs(hh, 0, T0)
z_te = zs(hh, T0, len(idx))
ordem = np.argsort(-np.abs(z_tot))
res = {"hipoteses": NH, "concursos": int(len(idx)), "corte_treino_teste": 1800}
res["tabela"] = [dict(definicao=hip[h][0], numeros=hip[h][1], z_total=round(float(z_tot[h]), 2), z_treino=round(float(z_tr[h]), 2), z_teste=round(float(z_te[h]), 2),
                      media_acertos=round(float(hh[h].mean()), 4), esperado=round(float(MU[h].mean()), 4), n_medio=round(float(n[h][idx].mean()), 2)) for h in ordem]
# ---- régua do acaso: sorteios deslocados em círculo contra os mapas; refaz tudo (inclusive a escolha da andada)
rng = np.random.default_rng(6)
NS = 300
max_nulo, and_nulo = [], []
Sxx = S[idx]
Mi = Mfull[:, idx]
for _ in range(NS):
    s = int(rng.integers(60, len(idx) - 60))
    Sh = np.roll(Sxx, s, axis=0)
    h = np.einsum("hcn,cn->hc", Mi, Sh)
    max_nulo.append(float(np.abs(zs(h, 0, len(idx))).max()))
    and_nulo.append(andada(h)[0])
max_nulo, and_nulo = np.array(max_nulo), np.array(and_nulo)
zmax = float(np.abs(z_tot).max())
res["maximo_da_familia"] = dict(z=round(zmax, 2), nulo_media=round(float(max_nulo.mean()), 2), nulo_p95=round(float(np.percentile(max_nulo, 95)), 2), chance=round(float((np.sum(max_nulo >= zmax) + 1) / (NS + 1)), 3))
za, por = andada(hh)
res["andada_10_em_10"] = dict(z=round(za, 2), janelas=len(por), nulo_media=round(float(and_nulo.mean()), 2), nulo_dp=round(float(and_nulo.std()), 2),
                              chance=round(float((np.sum(and_nulo >= za) + 1) / (NS + 1)), 3),
                              regras_mais_escolhidas=[(k, c) for k, c in sorted(((str(p[1]), 0) for p in por), key=lambda x: x)][:0])
cont = {}
for p in por:
    cont[f"{p[1][0]}/{p[1][1]}"] = cont.get(f"{p[1][0]}/{p[1][1]}", 0) + 1
res["andada_10_em_10"]["regras_mais_escolhidas"] = sorted(cont.items(), key=lambda x: -x[1])[:8]
# ---- a prova dos últimos 10 (sem olhar): regra escolhida com concursos <= 3084 e medida em 3085..3094
a = len(idx) - 10
cd = (hh[:, :a] - MU[:, :a]).sum(1)
z = cd / np.sqrt(VAR[:, :a].sum(1))
j = int(np.argmax(np.abs(z)))
sg_ = 1 if z[j] >= 0 else -1
dd = float((hh[j, a:] - MU[j, a:]).sum())
res["ultimos_10"] = dict(regra=f"{hip[j][0]} / {hip[j][1]}", z_no_passado=round(float(z[j]), 2), direcao=sg_, concursos=[int(x) for x in cx[a:]], acertos=[int(x) for x in hh[j, a:]],
                         esperado=round(float(MU[j, a:].sum()), 2), desvio_na_direcao=round(sg_ * dd, 2), z=round(sg_ * dd / math.sqrt(VAR[j, a:].sum()), 2))
# ---- por signo: o signo carrega mais acertos? (definição × signo, mapa bloco), exato
sinal = {}
for d_i, dn in enumerate(DEFS):
    h_i = hip.index((dn, "bloco"))
    sgn = np.array([def_signo(dn, i)[0] for i in range(len(L))])[idx]
    linhas = []
    for s in range(12):
        sel = sgn == s
        if sel.sum() < 30:
            linhas.append(None)
            continue
        z1 = float((hh[h_i, sel] - MU[h_i, sel]).sum() / math.sqrt(VAR[h_i, sel].sum()))
        linhas.append(dict(signo=NOMES[s], concursos=int(sel.sum()), media=round(float(hh[h_i, sel].mean()), 3), esperado=round(float(MU[h_i, sel].mean()), 3), z=round(z1, 2)))
    sinal[dn] = linhas
res["por_signo"] = sinal
zs_all = [l["z"] for v in sinal.values() for l in v if l]
res["por_signo_resumo"] = dict(celulas=len(zs_all), acima_2=int(sum(abs(z_) > 2 for z_ in zs_all)), acima_3=int(sum(abs(z_) > 3 for z_ in zs_all)), maior=round(max(zs_all, key=abs), 2))
# ---- congelar o próximo (3095): regra da andada com TODO o passado
cdp = (hh - MU).sum(1)
zp = cdp / np.sqrt(VAR.sum(1))
jp = int(np.argmax(np.abs(zp)))
ip = len(L) - 1
sp, pp = def_signo(hip[jp][0], ip)
nums = numeros(hip[jp][1], sp, pontos[pp][ip])
res["congelado_3095"] = dict(regra=f"{hip[jp][0]} / {hip[jp][1]}", z_no_passado=round(float(zp[jp]), 2), direcao="acima" if zp[jp] >= 0 else "abaixo", signo=NOMES[sp], dezenas=nums)
# ---- mapas de exemplo (2927 e 2926 e o último)
ex = {}
for c in (2926, 2927, 3094, 3095):
    i = int(np.flatnonzero(conc == c)[0])
    e = {dn: NOMES[def_signo(dn, i)[0]] for dn in DEFS}
    e["dezenas_sorteadas"] = [int(x) for x in D[i]] if c <= 3094 else None
    e["dezenas_signo_jupiter_bloco"] = numeros("bloco", def_signo("jupiter", i)[0], 0)
    ex[str(c)] = e
res["exemplos"] = ex
json.dump(res, open(os.path.join(AQUI, "sorte_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=int)
print("maior |z| total", res["maximo_da_familia"])
print("andada", {k: v for k, v in res["andada_10_em_10"].items() if k != "regras_mais_escolhidas"}, res["andada_10_em_10"]["regras_mais_escolhidas"][:4])
print("últimos 10", res["ultimos_10"])
print("por signo", res["por_signo_resumo"])
print("congelado", res["congelado_3095"])
for r in res["tabela"][:8]:
    print(r)

# =====================================================================================================================
# PARTE 2 (mesmo dia): a hipótese LITERAL do doug (só a direção "sorte": os números do signo de sorte saem MAIS), sem escolher o que deu bom.
# Conjuntos de 5 ou mais dezenas apenas (o 'grau exato' tem 1 dezena e quase nenhum poder). A escolha continua usando só o passado.
# =====================================================================================================================
usa = np.array([h for h in range(NH) if hip[h][1] != "grau_exato"])
res2 = {}
# (a) as 10 definições × mapa 'bloco' (a leitura mais direta): z em todo o histórico, no teste, e nos últimos 10 (sem olhar)
lit = []
a = len(idx) - 10
for dn in DEFS:
    h = hip.index((dn, "bloco"))
    lit.append(dict(definicao=dn, z_total=round(float(z_tot[h]), 2), z_treino=round(float(z_tr[h]), 2), z_teste=round(float(z_te[h]), 2),
                    media=round(float(hh[h].mean()), 4), esperado=round(float(MU[h].mean()), 4),
                    ultimos10_acertos=int(hh[h, a:].sum()), ultimos10_esperado=round(float(MU[h, a:].sum()), 1),
                    ultimos10_por_concurso=[int(x) for x in hh[h, a:]]))
res2["hipotese_literal_bloco"] = lit
# (b) andada 10 em 10, só direção 'sorte' e só conjuntos de 5+ dezenas, com régua do acaso que refaz a escolha


def andada_pos(h, janela=10, inicio=1800):
    cd = np.cumsum(h - MU, axis=1)
    cv = np.cumsum(VAR, axis=1)
    a0 = int(np.searchsorted(conc[idx], inicio)) + 1
    tot, vt, por = 0.0, 0.0, []
    for a_ in range(a0, len(idx) - janela + 1, janela):
        z = cd[usa, a_ - 1] / np.sqrt(cv[usa, a_ - 1])
        j = int(usa[int(np.argmax(z))])                     # a melhor no sentido 'saem mais'
        d = (h[j, a_:a_ + janela] - MU[j, a_:a_ + janela]).sum()
        tot += d
        vt += VAR[j, a_:a_ + janela].sum()
        por.append((int(conc[idx][a_]), hip[j], float(d), float(VAR[j, a_:a_ + janela].sum()), float(h[j, a_:a_ + janela].sum()), float(MU[j, a_:a_ + janela].sum())))
    return tot / math.sqrt(vt), por


zp_, por_p = andada_pos(hh)
nul = []
for _ in range(NS):
    s = int(rng.integers(60, len(idx) - 60))
    h = np.einsum("hcn,cn->hc", Mi, np.roll(Sxx, s, axis=0))
    nul.append(andada_pos(h)[0])
nul = np.array(nul)
res2["andada_sorte_5mais"] = dict(z=round(float(zp_), 2), janelas=len(por_p), nulo_media=round(float(nul.mean()), 2), nulo_dp=round(float(nul.std()), 2),
                                   chance=round(float((np.sum(nul >= zp_) + 1) / (NS + 1)), 3),
                                   acertos_total=int(sum(p[4] for p in por_p)), esperado_total=round(float(sum(p[5] for p in por_p)), 1))
# (c) os 10 concursos seguintes, fingindo não saber: regra escolhida só com <= 3084
z = (hh[:, :a] - MU[:, :a]).sum(1) / np.sqrt(VAR[:, :a].sum(1))
j = int(usa[int(np.argmax(z[usa]))])
res2["ultimos_10_sem_olhar"] = dict(regra=f"{hip[j][0]} / {hip[j][1]}", z_no_passado=round(float(z[j]), 2), concursos=[int(x) for x in cx[a:]],
                                    acertos_por_concurso=[int(x) for x in hh[j, a:]], acertos=int(hh[j, a:].sum()), esperado=round(float(MU[j, a:].sum()), 1),
                                    z=round(float((hh[j, a:] - MU[j, a:]).sum() / math.sqrt(VAR[j, a:].sum())), 2))
# (d) prova prospectiva: regra com TODO o passado, dezenas do concurso 3095 (a data de hoje, 06/12/2026, 20:00 de Brasília)
zz = (hh - MU).sum(1) / np.sqrt(VAR.sum(1))
jp = int(usa[int(np.argmax(zz[usa]))])
ip = len(L) - 1
sp, pp = def_signo(hip[jp][0], ip)
res2["congelado_3095_sorte"] = dict(regra=f"{hip[jp][0]} / {hip[jp][1]}", z_no_passado=round(float(zz[jp]), 2), signo=NOMES[sp], dezenas=[int(x) for x in numeros(hip[jp][1], sp, pontos[pp][ip])],
                                    todas_as_definicoes_bloco={dn: dict(signo=NOMES[def_signo(dn, ip)[0]], dezenas=[int(x) for x in numeros("bloco", def_signo(dn, ip)[0], 0)]) for dn in DEFS})
res.update(res2)
json.dump(res, open(os.path.join(AQUI, "sorte_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=int)
print("PARTE 2")
print({k: v for k, v in res2["andada_sorte_5mais"].items()})
print(res2["ultimos_10_sem_olhar"])
print(res2["congelado_3095_sorte"]["regra"], res2["congelado_3095_sorte"]["signo"], res2["congelado_3095_sorte"]["dezenas"])
for r in lit:
    print(r["definicao"], r["z_total"], r["z_teste"], r["ultimos10_acertos"], "/", r["ultimos10_esperado"])
