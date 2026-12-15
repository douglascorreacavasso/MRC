# -*- coding: utf-8 -*-
"""MCR v6 · calibração da bateria do acaso (Claude Fable, 22/11/2026). Infraestrutura do Claude, fora do Nerael.
Roda as 14 provas em N loterias JUSTAS do tamanho da Mega real. Prova boa dá p < 0,05 em cerca de 5% delas.
Prova que acusa muito mais do que isso está quebrada (alarme falso) e não pode entrar no veredito.
Uso: python calibrar_bateria.py [--n 100] [--saida arquivo.json]"""
import argparse
import json
import os
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mcr6_crivo as CR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=100)
    ap.add_argument('--concursos', type=int, default=3033)
    ap.add_argument('--saida', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calibracao_bateria.json'))
    a = ap.parse_args()
    try:
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
    except Exception:
        pass
    rng = np.random.default_rng(20261122)
    ps, difere = {}, 0
    t0 = time.time()
    for i in range(a.n):
        S = np.array([np.sort(rng.choice(60, 6, replace=False) + 1) for _ in range(a.concursos)])
        r = CR.bateria_acaso(S, rng=rng)
        difere += r['veredito'].startswith('DIFERE')
        for k, v in r['p'].items():
            ps.setdefault(k, []).append(float(v))
        if (i + 1) % 10 == 0:
            print(i + 1, 'loterias justas;', round(time.time() - t0), 's', flush=True)
    out = dict(loterias_justas=a.n, concursos_cada=a.concursos, veredito_difere_em=difere, taxa_de_alarme_falso_do_veredito=round(difere / a.n, 3),
               por_prova={k: dict(fracao_com_p_abaixo_de_0_05=round(float(np.mean(np.array(v) < 0.05)), 3), fracao_com_p_abaixo_de_0_01=round(float(np.mean(np.array(v) < 0.01)), 3),
                                  p_mediano=round(float(np.median(v)), 3), situacao='ok' if np.mean(np.array(v) < 0.05) <= 0.12 else 'QUEBRADA (alarme falso)') for k, v in ps.items()})
    json.dump(out, open(a.saida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
