# -*- coding: utf-8 -*-
"""MCR · família CÉU CIRCULAR (Claude Fable, 22/11/2026, pedido do doug: cruzar os sorteios com os dados astrais de cada jogo).
Infraestrutura do Claude, fora do Nerael. Leitura simbólica do céu; aqui só se mede se existe relação estatística.

Por que uma família nova: longitude é ÂNGULO. Correlação comum (linha reta) entre "longitude da Lua" e uma dezena não
enxerga relação circular (359° e 1° são vizinhos) nem ASPECTOS (ângulo entre dois corpos). Esta família testa:
  1. cada corpo: harmônicos k = 1, 2, 3, 4, 6, 12 do ângulo (k=12 repete a cada signo de 30°);
  2. cada PAR de corpos: harmônicos k = 1, 2, 3, 4, 6 do ângulo entre eles (conjunção, oposição, trígono, quadratura, sextil);
  3. alvos: as 60 dezenas, formas do sorteio (soma, amplitude, pares, primos, baixas, consecutivos, repetidas) e alvos
     extras (por exemplo "o grupinho fechou neste concurso").
Régua: R² da regressão em (cos kθ, sen kθ). O MAIOR R² entre todos os pares é comparado com o maior R² depois de
embaralhar a ordem dos sorteios (o céu fica no lugar); assim "testei 30 mil pares" já está descontado.
Prova fora da amostra: escolhe os 20 melhores na 1ª metade, congela os coeficientes e mede na 2ª metade.
Aviso embutido: corpo LENTO (Saturno, Urano, Netuno, Plutão, nodo) anda pouco em 30 anos; relação com ele é relógio
(tendência no tempo), não céu. Sai marcado como 'lento'."""
import csv
import math

import numpy as np

CORPOS = ('sol', 'lua', 'mer', 'ven', 'mar', 'jup', 'sat', 'ura', 'net', 'plu', 'nod', 'asc', 'mc')
LENTOS = {'sat', 'ura', 'net', 'plu', 'nod'}
K_CORPO = (1, 2, 3, 4, 6, 12)
K_PAR = (1, 2, 3, 4, 6)
PRIMOS = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59}


def ler_ceu(caminho):
    """Devolve {concurso: {coluna: valor}} só com o que esta família usa, mais o calendário (dia da semana, mês, Lua)."""
    ceu, cal = {}, {}
    with open(caminho, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f, delimiter=';'):
            try:
                c = int(r['concurso'])
            except (ValueError, KeyError):
                continue
            linha = {}
            for b in CORPOS:
                try:
                    linha[b] = float(r[b + '_lon'])
                except (ValueError, KeyError):
                    pass
            try:
                linha['fase_lua'] = float(r['lua_fase_angulo'])
            except (ValueError, KeyError):
                pass
            ceu[c] = linha
            mes = int(r['data'][5:7]) if r.get('data') else None
            cal[c] = dict(dia_semana=r.get('dia_semana'), mes=mes,
                          lua_oitavo=int(linha['fase_lua'] // 45) % 8 if 'fase_lua' in linha else None,
                          estacao=None if mes is None else ('verao' if mes in (12, 1, 2) else 'outono' if mes in (3, 4, 5) else 'inverno' if mes in (6, 7, 8) else 'primavera'))
    return ceu, cal


def montar_fatores(ceu, conc):
    """Matriz de fatores: para cada ângulo e harmônico, duas colunas (cos, sen). Devolve nomes dos pares e a matriz n × 2P."""
    nomes, cols = [], []
    rad = math.pi / 180.0
    ang = {b: np.array([ceu[c].get(b, np.nan) for c in conc]) * rad for b in CORPOS + ('fase_lua',)}
    for b in CORPOS + ('fase_lua',):
        if np.isnan(ang[b]).any():
            continue
        for k in K_CORPO:
            nomes.append(dict(nome=f'{b} k={k}', tipo='corpo', lento=b in LENTOS))
            cols += [np.cos(k * ang[b]), np.sin(k * ang[b])]
    for i, a in enumerate(CORPOS):
        for b in CORPOS[i + 1:]:
            if np.isnan(ang[a]).any() or np.isnan(ang[b]).any():
                continue
            if a in ('asc', 'mc') and b in ('asc', 'mc'):
                continue
            for k in K_PAR:
                nomes.append(dict(nome=f'{a}-{b} k={k}', tipo='par', lento=(a in LENTOS and b in LENTOS)))
                cols += [np.cos(k * (ang[a] - ang[b])), np.sin(k * (ang[a] - ang[b]))]
    return nomes, np.array(cols).T


def montar_alvos(sorteios, conc, extras=None):
    nomes, cols = [], []
    S = [sorted(sorteios[c]) for c in conc]
    for d in range(1, 61):
        nomes.append(f'dezena {d:02d}')
        cols.append([1.0 if d in s else 0.0 for s in S])
    formas = {
        'soma': [sum(s) for s in S], 'amplitude': [s[-1] - s[0] for s in S], 'pares': [sum(1 for x in s if x % 2 == 0) for s in S],
        'primos': [sum(1 for x in s if x in PRIMOS) for s in S], 'baixas_1a30': [sum(1 for x in s if x <= 30) for s in S],
        'consecutivos': [sum(1 for a, b in zip(s, s[1:]) if b - a == 1) for s in S],
        'repetidas_do_anterior': [0] + [len(set(S[i]) & set(S[i - 1])) for i in range(1, len(S))],
        'menor': [s[0] for s in S], 'maior': [s[-1] for s in S],
    }
    for k, v in formas.items():
        nomes.append('forma ' + k)
        cols.append([float(x) for x in v])
    for k, v in (extras or {}).items():
        if sum(1 for c in conc if c in v) >= 0.9 * len(conc):
            nomes.append('extra ' + k)
            cols.append([float(v.get(c, 0.0)) for c in conc])
    return nomes, np.array(cols).T


def _padroniza(A):
    A = A - A.mean(0)
    s = A.std(0)
    s[s == 0] = 1.0
    return A / s


def r2_pares(F, Y):
    """R² de cada alvo em cada par (cos, sen): matriz P × A."""
    n = F.shape[0]
    Fz, Yz = _padroniza(F), _padroniza(Y)
    R = Fz.T @ Yz / n                                   # 2P × A
    rc, rs = R[0::2], R[1::2]
    rcs = np.sum(Fz[:, 0::2] * Fz[:, 1::2], axis=0) / n  # correlação cos×sen de cada par
    den = np.maximum(1 - rcs ** 2, 1e-6)[:, None]
    return (rc ** 2 + rs ** 2 - 2 * rc * rs * rcs[:, None]) / den


def estudar(ceu, sorteios, extras=None, perms=300, semente=2211, topo=20, sims_split=40):
    conc = sorted(c for c in sorteios if c in ceu and len(ceu[c]) >= len(CORPOS))
    n = len(conc)
    rng = np.random.default_rng(semente)
    fn, F = montar_fatores(ceu, conc)
    an, Y = montar_alvos(sorteios, conc, extras)
    R2 = r2_pares(F, Y)
    lento = np.array([f['lento'] for f in fn])
    classes = {'dezenas': np.array([a.startswith('dezena') for a in an]), 'formas': np.array([a.startswith('forma') for a in an]),
               'extras': np.array([a.startswith('extra') for a in an])}

    def maximos(r2):
        out = {}
        for cl, m in classes.items():
            if m.any():
                out[cl + ' / tudo'] = float(r2[:, m].max())
                out[cl + ' / sem lentos'] = float(r2[~lento][:, m].max())
        return out
    real_max = maximos(R2)
    nulos = {k: [] for k in real_max}
    for _ in range(perms):
        r2p = r2_pares(F, Y[rng.permutation(n)])
        for k, v in maximos(r2p).items():
            nulos[k].append(v)
    globais = {k: dict(maior_r2=round(v, 5), embaralhado_media=round(float(np.mean(nulos[k])), 5), embaralhado_max=round(float(np.max(nulos[k])), 5),
                       p_acaso=round((sum(1 for x in nulos[k] if x >= v) + 1) / (perms + 1), 4)) for k, v in real_max.items()}
    ordem = np.dstack(np.unravel_index(np.argsort(-R2, axis=None)[:15], R2.shape))[0]
    melhores = [dict(fator=fn[i]['nome'], lento=bool(fn[i]['lento']), alvo=an[j], r2=round(float(R2[i, j]), 5), r=round(math.sqrt(max(0.0, float(R2[i, j]))), 4)) for i, j in ordem]

    # prova fora da amostra: escolhe na 1ª metade, congela os coeficientes, mede na 2ª
    def prova(Yx):
        h = n // 2
        r2a = r2_pares(F[:h], Yx[:h])
        esc = np.dstack(np.unravel_index(np.argsort(-r2a, axis=None)[:topo], r2a.shape))[0]
        res = []
        for i, j in esc:
            X1 = np.column_stack([np.ones(h), F[:h, 2 * i], F[:h, 2 * i + 1]])
            beta, *_ = np.linalg.lstsq(X1, Yx[:h, j], rcond=None)
            X2 = np.column_stack([np.ones(n - h), F[h:, 2 * i], F[h:, 2 * i + 1]])
            pred = X2 @ beta
            y2 = Yx[h:, j]
            r = float(np.corrcoef(pred, y2)[0, 1]) if pred.std() > 0 and y2.std() > 0 else 0.0
            res.append((int(i), int(j), float(r2a[i, j]), r, r * math.sqrt(n - h)))
        return res
    pr = prova(Y)
    lim = 3.02                                         # z unilateral para 0,05/20
    fora = [dict(fator=fn[i]['nome'], lento=bool(fn[i]['lento']), alvo=an[j], r2_na_1a_metade=round(a, 5), r_na_2a_metade=round(r, 4), z_na_2a_metade=round(zz, 2),
                 passou=bool(zz >= lim)) for i, j, a, r, zz in pr]
    sim_pass, sim_zmax = 0, []
    for _ in range(sims_split):
        ps = prova(Y[rng.permutation(n)])
        zs = [x[4] for x in ps]
        sim_zmax.append(max(zs))
        sim_pass += any(z >= lim for z in zs)
    # controle positivo: dezena cuja chance depende da fase da Lua (k=1) com amplitude a
    poder = []
    if 'fase_lua' in ceu[conc[0]]:
        th = np.array([ceu[c]['fase_lua'] for c in conc]) * math.pi / 180
        jf = next(i for i, f in enumerate(fn) if f['nome'] == 'fase_lua k=1')
        for amp in (0.3, 0.6, 1.0):
            ach = 0
            for _ in range(20):
                Yp = Y[rng.permutation(n)].copy()
                Yp[:, 14] = (rng.random(n) < 0.1 * (1 + amp * np.cos(th))).astype(float)   # dezena 15
                r2p = r2_pares(F, Yp)
                ach += r2p[jf, 14] >= np.quantile(nulos['dezenas / tudo'], 0.95)
            poder.append(dict(regra='chance da dezena 15 = 10% × (1 + a·cos(fase da Lua))', a=amp, achou=round(ach / 20, 2)))
    return dict(concursos=n, primeiro=conc[0], ultimo=conc[-1], fatores_testados=len(fn), alvos=len(an), pares_testados=int(R2.size),
                maior_relacao_por_classe=globais, quinze_maiores=melhores,
                fora_da_amostra=dict(escolhidos_na_1a_metade=topo, limite_z=lim, passaram=sum(1 for x in fora if x['passou']), lista=fora,
                                     embaralhado_com_algum_passando=round(sim_pass / max(1, sims_split), 3), embaralhado_maior_z_media=round(float(np.mean(sim_zmax)), 2),
                                     maior_z_real=round(max(x['z_na_2a_metade'] for x in fora), 2)),
                controle_plantado=poder)


def rodar(d, cad, corte):
    """Entrada pelo registro das famílias abertas: procura um CSV do céu (colunas *_lon) na pasta lida."""
    cam = d.get('arquivo_ceu')
    so = d.get('sorteios') or {}
    if not cam or len(so) < 600:
        return []
    hid = f'ceu_circular:n{len(so)}'
    if cad.ja(hid):
        return [cad.vistas[hid]]
    ceu, _ = ler_ceu(cam)
    r = estudar(ceu, so, perms=100, sims_split=10)
    g = r['maior_relacao_por_classe']
    h = dict(id=hid, familia='ceu_circular', z_treino=r['fora_da_amostra']['maior_z_real'], p_dezenas=g.get('dezenas / sem lentos', {}).get('p_acaso'),
             passaram_fora_da_amostra=r['fora_da_amostra']['passaram'],
             passou=bool(r['fora_da_amostra']['passaram'] > 0 and g.get('dezenas / sem lentos', {}).get('p_acaso', 1) < 0.05), resumo=r)
    cad.anotar(h)
    return [h]
