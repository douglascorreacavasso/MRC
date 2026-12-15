# -*- coding: utf-8 -*-
"""MCR v5 (Claude, 16/11/2026): tudo do v4 + o que o desafio v2 mostrou que faltava.
 - curva (x²) e sinal na varredura com atraso; fórmula com termos atrasados e ao quadrado
 - confirmação de cada relação também nas DIFERENÇAS (mata correlação falsa de ondas lentas)
 - gatilhos combinados (E) com atrasos diferentes entre colunas (interação)
 - motivo invertido e espelhado; padrão dentro do padrão (escala e intervalo das repetições)
 - fantasma que MULTIPLICA (além de somar) e fantasma em onda quadrada (faixa de restos)
 - sorteios: contas entre dezenas (soma/diferença mod 60) e gatilhos combinados (E)
Uso: python mcr5.py --pasta <dados> --saida <pasta no E:> [--embaralhar]"""
import os, sys, json, math, time, argparse
from itertools import combinations
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mcr4 as V4
from mcr4 import padronizar, tirar_lento, preencher
# 21/11/2026: o cálculo de acaso vem do núcleo COMUM com o SUTIL (item 16), sem cópia
# 22/11: depois da reorganização do E: o núcleo está em E:\PROJETOS\_COMUM\_NUCLEO_MCR; o caminho relativo antigo quebrou o MCR
for _n in (os.environ.get('MRC_NUCLEO_DIR',''), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '_COMUM', '_NUCLEO_MCR'),
           os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '_NUCLEO_MCR'), r'E:\PROJETOS\_COMUM\_NUCLEO_MCR'):
    if os.path.exists(os.path.join(_n, 'mcr_nucleo.py')):
        sys.path.insert(0, os.path.abspath(_n)); break
import mcr_nucleo as N
from mcr_nucleo import limite_acaso, confirma_posicao, VERSAO_NUCLEO
V4.limite_acaso = N.limite_acaso      # as partes do v4 usadas pelo v5 também passam a usar o núcleo comum

# ---------- 1. varredura com curva e confirmação nas diferenças ----------
def confirma_diferenca(X, i, j, l, zmin):
    a, b = np.diff(X[:, i]), np.diff(X[:, j]); n = len(a)
    a, b = a[:n - l], b[l:]
    r = np.corrcoef(a, b)[0, 1]
    return abs(r) * math.sqrt(len(a)) > zmin, float(r)

def varredura_v5(X, nomes, L, embaralhado=False):
    n, m = X.shape; Z = padronizar(tirar_lento(X))
    feats = [Z]; tipos = ['x']
    if m <= 2000:
        Q = padronizar(Z ** 2); feats.append(Q); tipos.append('x²')
    testes = m * m * (L + 1) * len(feats); zl = limite_acaso(n, testes)
    achados = []
    for f, tipo in zip(feats, tipos):
        for l in range(0, L + 1):
            A, B = f[:n - l], Z[l:]
            R = (A.T @ B) / (n - l)
            if l == 0 and tipo == 'x': np.fill_diagonal(R, 0); R = np.triu(R)
            zz = np.abs(R) * math.sqrt(n - l)
            for i, j in zip(*np.where(zz > zl)):
                if i == j: continue  # a própria coluna (autocorrelação) é tratada em outro lugar
                if tipo == 'x':
                    ok, rd = confirma_diferenca(X, i, j, l, zl - 1.5)
                    if not ok: continue
                # 21/11: toda relação (reta E curva x²) precisa sobreviver também pela POSIÇÃO dos valores.
                # Antes a curva x² não tinha conferência e dava falso no controle embaralhado com colunas de picos (ganhadores).
                ok_p, rp, zp = confirma_posicao(f[:, i], Z[:, j], l, zl - 1.5)
                if not ok_p: continue
                if tipo == 'x²':
                    # a curva também precisa aparecer nos valores CRUS (sem tirar a parte lenta): tirar a parte lenta espalha
                    # um pico por ~50 linhas vizinhas e dois picos isolados viram uma "nuvem" que imita relação
                    ok_c, _, _ = confirma_posicao(np.abs(X[:, i] - np.median(X[:, i])), X[:, j], l, zl - 1.5)
                    if not ok_c: continue
                achados.append(dict(origem=int(i), destino=int(j), atraso=l, tipo=tipo, r=float(R[i, j]), z=float(zz[i, j])))
    return achados, zl, testes

# ---------- 2. fórmula com termos atrasados ----------
def formula_atrasada(X, nomes, alvo, termos):
    """termos: lista de (coluna, atraso, tipo). Monta colunas atrasadas, quadrados e produtos, escolhe por BIC no treino."""
    n = X.shape[0]; Lmax = max(t[1] for t in termos); idx = np.arange(Lmax, n)
    base, nb = [], []
    for c, l, tp in termos:
        v = X[idx - l, c]
        base.append(v); nb.append(f'{nomes[c]}(t-{l})' if l else nomes[c])
    F, nf = list(base), list(nb)
    for a in range(len(base)):
        F.append((base[a] - base[a].mean()) ** 2); nf.append(f'({nb[a]} − média)²')
        for b in range(a + 1, len(base)): F.append(base[a] * base[b]); nf.append(f'{nb[a]} × {nb[b]}')
    F = np.column_stack(F); y = X[idx, alvo]; treino = np.arange(len(y)) < int(len(y) * 0.6)
    esc, coef = V4.bic_forward(y, F, nf, treino)
    A = np.column_stack([np.ones(len(y))] + [F[:, c] for c in esc]); res = y - A @ coef
    r2 = 1 - res[~treino].var() / y[~treino].var()
    return dict(alvo=nomes[alvo], constante=float(coef[0]), termos=[f'{coef[k+1]:+.3f}·[{nf[c]}]' for k, c in enumerate(esc)], r2_prova=float(r2)), res, idx, [F[:, c] for c in esc]

# ---------- 3. fantasma que soma ou multiplica, em onda quadrada ----------
def faixas(lista):
    lista = sorted(lista); out = []; ini = ant = lista[0]
    for x in lista[1:]:
        if x == ant + 1: ant = x; continue
        out.append(f'{ini}-{ant}' if ini != ant else f'{ini}'); ini = ant = x
    out.append(f'{ini}-{ant}' if ini != ant else f'{ini}'); return ', '.join(out)

def fantasma_v5(res, linhas, preditores):
    g = V4.fantasma_periodo(res)
    out = []
    if g:
        k = g['periodo']; t = linhas
        med = np.array([res[t % k == r].mean() for r in range(k)]); meio = (med.max() + med.min()) / 2
        S = [r for r in range(k) if med[r] > meio]; ind = np.isin(t % k, S).astype(float)
        aditivo = np.polyfit(ind, res, 1); r2a = 1 - np.var(res - np.polyval(aditivo, ind)) / np.var(res)
        melhor = dict(tipo='periodo', periodo=k, restos=faixas(S), forma='soma', efeito=float(aditivo[0]), F=g['F'])
        for nome, x in preditores:
            if np.min(np.abs(x)) < 0.3: continue
            b = np.polyfit(ind * x, res, 1); r2m = 1 - np.var(res - np.polyval(b, ind * x)) / np.var(res)
            if r2m > r2a + 0.01: melhor.update(forma='multiplica', termo=nome, fator=float(b[0])); r2a = r2m
        melhor['r2_sobra_explicada'] = round(float(r2a), 3); out.append(melhor)
    r = V4.fantasma_regime(res)
    if r: out.append(r)
    return out

# ---------- 4. gatilhos combinados entre colunas ----------
def gatilhos_combinados(X, nomes, L=30, q=0.2, topo=60):
    n, m = X.shape; Z = padronizar(tirar_lento(X)); Lmax = L
    ind, desc = [], []
    for j in range(m):
        hi, lo = Z[:, j] > np.quantile(Z[:, j], 1 - q), Z[:, j] < np.quantile(Z[:, j], q)
        for l in range(0, L + 1):
            for nome_b, b in (('alto', hi), ('baixo', lo)):
                v = np.zeros(n, bool); v[l:] = b[:n - l]; ind.append(v); desc.append((j, l, nome_b))
    I = np.array(ind, dtype=np.float32)           # (indicadores x n)
    Y = Z[Lmax:].astype(np.float32); I = I[:, Lmax:]
    cnt = I.sum(1, keepdims=True) + 1e-9
    zs = (I @ Y) / np.sqrt(cnt)                    # z de cada indicador sobre cada coluna-alvo
    achados = []
    cnt1 = cnt[:, 0]; npares = m * topo * (topo - 1) / 2; zl2 = limite_acaso(None, npares, 0.5)
    # limite pelo acaso de verdade: mesma busca com as linhas do alvo embaralhadas (a escolha dos candidatos infla o z)
    rng = np.random.default_rng(11); nulo = 0.0
    for alvo in [a_ for _ in range(3) for a_ in range(m)]:
        y0 = Y[rng.permutation(len(Y)), alvo]; z0 = np.abs((I @ y0) / np.sqrt(cnt1)); cand = np.argsort(-z0)[:topo]
        C = I[cand]; S0 = (C * y0) @ C.T; K0 = C @ C.T; zE0 = np.abs(S0 / np.sqrt(K0 + 1e-9)); np.fill_diagonal(zE0, 0)
        zE0[K0 < 25] = 0; nulo = max(nulo, float(zE0.max()))
    zl2 = max(zl2, nulo + 0.8)
    for alvo in range(m):
        col = np.abs(zs[:, alvo]).copy()
        for k, (j, l, _) in enumerate(desc):
            if j == alvo: col[k] = 0
        cand = np.argsort(-col)[:topo]
        C = I[cand]; y = Y[:, alvo]
        Ssum = (C * y) @ C.T; K = C @ C.T                      # soma de y e contagem quando as DUAS condições valem
        sa = (C @ y)                                           # soma de y com cada condição
        zE = Ssum / np.sqrt(K + 1e-9)
        so_a = (sa[:, None] - Ssum) / np.sqrt(np.maximum(cnt1[cand][:, None] - K, 1))
        so_b = so_a.T
        ok = (K >= 25) & (np.abs(zE) > zl2) & (np.abs(zE) > 2 * np.maximum(np.abs(so_a), np.abs(so_b)))
        for a, b in zip(*np.where(np.triu(ok, 1))):
            ka, kb = cand[a], cand[b]
            if desc[ka][0] == desc[kb][0]: continue
            E = (I[ka] * I[kb]) > 0
            meio = len(E) // 2; ok_metades = True
            for parte in (slice(0, meio), slice(meio, None)):
                e = E[parte]
                if e.sum() < 10 or abs(Y[parte, alvo][e].sum() / math.sqrt(e.sum())) < 2.5: ok_metades = False
            if not ok_metades: continue
            if np.median(np.abs(Y[E, alvo])) < 0.3 * np.median(np.abs(Y[:, alvo])): continue
            ja, la, na = desc[ka]; jb, lb, nb = desc[kb]
            achados.append(dict(alvo=nomes[alvo], cond1=f'{nomes[ja]} {na} (t-{la})', cond2=f'{nomes[jb]} {nb} (t-{lb})',
                                efeito=float(X[Lmax:, alvo][E].mean() - X[Lmax:, alvo][~E].mean()), linhas=int(E.sum()), z=round(float(zE[a, b]), 1),
                                z_so_um=round(float(max(abs(so_a[a, b]), abs(so_b[a, b]))), 1)))
    return sorted(achados, key=lambda a: -abs(a['z']))[:10]

# ---------- 5. motivo invertido/espelhado + padrão dentro do padrão ----------
def motivo_v5(v, nome):
    melhor = None
    for sinal, esp in ((1, False), (-1, False), (1, True), (-1, True)):
        w = sinal * v[::-1] if esp else sinal * v
        r = V4.motivo_repetido(w, nome)
        if r and (melhor is None or len(r['ocorrencias']) > len(melhor[0]['ocorrencias'])):
            melhor = (r, sinal, esp)
    if not melhor: return None
    r, sinal, esp = melhor; n = len(v)
    w = sinal * v[::-1] if esp else sinal * v
    for k in range(3):   # o acaso acha a mesma coisa? então não é padrão
        if V4.motivo_repetido(np.random.default_rng(100 + k).permutation(w), nome): return None
    if esp:
        for o in r['ocorrencias']: o['linha'] = n - o['linha'] - o['comprimento'] + 2
    r['ocorrencias'].sort(key=lambda o: o['linha'])
    fora = np.ones(n, bool)
    for o in r['ocorrencias']: fora[max(0, o['linha'] - 2): o['linha'] - 1 + o['comprimento'] + 1] = False
    resto = v[fora]; k_resto = ((resto - resto.mean()) ** 4).mean() / (resto.var() ** 2 + 1e-12) - 3
    if k_resto > 1.5: return None   # a coluna toda tem picos (cauda pesada): repetição de pico não é padrão
    r['visto_como'] = ('invertido ' if sinal < 0 else '') + ('espelhado no tempo' if esp else '') or 'direto'
    # cada ocorrência: confere se é direta, invertida ou espelhada contra o molde
    ref = v[r['ocorrencias'][0]['linha'] - 1: r['ocorrencias'][0]['linha'] - 1 + r['ocorrencias'][0]['comprimento']]
    mz = V4._reamostra(ref)
    for o in r['ocorrencias']:
        seg = V4._reamostra(v[o['linha'] - 1: o['linha'] - 1 + o['comprimento']])
        cands = {'direto': mz @ seg, 'invertido': -mz @ seg, 'espelhado': mz[::-1] @ seg, 'invertido+espelhado': -mz[::-1] @ seg}
        o['forma'] = max(cands, key=cands.get)
        o['amplitude'] = round(float(np.ptp(v[o['linha'] - 1: o['linha'] - 1 + o['comprimento']])), 2)
    # padrão dentro do padrão
    lin = np.array([o['linha'] for o in r['ocorrencias']]); amp = np.array([o['amplitude'] for o in r['ocorrencias']])
    if len(lin) >= 4:
        gaps = np.diff(lin); razao = gaps[1:] / gaps[:-1]
        sub = {}
        if np.std(razao) < 0.08 and abs(np.mean(razao) - 1) > 0.1: sub['intervalo'] = f'cada intervalo ≈ {np.mean(razao):.2f} × o anterior ({", ".join(map(str, gaps))})'
        elif np.std(gaps) < 0.05 * np.mean(gaps): sub['intervalo'] = f'intervalo fixo ≈ {np.mean(gaps):.0f} linhas'
        c = np.corrcoef(np.arange(len(amp)), amp)[0, 1]
        if abs(c) > 0.9: sub['amplitude'] = f'a amplitude {"cresce" if c > 0 else "cai"} a cada repetição ({", ".join(map(str, amp))})'
        if sub: r['padrao_dentro'] = sub
    return r

# ---------- 6. sorteios: contas e gatilhos combinados ----------
def sorteios_v5(S, atraso_max=10):
    base = V4.regras_sorteios(S, atraso_max); n = len(S); M = np.zeros((n, 61), bool)
    for t in range(n): M[t, S[t]] = True
    contas = []; testes = 6 * 6 * 6 * 2
    for l in range(1, 6):
        for i in range(6):
            for j in range(6):
                if l == 0 and i == j: continue
                for op in ('+', '-'):
                    a, b = S[l:, i], S[:n - l, j]
                    v = (a + b) % 60 if op == '+' else (a - b) % 60
                    v = np.where(v == 0, 60, v)
                    hit = M[np.arange(l, n), v].mean()
                    rng = np.random.default_rng(i * 7 + j); base_rate = np.mean([M[np.arange(l, n), np.where((x := ((a + rng.permutation(b)) % 60 if op == '+' else (a - rng.permutation(b)) % 60)) == 0, 60, x)].mean() for _ in range(20)])
                    z = (hit - base_rate) / math.sqrt(base_rate * (1 - base_rate) / len(a))
                    if z > limite_acaso(None, testes, 2.5):
                        contas.append(dict(regra=f'(dezena {i+1} do concurso t {op} dezena {j+1} do concurso t-{l}) mod 60 está no concurso t', acerto=round(float(hit) * 100, 1), acaso=round(float(base_rate) * 100, 1), z=round(float(z), 1)))
    # gatilhos estruturais e combinados
    soma = S.sum(1); imp = (S % 2 == 1).sum(1)
    est = {f'soma ≥ {int(np.quantile(soma, q))}': soma >= np.quantile(soma, q) for q in (0.8, 0.9, 0.95)}
    est.update({f'soma ≤ {int(np.quantile(soma, q))}': soma <= np.quantile(soma, q) for q in (0.05, 0.1, 0.2)})
    est.update({f'{k} ímpares': imp == k for k in range(7)})
    est['tem consecutivos'] = np.array([np.any(np.diff(s) == 1) for s in S])
    nomes = list(est); comb = []
    pares = [(a, b) for a, b in combinations(nomes, 2) if not (('soma' in a) and ('soma' in b)) and not (('ímpares' in a) and ('ímpares' in b))]
    testes2 = len(pares) * 60 * atraso_max; zl = limite_acaso(None, testes2, 1.5)
    for a, b in pares:
        g = est[a] & est[b]
        if g.sum() < 15: continue
        for l in range(1, atraso_max + 1):
            G = g[:n - l]; E = M[l:, 1:]; ng = G.sum()
            p1 = E[G].mean(0); p0 = E[~G].mean(0); pp = E.mean(0)
            z = (p1 - p0) / np.sqrt(pp * (1 - pp) * (1 / ng + 1 / (len(G) - ng)) + 1e-12)
            for d in np.flatnonzero(z > zl):
                comb.append(dict(gatilho=f'{a} E {b}', atraso=l, dezena=int(d + 1), p_com=float(p1[d]), p_sem=float(p0[d]), z=float(z[d]), casos=int(ng)))
    base['contas'] = sorted(contas, key=lambda c: -c['z'])[:8]
    base['combinados'] = sorted(comb, key=lambda c: -c['z'])[:8]
    return base

# ---------- principal ----------
def rodar(pasta, saida, L=60, embaralhar=False):
    t0 = time.time(); os.makedirs(saida, exist_ok=True)
    tab = V4.ler_pasta(pasta); nomes, X, S = V4.montar_matriz(tab)
    if embaralhar:
        rng = np.random.default_rng(0)
        if X.shape[1]: X = np.column_stack([rng.permutation(X[:, j]) for j in range(X.shape[1])])
        if S is not None: S = S[rng.permutation(len(S))]
    X = preencher(X); n, m = X.shape
    rel = dict(pasta=pasta, arquivos=list(tab), colunas=m, linhas=n, sorteios=None if S is None else int(len(S)), versao_nucleo=VERSAO_NUCLEO)
    a = dict(ondas=[], atraso=[], formulas=[], fantasmas=[], gatilhos=[], motivos=[], sorteios=None)
    if m:
        va, zl, testes = varredura_v5(X, nomes, L)
        rel.update(limite_z_varredura=round(zl, 2), testes_varredura=testes)
        from collections import defaultdict
        grupo = defaultdict(list)
        for x in va: grupo[(min(x['origem'], x['destino']), max(x['origem'], x['destino']))].append(x)
        unicos = []
        for par, xs in grupo.items():
            if len(xs) >= 5: a['ondas'].append(dict(a=nomes[par[0]], b=nomes[par[1]], atrasos=len(xs), z=round(max(x['z'] for x in xs), 1)))
            else: unicos.append(max(xs, key=lambda x: x['z']))
        unicos.sort(key=lambda x: -x['z'])
        a['atraso'] = [dict(x, origem=nomes[x['origem']], destino=nomes[x['destino']]) for x in unicos[:30]]
        # fórmulas por alvo, com os termos atrasados que passaram
        por_alvo = defaultdict(list)
        for x in unicos:
            por_alvo[x['destino']].append(x)
            if x['atraso'] == 0 and x['tipo'] == 'x':   # relação no mesmo instante vale nos dois sentidos
                por_alvo[x['origem']].append(dict(x, origem=x['destino'], destino=x['origem']))
        for alvo, xs in sorted(por_alvo.items(), key=lambda kv: -sum(x['z'] for x in kv[1]))[:8]:
            termos = sorted({(x['origem'], x['atraso'], x['tipo']) for x in xs})[:6]
            # se a relação foi achada ao contrário (alvo é a causa), usa a coluna de origem como alvo também
            f, res, idx, prs = formula_atrasada(X, nomes, alvo, termos)
            if f['r2_prova'] < 0.05: continue
            a['formulas'].append(f)
            for g in fantasma_v5(res, idx, [(t, p) for t, p in zip(f['termos'], prs)] + [(nomes[c], X[idx, c]) for c, l, _ in termos if l == 0]):
                g['alvo'] = f['alvo']; a['fantasmas'].append(g)
        if m <= 600: a['gatilhos'] = gatilhos_combinados(X, nomes, L=min(L, 30))
        Z = padronizar(tirar_lento(X)); kurt = ((Z - Z.mean(0)) ** 4).mean(0) / (Z.var(0) ** 2 + 1e-12) - 3
        for j in np.argsort(-kurt)[:8]:
            if kurt[j] < 2.5: break
            mt = motivo_v5(X[:, j], nomes[j])
            if mt: a['motivos'].append(mt)
    if S is not None: a['sorteios'] = sorteios_v5(S)
    # 22/11: famílias ABERTAS (detector de tipo de dado + caderno de hipóteses que não esquece; ver familias_abertas.py).
    # Linhas de chute e outras tabelas que não cabem na matriz ficam em <pasta>_abertas (ou na variável MCR_ABERTAS).
    try:
        import familias_abertas as FA
        pa = os.environ.get('MCR_ABERTAS') or (pasta.rstrip('\\/') + '_abertas')
        if os.path.isdir(pa) and not embaralhar:
            a['abertas'] = FA.rodar_abertas(pa, saida)
    except Exception as ex:
        a['abertas'] = {'erro': f'{type(ex).__name__}: {ex}'}
    rel['segundos'] = round(time.time() - t0, 1)
    json.dump(dict(resumo=rel, achados=a), open(os.path.join(saida, 'achados.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    relatorio(rel, a, os.path.join(saida, 'relatorio.md'))
    return rel, a

def relatorio(rel, a, caminho):
    L = [f"# MCR v5 — {rel['pasta']}", '', f"{len(rel['arquivos'])} arquivos · {rel['colunas']} colunas · {rel['linhas']} linhas · sorteios: {rel['sorteios']} · {rel['segundos']} s", '']
    nada = True
    if 'limite_z_varredura' in rel: L.append(f"Varredura (reta e curva, com atraso): {rel['testes_varredura']:,} testes; só aceito z > {rel['limite_z_varredura']}, confirmado nas diferenças e pela posição dos valores (núcleo de acaso v{rel.get('versao_nucleo', '?')}).".replace(',', '.'))
    if a['ondas']:
        L += ['', '## Ondas compartilhadas (não são causa)'] + [f"- {o['a']} e {o['b']}: {o['atrasos']} atrasos (z até {o['z']})" for o in a['ondas'][:5]]
    if a['atraso']:
        nada = False; L += ['', '## Relações acima do acaso']
        for x in a['atraso'][:12]:
            L.append(f"- {x['destino']} ≈ {x['r']:+.2f} × {'(' + x['origem'] + ')²' if x['tipo'] == 'x²' else x['origem']} de {x['atraso']} linha(s) antes · z = {x['z']:.1f}")
    if a['formulas']:
        nada = False; L += ['', '## Fórmulas (treino → prova)'] + [f"- {f['alvo']} = {f['constante']:+.3f} " + ' '.join(f['termos']) + f" · R² na prova {f['r2_prova']:.3f}" for f in a['formulas']]
    if a['fantasmas']:
        nada = False; L += ['', '## Variáveis fantasma (hipóteses)']
        for g in a['fantasmas']:
            if g['tipo'] == 'periodo':
                if g['forma'] == 'multiplica': L.append(f"- {g['alvo']}: um fantasma MULTIPLICA {g['termo']} por ~{1 + g['fator']:.2f} quando linha % {g['periodo']} ∈ {{{g['restos']}}} (onda de período {g['periodo']})")
                else: L.append(f"- {g['alvo']}: soma {g['efeito']:+.2f} quando linha % {g['periodo']} ∈ {{{g['restos']}}}")
            else: L.append(f"- {g['alvo']}: regime escondido ({g['efeito']:+.2f}; {g['blocos']} blocos de ~{g['tamanho_medio']:.0f} linhas)")
    if a['gatilhos']:
        nada = False; L += ['', '## Gatilhos combinados (as duas condições juntas)']
        for g in a['gatilhos'][:6]: L.append(f"- {g['alvo']} muda {g['efeito']:+.2f} quando {g['cond1']} E {g['cond2']} ({g['linhas']} linhas, z {g['z']}; cada uma sozinha z ≤ {g['z_so_um']})")
    if a['motivos']:
        nada = False; L += ['', '## Mesmo padrão repetido']
        for mt in a['motivos']:
            L.append(f"- {mt['coluna']}: {len(mt['ocorrencias'])} vezes")
            for o in mt['ocorrencias']: L.append(f"  - linha {o['linha']}: {o['forma']}, amplitude {o['amplitude']}, esticado ×{o['esticado']}")
            for k, v in mt.get('padrao_dentro', {}).items(): L.append(f"  - padrão dentro do padrão ({k}): {v}")
    s = a.get('sorteios')
    if s:
        L += ['', '## Sorteios']
        for r in s['condicionadas'][:5]: nada = False; L.append(f"- '{r['gatilho']}' em t → {r['dezena']:02d} em t+{r['atraso']}: {r['p_com']*100:.0f}% contra {r['p_sem']*100:.0f}% (z {r['z']:.1f})")
        for r in s['combinados'][:5]: nada = False; L.append(f"- '{r['gatilho']}' em t ({r['casos']} casos) → {r['dezena']:02d} em t+{r['atraso']}: {r['p_com']*100:.0f}% contra {r['p_sem']*100:.0f}% (z {r['z']:.1f})")
        for r in s['contas'][:5]: nada = False; L.append(f"- {r['regra']}: {r['acerto']}% contra {r['acaso']}% do acaso (z {r['z']})")
        for r in s['marginais']: L.append(f"- o {r['dezena']:02d} saiu {r['vezes']} vezes (esperado {r['esperado']}), z {r['z']} (contagem; embaralhar a ordem não muda isso)")
    if nada: L += ['', '**Resultado: não difere do acaso** em tudo o que foi testado.']
    open(caminho, 'w', encoding='utf-8').write('\n'.join(L))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--pasta', required=True); ap.add_argument('--saida', required=True)
    ap.add_argument('--atraso', type=int, default=60); ap.add_argument('--embaralhar', action='store_true')
    x = ap.parse_args(); r, _ = rodar(x.pasta, x.saida, x.atraso, x.embaralhar); print(json.dumps(r, ensure_ascii=False))
