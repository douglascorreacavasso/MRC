# -*- coding: utf-8 -*-
"""MCR · ÚLTIMO FALTANTE, segunda varredura divergente + seletor de especialista (Claude, 07/12/2026).
Continua de onde o GPT parou (ferramentas/mcr_ultimo_faltante_varredura_divergente.py). Mesmos 586 casos em que o grupo 36_diversidade pegou 5 das 6:
qual das 24 dezenas fora do grupo é a que faltou? Acaso por caso: 1/24 (top1), 3/24, 5/24; posto médio esperado 12,5.
Métodos novos (todos só com o passado): votos, Bayes ingênuo sobre as técnicas, regressão ridge (técnicas / classes / dados do sorteio / tudo), eco do faltante,
comitê de postos e SELETOR (adaptativo e por regime) que escolhe o método olhando só os casos anteriores.
Régua do acaso: em cada mundo o faltante de cada caso é sorteado entre as 24 candidatas e TODO o pipeline (treino, seletor, escolha do melhor) é refeito.
Saída: RESULTADO_V2.json."""
import csv, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

sys.path.insert(0, r"E:\PROJETOS\MCR - padro de dados massivos\DOBRO_07DEZ")
MCR = Path(r"E:\PROJETOS\MCR - padro de dados massivos")
OUT = MCR / "FALTANTE_DIVERGENTE_07DEZ"
HF = MCR / "SIGNO_SORTE_HOLDOUT10_06DEZ/PIRAMIDE_COBERTURA_MULTIVERSOES/HISTORICO_CONCURSO_A_CONCURSO.json"
LF = MCR / "CHUTES_AGRUPADOS_23NOV/fontes/regerado47/linhas_de_chute.csv"
SIGNOS = ["Áries", "Touro", "Gêmeos", "Câncer", "Leão", "Virgem", "Libra", "Escorpião", "Sagitário", "Capricórnio", "Aquário", "Peixes"]


def carregar_X():
    s = [r for r in csv.reader(open(MCR / "MEGA_REAL/entradas/real/sorteios.csv", encoding="utf-8-sig"), delimiter=";")][1:]
    s = sorted(((int(r[0]), [int(x) for x in r[1:7]]) for r in s))
    X = np.zeros((len(s), 60), np.uint8)
    for t, (_, d) in enumerate(s):
        X[t, np.array(d) - 1] = 1
    return X


def casos(grupo="36_diversidade"):
    H = json.loads(HF.read_text(encoding="utf-8")); by = defaultdict(list)
    for r in csv.DictReader(open(LF, encoding="utf-8")):
        by[int(r["concurso"])].append((r["fonte"], [int(r[f"n{i}"]) for i in range(1, 7)]))
    techs = sorted({n for v in by.values() for n, _ in v}); ti = {n: i for i, n in enumerate(techs)}
    X = carregar_X(); out = []
    for r in H:
        base = set(r["grupos"][grupo]["numeros"]); truth = set(r["resultado"])
        if len(base & truth) != 5:
            continue
        c = r["concurso"]; bits = np.zeros((60, len(techs)), np.float32)
        for name, nums in by[c]:
            bits[np.array(nums) - 1, ti[name]] = 1
        cand = np.array(sorted(set(range(1, 61)) - base)); miss = list(truth - base)[0]; sg = SIGNOS.index(r["signo"])
        # características por candidata (só passado: sorteios < c)
        P = X[:c - 1]
        f100 = P[-100:].mean(0); f1000 = P[-1000:].mean(0); fall = P.mean(0)
        last = np.full(60, 200.0)
        for k in range(60):
            w = np.flatnonzero(P[:, k])
            if len(w): last[k] = min(200.0, len(P) - 1 - w[-1])
        prev1 = P[-1].astype(float); prev2 = P[-2].astype(float)
        draw = np.stack([f100, f1000, fall, last / 100.0, prev1, prev2], 1)[cand - 1]
        n = cand
        cls = np.zeros((len(n), 12 + 6 + 10 + 2), np.float32)
        cls[np.arange(len(n)), n % 12] = 1; cls[np.arange(len(n)), 12 + (n - 1) // 10] = 1; cls[np.arange(len(n)), 18 + n % 10] = 1
        cls[:, 28] = ((n - 1) % 12 == sg); cls[:, 29] = ((n - 1) % 12 == (sg + 6) % 12)
        out.append(dict(c=c, miss=miss, cand=cand, y=int(np.flatnonzero(cand == miss)[0]), bits=bits[cand - 1], draw=draw, cls=cls, sg=sg))
    return techs, out


def ridge(F, y, lam):
    A = F.T @ F + lam * np.eye(F.shape[1]); return np.linalg.solve(A, F.T @ (y - y.mean()))


def ajustar(tr):
    """treina todos os métodos em tr (lista de casos com 'y'); devolve função pontuar(caso)->dict método->vetor 24"""
    B = np.concatenate([q["bits"] for q in tr]); D = np.concatenate([q["draw"] for q in tr]); C = np.concatenate([q["cls"] for q in tr])
    y = np.concatenate([np.eye(24)[q["y"]] for q in tr])
    mu, sd = D.mean(0), D.std(0) + 1e-9
    Dn = (D - mu) / sd
    pos, neg = y == 1, y == 0
    a1 = (B[pos].sum(0) + 1) / (pos.sum() + 2); a0 = (B[neg].sum(0) + 1) / (neg.sum() + 2)
    w1, w0 = np.log(a1 / a0), np.log((1 - a1) / (1 - a0))
    wb = ridge(B, y, 60.0); wc = ridge(C, y, 30.0); wd = ridge(Dn, y, 30.0)
    FA = np.concatenate([B, C, Dn], 1); wa = ridge(FA, y, 120.0)
    recentes = [q["miss"] for q in tr[-40:]]

    def pont(q, recent_miss=None):
        b, d, cl = q["bits"], (q["draw"] - mu) / sd, q["cls"]
        s = {"votos": b.sum(1), "bayes": b @ (w1 - w0) + w0.sum(), "ridge_tecnicas": b @ wb, "ridge_classes": cl @ wc, "ridge_sorteios": d @ wd,
             "ridge_tudo": np.concatenate([b, cl, d], 1) @ wa}
        rm = recent_miss if recent_miss is not None else recentes
        s["eco_faltante"] = np.array([sum(1 for m in rm if m == n) for n in q["cand"]], float)
        return s
    pont.pesos = dict(bayes=(w1 - w0).tolist(), bayes_0=float(w0.sum()), ridge_tecnicas=wb.tolist(), ridge_classes=wc.tolist(), n_treino=len(tr))
    return pont


def postos(s, y):
    """posto (1..24) do verdadeiro; desempate por ordem fixa (índice), sem favorecer"""
    o = np.lexsort((np.arange(len(s)), -s)); return int(np.flatnonzero(o == y)[0]) + 1


def rodar_mundo(cs, rng=None):
    """cs: lista cronológica de casos. Se rng, o faltante é sorteado ao acaso entre as candidatas (mundo nulo). Devolve estatísticas."""
    cs = [dict(q) for q in cs]
    if rng is not None:
        for q in cs:
            q["y"] = int(rng.integers(24)); q["miss"] = int(q["cand"][q["y"]])
    tr = [q for q in cs if q["c"] <= 2284]; va = [q for q in cs if 2285 <= q["c"] <= 3084]
    pont = ajustar(tr)
    hist = [q["miss"] for q in tr]; R = defaultdict(list); regime = []; conc = []
    NOM = None
    for q in va:
        s = pont(q, hist[-40:]); NOM = list(s)
        for m, v in s.items():
            R[m].append(postos(v, q["y"]))
        # comitê por soma de percentis (sem eco, que é raro)
        com = sum((24 - np.argsort(np.argsort(-s[m], kind="stable"), kind="stable")) / 24 for m in NOM if m != "votos")
        R["comite"].append(postos(com, q["y"]))
        v = s["votos"]; conc.append(float(v.max()))
        hist.append(q["miss"])
    metodos = list(R)
    # seletor adaptativo: método de menor posto médio nos 40 casos anteriores (a partir do 15º; antes usa 'comite')
    R["seletor_adaptativo"] = []; R["seletor_regime"] = []
    ter = np.quantile(conc, [1 / 3, 2 / 3]); reg = [int(c > ter[0]) + int(c > ter[1]) for c in conc]
    for i in range(len(va)):
        if i >= 15:
            lo = max(0, i - 40); best = min(metodos, key=lambda m: (np.mean(R[m][lo:i]), m)); R["seletor_adaptativo"].append(R[best][i])
            idx = [j for j in range(i) if reg[j] == reg[i]]
            if len(idx) >= 8:
                best = min(metodos, key=lambda m: (np.mean([R[m][j] for j in idx]), m)); R["seletor_regime"].append(R[best][i])
            else:
                R["seletor_regime"].append(R["comite"][i])
        else:
            R["seletor_adaptativo"].append(R["comite"][i]); R["seletor_regime"].append(R["comite"][i])
    N = len(va); res = {}
    for m, v in R.items():
        v = np.array(v)
        res[m] = dict(n=N, top1=int((v == 1).sum()), top3=int((v <= 3).sum()), top5=int((v <= 5).sum()), posto_medio=float(v.mean()),
                      z_top3=float(((v <= 3).sum() - N * 3 / 24) / math.sqrt(N * 3 / 24 * 21 / 24)),
                      z_posto=float((12.5 - v.mean()) / (math.sqrt((24 ** 2 - 1) / 12) / math.sqrt(N))))
    return res, tr, va, pont


def exportar_pesos():
    """pesos treinados com TODOS os casos (até o 3094), para a calculadora ao vivo do programa da Mega (APP_V3)"""
    techs, cs = casos(); cs.sort(key=lambda q: q["c"])
    pont = ajustar(cs)
    d = dict(tecnicas=techs, **pont.pesos, classes_ordem="resto12(12) + década(6) + final(10) + signo(1) + oposto(1)")
    (OUT / "PESOS_AO_VIVO.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


def main(W=300, grupo="36_diversidade"):
    techs, cs = casos(grupo); cs.sort(key=lambda q: q["c"])
    print(grupo, "casos", len(cs), "técnicas", len(techs), flush=True)
    real, tr, va, pont = rodar_mundo(cs)
    # holdout (3085–3094): refit em treino + validação (só passado)
    hold = [q for q in cs if 3085 <= q["c"] <= 3094]; fit = [q for q in cs if q["c"] <= 3084]
    pont2 = ajustar(fit); h = []
    for q in hold:
        s = pont2(q, [x["miss"] for x in fit[-40:]]); h.append(dict(concurso=q["c"], faltou=q["miss"], postos={m: postos(v, q["y"]) for m, v in s.items()},
                                                                      top3={m: [int(q["cand"][i]) for i in np.lexsort((np.arange(24), -v))[:3]] for m, v in s.items()}))
    rng = np.random.default_rng(20261207); nul = []
    for w in range(W):
        r, *_ = rodar_mundo(cs, rng); nul.append(r)
        if (w + 1) % 50 == 0:
            print("mundo", w + 1, flush=True)
    chaves = ["z_top3", "z_posto"]
    out = dict(grupo=grupo, casos=len(cs), validacao=len(va), holdout=len(hold), acaso=dict(top1=len(va) / 24, top3=len(va) * 3 / 24, top5=len(va) * 5 / 24, posto_medio=12.5), real=real, holdout_casos=h, nulos_n=W)
    out["max_entre_metodos"] = {}
    for k in chaves:
        rv = max(v[k] for v in real.values()); nv = [max(v[k] for v in r.values()) for r in nul]
        out["max_entre_metodos"][k] = dict(real=rv, acaso_media=float(np.mean(nv)), acaso_p95=float(np.quantile(nv, .95)), p=(1 + sum(x >= rv for x in nv)) / (1 + W))
    out["por_metodo_p"] = {}
    for m in real:
        out["por_metodo_p"][m] = {k: (1 + sum(r[m][k] >= real[m][k] for r in nul)) / (1 + W) for k in chaves}
    (OUT / ("RESULTADO_V2.json" if grupo == "36_diversidade" else f"RESULTADO_V2_{grupo}.json")).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{'método':20s} top1 top3 top5 posto  z_top3 z_posto  p(z_top3) p(z_posto)")
    for m, v in real.items():
        print(f"{m:20s} {v['top1']:4d} {v['top3']:4d} {v['top5']:4d} {v['posto_medio']:5.2f} {v['z_top3']:6.2f} {v['z_posto']:6.2f}  {out['por_metodo_p'][m]['z_top3']:.3f}  {out['por_metodo_p'][m]['z_posto']:.3f}")
    print("acaso esperado: top1 %.1f top3 %.1f top5 %.1f posto 12.5" % (len(va) / 24, len(va) * 3 / 24, len(va) * 5 / 24))
    print("máximo entre métodos:", json.dumps(out["max_entre_metodos"], ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "pesos":
        exportar_pesos(); print("pesos ok"); sys.exit()
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 300, sys.argv[2] if len(sys.argv) > 2 else "36_diversidade")
