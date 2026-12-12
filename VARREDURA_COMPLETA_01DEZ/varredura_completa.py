# -*- coding: utf-8 -*-
"""MCR · VARREDURA COMPLETA da Mega (Claude, 01/12/2026, correção do doug: usar TODOS os sorteios e TODOS os dados já processados, com cruzamentos entre as fontes; entregar o CRU).
Fontes alinhadas por concurso (nenhuma é cortada em 1.179 ou 190): sorteios 1–3089; cálculos da Caixa 1–3033 (prêmios, ganhadores, lua); mapa do céu do ASTRAL 1–3010 (143 colunas);
acertos de cada uma das 47 técnicas de chute (regeradas por concurso, 11–3089). Onde uma fonte não cobre tudo, cruza-se só o que existe (M_cruz) e usa-se a fonte completa no resto (M_cheia).
Saídas em VARREDURA_COMPLETA_01DEZ: cobertura.csv, tabela_mestra.csv, cruzamentos_top.csv, achados_ferramentas.json, VARREDURA_CRUA.md."""
import csv
import itertools
import json
import os
import sys
import time
import warnings
from collections import defaultdict

warnings.filterwarnings("ignore")
os.environ.setdefault("OMP_NUM_THREADS", "4")
import numpy as np

B = "E:/PROJETOS/MCR - padro de dados massivos"
S = B + "/VARREDURA_COMPLETA_01DEZ"
sys.path.insert(0, B + "/MCR_V6")
import mcr6
import mcr6_ferramentas as FE

t0 = time.time()
LOG = open(S + "/progresso.log", "a", encoding="utf-8")


def log(m):
    LOG.write(f"{time.strftime('%H:%M:%S')} {m}\n")
    LOG.flush()


# ------------------------------------------------------------------ 1) leitura das fontes
draw = {int(r["concurso"]): sorted(int(r[f"d{i}"]) for i in range(1, 7)) for r in csv.DictReader(open(B + "/MEGA_REAL/entradas/real/sorteios.csv", encoding="utf-8"), delimiter=";")}
conc = sorted(draw)
PRIMOS = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59}
cols = {}                                           # nome -> {concurso: valor}
fonte_de = {}


def poe(nome, d, fonte):
    cols[nome] = d
    fonte_de[nome] = fonte


f = {c: draw[c] for c in conc}
poe("soma", {c: sum(v) for c, v in f.items()}, "sorteio")
poe("amplitude", {c: v[-1] - v[0] for c, v in f.items()}, "sorteio")
poe("pares", {c: sum(1 for n in v if n % 2 == 0) for c, v in f.items()}, "sorteio")
poe("primos", {c: sum(1 for n in v if n in PRIMOS) for c, v in f.items()}, "sorteio")
poe("consecutivos", {c: sum(1 for a, b in zip(v, v[1:]) if b - a == 1) for c, v in f.items()}, "sorteio")
poe("menor_dezena", {c: v[0] for c, v in f.items()}, "sorteio")
poe("maior_dezena", {c: v[-1] for c, v in f.items()}, "sorteio")
poe("maior_salto", {c: max(b - a for a, b in zip(v, v[1:])) for c, v in f.items()}, "sorteio")
poe("menor_salto", {c: min(b - a for a, b in zip(v, v[1:])) for c, v in f.items()}, "sorteio")
poe("soma_digitos", {c: sum(int(ch) for n in v for ch in str(n)) for c, v in f.items()}, "sorteio")
for k in range(6):
    poe(f"decada_{k}", {c: sum(1 for n in v if (n - 1) // 10 == k) for c, v in f.items()}, "sorteio")
for k in range(10):
    poe(f"terminacao_{k}", {c: sum(1 for n in v if n % 10 == k) for c, v in f.items()}, "sorteio")
poe("repete_do_anterior", {c: len(set(f[c]) & set(f[c - 1])) for c in conc if c - 1 in f}, "sorteio")
poe("repete_de_2_antes", {c: len(set(f[c]) & set(f[c - 2])) for c in conc if c - 2 in f}, "sorteio")
log(f"sorteios {len(conc)}: {conc[0]}–{conc[-1]}")

# cálculos da Caixa (prêmios, ganhadores, lua)
JA = set(cols)
for r in csv.DictReader(open(B + "/MEGA_REAL/entradas/real/calculos.csv", encoding="utf-8"), delimiter=";"):
    c = int(r["concurso"])
    for k, v in r.items():
        if k == "concurso" or k in JA or k in ("pares", "primos", "soma", "amplitude", "maior_salto", "menor_salto", "consecutivos", "soma_digitos", "primeira_dezena", "ultima_dezena"):
            continue
        try:
            cols.setdefault("caixa_" + k, {})[c] = float(str(v).replace(",", "."))
            fonte_de["caixa_" + k] = "calculos da Caixa"
        except ValueError:
            pass
log("calculos lidos")

# céu do ASTRAL
ceu = list(csv.DictReader(open(B + "/GRUPO_CHUTES_22NOV/astral_mega_detalhado.csv", encoding="utf-8"), delimiter=";"))
for k in ceu[0]:
    if k == "concurso":
        continue
    vals = {}
    for r in ceu:
        try:
            vals[int(r["concurso"])] = float(r[k].replace(",", "."))
        except (ValueError, AttributeError):
            pass
    if len(vals) > 0.9 * len(ceu) and len(set(vals.values())) > 3:
        if k.endswith("_lon") or k.endswith("_dec"):
            # ângulo: entra como seno e cosseno (a circularidade não vira "salto" de 360 para 0)
            pass
        cols["ceu_" + k] = vals
        fonte_de["ceu_" + k] = "ASTRAL"
        if k.endswith("_lon"):
            cols["ceu_" + k + "_sen"] = {c: float(np.sin(np.radians(v))) for c, v in vals.items()}
            cols["ceu_" + k + "_cos"] = {c: float(np.cos(np.radians(v))) for c, v in vals.items()}
            fonte_de["ceu_" + k + "_sen"] = fonte_de["ceu_" + k + "_cos"] = "ASTRAL"
log(f"céu: {sum(1 for n in cols if n.startswith('ceu_'))} colunas")

# técnicas: acertos de cada linha por concurso (regeradas 11–3089) e fechamento
lin = defaultdict(dict)
for r in csv.DictReader(open(B + "/CHUTES_AGRUPADOS_23NOV/fontes/regerado47/linhas_de_chute.csv", encoding="utf-8")):
    c = int(r["concurso"])
    if c in draw:
        s = {int(r[f"n{i}"]) for i in range(1, 7)}
        lin[r["fonte"]][c] = (len(s & set(draw[c])), s)
for t, d in lin.items():
    cols["acertos_" + t] = {c: float(v[0]) for c, v in d.items()}
    fonte_de["acertos_" + t] = "técnicas (47)"
todos = sorted({c for d in lin.values() for c in d})
cols["tecnicas_soma_acertos"] = {c: float(sum(lin[t][c][0] for t in lin if c in lin[t])) for c in todos}
cols["tecnicas_uniao_tamanho"] = {c: float(len(set().union(*[lin[t][c][1] for t in lin if c in lin[t]]))) for c in todos}
cols["tecnicas_uniao_cobre"] = {c: float(len(set().union(*[lin[t][c][1] for t in lin if c in lin[t]]) & set(draw[c]))) for c in todos}
for n in ("tecnicas_soma_acertos", "tecnicas_uniao_tamanho", "tecnicas_uniao_cobre"):
    fonte_de[n] = "técnicas (47)"
log(f"técnicas {len(lin)}; concursos {todos[0]}–{todos[-1]}")

# Laboratório Esotérico: acertos (0 a 6) de 99 técnicas por concurso, 1–3089 (entrega de 01/12 em LABORATORIO ESOTERICO\PROGRAMA_V1\SAIDA\para_o_MCR)
LAB = "E:/PROJETOS/LABORATORIO ESOTERICO/PROGRAMA_V1/SAIDA/para_o_MCR"
lab_rows = list(csv.DictReader(open(LAB + "/tecnicas_por_concurso.csv", encoding="utf-8"), delimiter=";"))
lab_cat = {r["coluna_acertos"]: r for r in csv.DictReader(open(LAB + "/tecnicas_catalogo.csv", encoding="utf-8"), delimiter=";")}
lab_cols = [k for k in lab_rows[0] if k.startswith("c_")]
for k in lab_cols:
    cols["lab_" + k[2:]] = {int(r["concurso"]): float(r[k]) for r in lab_rows if r[k] != ""}
    fonte_de["lab_" + k[2:]] = "Laboratório Esotérico (99)"
cols["lab_soma_acertos"] = {int(r["concurso"]): float(sum(float(r[k]) for k in lab_cols)) for r in lab_rows}
fonte_de["lab_soma_acertos"] = "Laboratório Esotérico (99)"
log(f"Laboratório Esotérico: {len(lab_cols)} técnicas, {len(lab_rows)} concursos")

# DNA_CACHE: 469 características já processadas por concurso (estatísticas, temporais, harmônicas, financeiras, astrológicas...), concursos 1–3033
dna_rows = list(csv.DictReader(open(S + "/dna_cache_por_concurso.csv", encoding="utf-8")))
dna_grupo = json.load(open(S + "/dna_cache_grupos.json", encoding="utf-8"))
for k in dna_rows[0]:
    if k == "concurso":
        continue
    vals = {}
    for r in dna_rows:
        if r[k] != "":
            try:
                vals[int(r["concurso"])] = float(r[k])
            except ValueError:
                pass
    # (02/12) TRAVA DE VAZAMENTO: coluna cujo valor em t é dezena do sorteio de t+1 bem mais vezes do que do próprio t
    # (ex.: "Sugestao Fut B - Num 6" = maior dezena de t+1 em 96,6%) traz o futuro e fica fora
    _prox = sum(1 for c, x in vals.items() if c + 1 in f and x in f[c + 1]); _mesmo = sum(1 for c, x in vals.items() if c in f and x in f[c])
    if vals and _prox > 0.5 * len(vals) and _prox > 3 * max(_mesmo, 1):
        log(f"DNA_CACHE: fora por vazamento do futuro: {k} ({_prox} de {len(vals)} iguais a uma dezena do concurso seguinte)")
        continue
    if len(vals) > 0.9 * len(dna_rows) and len(set(vals.values())) > 2:
        cols["dna_" + k[:60]] = vals
        fonte_de["dna_" + k[:60]] = "DNA_CACHE (469)"
log(f"DNA_CACHE: {sum(1 for n in cols if n.startswith('dna_'))} colunas")

# ------------------------------------------------------------------ 2) cobertura e tabela mestra
nomes = list(cols)
with open(S + "/cobertura.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["coluna", "fonte", "primeiro_concurso", "ultimo_concurso", "concursos_com_valor"])
    for n in nomes:
        ks = sorted(cols[n])
        w.writerow([n, fonte_de[n], ks[0], ks[-1], len(ks)])
allc = list(range(conc[0], conc[-1] + 1))
with open(S + "/tabela_mestra.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["concurso"] + nomes)
    for c in allc:
        w.writerow([c] + [("" if c not in cols[n] else cols[n][c]) for n in nomes])
log(f"tabela mestra: {len(allc)} concursos x {len(nomes)} colunas")


def matriz(lista, ini, fim):
    rows = list(range(ini, fim + 1))
    M = np.array([[cols[n].get(c, np.nan) for n in lista] for c in rows], float)
    return rows, M


# M_cheia: fontes completas (sorteio + técnicas), concursos 11..3089
cheia = [n for n in nomes if fonte_de[n] in ("sorteio", "técnicas (47)", "Laboratório Esotérico (99)")]
r1, M1 = matriz(cheia, 11, conc[-1])
ok = np.isfinite(M1).all(0)
cheia = [n for n, o in zip(cheia, ok) if o]
M1 = M1[:, ok]
# M_cruz: tudo que existe no trecho comum (11..3010), colunas com cobertura ≥ 98% do trecho
cruz_nomes = [n for n in nomes if sum(1 for c in range(11, 3011) if c in cols[n]) >= 0.98 * 3000]
r2, M2 = matriz(cruz_nomes, 11, 3010)
bom = np.isfinite(M2).mean(0) >= 0.95                 # colunas com pelo menos 95% do trecho
cruz_nomes = [n for n, o in zip(cruz_nomes, bom) if o]
M2 = M2[:, bom]
lin_ok = np.isfinite(M2).all(1)                        # os concursos sem alguma fonte (p.ex. 2933 a 2955 sem data no céu) saem SÓ desta matriz
log(f"M_cruz: {int((~lin_ok).sum())} concursos fora por falta de alguma fonte: {[c for c, o in zip(r2, lin_ok) if not o][:30]}")
r2 = [c for c, o in zip(r2, lin_ok) if o]
M2 = M2[lin_ok]
sd_ok = M2.std(0) > 1e-9
cruz_nomes = [n for n, o in zip(cruz_nomes, sd_ok) if o]
M2 = M2[:, sd_ok]
from scipy import stats as _st


def gauss(M):
    """postos -> normal (rank-gauss): cauda pesada (ganhadores) e degraus deixam de mandar na correlação; os ângulos já entram como seno/cosseno"""
    out = np.empty_like(M)
    for j in range(M.shape[1]):
        r = _st.rankdata(M[:, j])
        out[:, j] = _st.norm.ppf((r - 0.5) / len(r))
    return out


M1 = gauss(M1)
M2 = gauss(M2)
log(f"M_cheia {M1.shape}; M_cruz {M2.shape} (todas em postos normalizados)")

# ------------------------------------------------------------------ 3) cruzamentos crus: correlação com atraso entre fontes diferentes
Z2 = (M2 - M2.mean(0)) / M2.std(0)


def _branco(x):
    """resíduo de AR(2) coluna a coluna: sem isso a diferença de uma série cria 'relação com atraso 1' (-0,5) consigo mesma e entre colunas parentes"""
    x = x - x.mean()
    A = np.column_stack([x[1:-1], x[:-2]])
    c, *_ = np.linalg.lstsq(A, x[2:], rcond=None)
    return x[2:] - A @ c


Zd = np.array([_branco(Z2[:, j]) for j in range(Z2.shape[1])]).T
Zd = (Zd - Zd.mean(0)) / (Zd.std(0) + 1e-12)
n_ef = len(Zd)
m2 = len(cruz_nomes)
fonte_idx = np.array([fonte_de[n] for n in cruz_nomes])
C0 = Zd.T @ Zd / n_ef
top0, topL = [], []
for lag in range(0, 13):
    A, Bm = (Zd[: n_ef - lag], Zd[lag:])
    C = A.T @ Bm / len(A)
    for i in range(m2):
        row = np.abs(C[i])
        for j in np.argsort(-row)[:8]:
            if fonte_idx[i] == fonte_idx[j]:
                continue
            reg = (float(row[j]), lag, cruz_nomes[i], cruz_nomes[j], float(C[i, j]))
            if lag == 0:
                if i < j:
                    top0.append(reg)
            elif abs(C0[i, j]) < 0.9:                          # pares quase idênticos no mesmo instante não contam como "efeito com atraso"
                topL.append(reg)
top0.sort(reverse=True)
topL.sort(reverse=True)
LIM = float(np.sqrt(2 * np.log(m2 * m2 * 13 / 2)))             # z que o ACASO sozinho alcança varrendo m2·m2·13 comparações (aprox.)
for nome_arq, lista, cab in (("cruzamentos_mesmo_instante.csv", top0, "mesmo concurso (relações por construção aparecem aqui)"), ("cruzamentos_com_atraso.csv", topL, "atraso de 1 a 12 concursos")):
    with open(S + "/" + nome_arq, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["|r|", "atraso", "coluna_A (no concurso t)", "coluna_B (no concurso t+atraso)", "r com sinal", "z aprox", "acima do acaso?", "fontes"])
        for r_, lag, a, b, rs in lista[:400]:
            z_ = r_ * np.sqrt(n_ef)
            w.writerow([round(r_, 4), lag, a, b, round(rs, 4), round(z_, 2), "SIM" if z_ > LIM else "não", f"{fonte_de[a]} -> {fonte_de[b]}"])
top = topL
log(f"cruzamentos: {len(top0)} no mesmo instante, {len(topL)} com atraso; z do acaso ≈ {LIM:.1f}")

# ------------------------------------------------------------------ 4) ferramentas do MCR v6 (todas, sem filtro de lógica)
rng = np.random.default_rng(20261201)
achados = {}


def roda(nome, f, X, nm, **kw):
    t1 = time.time()
    try:
        r = f(X, nm, rng, **kw)
    except Exception as ex:
        r = [dict(ferramenta=nome, tipo="erro", descricao=f"{type(ex).__name__}: {ex}", escore=0, p=1, detalhes={})]
    achados[nome] = [dict(descricao=a["descricao"], p=a["p"], escore=a["escore"], tipo=a["tipo"]) for a in r]
    log(f"{nome}: {len(r)} achado(s), {time.time() - t1:.0f}s")


X2 = M2 + 1e-9 * rng.standard_normal(M2.shape)
roda("grupos (M_cruz)", FE.grupos, X2, cruz_nomes)
roda("fatores_latentes (M_cruz)", FE.fatores_latentes, X2, cruz_nomes)
roda("direcao_causal (M_cruz)", FE.direcao_causal, X2, cruz_nomes)
roda("ciclos_multiescala (M_cruz)", FE.ciclos_multiescala, X2, cruz_nomes)
# MIC dirigido: cada característica do sorteio × todas as outras colunas de OUTRA fonte
alvos = [i for i, n in enumerate(cruz_nomes) if fonte_de[n] == "sorteio"][:12]
pares = [(a, j) for a in alvos for j in range(m2) if fonte_de[cruz_nomes[j]] != "sorteio"]
roda("mic_relacoes dirigido (sorteio x outras fontes)", FE.mic_relacoes, X2, cruz_nomes, pares=pares, max_pares=10 ** 6, ns=29)
X1 = M1 + 1e-9 * rng.standard_normal(M1.shape)
tec = [i for i, n in enumerate(cheia) if n.startswith("acertos_") or n.startswith("tecnicas_")]
labi = [i for i, n in enumerate(cheia) if fonte_de[n] == "Laboratório Esotérico (99)"]
ep_cols = [i for i, n in enumerate(cheia) if fonte_de[n] == "sorteio"][:24] + tec[:24] + labi[:40]
roda("episodios (M_cheia: sorteio + técnicas + Laboratório)", FE.episodios, X1[:, ep_cols], [cheia[i] for i in ep_cols])
# família própria do Laboratório: cada técnica contra a hipergeométrica exata (esperado do catálogo), 1ª e 2ª metade, e a soma
lab_lin = []
for k in lab_cols:
    v = np.array([cols["lab_" + k[2:]].get(c, np.nan) for c in conc], float)
    v = v[np.isfinite(v)]
    esp = float(lab_cat[k]["esperado_medio_por_jogo"])
    h = len(v) // 2
    sd = float(np.sqrt(max(v.var(), 1e-9) / len(v)))
    lab_lin.append((float((v.mean() - esp) / sd), k[2:], esp, float(v.mean()), float(v[:h].mean() - esp), float(v[h:].mean() - esp)))
lab_lin.sort(key=lambda t: -abs(t[0]))
achados["Laboratório: técnica contra o acaso (z da média de acertos)"] = [dict(descricao=f"{n}: média {m:.3f} contra {e:.3f} esperado (z {z_:+.2f}); 1ª metade {a1:+.3f}, 2ª metade {a2:+.3f}", p=float(__import__("math").erfc(abs(z_) / 2 ** 0.5)), escore=z_, tipo="lab") for z_, n, e, m, a1, a2 in lab_lin[:15]]
with open(S + "/laboratorio_tecnica_vs_acaso.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["tecnica", "esperado_por_jogo", "media_de_acertos", "z", "1a_metade_menos_esperado", "2a_metade_menos_esperado"])
    for z_, n, e, m, a1, a2 in lab_lin:
        w.writerow([n, e, round(m, 4), round(z_, 2), round(a1, 4), round(a2, 4)])
log(f"Laboratório: maior |z| = {abs(lab_lin[0][0]):.2f} ({lab_lin[0][1]}); {sum(1 for t in lab_lin if abs(t[0]) > 3.5)} técnicas com |z| > 3,5")

roda("previsao_conformal (M_cheia)", FE.previsao_conformal, X1[:, :40], cheia[:40])
json.dump(dict(colunas_cheia=len(cheia), colunas_cruz=len(cruz_nomes), concursos_cheia=len(r1), concursos_cruz=len(r2), achados=achados, segundos=round(time.time() - t0)), open(S + "/achados_ferramentas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

L = ["# Varredura COMPLETA da Mega (cru), 01/12/2026", "",
     f"Fontes alinhadas por concurso: **{len(conc)} sorteios (1 a {conc[-1]})**; cálculos da Caixa até 3033; céu do ASTRAL até 3010; 47 técnicas de chute regeradas de 11 a {todos[-1]}. Tabela mestra: `tabela_mestra.csv` ({len(allc)} concursos × {len(nomes)} colunas); cobertura de cada coluna: `cobertura.csv`.", "",
     f"- M_cheia (só fontes completas: sorteio e técnicas): {len(r1)} concursos × {len(cheia)} colunas.",
     f"- M_cruz (tudo que existe no trecho comum 11 a 3010): {len(r2)} concursos × {len(cruz_nomes)} colunas.", "",
     "## Cruzamentos crus entre fontes diferentes (400 maiores de cada tipo em `cruzamentos_mesmo_instante.csv` e `cruzamentos_com_atraso.csv`)", "",
     f"Correlação entre os RESÍDUOS (memória própria de cada coluna retirada) de uma coluna (concurso t) e de outra (t+atraso). Sem filtro de lógica. 'z aprox' = |r|·√n; varrendo {m2}×{m2}×13 comparações o acaso sozinho chega a z ≈ {LIM:.1f}; acima disso a coluna 'acima do acaso?' diz SIM. No mesmo instante, relações por construção (a mesma conta escrita de dois jeitos) aparecem no topo e não são descoberta.", "",
     f"- Com atraso (1 a 12), entre fontes diferentes: {sum(1 for t in topL if t[0] * np.sqrt(n_ef) > LIM)} acima do acaso entre as {len(topL)} maiores. Mesmo instante: {sum(1 for t in top0 if t[0] * np.sqrt(n_ef) > LIM)} acima do acaso (a maioria por construção).", "",
     "### 25 maiores COM ATRASO", "",
     "| |r| | atraso | A (t) | B (t+atraso) | r | z aprox |", "|---|---|---|---|---|---|"]
for r_, lag, a, b, rs in topL[:25]:
    L.append(f"| {r_:.3f} | {lag} | {a} | {b} | {rs:+.3f} | {r_ * np.sqrt(n_ef):.1f} |")
L += ["", "## O que as ferramentas do MCR v6 acharam (régua do acaso de cada uma; cru, sem julgar se faz sentido)", ""]
for k, v in achados.items():
    L.append(f"### {k}: {len(v)} achado(s)")
    L += [f"- {a['descricao']} (p ≈ {a['p']:.3g})" for a in v[:30]] or ["- nada passou da régua."]
open(S + "/VARREDURA_CRUA.md", "w", encoding="utf-8").write("\n".join(L))
log(f"PRONTO em {time.time() - t0:.0f}s")
