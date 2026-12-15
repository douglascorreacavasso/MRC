#!/usr/bin/env python3
"""MCR + ASTRAL: signo de maior sorte por sorteio e holdout dos 10 últimos.

O arquétipo de cada signo é o Sol a 15° do signo e seu regente tradicional.
Ranking usa apenas céu/data do concurso e mapa natal da Mega; nunca as dezenas.
"""
from __future__ import annotations

import csv
import json
import math
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

MCR = Path(r"E:\PROJETOS\MCR - padro de dados massivos")
ASTRAL = Path(r"E:\PROJETOS\ASTRAL\PROGRAMA_V1")
SAIDA = MCR / "SIGNO_SORTE_HOLDOUT10_06DEZ"
MAPA = MCR / "RODADA_CONTINUA_03DEZ/astral_mega_detalhado.csv"
SORTEIOS = MCR / "MEGA_REAL/entradas/real/sorteios.csv"
CALCULOS = MCR / "MEGA_REAL/entradas/real/calculos.csv"
SIGNOS = ["Áries", "Touro", "Gêmeos", "Câncer", "Leão", "Virgem", "Libra", "Escorpião", "Sagitário", "Capricórnio", "Aquário", "Peixes"]
REGENTES = ["mar", "ven", "mer", "lua", "sol", "mer", "ven", "mar", "jup", "sat", "sat", "jup"]
PLANETAS = ["sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu"]
ANGULOS = {"conj": 0, "sext": 60, "quad": 90, "trig": 120, "opos": 180}
TOM = {"conj": .55, "sext": .60, "quad": -.75, "trig": .85, "opos": -.70}
ORBE = {"lua": 3., "sol": 2., "mer": 2., "ven": 2., "mar": 2., "jup": 2., "sat": 2., "ura": 1.5, "net": 1.5, "plu": 1.5}
PESO = {"lua": .5, "sol": .7, "mer": .6, "ven": .6, "mar": .7, "jup": .9, "sat": .9, "ura": 1., "net": 1., "plu": 1.}


def norm(x): return ((x + 180) % 360) - 180


def aspecto_score(lon, alvo, planeta, conj_tom=None):
    melhor = 0.0
    for nome, ang in ANGULOS.items():
        d = abs(abs(norm(lon - alvo)) - ang)
        if d <= ORBE[planeta]:
            tom = conj_tom if nome == "conj" and conj_tom is not None else TOM[nome]
            melhor = tom * PESO[planeta] * (1 - d / ORBE[planeta])
            break
    return melhor


def carregar():
    draws = {}
    with SORTEIOS.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            draws[int(r["concurso"])] = [int(r[f"d{i}"]) for i in range(1, 7)]
    astro = {}
    with MAPA.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            astro[int(r["concurso"])] = r
    calculos = {}
    with CALCULOS.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            calculos[int(r["concurso"])] = r
    conc = sorted(set(draws) & set(astro))
    return conc, draws, astro, calculos


def natal_mega():
    sys.path.insert(0, str(ASTRAL))
    from astral import coisas as C
    m = C.mapa_mega()
    return {p["id"]: float(p["lon"]) for p in m["pontos"] if p["id"] in PLANETAS}


def placar_signos(row, natal):
    pos = {p: float(row[f"{p}_lon"]) for p in PLANETAS}
    ceu_mega = 0.0
    for p, lon in pos.items():
        ct = -.6 if p in ("sat", "plu", "mar", "net") else .8
        ceu_mega += sum(aspecto_score(lon, nlon, p, ct) for nlon in natal.values())
    componentes = []
    for s in range(12):
        arq = 15 + 30 * s
        ceu_signo = sum(aspecto_score(pos[p], arq, p, -.6 if p in ("sat", "plu", "mar", "net") else .8) for p in PLANETAS)
        mega_signo = sum(max(TOM[n] * (1 - abs(abs(norm(nlon - arq)) - a) / 6), 0) if abs(abs(norm(nlon - arq)) - a) <= 6 else 0
                          for nlon in natal.values() for n, a in ANGULOS.items())
        reg = REGENTES[s]; reg_mega = sum(aspecto_score(pos[reg], nlon, reg, .8 if reg in ("sol", "lua", "ven", "jup") else -.25) for nlon in natal.values())
        mes_signo = 1.0 if int(pos["sol"] // 30) == s else 0.0
        # Interação tripla: céu↔signo + signo↔Mega + regente↔Mega; o céu↔Mega modula, não decide sozinho.
        total = 1.0 * ceu_signo + .35 * mega_signo + .75 * reg_mega + .15 * ceu_mega * math.tanh(ceu_signo) + .20 * mes_signo
        componentes.append((total, ceu_signo, mega_signo, reg_mega, mes_signo))
    a = np.array([x[0] for x in componentes]); z = (a - a.mean()) / (a.std() + 1e-12)
    return z, componentes, int(np.argmax(z)), ceu_mega, int(pos["sol"] // 30)


def estrutura(draw, anterior=None):
    d = np.array(sorted(draw)); gaps = np.diff(d)
    return {"soma": int(d.sum()), "pares": int((d % 2 == 0).sum()), "baixas": int((d <= 30).sum()),
            "amplitude": int(d[-1] - d[0]), "primos": int(sum(int(x) in {2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59} for x in d)),
            "consecutiva": int((gaps == 1).any()), "repetidas": int(len(set(d) & set(anterior or []))),
            "grupo_dominante": int(np.bincount((d - 1) // 10, minlength=6).argmax())}


def eta2(cats, vals):
    vals = np.asarray(vals, float); media = vals.mean(); den = ((vals - media) ** 2).sum()
    if den == 0: return 0.0
    return float(sum(len(vals[cats == k]) * (vals[cats == k].mean() - media) ** 2 for k in np.unique(cats)) / den)


def permutacao_eta(cats, vals, rng, n=500):
    obs = eta2(cats, vals); ge = 1
    for _ in range(n): ge += eta2(rng.permutation(cats), vals) >= obs
    return obs, ge / (n + 1)


def features_numeros(t, concursos, draws, winners, sun_signs, acumulou):
    histc = concursos[:t]; alvo_w = winners[t]; nums = np.arange(1, 61); arr = np.array([draws[c] for c in histc])
    def freq(indices):
        a = np.zeros(60, float)
        for i in indices:
            a[np.array(draws[concursos[i]]) - 1] += 1
        return a / max(1, len(indices))
    fs = []
    fs.append(freq(range(t)))
    fs.append(freq(range(max(0, t - 12), t)))
    fs.append(freq(range(max(0, t - 60), t)))
    fs.append(freq(range(max(0, t - 240), t)))
    idx_sign = [i for i in range(t) if winners[i] == alvo_w]
    fs.append(freq(idx_sign))
    idx_mes = [i for i in range(t) if sun_signs[i] == sun_signs[t]]
    fs.append(freq(idx_mes))
    if t:
        pw = winners[t - 1]; idx_par = [i for i in range(1, t) if winners[i - 1] == pw and winners[i] == alvo_w]
        fs.append(freq(idx_par))
    else: fs.append(np.zeros(60))
    fs.append(((nums - 1) % 12 == alvo_w).astype(float))
    prev_acc = acumulou.get(concursos[t - 1], 0) if t else 0
    idx_acc = [i for i in range(1, t) if acumulou.get(concursos[i - 1], 0) == prev_acc]
    fs.append(freq(idx_acc))
    # Movimento recente da massa por década, aplicado às dezenas da década.
    recent = arr[-5:] if len(arr) else np.empty((0, 6)); long = arr[-100:] if len(arr) else np.empty((0, 6))
    mov = np.zeros(60)
    for g in range(6):
        rr = ((recent - 1) // 10 == g).mean() if recent.size else 0
        ll = ((long - 1) // 10 == g).mean() if long.size else 0
        mov[g*10:(g+1)*10] = rr - ll
    fs.append(mov)
    F = np.stack(fs, axis=1)
    mu, sd = F.mean(0), F.std(0)
    return np.divide(F - mu, sd, out=np.zeros_like(F), where=sd > 1e-12)


def avaliar_modelo(F, truths, train_idx, val_idx, test_idx, cols, seed):
    rng = np.random.default_rng(seed); k = 5000; d = len(cols)
    W = rng.choice(np.array([-2., -1., -.5, .5, 1., 2.]), size=(k, d))
    W /= np.linalg.norm(W, axis=1, keepdims=True)
    def metric(indices):
        h6 = np.zeros(k); h20 = np.zeros(k)
        for i in indices:
            scores = F[i][:, cols] @ W.T
            top6 = np.argpartition(scores, -6, axis=0)[-6:]
            top20 = np.argpartition(scores, -20, axis=0)[-20:]
            real = truths[i]
            h6 += np.isin(top6, real).sum(0); h20 += np.isin(top20, real).sum(0)
        return h6 / len(indices), h20 / len(indices)
    tr6, tr20 = metric(train_idx); va6, va20 = metric(val_idx)
    eleg = np.where((tr6 >= .6) & (tr20 >= 2.0))[0]
    rank = eleg[np.argsort((va6[eleg] - .6) + .25 * (va20[eleg] - 2))[::-1]]
    escolhidas = rank[:5]; wf = W[escolhidas].mean(0)
    detalhes, hh6, hh20 = [], [], []
    for i in test_idx:
        sc = F[i][:, cols] @ wf; top6 = np.argpartition(sc, -6)[-6:]; top20 = np.argpartition(sc, -20)[-20:]
        h6 = len(set(top6) & set(truths[i])); h20 = len(set(top20) & set(truths[i]))
        hh6.append(h6); hh20.append(h20); detalhes.append((top6, top20, h6, h20))
    return {"treino_top6": float(np.mean([tr6[x] for x in escolhidas])), "validacao_top6": float(np.mean([va6[x] for x in escolhidas])),
            "teste_top6": float(np.mean(hh6)), "teste_top20": float(np.mean(hh20)), "pesos": wf.tolist(), "escolhidas": escolhidas.tolist()}, detalhes


def main():
    t0 = time.time(); SAIDA.mkdir(parents=True, exist_ok=True); shutil.copy2(Path(__file__), SAIDA / Path(__file__).name)
    concursos, draws, astro, calc = carregar(); natal = natal_mega()
    winners, sun_signs, score_rows, estruturas = [], [], [], []
    for i, c in enumerate(concursos):
        z, comp, win, cm, ss = placar_signos(astro[c], natal); winners.append(win); sun_signs.append(ss)
        est = estrutura(draws[c], draws[concursos[i - 1]] if i else None); estruturas.append(est)
        row = {"concurso": c, "signo_vencedor": SIGNOS[win], "signo_id": win, "signo_mes": SIGNOS[ss], "ceu_mega": round(cm, 6), **est}
        for s, nome in enumerate(SIGNOS): row[f"score_{nome}"] = round(float(z[s]), 6)
        score_rows.append(row)
    winners = np.array(winners); sun_signs = np.array(sun_signs)
    with (SAIDA / "MAPA_SIGNOS_POR_CONCURSO.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=score_rows[0].keys(), delimiter=";"); w.writeheader(); w.writerows(score_rows)
    acumulou = {c: int(float(calc[c].get("acumulou", 0) or 0)) for c in concursos if c in calc}
    rng = np.random.default_rng(20261206); relacoes = []
    for nome in ("soma", "pares", "baixas", "amplitude", "primos", "consecutiva", "repetidas", "grupo_dominante"):
        vals = np.array([e[nome] for e in estruturas]); e, p = permutacao_eta(winners, vals, rng)
        relacoes.append({"alvo": nome, "eta2": e, "p_permutacao": p})
    acc_idx = [i for i, c in enumerate(concursos) if c in acumulou]
    if acc_idx:
        vals = np.array([acumulou[concursos[i]] for i in acc_idx]); e, p = permutacao_eta(winners[acc_idx], vals, rng)
        relacoes.append({"alvo": "acumulou_retrospetivo", "eta2": e, "p_permutacao": p})
    # Períodos grandes, médios e micro: distribuição e signo dominante.
    periodos = []
    for tam, nome in ((240, "grande"), (60, "medio"), (12, "micro")):
        for a in range(0, len(concursos), tam):
            b = min(len(concursos), a + tam); ct = Counter(winners[a:b]); dom, n = ct.most_common(1)[0]
            periodos.append({"tipo": nome, "inicio": concursos[a], "fim": concursos[b - 1], "signo_dominante": SIGNOS[dom], "fracao": n / (b - a)})
    with (SAIDA / "PERIODOS_SIGNOS.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=periodos[0].keys(), delimiter=";"); w.writeheader(); w.writerows(periodos)
    # Holdout verdadeiro dos dez últimos. Fórmulas escolhidas nos 600 anteriores (400 treino + 200 validação).
    F = np.stack([features_numeros(i, concursos, draws, winners, sun_signs, acumulou) for i in range(len(concursos))])
    truths = [np.array(draws[c]) - 1 for c in concursos]
    test = np.arange(len(concursos) - 10, len(concursos)); val = np.arange(len(concursos) - 210, len(concursos) - 10); train = np.arange(len(concursos) - 610, len(concursos) - 210)
    modelos = {"astral_signo": [4, 5, 6, 7], "numerico": [0, 1, 2, 3, 8, 9], "combinado": list(range(10))}
    resultados, detalhes = {}, {}
    for j, (nome, cols) in enumerate(modelos.items()):
        resultados[nome], detalhes[nome] = avaliar_modelo(F, truths, train, val, test, cols, 20261206 + j)
    hold = []
    for k, i in enumerate(test):
        row = {"concurso": concursos[i], "resultado": " ".join(f"{x:02d}" for x in draws[concursos[i]]), "signo": SIGNOS[winners[i]]}
        for nome in modelos:
            top6, top20, h6, h20 = detalhes[nome][k]
            row[f"{nome}_jogo"] = " ".join(f"{x+1:02d}" for x in sorted(top6)); row[f"{nome}_acertos6"] = h6; row[f"{nome}_acertos20"] = h20
        hold.append(row)
    with (SAIDA / "HOLDOUT_10_CONCURSOS.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=hold[0].keys(), delimiter=";"); w.writeheader(); w.writerows(hold)
    cont = Counter(winners); trans = np.zeros((12, 12), int)
    for a, b in zip(winners[:-1], winners[1:]): trans[a, b] += 1
    resumo = {"concursos": len(concursos), "faixa": [concursos[0], concursos[-1]], "hora_convencao": "20:00 America/Sao_Paulo; horários históricos individuais não disponíveis",
              "definicao_signo": "Sol arquetípico a 15 graus + regente tradicional; aspectos do céu e mapa natal da Mega",
              "frequencia_vencedores": {SIGNOS[i]: int(cont[i]) for i in range(12)}, "relacoes_permutacao": relacoes,
              "periodos": {"grande": 240, "medio": 60, "micro": 12}, "modelos_holdout10": resultados,
              "baseline": {"top6": .6, "top20": 2.0}, "holdout_concursos": [int(concursos[i]) for i in test],
              "transicoes": {SIGNOS[i]: {SIGNOS[j]: int(trans[i,j]) for j in range(12)} for i in range(12)},
              "segundos": round(time.time() - t0, 2), "aviso": "estudo simbólico; sinal só é útil se o holdout vencer o acaso e controles"}
    (SAIDA / "RESULTADO.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    sig = sorted(relacoes, key=lambda x: x["p_permutacao"])
    linhas = ["# MCR + ASTRAL — signo de maior sorte e holdout dos 10 últimos", "",
              f"Foram avaliados {len(concursos)} concursos ({concursos[0]}–{concursos[-1]}), sempre às 20:00 de Brasília pela convenção disponível.", "",
              "## Holdout congelado", ""]
    for nome, r in resultados.items(): linhas.append(f"- {nome}: top-6 médio {r['teste_top6']:.3f}; grupo-20 médio {r['teste_top20']:.3f} (acaso: 0,600 e 2,000).")
    linhas += ["", "## Relações retrospectivas mais fortes", ""]
    for x in sig[:8]: linhas.append(f"- {x['alvo']}: η²={x['eta2']:.5f}; p por permutação={x['p_permutacao']:.4f}.")
    linhas += ["", "## Limites", "", "O signo vencedor é calculado sem dezenas. Porém, astrologia é uma hipótese simbólica: múltiplos cruzamentos exigem correção e confirmação prospectiva. O horário histórico individual não existe na base; foi usada a convenção de 20:00 do ASTRAL."]
    (SAIDA / "RELATORIO.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    (SAIDA / "LEIA_PRIMEIRO.md").write_text("# Estudo signo de sorte\n\nAbra `RELATORIO.md`, `HOLDOUT_10_CONCURSOS.csv` e `RESULTADO.json`.\n", encoding="utf-8")
    (SAIDA / "INTERFACE.md").write_text("# Interface\n\n`MAPA_SIGNOS_POR_CONCURSO.csv` é a tabela para o MCR; uma linha por concurso e 12 scores sem usar dezenas.\n", encoding="utf-8")
    (SAIDA / "ESTADO.md").write_text("# Estado\n\nEstudo calculado fora do NERAEL; holdout dos dez últimos congelado antes da leitura dos resultados.\n", encoding="utf-8")
    rel = Path(r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\06DEZ_mcr_signos_holdout10"); rel.mkdir(parents=True, exist_ok=True)
    for nome in ("RELATORIO.md", "RESULTADO.json", "HOLDOUT_10_CONCURSOS.csv", "PERIODOS_SIGNOS.csv"):
        shutil.copy2(SAIDA / nome, rel / nome)
    print(json.dumps({"concursos": len(concursos), "holdout": resumo["holdout_concursos"], "modelos": resultados, "melhor_relacao": sig[0], "segundos": resumo["segundos"]}, ensure_ascii=False))
    print("TERMINOU signo sorte holdout10")


if __name__ == "__main__": main()
