#!/usr/bin/env python3
"""10 mil ataques matematicos sobre a Mega, sem olhar o futuro.

Infraestrutura externa ao NERAEL. Usa apenas resultados anteriores a cada concurso.
Treino/validacao/teste temporal sao separados; o concurso seguinte so e pontuado no fim.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import time
from pathlib import Path

import numpy as np

PRIMES = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59}


def load_draws(path: Path):
    draws = []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            draws.append((int(r["concurso"]), [int(r[f"d{i}"]) for i in range(1, 7)]))
    draws.sort()
    return draws


def mask(vals):
    a = np.zeros(60, dtype=np.float32)
    for v in vals:
        if 1 <= int(v) <= 60:
            a[int(v) - 1] = 1.0
    return a


def mod60(v):
    return ((int(v) - 1) % 60) + 1


def feature_cube(draws, start, astro=None):
    nums = np.arange(1, 61)
    static_prime = np.array([n in PRIMES for n in nums], dtype=np.float32)
    static_composite = np.array([n > 1 and n not in PRIMES for n in nums], dtype=np.float32)
    names = []
    rows = []
    targets = []
    contests = []
    windows = [5, 10, 20, 30, 50, 75, 100, 150, 250, 400]
    echo_lags = [1, 2, 3, 5, 8, 13, 21, 34, 43, 47, 52]
    for t in range(start, len(draws) + 1):
        history = draws[:t]
        feats = []
        fn = []
        for w in windows:
            recent = history[-w:]
            freq = np.zeros(60, dtype=np.float32)
            for _, ds in recent:
                freq[np.array(ds) - 1] += 1
            freq /= max(1, len(recent))
            feats += [freq, -freq]
            fn += [f"quentes_{w}", f"frios_{w}"]
        last_seen = np.full(60, min(400, len(history)), dtype=np.float32)
        for age, (_, ds) in enumerate(reversed(history[-400:]), 1):
            for d in ds:
                if last_seen[d - 1] == min(400, len(history)):
                    last_seen[d - 1] = age
        feats += [last_seen / 400.0, -last_seen / 400.0]
        fn += ["atraso", "retorno_rapido"]
        for lag_n in echo_lags:
            feats.append(mask(history[-lag_n][1]) if len(history) >= lag_n else np.zeros(60, np.float32))
            fn.append(f"eco_{lag_n}")
        prev = history[-1][1]
        transforms = {
            "vizinho": [mod60(x + s) for x in prev for s in (-1, 1)],
            "dezena": [mod60(x + s) for x in prev for s in (-10, 10)],
            "espelho": [61 - x for x in prev],
            "reverso": [mod60(int(str(x).zfill(2)[::-1])) for x in prev],
            "soma_par": [mod60(a + b) for i, a in enumerate(prev) for b in prev[i + 1:]],
            "dif_par": [mod60(abs(a - b)) for i, a in enumerate(prev) for b in prev[i + 1:]],
            "produto_par": [mod60(a * b) for i, a in enumerate(prev) for b in prev[i + 1:]],
            "norma_complexa": [mod60(a * a + b * b) for i, a in enumerate(prev) for b in prev[i + 1:]],
        }
        if len(history) >= 2:
            p2 = history[-2][1]
            transforms["complexo_real"] = [mod60(a * c - b * d) for a, b, c, d in zip(prev[:3], prev[3:], p2[:3], p2[3:])]
            transforms["complexo_imag"] = [mod60(a * d + b * c) for a, b, c, d in zip(prev[:3], prev[3:], p2[:3], p2[3:])]
        for key, vals in transforms.items():
            feats.append(mask(vals)); fn.append("fantasma_" + key)
        feats += [static_prime, static_composite, (nums % 2 == 0).astype(np.float32), (nums % 3 == 0).astype(np.float32),
                  (nums % 5 == 0).astype(np.float32)]
        fn += ["primos", "compostos", "pares", "multiplos_3", "multiplos_5"]
        prev_sum = sum(prev)
        for p in [2, 3, 5, 7, 11, 13]:
            feats.append(((nums % p) == (prev_sum % p)).astype(np.float32)); fn.append(f"residuo_soma_mod_{p}")
            feats.append(((nums % p) == ((t + 1) % p)).astype(np.float32)); fn.append(f"periodo_concurso_mod_{p}")
        # Valor fantasma que completa a soma para alvos historicos (mediana e quartis recentes).
        sums = np.array([sum(ds) for _, ds in history[-100:]], dtype=float)
        for label, q in [("q25", .25), ("mediana", .5), ("q75", .75)]:
            target = int(round(float(np.quantile(sums, q))))
            vals = [mod60(target - (sum(prev) - x)) for x in prev]
            feats.append(mask(vals)); fn.append(f"fantasma_completa_soma_{label}")
        # Cruzamento astral/numerico: o mapa do concurso-alvo e calculado antes
        # do sorteio. Cada valor astral vira classes numericas no dominio 1..60.
        target_contest = draws[t][0] if t < len(draws) else draws[-1][0] + 1
        ar = (astro or {}).get(target_contest, {})
        astro_cols = [
            'sol_signo','lua_signo','mer_signo','ven_signo','mar_signo','jup_signo','sat_signo',
            'lua_mansao','tithi','dia_tronco','dia_ramo','mes_tronco','mes_ramo','ano_tronco','ano_ramo',
            'tzolkin_tom','tzolkin_selo','taro_sol','dia_universal','dia_pessoal_mega','ano_pessoal_mega',
            'natal_conj','natal_sext','natal_quad','natal_trig','natal_opos','natal_total'
        ]
        for col in astro_cols:
            try: value = int(round(float(ar[col])))
            except Exception: value = 0
            for p in (5, 7, 11):
                feats.append(((nums % p) == (value % p)).astype(np.float32))
                fn.append(f"astral_{col}_mod_{p}")
        arr = np.stack(feats)
        # Padroniza cada pista no universo 1..60; pista constante vira zero.
        mu = arr.mean(axis=1, keepdims=True); sd = arr.std(axis=1, keepdims=True)
        arr = np.divide(arr - mu, sd, out=np.zeros_like(arr), where=sd > 1e-8)
        if not names:
            names = fn
        rows.append(arr)
        contests.append(draws[t][0] if t < len(draws) else draws[-1][0] + 1)
        targets.append(mask(draws[t][1]) if t < len(draws) else np.zeros(60, np.float32))
    return names, np.stack(rows), np.stack(targets), contests


def evaluate(scores, targets):
    top6 = np.argpartition(scores, -6, axis=2)[:, :, -6:]
    top20 = np.argpartition(scores, -20, axis=2)[:, :, -20:]
    b, t, _ = scores.shape
    truth = np.broadcast_to(targets[None, :, :], (b, t, 60))
    h6 = np.take_along_axis(truth, top6, axis=2).sum(axis=2)
    h20 = np.take_along_axis(truth, top20, axis=2).sum(axis=2)
    return h6, h20


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--ataques", type=int, default=10000)
    ap.add_argument("--astral", type=Path)
    args = ap.parse_args()
    started = time.time()
    draws = load_draws(args.csv)
    last_contest = draws[-1][0]
    # 600 concursos avaliados: 400 treino, 150 validacao, 50 teste final.
    start = len(draws) - 600
    astro = {}
    if args.astral and args.astral.exists():
        with args.astral.open(encoding='utf-8-sig', newline='') as fh:
            for row in csv.DictReader(fh, delimiter=';'):
                astro[int(row['concurso'])] = row
    names, cube, targets, contests = feature_cube(draws, start, astro)
    # cube inclui uma linha extra para o proximo concurso.
    hist_cube, next_cube = cube[:-1], cube[-1]
    hist_targets = targets[:-1]
    rng = np.random.default_rng(20261203)
    weights = np.zeros((args.ataques, len(names)), dtype=np.float32)
    recipes = []
    for i in range(args.ataques):
        k = int(rng.integers(2, 8))
        idx = rng.choice(len(names), size=k, replace=False)
        w = rng.choice(np.array([-2., -1., -.5, .5, 1., 2.], np.float32), size=k)
        weights[i, idx] = w
        recipes.append([(names[int(j)], float(v)) for j, v in zip(idx, w)])
    # Inclui regras simples como controles dentro dos 10 mil.
    for i, name in enumerate(names[:min(len(names), args.ataques)]):
        weights[i, :] = 0; weights[i, i] = 1; recipes[i] = [(name, 1.0)]

    split_train = slice(0, 400); split_val = slice(400, 550); split_test = slice(550, 600)
    metrics = np.zeros((args.ataques, 6), dtype=np.float32)
    chunk = 200
    for lo in range(0, args.ataques, chunk):
        hi = min(args.ataques, lo + chunk)
        scores = np.einsum("bf,tfv->btv", weights[lo:hi], hist_cube, optimize=True)
        h6, h20 = evaluate(scores, hist_targets)
        metrics[lo:hi, 0] = h6[:, split_train].mean(axis=1)
        metrics[lo:hi, 1] = h20[:, split_train].mean(axis=1)
        metrics[lo:hi, 2] = h6[:, split_val].mean(axis=1)
        metrics[lo:hi, 3] = h20[:, split_val].mean(axis=1)
        metrics[lo:hi, 4] = h6[:, split_test].mean(axis=1)
        metrics[lo:hi, 5] = h20[:, split_test].mean(axis=1)
    # Escolha sem teste: exige vencer a linha de base no treino e ordena so pela validacao.
    eligible = np.where((metrics[:, 0] >= .60) & (metrics[:, 1] >= 2.0))[0]
    val_score = (metrics[:, 2] - .60) / math.sqrt(.54 / 150) + .35 * (metrics[:, 3] - 2.0) / math.sqrt((2 * 40 / 60) / 150)
    ranked = eligible[np.argsort(val_score[eligible])[::-1]]
    finalists = ranked[:20]
    # Regra final: media normalizada dos 5 melhores da validacao, antes de ver o teste.
    chosen = finalists[:5]
    final_w = weights[chosen].mean(axis=0)
    final_scores_hist = np.einsum("f,tfv->tv", final_w, hist_cube)
    final_h6, final_h20 = evaluate(final_scores_hist[None, :, :], hist_targets)
    score_next = final_w @ next_cube
    order = np.argsort(score_next)[::-1] + 1
    top6 = sorted(int(x) for x in order[:6])
    top20 = sorted(int(x) for x in order[:20])
    # Probabilidade teorica para qualquer conjunto fixo; nao muda por pontuacao.
    p6 = 1 / math.comb(60, 6)
    p20_all = math.comb(20, 6) / math.comb(60, 6)
    result = {
        "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"),
        "fonte": str(args.csv),
        "mapa_astral": str(args.astral) if args.astral else None,
        "concursos_com_mapa_astral": len(astro),
        "ultimo_concurso": last_contest,
        "proximo_concurso": last_contest + 1,
        "ataques": args.ataques,
        "semente": 20261203,
        "separacao": {"treino": [contests[0], contests[399]], "validacao": [contests[400], contests[549]], "teste_final": [contests[550], contests[599]]},
        "linha_base": {"acertos_medios_top6": .6, "acertos_medios_top20": 2.0, "chance_jogo_6_sena": p6, "chance_top20_conter_as_6": p20_all},
        "finalistas_escolhidos_sem_teste": [int(x) for x in chosen],
        "receitas": {str(int(i)): recipes[int(i)] for i in chosen},
        "desempenho_regra_final": {
            "treino_top6": float(final_h6[0, split_train].mean()), "treino_top20": float(final_h20[0, split_train].mean()),
            "validacao_top6": float(final_h6[0, split_val].mean()), "validacao_top20": float(final_h20[0, split_val].mean()),
            "teste_top6": float(final_h6[0, split_test].mean()), "teste_top20": float(final_h20[0, split_test].mean()),
            "teste_distribuicao_top6": {str(k): int((final_h6[0, split_test] == k).sum()) for k in range(7)},
            "teste_fechou_top20": int((final_h20[0, split_test] == 6).sum()),
        },
        "chute_experimental": {"6_numeros": top6, "grupo_20": top20, "pontuacao_1_a_60": {str(i + 1): round(float(score_next[i]), 6) for i in range(60)}},
        "veredito": "experimental; so ha sinal util se o teste final vencer a linha de base. A chance teorica de qualquer jogo fixo de 6 numeros permanece igual.",
        "segundos": round(time.time() - started, 2),
    }
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"saida": str(args.saida), "ultimo": last_contest, "proximo": last_contest + 1,
                      "teste_top6": result["desempenho_regra_final"]["teste_top6"],
                      "teste_top20": result["desempenho_regra_final"]["teste_top20"],
                      "chute": top6, "grupo20": top20, "segundos": result["segundos"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
