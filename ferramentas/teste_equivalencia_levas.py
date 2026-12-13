"""Confere que a leva nova produz exatamente o mesmo resultado do código antigo."""
import json
import sys
from itertools import product
from pathlib import Path

import numpy as np

FERRAMENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(FERRAMENTAS.parent))
sys.path.insert(0, str(FERRAMENTAS))

import mrc_duas_levas as novo  # noqa: E402
from MCR_V4.perfis_recorrentes import auditar_recorrencia  # noqa: E402


def referencia_antiga(draws, ages, atrasadas, perfis, ausencia, curta, longa, shrink, peso, third, sizes):
    """Trecho copiado do run_second original, um resultado por tamanho."""
    condition = ages >= ausencia
    count = novo.cumulative(condition, curta)
    hit = novo.cumulative(condition & draws, curta)
    baseline = novo.cumulative(draws, longa) / longa
    conditional = (hit + shrink * baseline) / (count + shrink)
    blend = peso / 11
    if third:
        family, strength = divmod(peso - 11, 10)
        memberships = np.clip((atrasadas - 14) / 12, 0, 1)
        factors = (memberships, 1 - memberships, 4 * memberships * (1 - memberships),
                   memberships ** 2, (1 - memberships) ** 2)
        blend = ((strength + 1) / 11 * factors[family])[:, None]
    score = baseline + blend * condition * (conditional - baseline)
    order = np.argsort(-score[300:], axis=1, kind="stable")[:, :max(sizes)]
    index_base = np.argsort(-baseline[300:], axis=1, kind="stable")[:, :max(sizes)]
    hits_all = np.take_along_axis(draws[300:], order, axis=1).cumsum(axis=1)
    control_all = np.take_along_axis(draws[300:], index_base, axis=1).cumsum(axis=1)
    saida = {}
    for size in sizes:
        hits = hits_all[:, size - 1]
        controls = control_all[:, size - 1]
        saida[size] = {"n": len(hits), "acertos": int(hits.sum()),
                       "fechamentos": int((hits == 6).sum()),
                       "perfis": auditar_recorrencia(perfis, hits == 6, controls == 6)}
    return saida


def main():
    _, draws, ages = novo.preparar_draws()
    atrasadas = (ages >= 10).sum(axis=1)
    perfis = [(int(n >= 17), int(n >= 23)) for n in atrasadas[300:]]
    segmentos = novo.preparar_perfis(perfis)
    tamanhos = novo.AXES[-1]
    bases = {}
    conferidos = 0
    for third, chaves in ((False, ((2, 24, 120, 5, 1), (7, 60, 300, 23, 9), (11, 48, 200, 40, 10))),
                          (True, ((2, 24, 120, 5, 11), (9, 44, 260, 30, 60), (4, 32, 160, 12, 26)))):
        for chave in chaves:
            esperado = referencia_antiga(draws, ages, atrasadas, perfis, *chave, third, tamanhos)
            score, base = novo.pontuar(draws, ages, atrasadas, *chave, third, bases)
            ordem = np.argsort(-score[300:], axis=1, kind="stable")[:, :tamanhos[-1]]
            ordem_base = np.argsort(-base[300:], axis=1, kind="stable")[:, :tamanhos[-1]]
            for size in tamanhos:
                acertos = np.take_along_axis(draws[300:], ordem[:, :size], axis=1).sum(axis=1)
                controle = np.take_along_axis(draws[300:], ordem_base[:, :size], axis=1).sum(axis=1)
                fechamentos = acertos == 6
                obtido = {"n": int(len(acertos)), "acertos": int(acertos.sum()),
                          "fechamentos": int(fechamentos.sum()),
                          "perfis": novo.auditar_rapido(segmentos, fechamentos, controle == 6)}
                assert json.loads(json.dumps(obtido)) == json.loads(json.dumps(esperado[size])), (
                    f"divergência em {chave} third={third} tamanho={size}")
                conferidos += 1
    print(f"ok: {conferidos} resultados idênticos ao código antigo")


if __name__ == "__main__":
    main()
