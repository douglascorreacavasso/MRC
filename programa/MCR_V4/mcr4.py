# -*- coding: utf-8 -*-
"""MCR v4 — motor de padrões em massa (Claude, 16/11/2026, pedido do doug). Versão nova, ao lado do MCR-META V3 (que não foi alterado).

O que faz (tudo no processador, sem modelo de IA):
 1. Lê pastas inteiras: CSV/TXT/TSV (detecta ; , tab e vírgula decimal brasileira) e XLSX (só leitura, em fluxo).
 2. Alinha arquivos pela coluna "concurso" quando existe; marca colunas que são só contador/índice.
 3. Varredura com atraso entre TODAS as colunas de todos os arquivos (atrasos 0..L) depois de tirar a parte lenta (tendência, ondas longas).
    Limite de aceitação pelo máximo do acaso (corrige pelo número de testes) e conferido com dados embaralhados.
 4. Fórmula: para cada coluna-alvo, escolhe termos (colunas, produtos, quadrados) por BIC no treino e confere na prova.
 5. Fantasma na sobra da fórmula: período (resto de k) e regime escondido (blocos que trocam de nível). Fantasma é hipótese, nunca dado.
 6. Mesmo padrão repetido transformado: acha rajadas, compara formatos por DTW depois de normalizar escala e deslocamento,
    e mede escala, deslocamento e esticado de cada ocorrência.
 7. Sorteios (6 de 60): regras "gatilho no concurso t → dezena no concurso t+atraso", contra o acaso exato, com correção do número de testes,
    separando efeito marginal de efeito condicionado.
 8. Relatório em português (relatorio.md) + achados.json, tudo no workspace (E:).
Uso: python mcr4.py --pasta <dados> --saida <pasta no E:> [--atraso 60] [--embaralhar]
"""
import os, re, sys, json, math, time, argparse, csv
import numpy as np

# ---------------- leitura ----------------
NUM_BR = re.compile(r'^-?\d{1,3}(\.\d{3})*,\d+$|^-?\d+,\d+$')
def _num(s, br):
    s = s.strip()
    if s == '': return np.nan
    if br: s = s.replace('.', '').replace(',', '.') if NUM_BR.match(s) else s
    try: return float(s)
    except ValueError: return np.nan

def ler_texto(caminho):
    with open(caminho, encoding='utf-8-sig', errors='replace') as f:
        amostra = f.read(20000)
    delim = max([';', '\t', ','], key=lambda d: amostra.count(d))
    br = delim != ',' and len(re.findall(r'\d,\d', amostra)) > 10
    cols, nomes = None, None
    with open(caminho, encoding='utf-8-sig', errors='replace') as f:
        r = csv.reader(f, delimiter=delim)
        nomes = next(r); cols = [[] for _ in nomes]
        for linha in r:
            for i in range(len(nomes)):
                cols[i].append(_num(linha[i], br) if i < len(linha) else np.nan)
    return {n.strip() or f'col{i}': np.array(c, float) for i, (n, c) in enumerate(zip(nomes, cols))}

def ler_xlsx(caminho, max_linhas=200000):
    import openpyxl
    wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    out = {}
    for ws in wb.worksheets:
        it = ws.iter_rows(values_only=True); cab = next(it, None)
        if not cab: continue
        dados = [[] for _ in cab]
        for k, linha in enumerate(it):
            if k >= max_linhas: break
            for i in range(len(cab)):
                v = linha[i] if i < len(linha) else None
                dados[i].append(float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else (_num(v, True) if isinstance(v, str) else np.nan))
        for i, c in enumerate(cab):
            a = np.array(dados[i], float)
            if np.isfinite(a).mean() > 0.5: out[f'{ws.title}:{c if c is not None else i}'] = a
    wb.close(); return out

def ler_pasta(pasta):
    tabelas = {}
    for raiz, _, arqs in os.walk(pasta):
        for a in sorted(arqs):
            c = os.path.join(raiz, a); ext = a.lower().rsplit('.', 1)[-1]
            try:
                if ext in ('csv', 'txt', 'tsv'): t = ler_texto(c)
                elif ext in ('xlsx', 'xlsm'): t = ler_xlsx(c)
                else: continue
            except Exception as e:
                print('não li', c, e); continue
            tabelas[os.path.relpath(c, pasta)] = t
    return tabelas

def eh_indice(v):
    f = v[np.isfinite(v)]
    return len(f) > 10 and np.all(np.diff(f) == 1)

def montar_matriz(tabelas):
    """Alinha pela coluna 'concurso' se houver; senão pela linha. Devolve nomes, matriz (n x m), sorteios (ou None)."""
    chave = None
    for t in tabelas.values():
        for n in t:
            if n.lower() in ('concurso', 'id', 'n', 'numero'): chave = n.lower(); break
    nomes, colunas, sorteios = [], [], None
    n_max = max(len(next(iter(t.values()))) for t in tabelas.values())
    for arq, t in tabelas.items():
        idx = None
        for n, v in t.items():
            if n.lower() == chave and eh_indice(v): idx = (v - np.nanmin(v)).astype(int)
        cand = [n for n, v in t.items() if not eh_indice(v)]
        # sorteios: 6 colunas inteiras entre 1 e 60
        dez = [n for n in cand if np.nanmin(t[n]) >= 1 and np.nanmax(t[n]) <= 60 and np.allclose(t[n][np.isfinite(t[n])] % 1, 0)]
        if len(dez) == 6 and len(cand) == 6:
            s = np.column_stack([t[n] for n in dez]).astype(int); sorteios = s if idx is None else s[np.argsort(idx)]
            continue
        for n in cand:
            v = t[n]; a = np.full(n_max, np.nan)
            if idx is not None: a[idx[:len(v)]] = v
            else: a[:len(v)] = v
            if np.isfinite(a).mean() > 0.8 and np.nanstd(a) > 0:
                nomes.append(f'{arq} › {n}'); colunas.append(a)
    X = np.column_stack(colunas) if colunas else np.zeros((n_max, 0))
    return nomes, X, sorteios

# ---------------- preparo ----------------
def preencher(X):
    X = X.copy()
    for j in range(X.shape[1]):
        v = X[:, j]; m = ~np.isfinite(v)
        if m.any(): v[m] = np.nanmedian(v)
    return X

def tirar_lento(X, janela=51):
    k = np.ones(janela) / janela
    S = np.apply_along_axis(lambda v: np.convolve(np.pad(v, (janela // 2, janela // 2), mode='edge'), k, 'valid'), 0, X)
    return X - S

def padronizar(X):
    s = X.std(0); s[s == 0] = 1
    return (X - X.mean(0)) / s

# ---------------- 3. varredura com atraso ----------------
def varredura_atraso(Z, L, z_limite):
    n, m = Z.shape; achados = []
    for l in range(0, L + 1):
        A, B = Z[:n - l], Z[l:]
        R = (A.T @ B) / (n - l)
        if l == 0: np.fill_diagonal(R, 0); R = np.triu(R)
        zz = np.abs(R) * math.sqrt(n - l)
        ii, jj = np.where(zz > z_limite)
        for i, j in zip(ii, jj):
            if l > 0 and i == j: continue  # autocorrelação vai em outro lugar
            achados.append(dict(origem=int(i), destino=int(j), atraso=l, r=float(R[i, j]), z=float(zz[i, j])))
    return achados

def limite_acaso(n, testes, margem=1.0):
    return math.sqrt(2 * math.log(max(testes, 2))) + margem

# ---------------- 4/5. fórmula + fantasma ----------------
def bic_forward(y, F, nomes_f, treino):
    escolhidos, melhor = [], None
    def bic(cols):
        A = np.column_stack([np.ones(treino.sum())] + [F[treino, c] for c in cols])
        coef, *_ = np.linalg.lstsq(A, y[treino], rcond=None); res = y[treino] - A @ coef
        k = len(cols) + 1; nn = treino.sum()
        return nn * math.log(res.var() + 1e-12) + k * math.log(nn), coef
    atual, _ = bic([])
    while len(escolhidos) < 6:
        cands = [(bic(escolhidos + [c])[0], c) for c in range(F.shape[1]) if c not in escolhidos]
        if not cands: break
        b, c = min(cands)
        if b < atual - 10: escolhidos.append(c); atual = b
        else: break
    _, coef = bic(escolhidos)
    return escolhidos, coef

def formula_para(y, X, nomes, cand):
    n = len(y); treino = np.arange(n) < int(n * 0.6)
    base = list(cand[:6]); F, nf = [], []
    for c in base: F.append(X[:, c]); nf.append(nomes[c])
    for a in range(len(base)):
        for b in range(a, len(base)):
            F.append(X[:, base[a]] * X[:, base[b]]); nf.append(f'{nomes[base[a]]} × {nomes[base[b]]}')
    F = np.column_stack(F)
    esc, coef = bic_forward(y, F, nf, treino)
    A = np.column_stack([np.ones(n)] + [F[:, c] for c in esc]); pred = A @ coef
    res = y - pred; prova = ~treino
    r2 = 1 - res[prova].var() / y[prova].var()
    termos = [f'{coef[k+1]:+.3f}·[{nf[c]}]' for k, c in enumerate(esc)]
    return dict(termos=termos, constante=float(coef[0]), r2_prova=float(r2)), res

def fantasma_periodo(res, kmax=40):
    n = len(res); t = np.arange(n); melhor = None
    for k in range(2, kmax + 1):
        g = [res[t % k == r] for r in range(k)]
        medias = np.array([x.mean() for x in g]); tam = np.array([len(x) for x in g])
        ssb = (tam * (medias - res.mean()) ** 2).sum(); ssw = sum(((x - x.mean()) ** 2).sum() for x in g)
        F = (ssb / (k - 1)) / (ssw / (n - k) + 1e-12)
        if melhor is None or F > melhor[0]: melhor = (F, k, medias)
    F, k, medias = melhor
    # limite: F crítico ~ 1 + 6*sqrt(2/(k-1)) (aprox. conservadora com 39 períodos testados)
    lim = 1 + 6 * math.sqrt(2 / (k - 1))
    if F < lim: return None
    alvo = int(np.argmax(np.abs(medias - np.median(medias))))
    return dict(tipo='periodo', periodo=k, resto=alvo, efeito=float(medias[alvo] - np.median(medias)), F=float(F), limite=float(lim))

def fantasma_regime(res):
    """Dois níveis em blocos: compara a autocorrelação da sobra com o acaso e separa por 2 médias com suavização."""
    n = len(res); r1 = np.corrcoef(res[:-1], res[1:])[0, 1]
    if r1 * math.sqrt(n) < 6: return None
    s = np.convolve(res, np.ones(9) / 9, 'same'); corte = np.median(s)
    estado = (s < corte).astype(int)
    # limpa trocas curtas (menos de 8 linhas)
    trocas = np.flatnonzero(np.diff(estado)) + 1
    blocos = np.split(np.arange(n), trocas)
    tam = [len(b) for b in blocos]
    efeito = res[estado == 1].mean() - res[estado == 0].mean()
    return dict(tipo='regime', efeito=float(efeito), blocos=len(blocos), tamanho_medio=float(np.mean(tam)),
                primeiras_trocas=[int(b[0]) + 1 for b in blocos[1:6]], autocorr_sobra=float(r1))

# ---------------- 6. mesmo padrão transformado ----------------
def dtw(a, b):
    n, m = len(a), len(b); D = np.full((n + 1, m + 1), np.inf); D[0, 0] = 0
    for i in range(1, n + 1):
        for j in range(max(1, i - 2 * max(n, m)), m + 1):
            c = (a[i - 1] - b[j - 1]) ** 2
            D[i, j] = c + min(D[i - 1, j], D[i, j - 1], D[i - 1, j - 1])
    return math.sqrt(D[n, m]) / (n + m)

def rajadas(v, k=4.5):
    med = np.median(v); mad = np.median(np.abs(v - med)) * 1.4826 + 1e-9
    fora = np.abs(v - med) / mad > k
    if fora.sum() < 6: return []
    idx = np.flatnonzero(fora); grupos = np.split(idx, np.flatnonzero(np.diff(idx) > 3) + 1)
    return [(int(g[0]), int(g[-1])) for g in grupos if len(g) >= 2]

def _reamostra(seg, k=24):
    z = (seg - seg.mean()) / (seg.std() + 1e-9)
    return np.interp(np.linspace(0, len(z) - 1, k), np.arange(len(z)), z)

def _busca_molde(v, molde, Lb, esticas, k=24):
    """Procura o molde (forma) em toda a série, com escala, deslocamento e esticado livres. Devolve a melhor correlação por posição."""
    melhores = []
    for e in esticas:
        L = max(4, int(round(Lb * e)))
        if L >= len(v): continue
        idx = np.arange(0, len(v) - L)
        W = np.stack([np.interp(np.linspace(0, L - 1, k), np.arange(L), v[i:i + L]) for i in idx])
        W = (W - W.mean(1, keepdims=True)) / (W.std(1, keepdims=True) + 1e-9)
        c = W @ molde / k
        melhores.append((e, L, c))
    return melhores

def motivo_repetido(v, nome, esticas=(0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25)):
    rj = rajadas(v, 4.0)
    if len(rj) < 2: return None
    # junta pedaços de rajada próximos (até 10 linhas)
    juntos = [list(rj[0])]
    for a, b in rj[1:]:
        if a - juntos[-1][1] <= 10: juntos[-1][1] = b
        else: juntos.append([a, b])
    # molde: começa na rajada mais forte; o comprimento é o que mais se repete ACIMA do que o acaso repete
    def picos(busca, lim):
        p = []
        for e, L, c in busca:
            for q in np.flatnonzero(c > lim):
                if c[q] >= c[max(0, q - L):q + L].max(): p.append((float(c[q]), int(q), L))
        p.sort(reverse=True); sel = []
        for cc, q, L in p:
            if all(abs(q - q2) > max(L, L2) for _, q2, L2 in sel): sel.append((cc, q, L))
        return len(sel)
    forte = max(juntos, key=lambda ab: np.abs(v[ab[0]:ab[1] + 1] - np.median(v)).max())
    ini = max(0, forte[0] - 1); rng = np.random.default_rng(7); melhor = None
    for Lb in range(6, 22):
        if ini + Lb > len(v): break
        molde = _reamostra(v[ini:ini + Lb])
        viradas = int((np.diff(np.sign(np.diff(molde))) != 0).sum())
        if np.abs(molde).max() > 2.6 or viradas < 3: continue   # um pico só não é padrão
        busca = _busca_molde(v, molde, Lb, esticas)
        emb = [_busca_molde(rng.permutation(v), molde, Lb, esticas) for _ in range(3)]
        lim = float(np.percentile(np.concatenate([c for b in emb for _, _, c in b]), 99.99))
        real = picos(busca, lim); acaso = np.mean([picos(b, lim) for b in emb])
        if real >= 5 and real >= 2 * acaso + 3 and (melhor is None or real - acaso > melhor[0]):
            melhor = (real - acaso, Lb, molde, busca, lim, acaso)
    if melhor is None: return None
    _, Lb, molde, busca, lim, acaso_medio = melhor
    # refina o molde: média das 4 ocorrências mais parecidas (tira o ruído), e limite estrito = maior pico em 3 embaralhamentos
    for _ in range(2):
        cand = []
        for e, L, c in busca:
            for q in np.argsort(-c)[:6]: cand.append((float(c[q]), int(q), L))
        cand.sort(reverse=True); top = []
        for cc, q, L in cand:
            if all(abs(q - q2) > max(L, L2) for _, q2, L2 in top): top.append((cc, q, L))
            if len(top) == 4: break
        molde = np.mean([_reamostra(v[q:q + L]) for _, q, L in top], axis=0); molde = (molde - molde.mean()) / (molde.std() + 1e-9)
        busca = _busca_molde(v, molde, Lb, esticas)
    lim = max(float(c.max()) for _ in range(3) for _, _, c in _busca_molde(rng.permutation(v), molde, Lb, esticas))
    oc = []
    for e, L, c in busca:
        for p in np.flatnonzero(c > lim):
            if c[p] < c[max(0, p - L):p + L].max(): continue
            oc.append((float(c[p]), int(p), e, L))
    oc.sort(reverse=True); escolhidas = []
    for cc, p, e, L in oc:
        if all(abs(p - q) > max(L, Lq) for _, q, _, Lq in escolhidas): escolhidas.append((cc, p, e, L))
    if len(escolhidas) < 5: return None  # 3-4 repetições acontecem por acaso em colunas de cauda pesada
    # corte natural: as verdadeiras ficam bem acima das falsas; corta no maior salto de semelhança
    sims = sorted((x[0] for x in escolhidas), reverse=True)
    if len(sims) > 5:
        saltos = [(sims[i] - sims[i + 1], i) for i in range(4, len(sims) - 1)]
        salto, i = max(saltos)
        if salto > 0.08: escolhidas = [x for x in escolhidas if x[0] >= sims[i]]
    escolhidas.sort(key=lambda x: x[1]); ref = v[escolhidas[0][1]:escolhidas[0][1] + escolhidas[0][3]]
    saida = []
    for cc, p, e, L in escolhidas:
        sg = v[p:p + L]
        saida.append(dict(linha=p + 1, comprimento=L, semelhanca=round(cc, 3), escala=round(float(sg.std() / (ref.std() + 1e-9)), 2),
                          deslocamento=round(float(sg.mean() - ref.mean() * sg.std() / (ref.std() + 1e-9)), 2), esticado=round(L / escolhidas[0][3], 2)))
    forma = np.interp(np.linspace(0, len(ref) - 1, 9), np.arange(len(ref)), ref)
    return dict(coluna=nome, ocorrencias=saida, forma_aprox=[round(float(x), 2) for x in forma], limite_acaso=round(lim, 3), repeticoes_no_acaso=round(float(acaso_medio), 1))

# ---------------- 7. sorteios: gatilho -> efeito ----------------
def regras_sorteios(S, atraso_max=10):
    n = len(S); M = np.zeros((n, 61), bool)
    for t in range(n): M[t, S[t]] = True
    gat = {'tem 2 consecutivos': np.array([np.any(np.diff(np.sort(S[t])) == 1) for t in range(n)]),
           'soma alta (>=210)': S.sum(1) >= 210, 'soma baixa (<=150)': S.sum(1) <= 150,
           '4+ pares': (S % 2 == 0).sum(1) >= 4, '4+ ímpares': (S % 2 == 1).sum(1) >= 4,
           'repetiu dezena do anterior': np.r_[False, [len(set(S[t]) & set(S[t - 1])) > 0 for t in range(1, n)]]}
    for d in range(1, 61): gat[f'saiu o {d:02d}'] = M[:, d]
    testes = len(gat) * 60 * atraso_max; z_lim = limite_acaso(None, testes, 0.5)
    achados = []
    p_base = M[:, 1:].mean(0)
    for nome, g in gat.items():
        for l in range(1, atraso_max + 1):
            G = g[:n - l]; E = M[l:, 1:]
            ng = G.sum(); nng = (~G).sum()
            if ng < 30 or nng < 30: continue
            p1 = E[G].mean(0); p0 = E[~G].mean(0)
            pp = (p1 * ng + p0 * nng) / (ng + nng)
            se = np.sqrt(pp * (1 - pp) * (1 / ng + 1 / nng)) + 1e-12
            z = (p1 - p0) / se
            for d in np.flatnonzero(np.abs(z) > z_lim):
                achados.append(dict(gatilho=nome, atraso=l, dezena=int(d + 1), p_com=float(p1[d]), p_sem=float(p0[d]), z=float(z[d])))
    marg = []
    chi_base = n * 6 / 60
    for d in range(1, 61):
        c = M[:, d].sum(); z = (c - chi_base) / math.sqrt(chi_base * (1 - 6 / 60))
        if abs(z) > limite_acaso(None, 60, 0.5): marg.append(dict(dezena=d, vezes=int(c), esperado=round(chi_base, 1), z=round(float(z), 1)))
    return dict(condicionadas=sorted(achados, key=lambda a: -abs(a['z']))[:20], marginais=marg, testes=testes, z_limite=z_lim)

# ---------------- principal ----------------
def rodar(pasta, saida, L=60, embaralhar=False, semente=0):
    t0 = time.time(); os.makedirs(saida, exist_ok=True)
    tabelas = ler_pasta(pasta)
    nomes, X, S = montar_matriz(tabelas)
    if embaralhar:
        rng = np.random.default_rng(semente)
        X = np.column_stack([rng.permutation(X[:, j]) for j in range(X.shape[1])]) if X.shape[1] else X
        if S is not None: S = S[rng.permutation(len(S))]
    rel = dict(pasta=pasta, arquivos=list(tabelas), colunas=len(nomes), linhas=int(X.shape[0]), sorteios=None if S is None else int(len(S)))
    X = preencher(X); n, m = X.shape
    achados = dict(ondas=[], atraso=[], formulas=[], fantasmas=[], motivos=[], sorteios=None)
    if m:
        Z = padronizar(tirar_lento(X))
        testes = m * m * (L + 1); zl = limite_acaso(n, testes)
        rel['limite_z_varredura'] = round(zl, 2); rel['testes_varredura'] = testes
        va = varredura_atraso(Z, L, zl)
        va.sort(key=lambda a: -a['z'])
        from collections import defaultdict
        grupo = defaultdict(list)
        for x in va: grupo[tuple(sorted((x['origem'], x['destino'])))].append(x)
        unicos, ondas = [], []
        for par, xs in grupo.items():
            if len(xs) >= 5: ondas.append(dict(a=nomes[par[0]], b=nomes[par[1]], atrasos=len(xs), z=round(max(x['z'] for x in xs), 1)))
            else: unicos.append(xs[0])
        unicos.sort(key=lambda a: -a['z'])
        achados['atraso'] = [dict(a, origem=nomes[a['origem']], destino=nomes[a['destino']]) for a in unicos[:30]]
        achados['ondas'] = ondas
        # fórmulas: alvo = colunas com relação forte no atraso 0
        R0 = np.abs(Z.T @ Z / n); np.fill_diagonal(R0, 0)   # parte rápida: ondas lentas não enganam
        fortes = (R0 * math.sqrt(n) > zl)
        alvos = [j for j in range(m) if fortes[j].any()]
        vistos = set()
        for j in sorted(alvos, key=lambda j: (-fortes[j].sum(), -R0[j].max()))[:8]:
            if j in vistos: continue
            cand = [int(c) for c in np.argsort(-R0[j])[:6]]; vistos.update([j] + [c for c in cand if fortes[j, c]])
            f, res = formula_para(X[:, j], X, nomes, cand)
            if f['r2_prova'] < 0.3: continue
            f['alvo'] = nomes[j]
            for fun in (fantasma_periodo, fantasma_regime):
                g = fun(res)
                if g: g['alvo'] = nomes[j]; achados['fantasmas'].append(g)
            achados['formulas'].append(f)
        # motivos: colunas com cauda muito pesada
        kurt = ((Z - Z.mean(0)) ** 4).mean(0) / (Z.var(0) ** 2 + 1e-12) - 3
        for j in np.argsort(-kurt)[:10]:
            if kurt[j] < 8: break
            mt = motivo_repetido(X[:, j], nomes[j])
            if mt: achados['motivos'].append(mt)
    if S is not None: achados['sorteios'] = regras_sorteios(S)
    rel['segundos'] = round(time.time() - t0, 1)
    json.dump(dict(resumo=rel, achados=achados), open(os.path.join(saida, 'achados.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    escrever_relatorio(rel, achados, os.path.join(saida, 'relatorio.md'))
    return rel, achados

def escrever_relatorio(rel, a, caminho):
    L = [f"# MCR v4 — {rel['pasta']}", '', f"{len(rel['arquivos'])} arquivos · {rel['colunas']} colunas · {rel['linhas']} linhas · sorteios: {rel['sorteios']} · {rel['segundos']} s", '']
    if 'limite_z_varredura' in rel: L.append(f"Varredura com atraso: {rel['testes_varredura']:,} testes; só aceito z > {rel['limite_z_varredura']} (máximo esperado do acaso).".replace(',', '.'))
    nada = True
    if a['atraso']:
        nada = False; L += ['', '## Relações (com atraso) acima do acaso']
        for x in a['atraso'][:12]: L.append(f"- {x['destino']} ≈ {x['r']:+.2f} × {x['origem']} de {x['atraso']} linha(s) antes · z = {x['z']:.1f}")
    if a.get('ondas'):
        L += ['', '## Ondas compartilhadas (não são causa: as duas colunas oscilam no mesmo ritmo)']
        for o in a['ondas']: L.append(f"- {o['a']} e {o['b']}: parecidas em {o['atrasos']} atrasos diferentes (z até {o['z']})")
    if a['formulas']:
        nada = False; L += ['', '## Fórmulas (escolhidas no treino, conferidas na prova)']
        for f in a['formulas']: L.append(f"- {f['alvo']} = {f['constante']:+.3f} " + ' '.join(f['termos']) + f"  · R² na prova {f['r2_prova']:.3f}")
    if a['fantasmas']:
        nada = False; L += ['', '## Variáveis fantasma (hipóteses: não estão nos dados)']
        for g in a['fantasmas']:
            if g['tipo'] == 'periodo': L.append(f"- {g['alvo']}: sobra de {g['efeito']:+.2f} quando linha % {g['periodo']} == {g['resto']} (F {g['F']:.0f}, limite {g['limite']:.1f})")
            else: L.append(f"- {g['alvo']}: regime escondido que muda o nível em {g['efeito']:+.2f}; {g['blocos']} blocos de ~{g['tamanho_medio']:.0f} linhas; primeiras trocas nas linhas {g['primeiras_trocas']}")
    if a['motivos']:
        nada = False; L += ['', '## Mesmo padrão repetido (transformado)']
        for mt in a['motivos']:
            L.append(f"- {mt['coluna']}: forma ≈ {mt['forma_aprox']} aparece {len(mt['ocorrencias'])} vezes:")
            for o in mt['ocorrencias']: L.append(f"  - linha {o['linha']}: escala ×{o['escala']}, deslocamento {o['deslocamento']:+}, esticado ×{o['esticado']}")
    s = a.get('sorteios')
    if s:
        L += ['', f"## Sorteios ({s['testes']:,} testes, z > {s['z_limite']:.1f})".replace(',', '.')]
        if s['condicionadas']:
            nada = False
            for r in s['condicionadas'][:8]: L.append(f"- quando '{r['gatilho']}' no concurso t → o {r['dezena']:02d} sai em t+{r['atraso']}: {r['p_com']*100:.0f}% contra {r['p_sem']*100:.0f}% sem o gatilho (z {r['z']:.1f})")
        if s['marginais']:
            nada = False
            for r in s['marginais']: L.append(f"- o {r['dezena']:02d} saiu {r['vezes']} vezes (esperado {r['esperado']}), z {r['z']}")
        if not s['condicionadas'] and not s['marginais']: L.append('- nada acima do acaso')
    if nada: L += ['', '**Resultado: não difere do acaso** em tudo o que foi testado. Isso não prova que não existe padrão; diz que estes testes não acharam.']
    L += ['', '## O que ainda não foi testado', '- interações de 3 ou mais colunas com atraso; regras com 2 gatilhos ao mesmo tempo; padrões espalhados por mais de 2 arquivos', '- pistas do doug (modo guiado) — próxima versão']
    open(caminho, 'w', encoding='utf-8').write('\n'.join(L))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--pasta', required=True); ap.add_argument('--saida', required=True)
    ap.add_argument('--atraso', type=int, default=60); ap.add_argument('--embaralhar', action='store_true')
    a = ap.parse_args(); rel, _ = rodar(a.pasta, a.saida, a.atraso, a.embaralhar)
    print(json.dumps(rel, ensure_ascii=False))
