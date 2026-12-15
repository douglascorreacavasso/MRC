# -*- coding: utf-8 -*-
"""Monta dados.js da tela nova do MCR (APP_V3) a partir dos RESULTADOS REAIS já medidos (só leitura). Claude, 02/12/2026.
Fontes: LEVA_CINZA_02DEZ (leva_real, cinza_exato, ciclos_20, hc_cinza, garantia_t_se_m, dados.npz), VARREDURA_COMPLETA_01DEZ
(cobertura, cruzamentos, lab_teste_exato, achados_ferramentas), o grafo antigo mcr.gep.sqlite e o ESTADO.md (histórico).
Fora do Nerael. Nada aqui é inventado: o que não foi medido não entra."""
import csv, json, os, re, sqlite3, sys
import numpy as np
from scipy import stats

AQUI = os.path.dirname(os.path.abspath(__file__))
E15 = os.path.dirname(AQUI)
LV = os.path.join(E15, "LEVA_CINZA_02DEZ")
VR = os.path.join(E15, "VARREDURA_COMPLETA_01DEZ")
GEP = os.environ.get("MRC_GEP",r"E:\NERAEL_GEP\mcr.gep.sqlite")
sys.path.insert(0, LV)
sys.argv = ["x"]
os.chdir(LV)
import leva_real as L  # noqa: E402

J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
OUT = {}

# ---------------------------------------------------------------- 1) Debate IA: grade fina das 511 combinações x níveis 2-6
nomes_pos = [f"g{i}" for i in range(1, 10)]


def grade(K, H, nomes):
    linhas = []
    for j, c in enumerate(L.COMB):
        lin = dict(c="+".join(nomes[g] for g in c), n=len(c), k=round(float(K[j].mean()), 1), niv={})
        for m in (2, 3, 4, 5, 6):
            p = L.TAIL[K[j], m]
            obs = int((H[j] >= m).sum())
            lam = float(p.sum())
            var = float((p * (1 - p)).sum())
            if lam < 5:
                ch = float(stats.poisson.sf(obs - 1, max(lam, 1e-12)))
            else:
                ch = float(stats.norm.sf((obs - 0.5 - lam) / max(var, 1e-12) ** 0.5))
            lin["niv"][str(m)] = [obs, round(lam, 2), round((obs - lam) / max(var, 1e-9) ** 0.5, 2), round(ch, 5)]
        linhas.append(lin)
    return linhas


OUT["debate"] = dict(concursos=[int(c) for c in L.CS],
                     sorteios=[[int(x) for x in L.SOR[L.IDX[int(c)]]] for c in L.CS],
                     nomes=L.NOMES, grade_nome=grade(L.KN, L.HN, L.NOMES), grade_pos=grade(L.KP, L.HP, nomes_pos),
                     linhas_pos=L.POS.astype(int).tolist(),
                     H_nome=L.HN.astype(int).tolist(), K_nome=L.KN.astype(int).tolist(),
                     H_pos=L.HP.astype(int).tolist(), K_pos=L.KP.astype(int).tolist())
R = J(LV, "leva_real.json")
OUT["leva"] = dict(parte2=R["parte2"], parte3=R["parte3"], parte4=R["parte4"], parte5=R["parte5"],
                   parte6={k: R["parte6"][k] for k in ("templates", "concursos", "maior_z", "maior_z_do_acaso_100_embaralhamentos",
                                                       "templates_com_z_acima_de_3", "melhores")},
                   cinza=J(LV, "cinza_exato.json"), c47=J(LV, "cinza_47.json"), gulosa=J(LV, "gulosa.json"), hc=J(LV, "hc_cinza.json"),
                   ciclos=J(LV, "ciclos_20.json"), garantia=J(LV, "garantia_t_se_m.json"))

# ---------------------------------------------------------------- 2) Varredura completa
cob = list(csv.DictReader(open(os.path.join(VR, "cobertura.csv"), encoding="utf-8")))
fontes = {}
for r in cob:
    f = r["fonte"]
    d = fontes.setdefault(f, dict(colunas=0, primeiro=10 ** 9, ultimo=0, exemplos=[]))
    d["colunas"] += 1
    if r["primeiro_concurso"]:
        d["primeiro"] = min(d["primeiro"], int(float(r["primeiro_concurso"])))
    if r["ultimo_concurso"]:
        d["ultimo"] = max(d["ultimo"], int(float(r["ultimo_concurso"])))
    if len(d["exemplos"]) < 8:
        d["exemplos"].append(r["coluna"])


def ler_cruz(arq, n=150):
    rows = list(csv.reader(open(os.path.join(VR, arq), encoding="utf-8")))
    return dict(cab=rows[0], linhas=rows[1:n + 1])


vaz = sorted("mega_formu_Megasena_Sugestao Fut B - Num %d" % i for i in range(1, 7))
OUT["varredura"] = dict(fontes=fontes, total_colunas=len(cob), atraso=ler_cruz("cruzamentos_com_atraso.csv"),
                        mesmo=ler_cruz("cruzamentos_mesmo_instante.csv"),
                        lab=list(csv.DictReader(open(os.path.join(VR, "lab_teste_exato.csv"), encoding="utf-8"))),
                        ferramentas=J(VR, "achados_ferramentas.json"), vazamento=vaz)

# ---------------------------------------------------------------- 3) Histórico (ESTADO.md)
est = open(os.path.join(E15, "ESTADO.md"), encoding="utf-8").read()
hist = [dict(quando=m.group(1).strip()[:60], texto=m.group(2).strip()[:1400])
        for m in re.finditer(r"^- (\d{2}/\d{2}[^:]*?):\s*(.+)$", est, re.M)]
OUT["historico"] = hist

# ---------------------------------------------------------------- 4) GRAFO DE APRENDIZADO (rico)
nos, ares = {}, []


def no(i, rot, tipo, **x):
    if i not in nos:
        nos[i] = dict(id=i, rot=rot, tipo=tipo, **x)
    return i


def ar(a, b, tipo, peso=1.0, **x):
    if a in nos and b in nos:
        ares.append(dict(de=a, para=b, tipo=tipo, peso=round(float(peso or 0), 3), **x))


raiz = no("mcr", "MCR · laboratório de padrões", "programa")
# 4a grafo antigo (GEP)
try:
    c = sqlite3.connect("file:" + GEP + "?mode=ro", uri=True)
    for (i, t, tp, cam, ms) in c.execute("select id, texto, tipo, camada, massa from gep_nos"):
        no("gep:" + str(i), (t or "")[:80], "gep", sub=tp, camada=cam, massa=ms)
    for (a, b, tp, p, u, s, f) in c.execute("select de, para, tipo, peso, usos, sucessos, falhas from gep_arestas"):
        ar("gep:" + str(a), "gep:" + str(b), tp or "liga", p or 1, usos=u, sucessos=s, falhas=f)
    gep_raiz = [n for n in nos if n.startswith("gep:")][:1]
    if gep_raiz:
        ar(raiz, gep_raiz[0], "memória antiga")
except Exception as ex:
    print("GEP:", ex)
# 4b fontes e grupos de colunas
for f, d in fontes.items():
    fi = no("fonte:" + f, f, "fonte", colunas=d["colunas"], primeiro=d["primeiro"], ultimo=d["ultimo"])
    ar(raiz, fi, "lê")
    pref = {}
    for r in cob:
        if r["fonte"] == f:
            p = (re.sub(r"_[^_]*$", "", r["coluna"]) or r["coluna"])[:30]
            pref[p] = pref.get(p, 0) + 1
    for p, n in sorted(pref.items(), key=lambda kv: -kv[1])[:14]:
        ar(fi, no("col:" + f + ":" + p, p + " (" + str(n) + ")", "colunas", n=n), "tem", n)
dna = next((k for k in nos if k.startswith("fonte:DNA")), raiz)
for v in vaz:
    ar(dna, no("vaz:" + v, v, "vazamento"), "vazamento do futuro", 2)
# 4c famílias e ferramentas
fam = {"sorteios": ["equação fantasma", "agrupamentos", "viés das dezenas"],
       "linhas de chute": ["cobertura", "fantasma na cobertura", "grupinho", "seletor prévio", "união dos grupos", "cobertura completa",
                           "padrões do doug", "tons de cinza"],
       "números": ["fórmula fantasma", "fantasma recorrente"], "números + ângulos": ["céu circular"]}
for tipo, fs in fam.items():
    ti = no("tipo:" + tipo, "dado: " + tipo, "tipo_de_dado")
    ar(raiz, ti, "detecta")
    for f in fs:
        ar(ti, no("fam:" + f, f, "familia"), "abre")
for t in ["perfil de matriz", "episódios", "ciclos multiescala", "grupos", "fatores latentes", "decomposição em ciclos", "direção causal",
          "contrafactual", "previsão com intervalo", "MIC", "bateria do acaso", "variáveis geradas", "investigação guiada",
          "Higher Criticism", "garantia t se m", "trava de vazamento"]:
    ar(raiz, no("ferr:" + t, t, "ferramenta"), "usa")
# 4d achados das ferramentas na varredura
af = OUT["varredura"]["ferramentas"]
if isinstance(af, dict):
    for ferr, xs in af.items():
        nome = re.sub(r" \(.*$", "", ferr)
        fi = no("ferr:" + nome, nome, "ferramenta")
        ar(raiz, fi, "usa")
        for k, a in enumerate((xs if isinstance(xs, list) else [])[:12]):
            d = (a.get("desc") or a.get("descricao") or json.dumps(a, ensure_ascii=False)) if isinstance(a, dict) else str(a)
            ar(fi, no(f"ach:{nome}:{k}", d[:110], "achado"), "achou")
# 4e mesa de atacantes x técnicas
ci = OUT["leva"]["ciclos"]
for i, (a, t) in enumerate(zip(ci["atacantes"], ci["tipos"])):
    no(f"atq:{i + 1}", f"A{i + 1} {a}", "atacante", lado=t)
for tec, v in ci["tecnicas"].items():
    base = re.sub(r" \[.*\]$", "", tec)
    bi = no("tecb:" + base, base, "tecnica")
    ti = no("tec:" + tec, tec, "versao")
    ar(bi, ti, "versão")
    ar("fam:tons de cinza", bi, "testada na mesa")
    for i, x in enumerate(v["taxa_com_limiar_pior_nulo"]):
        if x >= 0.05:
            ar(f"atq:{i + 1}", ti, "enganou" if ci["tipos"][i] == "nulo" else "foi achado por", x)
# 4f hipóteses e vereditos (do que foi medido)
hip = [("hip:2927", "o 2927 (3–4 linhas, ~18 números com as 6)", "acaso", "2 concursos tão raros em 369; o acaso dá 2,6"),
       ("hip:nucleo", "núcleo repetido explica o 2927", "mecânica real", "correlação 0,36 (o acaso dá 0,43); núcleo sai 212 contra 199,4"),
       ("hip:ai_padrao", "AI_Padrao + G5_rank3 no nível 2", "candidato fraco", "teste z 2,9; some no Higher Criticism desalinhado (0,34)"),
       ("hip:persist3", "persistência do nível 3 nas 47 técnicas", "candidato fraco", "treino→teste 0,17 (acaso 0,01 ± 0,07)"),
       ("hip:pares", "pares e trios do sorteio no mesmo grupo", "acaso", "z 0,03 e −0,2"),
       ("hip:voto", "voto de consenso dos grupos", "acaso", "z 0,39"),
       ("hip:fantasma_fora", "fantasma nos números que os grupos não pegaram", "acaso", "maior z 4,09; o acaso dá 3,99"),
       ("hip:hc", "excesso de chances pequenas em todos os níveis", "acaso", "Higher Criticism dentro da régua desalinhada"),
       ("hip:eco", "eco das dezenas 43–52 concursos depois", "candidato fraco", "efeito 2,8%; espera sorteios novos"),
       ("hip:sol16", "Sol sextil Nó → dezena 16", "prova futura", "z teste 3,32; janelas 12/2026, 04/2027, 11/2027"),
       ("hip:lab", "99 técnicas do Laboratório Esotérico", "acaso", "0 de 99 (maior |z| 2,73)"),
       ("hip:marte", "ganhadores × longitude de Marte", "artefato", "Spearman +0,02; deslocando Marte p 0,24"),
       ("hip:sugfut", "Sugestão Fut B prevê o sorteio", "vazamento", "é o sorteio seguinte em 96,6%"),
       ("hip:espelho", "espelho 61 − n", "candidato fraco", "acerta MENOS no teste (393 × 470)"),
       ("hip:soma", "soma alta fecha menos", "pista", "baixa 36,5% × 31,7%; alta 25,4% × 33,6%")]
classe = {"acaso": "acaso", "candidato fraco": "candidato", "prova futura": "candidato", "pista": "candidato",
          "mecânica real": "real", "artefato": "defeito", "vazamento": "defeito"}
for i, r, v, n in hip:
    no(i, r, "hipotese", veredito=v, classe=classe[v], nota=n)
    ar(raiz, i, "investigou")
for a, b, t in [("hip:2927", "fam:união dos grupos", "medida por"), ("hip:nucleo", "fam:tons de cinza", "medida por"),
                ("hip:ai_padrao", "fam:tons de cinza", "medida por"), ("hip:ai_padrao", "ferr:Higher Criticism", "enfraquecida por"),
                ("hip:hc", "ferr:Higher Criticism", "medida por"), ("hip:pares", "tecb:T3 pares no mesmo grupo", "medida por"),
                ("hip:voto", "tecb:T4 voto de consenso", "medida por"),
                ("hip:fantasma_fora", "tecb:T5 fantasma nos números não pegos (200 equações)", "medida por"),
                ("hip:eco", "fam:viés das dezenas", "medida por"), ("hip:sol16", "fam:céu circular", "medida por"),
                ("hip:marte", "ferr:direção causal", "conferida por"), ("hip:sugfut", "vaz:" + vaz[-1], "é"),
                ("hip:sugfut", "ferr:trava de vazamento", "barrada por"), ("hip:espelho", "fam:fórmula fantasma", "medida por"),
                ("hip:persist3", "fam:tons de cinza", "medida por"), ("hip:soma", "fam:cobertura", "medida por"),
                ("hip:hc", "ferr:bateria do acaso", "régua")]:
    ar(a, b, t, 1.5)
lab = next((k for k in nos if k.startswith("fonte:Laborat")), None)
if lab:
    ar("hip:lab", lab, "medida em", 1.5)
# 4g concursos excepcionais
for x in R["parte2"]["os_10_mais_excepcionais"]:
    k = no("conc:%d" % x["concurso"], "concurso %d" % x["concurso"], "concurso", chance=x["melhor_grupo_chance"],
           comb=x["combinacao"], dentro=x["dentro"], tamanho=x["tamanho"])
    ar("hip:2927", k, "exemplo", 1 - x["chance_acaso"])
ar("hip:nucleo", no("conc:2926", "concurso 2926", "concurso"), "contraexemplo")
# 4h linha do tempo dos experimentos
ant = None
for k, h in enumerate(hist):
    i = no(f"exp:{k}", h["quando"], "experimento", texto=h["texto"][:400])
    if ant:
        ar(ant, i, "depois")
    else:
        ar(raiz, i, "começou")
    ant = i
OUT["grafo"] = dict(nos=list(nos.values()), arestas=ares)
print("grafo:", len(nos), "nós,", len(ares), "arestas")
txt = "window.MCR_DADOS=" + json.dumps(OUT, ensure_ascii=False, separators=(",", ":"), default=float) + ";"
open(os.path.join(AQUI, "dados.js"), "w", encoding="utf-8").write(txt)
print("dados.js", round(len(txt) / 1e6, 2), "MB")
