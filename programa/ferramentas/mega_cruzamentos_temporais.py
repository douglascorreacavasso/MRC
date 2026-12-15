"""Compara frequência, coocorrência e sua combinação em ordem cronológica."""
import csv
import json
from math import comb
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PESQUISAS = ROOT / "pesquisas" if (ROOT / "pesquisas").is_dir() else ROOT


def main():
    with (PESQUISAS / "MEGA_REAL/entradas/real/sorteios.csv").open(encoding="utf-8-sig") as file:
        rows = sorted(csv.DictReader(file, delimiter=";"), key=lambda r: int(r["concurso"]))
    contests = np.array([int(row["concurso"]) for row in rows])
    draws = np.array([[int(row[f"d{i}"]) - 1 for i in range(1, 7)] for row in rows])
    masks = np.eye(60, dtype=np.int32)[draws].sum(axis=1)
    assert np.all(np.diff(contests) == 1)
    assert np.all(masks <= 1)
    measurements = {}
    for window in (60, 120, 240):
        for i in range(240, len(rows)):
            past = masks[i - window:i]
            frequency = past.mean(axis=0)
            previous = draws[i - 1]
            # Exclude the previous draw itself when learning its transition.
            triggers = past[:-1, previous]
            targets = past[1:]
            transitions = (triggers.T @ targets + 15 * frequency) / (triggers.sum(axis=0)[:, None] + 15)
            conditional = transitions.mean(axis=0)
            for label, score in {
                "frequencia": frequency,
                "transicao": conditional,
                "hibrido": (frequency + conditional) / 2,
            }.items():
                tie = (np.arange(60) - contests[i]) % 60
                order = np.lexsort((tie, -score))
                block = "ate_2484" if contests[i] <= 2484 else "2485_em_diante"
                for size in (6, 20, 36, 40):
                    key = f"{window}/{label}/{size}/{block}"
                    row = measurements.setdefault(key, {"n": 0, "acertos": 0, "5_ou_mais": 0, "6_de_6": 0})
                    hit = int(masks[i, order[:size]].sum())
                    row["n"] += 1
                    row["acertos"] += hit
                    row["5_ou_mais"] += hit >= 5
                    row["6_de_6"] += hit == 6
    for key, row in measurements.items():
        size = int(key.split("/")[2])
        row["esperados_6_de_6"] = row["n"] * comb(size, 6) / comb(60, 6)
    print(json.dumps({"ultimo_concurso": int(contests[-1]), "resultados": measurements}, indent=2))


if __name__ == "__main__":
    main()
