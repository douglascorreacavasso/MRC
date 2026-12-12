# -*- coding: utf-8 -*-
"""Prepara a pasta da Mega para o MCR v5 (Claude, 20/11/2026).
Lê SÓ a fonte limpa (dados_sena/saida_tratada.xlsx, abas MegasenaEpreCal e Analise_Por_Concurso) — a fonte
"_COMPLETO" vaza a dezena do próprio sorteio e fica de fora. Nada é gravado na pasta da Mega (D:).

Grava em MEGA_REAL/entradas/:
  real/        sorteios.csv (concurso; d1..d6) + calculos.csv (contas de cada sorteio + prêmio, ganhadores, lua, data)
  sim_01..NN/  a MESMA estrutura, mas com sorteios sorteados ao acaso pelo computador (loteria justa simulada).
               As contas do sorteio são refeitas do mesmo jeito; prêmio, ganhadores e lua ficam os reais.
O MCR roda igual em todas. Se a real achar bem mais que as simuladas, há algo além do acaso.
Uso: python preparar_mega.py <saida_tratada.xlsx> <pasta_entradas> [n_sim=20]"""
import os, sys, csv, math, datetime
import numpy as np
import openpyxl

PRIMOS = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59}
FIBO = {1, 2, 3, 5, 8, 13, 21, 34, 55}
MOLDURA = {d for d in range(1, 61) if d <= 10 or d >= 51 or d % 10 in (0, 1)}

def num(v):
    if v is None: return math.nan
    if isinstance(v, bool): return float(v)
    if isinstance(v, (int, float)): return float(v)
    s = str(v).strip().replace('R$', '').strip()
    if s in ('Sim', 'sim', 'True'): return 1.0
    if s in ('Não', 'não', 'Nao', 'False'): return 0.0
    try: return float(s.replace('.', '').replace(',', '.')) if ',' in s else float(s)
    except ValueError: return math.nan

def ler(caminho):
    wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    ws = wb['MegasenaEpreCal']; it = ws.iter_rows(values_only=True); cab = list(next(it))
    ic = {c: i for i, c in enumerate(cab)}
    linhas = []
    for r in it:
        if r[ic['Concurso']] is None: continue
        dz = sorted(int(x) for x in str(r[ic['Números Sorteados']]).replace(' ', '').split(',') if x)
        if len(dz) != 6: continue
        linhas.append(dict(concurso=int(r[ic['Concurso']]), data=str(r[ic['Data Sorteio']]), dez=dz,
                           g6=num(r[ic['Ganhadores 6 acertos']]), p6=num(r[ic['Premio 6 acertos (R$)']]),
                           g5=num(r[ic['Ganhadores 5 acertos']]), p5=num(r[ic['Premio 5 acertos (R$)']]),
                           g4=num(r[ic['Ganhadores 4 acertos']]), p4=num(r[ic['Premio 4 acertos (R$)']]),
                           acumulou=num(r[ic['Acumulou?']])))
    lua = {}
    ws = wb['Analise_Por_Concurso']; it = ws.iter_rows(values_only=True); cab = list(next(it)); ic = {c: i for i, c in enumerate(cab)}
    for r in it:
        if r[ic['Concurso']] is None: continue
        lua[int(r[ic['Concurso']])] = dict(lua_iluminacao=num(r[ic['Iluminação (%)']]), lua_idade=num(r[ic['Idade da Lua (dias)']]),
                                           lua_dist_terra=num(r[ic['Dist. Terra-Lua (km)']]))
    wb.close()
    linhas.sort(key=lambda x: x['concurso'])
    return linhas, lua

def contas(S):
    """Contas feitas só com as dezenas (iguais para real e simulado)."""
    n = len(S); out = {k: np.zeros(n) for k in ('pares', 'primos', 'repetidas_do_anterior', 'soma', 'desvio', 'mult3', 'fibonacci',
                                                  'moldura', 'amplitude', 'maior_salto', 'menor_salto', 'consecutivos', 'soma_digitos',
                                                  'terminacoes_repetidas', 'primeira_dezena', 'ultima_dezena', 'baixas_1a30')}
    for t in range(n):
        s = np.sort(S[t]); d = np.diff(s); st = set(s.tolist())
        out['pares'][t] = (s % 2 == 0).sum(); out['primos'][t] = len(st & PRIMOS)
        out['repetidas_do_anterior'][t] = len(st & set(S[t - 1].tolist())) if t else 0
        out['soma'][t] = s.sum(); out['desvio'][t] = s.std(); out['mult3'][t] = (s % 3 == 0).sum()
        out['fibonacci'][t] = len(st & FIBO); out['moldura'][t] = len(st & MOLDURA); out['amplitude'][t] = s[-1] - s[0]
        out['maior_salto'][t] = d.max(); out['menor_salto'][t] = d.min(); out['consecutivos'][t] = (d == 1).sum()
        out['soma_digitos'][t] = sum(int(c) for x in s for c in str(x)); out['terminacoes_repetidas'][t] = 6 - len(set((s % 10).tolist()))
        out['primeira_dezena'][t] = s[0]; out['ultima_dezena'][t] = s[-1]; out['baixas_1a30'][t] = (s <= 30).sum()
    return out

def gravar(pasta, linhas, lua, S):
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, 'sorteios.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter=';'); w.writerow(['concurso', 'd1', 'd2', 'd3', 'd4', 'd5', 'd6'])
        for l, s in zip(linhas, S): w.writerow([l['concurso']] + sorted(int(x) for x in s))
    C = contas(S); ext = ['g6', 'p6', 'g5', 'p5', 'g4', 'p4', 'acumulou']; lk = ['lua_iluminacao', 'lua_idade', 'lua_dist_terra']
    with open(os.path.join(pasta, 'calculos.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['concurso'] + list(C) + ['ganhadores_6', 'premio_6', 'ganhadores_5', 'premio_5', 'ganhadores_4', 'premio_4', 'acumulou'] + lk + ['dia_semana', 'mes'])
        for t, l in enumerate(linhas):
            try: dt = datetime.datetime.strptime(l['data'][:10], '%d/%m/%Y'); ds, ms = dt.weekday(), dt.month
            except ValueError: ds = ms = ''
            lu = lua.get(l['concurso'], {})
            w.writerow([l['concurso']] + [f'{C[k][t]:.4f}'.rstrip('0').rstrip('.') for k in C] + [('' if math.isnan(l[k]) else l[k]) for k in ext]
                       + [('' if (k not in lu or math.isnan(lu[k])) else lu[k]) for k in lk] + [ds, ms])

def main():
    fonte, saida = sys.argv[1], sys.argv[2]; nsim = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    linhas, lua = ler(fonte)
    conc = [l['concurso'] for l in linhas]
    assert conc == list(range(conc[0], conc[0] + len(conc))), 'faltam concursos no meio'
    S = np.array([l['dez'] for l in linhas])
    gravar(os.path.join(saida, 'real'), linhas, lua, S)
    for k in range(1, nsim + 1):
        rng = np.random.default_rng(1000 + k)
        Ss = np.array([np.sort(rng.choice(np.arange(1, 61), 6, replace=False)) for _ in range(len(S))])
        gravar(os.path.join(saida, f'sim_{k:02d}'), linhas, lua, Ss)
    print(f'concursos {conc[0]}..{conc[-1]} ({len(conc)}); datas {linhas[0]["data"]} .. {linhas[-1]["data"]}; lua em {sum(c in lua for c in conc)}; simulações {nsim}')

if __name__ == '__main__':
    main()
