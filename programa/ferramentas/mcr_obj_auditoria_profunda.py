#!/usr/bin/env python3
"""Audita a fusão OBJ sem alterar a previsão congelada do concurso 3096."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

MCR = Path(r"E:\PROJETOS\MCR - padro de dados massivos")
ROOT = MCR / "SIGNO_SORTE_HOLDOUT10_06DEZ"
OUT = ROOT / "FUSAO_PROSPECTIVA_REGIMES" / "AUDITORIA_PROFUNDA_OBJ"
WORK = Path(__file__).parent
FROZEN = ROOT / "FUSAO_PROSPECTIVA_REGIMES" / "PREVISAO_3096_CONGELADA.json"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def expected_close(size):
    return math.comb(size, 6) / math.comb(60, 6) if size >= 6 else 0.0


def poisson_binomial_tail(probabilities, observed):
    distribution = [1.0] + [0.0] * len(probabilities)
    used = 0
    for probability in probabilities:
        used += 1
        for count in range(used, 0, -1):
            distribution[count] = distribution[count] * (1 - probability) + distribution[count - 1] * probability
        distribution[0] *= 1 - probability
    return float(sum(distribution[observed:]))


def summary(rows, key_hits, key_size):
    hits = [r[key_hits] for r in rows]
    sizes = [r[key_size] for r in rows]
    expected_hits = [6 * k / 60 for k in sizes]
    expected_closes = [expected_close(k) for k in sizes]
    closes = sum(h == 6 for h in hits)
    expected_total = sum(expected_hits)
    variance_total = sum(6 * (k / 60) * (1 - k / 60) * (54 / 59) for k in sizes)
    return {
        "n": len(rows),
        "media_acertos": float(np.mean(hits)),
        "media_tamanho": float(np.mean(sizes)),
        "acertos_esperados_so_pelo_tamanho": float(np.mean(expected_hits)),
        "lift_acertos": float(np.mean(hits) - np.mean(expected_hits)),
        "z_acertos_contra_grupo_aleatorio_mesmo_tamanho": float((sum(hits) - expected_total) / math.sqrt(variance_total)) if variance_total else 0.0,
        "fechamentos_6": closes,
        "fechamentos_esperados_so_pelo_tamanho": float(sum(expected_closes)),
        "p_cauda_fechamentos_mesmo_tamanho": poisson_binomial_tail(expected_closes, closes),
        "cinco_ou_mais": sum(h >= 5 for h in hits),
    }


def main():
    frozen_hash_before = hashlib.sha256(FROZEN.read_bytes()).hexdigest().upper()
    C = load_module("continuo_obj", WORK / "mcr_mega_10mil_ataques_03dez.py")
    A = load_module("astral_obj", WORK / "mcr_signos_sorte_holdout10.py")

    rc = json.loads((MCR / "RODADA_CONTINUA_03DEZ" / "RESULTADO_ATUAL.json").read_text(encoding="utf-8"))
    draws_c = C.load_draws(Path(rc["fonte"]))
    astro_c = {}
    with Path(rc["mapa_astral"]).open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle, delimiter=";"):
            astro_c[int(row["concurso"])] = row
    names, cube, _, contests = C.feature_cube(draws_c, len(draws_c) - 600, astro_c)
    rng = np.random.default_rng(rc["semente"])
    weights = np.zeros((rc["ataques"], len(names)), np.float32)
    choices = np.array([-2.0, -1.0, -0.5, 0.5, 1.0, 2.0], np.float32)
    for i in range(rc["ataques"]):
        k = int(rng.integers(2, 8))
        idx = rng.choice(len(names), size=k, replace=False)
        weights[i, idx] = rng.choice(choices, size=k)
    for i in range(min(len(names), rc["ataques"])):
        weights[i, :] = 0
        weights[i, i] = 1
    final_weight = weights[np.array(rc["finalistas_escolhidos_sem_teste"][:5])].mean(0)
    score_c = np.einsum("f,tfv->tv", final_weight, cube)
    set_c = {int(c): set((np.argsort(score_c[i])[::-1][:20] + 1).tolist()) for i, c in enumerate(contests)}

    concursos, draws_a, astro_a, calc = A.carregar()
    natal = A.natal_mega()
    winners, sun = [], []
    for contest in concursos:
        _, _, winner, _, sun_score = A.placar_signos(astro_a[contest], natal)
        winners.append(winner)
        sun.append(sun_score)
    winners, sun = np.array(winners), np.array(sun)
    accumulated = {c: int(float(calc[c].get("acumulou", 0) or 0)) for c in concursos if c in calc}
    features = np.stack([A.features_numeros(i, concursos, draws_a, winners, sun, accumulated) for i in range(len(concursos))])
    astral_result = json.loads((ROOT / "RESULTADO.json").read_text(encoding="utf-8"))
    astral_weight = np.array(astral_result["modelos_holdout10"]["astral_signo"]["pesos"])
    set_a = {c: set((np.argsort(features[i][:, [4, 5, 6, 7]] @ astral_weight)[::-1][:20] + 1).tolist()) for i, c in enumerate(concursos)}

    common = sorted(set(set_a) & set(set_c))
    rows = []
    for contest in common:
        real, a, c = set(draws_a[contest]), set_a[contest], set_c[contest]
        union, inter = a | c, a & c
        rows.append({
            "concurso": contest,
            "a": len(a & real), "c": len(c & real),
            "uniao": len(union & real), "tam_uniao": len(union),
            "inter": len(inter & real), "tam_inter": len(inter),
            "so_a": len((a - c) & real), "tam_so_a": len(a - c),
            "so_c": len((c - a) & real), "tam_so_c": len(c - a),
            "fora": len(real - union),
        })

    blocks = []
    for start in range(0, len(rows), 100):
        part = rows[start:start + 100]
        blocks.append({
            "de": part[0]["concurso"], "ate": part[-1]["concurso"],
            "uniao": summary(part, "uniao", "tam_uniao"),
            "intersecao": summary(part, "inter", "tam_inter"),
        })
    holdout = [r for r in rows if 3085 <= r["concurso"] <= 3094]
    prior = [r for r in rows if r["concurso"] < 3085]
    out = {
        "classificacao": {
            "historico_anterior": "auditoria retrospectiva; os motores já haviam sido escolhidos",
            "holdout_3085_3094": "teste separado já existente",
            "concurso_3096": "prova prospectiva congelada e não aberta",
        },
        "faixa_comum": [common[0], common[-1]],
        "n_concursos": len(rows),
        "historico_anterior": {
            "astral20": summary([{**r, "tam_a": 20} for r in prior], "a", "tam_a"),
            "continuo20": summary([{**r, "tam_c": 20} for r in prior], "c", "tam_c"),
            "uniao": summary(prior, "uniao", "tam_uniao"),
            "intersecao": summary(prior, "inter", "tam_inter"),
            "exclusivo_astral": summary(prior, "so_a", "tam_so_a"),
            "exclusivo_continuo": summary(prior, "so_c", "tam_so_c"),
            "media_fora_da_uniao": float(np.mean([r["fora"] for r in prior])),
        },
        "holdout_3085_3094": {
            "uniao": summary(holdout, "uniao", "tam_uniao"),
            "intersecao": summary(holdout, "inter", "tam_inter"),
            "exclusivo_astral": summary(holdout, "so_a", "tam_so_a"),
            "exclusivo_continuo": summary(holdout, "so_c", "tam_so_c"),
            "casos": holdout,
        },
        "estabilidade_blocos_100": blocks,
        "diagnostico": {
            "pergunta_1": "A interseção concentra acertos por dezena selecionada?",
            "pergunta_2": "Cada motor traz dezenas verdadeiras exclusivas ou só aumenta tamanho?",
            "pergunta_3": "O número de fechamentos supera o esperado para grupos do mesmo tamanho?",
            "regra_promocao": "nenhuma regra nova antes de três concursos futuros; 3096 permanece imutável",
        },
        "hash_congelado_antes": frozen_hash_before,
        "hash_congelado_depois": hashlib.sha256(FROZEN.read_bytes()).hexdigest().upper(),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "RESULTADO.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"n": len(rows), "anterior": out["historico_anterior"], "holdout": out["holdout_3085_3094"], "hash": out["hash_congelado_depois"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
