# -*- coding: utf-8 -*-
"""Conferência independente (por posição/ranking, que não se engana com picos) dos achados que o MCR v5 só viu na Mega real,
e o teste direto de previsão: alguma conta do sorteio t ajuda a adivinhar o sorteio t+1? (Claude, 20/11/2026)
Uso: python verificar_achados.py <MEGA_REAL>"""
import os, sys, csv, json
import numpy as np
base = sys.argv[1]; ent = os.path.join(base, 'entradas')

def ler(p):
    with open(p, encoding='utf-8') as f:
        r = list(csv.reader(f, delimiter=';'))
    cab = r[0]; d = {c: np.array([float(x) if x != '' else np.nan for x in col]) for c, col in zip(cab, zip(*r[1:]))}
    return d

def rank(v):
    _, inv, c = np.unique(v, return_inverse=True, return_counts=True); return (np.cumsum(c) - (c + 1) / 2)[inv]

def spear(a, b):
    ok = np.isfinite(a) & np.isfinite(b); a, b = rank(a[ok]), rank(b[ok]); return float(np.corrcoef(a, b)[0, 1])

real = ler(os.path.join(ent, 'real', 'calculos.csv'))
sims = [ler(os.path.join(ent, d, 'calculos.csv')) for d in sorted(os.listdir(ent)) if d.startswith('sim_')]
out = {}
L = ['# Conferência independente (ranking, robusta a picos)', '']
L.append('## 1. Sorteio x prêmio no mesmo concurso (achado que só a Mega real teve)')
for a, b in (('baixas_1a30', 'ganhadores_4'), ('baixas_1a30', 'premio_4'), ('baixas_1a30', 'ganhadores_5'), ('soma', 'ganhadores_4'), ('soma', 'premio_4'), ('consecutivos', 'ganhadores_4')):
    r = spear(real[a], real[b]); rs = [spear(s[a], s[b]) for s in sims]
    rng = np.random.default_rng(1); nulo = [spear(rng.permutation(real[a]), real[b]) for _ in range(999)]
    p = (1 + sum(abs(x) >= abs(r) for x in nulo)) / 1000
    out[f'{a}~{b}'] = dict(real=r, simuladas_max=max(abs(x) for x in rs), p=p)
    L.append(f'- {a} e {b}: força {r:+.3f} na Mega real; nas 20 simuladas no máximo {max(abs(x) for x in rs):.3f}; chance de acaso (999 embaralhamentos) {p:.3f}')
# 2. previsão: as contas do concurso t dizem algo sobre as contas do t+1?
L += ['', '## 2. Previsão: conta do concurso t contra conta do concurso t+1 (o que interessaria para apostar)']
cols = ['pares', 'primos', 'soma', 'desvio', 'amplitude', 'consecutivos', 'baixas_1a30', 'primeira_dezena', 'ultima_dezena', 'moldura', 'mult3']
rr = []
for a in cols:
    for b in cols:
        rr.append((spear(real[a][:-1], real[b][1:]), a, b))
n = len(real['soma']) - 1; lim = 3.0 / np.sqrt(n)
fortes = [x for x in rr if abs(x[0]) > lim]
rs_max = []
for s in sims:
    rs_max.append(max(abs(spear(s[a][:-1], s[b][1:])) for a in cols for b in cols))
L.append(f'- {len(rr)} pares testados; a maior força na Mega real foi {max(abs(x[0]) for x in rr):.3f}; nas simuladas a maior ficou entre {min(rs_max):.3f} e {max(rs_max):.3f}.')
L.append(f'- acima de 3 desvios do acaso ({lim:.3f}): {len(fortes)} na real' + (': ' + '; '.join(f'{a}->{b} {r:+.3f}' for r, a, b in fortes) if fortes else '') + '.')
out['previsao'] = dict(maior_real=max(abs(x[0]) for x in rr), simuladas=[min(rs_max), max(rs_max)], acima_3dp=len(fortes))
json.dump(out, open(os.path.join(base, 'VERIFICACAO.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(base, 'VERIFICACAO.md'), 'w', encoding='utf-8').write('\n'.join(L))
print('\n'.join(L))
