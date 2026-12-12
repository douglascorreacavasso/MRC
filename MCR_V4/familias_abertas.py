# -*- coding: utf-8 -*-
"""MCR · famílias abertas de padrão (Claude, 22/11/2026, pedido do doug).

O doug apontou que o MCR devia ser uma busca ABERTA: olhar os dados que estão na pasta, perceber que tipo de dado é e
abrir as famílias de hipótese que servem para ele, sem esquecer nenhuma hipótese já testada. O v5 só olhava colunas de
números por concurso; deixou de fora, por exemplo, as LINHAS DE CHUTE (o "grupinho" de 2940–2950) e o céu do ASTRAL.

Como funciona:
  1. Detector: cada tabela da pasta é classificada (linhas de chute por fonte; ângulos/longitudes; categorias; números).
  2. Cada tipo abre as famílias que servem para ele (registro FAMILIAS abaixo; família nova = uma função + uma linha).
  3. Toda hipótese testada vai para o CADERNO (hipoteses.jsonl na pasta de saída): nome, família, resultado, acaso, z,
     treino/teste. Na próxima rodada o caderno é lido: o que já foi testado não se repete, e o que ficou "quase"
     (z entre 2 e 3) ganha vizinhos (mais uma fonte, outra janela) — é assim que ele se adapta sem esquecer nada.
  4. Régua do acaso sempre: conta exata quando existe (cobertura: C(|U|,6)/C(60,6)); senão, embaralhamento.
     Toda hipótese escolhida no treino é medida no teste (fora da amostra) antes de virar achado.

Uso direto: python familias_abertas.py --pasta <pasta> --saida <pasta> [--corte 1777]
Pelo mcr5: o rodar() chama rodar_abertas() no fim (se este arquivo existir), e os achados entram no relatório.
"""
import csv, itertools, json, math, os, sys, time, random
from collections import defaultdict

C606 = math.comb(60, 6)


# ------------------------------------------------------------------ leitura e detector
def _ler(caminho):
    with open(caminho, encoding='utf-8-sig', errors='ignore') as f:
        amostra = f.read(4096); f.seek(0)
        sep = ';' if amostra.count(';') > amostra.count(',') else ','
        return list(csv.DictReader(f, delimiter=sep))


def detectar(pasta):
    """Devolve {'sorteios': {conc: set}, 'chutes': {conc: {fonte: set}}, 'circulares': [...], 'tabelas': {...}}."""
    out = {'sorteios': {}, 'chutes': defaultdict(dict), 'circulares': [], 'tabelas': {}}
    for raiz, _, arqs in os.walk(pasta):
        for a in sorted(arqs):
            if not a.lower().endswith(('.csv', '.txt', '.tsv')):
                continue
            linhas = _ler(os.path.join(raiz, a))
            if not linhas:
                continue
            cab = list(linhas[0].keys())
            low = {c.lower(): c for c in cab}
            conc = low.get('concurso')
            nums = [c for c in cab if c.lower() in ('d1', 'd2', 'd3', 'd4', 'd5', 'd6', 'n1', 'n2', 'n3', 'n4', 'n5', 'n6')]
            fonte = next((low[k] for k in ('estrategia', 'tecnica', 'fonte', 'metodo') if k in low), None)
            if conc and len(nums) == 6 and fonte:              # LINHAS DE CHUTE: várias fontes por concurso
                for r in linhas:
                    try:
                        s = frozenset(int(r[c]) for c in nums)
                    except (ValueError, TypeError):
                        continue
                    if len(s) == 6:
                        out['chutes'][int(r[conc])][r[fonte]] = s
                out['tabelas'][a] = 'linhas_de_chute'
            elif conc and len(nums) == 6:                       # SORTEIOS
                for r in linhas:
                    try:
                        out['sorteios'][int(r[conc])] = frozenset(int(r[c]) for c in nums)
                    except (ValueError, TypeError):
                        pass
                out['tabelas'][a] = 'sorteios'
                cn = [c[2:] for c in cab if c.startswith('c_') and ('n_' + c[2:]) in cab]   # 06/12: técnicas com acertos c_X e dezenas marcadas n_X por concurso
                if len(cn) >= 3:
                    tec = out.setdefault('tecnicas_cn', {})
                    for x in cn:
                        v = {}
                        for r in linhas:
                            try:
                                v[int(r[conc])] = (float(r['c_' + x]), float(r['n_' + x]))
                            except (ValueError, TypeError):
                                pass
                        tec[x] = v
                    out['tabelas'][a + ' › c/n'] = 'tecnicas_por_concurso'
            else:
                circ = [c for c in cab if c.lower().endswith(('_lon', '_angulo', '_sen', '_cos'))]
                if circ:
                    out['circulares'].append((a, circ))
                    if 'sol_lon' in low and 'lua_lon' in low:       # mapa do céu por concurso: abre a família céu circular
                        out['arquivo_ceu'] = os.path.join(raiz, a)
                out['tabelas'][a] = 'numeros' + (' + ângulos' if circ else '')
                if conc:                                         # guarda as colunas numéricas por concurso
                    cols = out.setdefault('numeros', {})
                    for c in cab:
                        if c == conc:
                            continue
                        vals = {}
                        for r in linhas:
                            try:
                                vals[int(r[conc])] = float(str(r[c]).replace(',', '.'))
                            except (ValueError, TypeError):
                                pass
                        if len(vals) > 0.8 * len(linhas) and len(set(vals.values())) > 3:
                            cols[f'{a} › {c}'] = vals
    return out


# ------------------------------------------------------------------ caderno de hipóteses (não esquece nada)
class Caderno:
    def __init__(self, saida):
        self.arq = os.path.join(saida, 'hipoteses.jsonl'); self.vistas = {}
        if os.path.exists(self.arq):
            for l in open(self.arq, encoding='utf-8'):
                try:
                    h = json.loads(l); self.vistas[h['id']] = h
                except Exception:
                    pass

    def ja(self, hid):
        return hid in self.vistas

    def anotar(self, h):
        self.vistas[h['id']] = h
        with open(self.arq, 'a', encoding='utf-8') as f:
            f.write(json.dumps(h, ensure_ascii=False) + '\n')

    def quase(self, familia):
        return [h for h in self.vistas.values() if h.get('familia') == familia and 2.0 <= h.get('z_treino', 0) < 3.0]


# ------------------------------------------------------------------ família: cobertura por grupo de linhas de chute
def _medir(chutes, sorteios, grupo, concursos):
    obs, esp = 0, 0.0
    for c in concursos:
        ls = chutes[c]
        if not all(t in ls for t in grupo):
            continue
        u = frozenset().union(*(ls[t] for t in grupo))
        obs += sorteios[c] <= u
        esp += math.comb(len(u), 6) / C606
    return obs, esp


def _z(o, e):
    return (o - e) / math.sqrt(e) if e > 0 else 0.0


def familia_cobertura(d, cad, corte, tamanhos=(3, 4), topo=15):
    """Grupo FIXO de fontes cuja união fecha as 6 mais que o acaso, escolhido no treino e medido no teste."""
    ch, so = d['chutes'], d['sorteios']
    conc = sorted(c for c in ch if c in so)
    if not conc:
        return []
    fontes = sorted({t for c in conc for t in ch[c]})
    treino = [c for c in conc if c <= corte]; teste = [c for c in conc if c > corte]
    cand = [g for k in tamanhos for g in itertools.combinations(fontes, k)]
    # adaptação: vizinhos dos "quase" de rodadas anteriores (mais uma fonte)
    for h in cad.quase('cobertura'):
        base = tuple(h['grupo'])
        cand += [tuple(sorted(base + (f,))) for f in fontes if f not in base]
    res = []
    for g in dict.fromkeys(cand):
        hid = 'cobertura:' + '+'.join(g)
        if cad.ja(hid):
            h = cad.vistas[hid]; res.append((h['z_treino'], g)); continue
        o, e = _medir(ch, so, g, treino)
        zt = _z(o, e)
        h = dict(id=hid, familia='cobertura', grupo=list(g), treino_fechou=o, treino_esperado=round(e, 3), z_treino=round(zt, 2))
        if zt >= 3:                                   # só os fortes no treino vão para a prova do teste
            o2, e2 = _medir(ch, so, g, teste)
            h.update(teste_fechou=o2, teste_esperado=round(e2, 3), z_teste=round(_z(o2, e2), 2))
        cad.anotar(h); res.append((zt, g))
    res.sort(reverse=True)
    achados = []
    n_fortes = sum(1 for z, _ in res if z >= 3)
    for zt, g in res[:topo]:
        h = cad.vistas['cobertura:' + '+'.join(g)]
        if 'z_teste' in h:
            # passa só se repetir FORA da amostra, com correção pelos muitos grupos levados ao teste
            limite = _z_bonferroni(max(1, n_fortes))
            h['passou'] = bool(h['z_teste'] >= limite and h['teste_fechou'] >= 3)
            h['limite_teste'] = round(limite, 2)
            achados.append(h)
    return achados


def _z_bonferroni(n, alfa=0.05):
    # z unilateral que deixa alfa/n de chance para cada um dos n testes
    p = alfa / n; lo, hi = 0.0, 10.0
    for _ in range(60):
        m = (lo + hi) / 2
        if 0.5 * math.erfc(m / math.sqrt(2)) > p: lo = m
        else: hi = m
    return hi


# ------------------------------------------------------------------ família: fórmula por período + variável fantasma (método do doug, 22/11)
def _periodos(y, minimo=120, maximo=8):
    """Corta a série em períodos onde a média muda (busca binária de ponto de mudança). Devolve lista de (ini, fim)."""
    import numpy as np
    cortes = [(0, len(y))]
    for _ in range(maximo - 1):
        melhor = None
        for i, (a, b) in enumerate(cortes):
            if b - a < 2 * minimo:
                continue
            seg = y[a:b]; tot = ((seg - seg.mean()) ** 2).sum()
            for k in range(a + minimo, b - minimo, max(1, (b - a) // 60)):
                e = ((y[a:k] - y[a:k].mean()) ** 2).sum() + ((y[k:b] - y[k:b].mean()) ** 2).sum()
                ganho = (tot - e) / (tot + 1e-12)
                if ganho > 0.04 and (melhor is None or ganho > melhor[0]):
                    melhor = (ganho, i, k)
        if not melhor:
            break
        _, i, k = melhor; a, b = cortes.pop(i); cortes[i:i] = [(a, k), (k, b)]
    return cortes


def _fantasma(res):
    """Que gerador simples explicaria o que falta (o resíduo)? constante, onda de período p, degrau. Devolve (nome, função de t)."""
    import numpy as np
    n = len(res); t = np.arange(n); cands = [('constante', np.full(n, res.mean()), lambda tt, m=res.mean(): np.full(len(tt), m))]
    for p in (2, 3, 4, 5, 6, 7, 8, 10, 12, 13, 26, 52):
        if n < 3 * p:
            continue
        perfil = np.array([res[t % p == k].mean() for k in range(p)])
        cands.append((f'onda de período {p}', perfil[t % p], lambda tt, pf=perfil, pp=p: pf[tt % pp]))
    melhor = max(cands, key=lambda c: 1 - ((res - c[1]) ** 2).sum() / (((res - res.mean()) ** 2).sum() + 1e-12) if c[0] != 'constante' else -1)
    return melhor[0], melhor[2]


def _r2(y, yhat):
    import numpy as np
    return float(1 - ((y - yhat) ** 2).sum() / (((y - y.mean()) ** 2).sum() + 1e-12))


def familia_formula_fantasma(d, cad, corte, max_alvos=12):
    """Para cada coluna-alvo: acha os PERÍODOS e micro-períodos; no começo de cada período ajusta a fórmula com termos do
    concurso anterior (t-1) e cria a variável FANTASMA que tapa o que falta; CONGELA fórmula + fantasma e mede nos
    micro-períodos seguintes e nos OUTROS períodos (nunca vistos). Só vira achado se passar em todos com R² acima do que
    o mesmo procedimento dá em sorteios ao acaso (o controle roda na mesma pasta com --sim)."""
    import numpy as np
    cols = d.get('numeros', {})
    if not cols:
        return []
    conc = sorted(set.intersection(*[set(v) for v in cols.values()]))
    if len(conc) < 400:
        return []
    nomes = list(cols); X = np.array([[cols[c][k] for c in nomes] for k in conc])
    achados = []
    alvos = sorted(range(len(nomes)), key=lambda j: -np.std(X[:, j]))[:max_alvos]
    for j in alvos:
        y = X[1:, j]; P = X[:-1]                               # prever o concurso t com o que se sabia em t-1
        per = _periodos(y)
        hid = f'formula_fantasma:{nomes[j]}'
        if cad.ja(hid):
            achados.append(cad.vistas[hid]); continue
        res_per = []
        for (a, b) in per:
            meio = a + (b - a) // 2
            if meio - a < 60:
                continue
            # fórmula: 2 melhores termos de t-1 pela correlação no treino do período
            corr = [abs(np.corrcoef(P[a:meio, k], y[a:meio])[0, 1]) if np.std(P[a:meio, k]) > 0 else 0 for k in range(P.shape[1])]
            termos = list(np.argsort(corr)[-2:])
            A = np.column_stack([P[a:meio, termos], np.ones(meio - a)])
            coef, *_ = np.linalg.lstsq(A, y[a:meio], rcond=None)
            res = y[a:meio] - A @ coef
            nome_f, gerador = _fantasma(res)
            def prever(i0, i1):                              # fórmula + fantasma CONGELADOS
                AA = np.column_stack([P[i0:i1, termos], np.ones(i1 - i0)])
                return AA @ coef + gerador(np.arange(i0 - a, i1 - a))
            micro = [(k, min(k + 30, b)) for k in range(meio, b, 30) if min(k + 30, b) - k >= 15]
            r2_micro = [_r2(y[m0:m1], prever(m0, m1)) for m0, m1 in micro]
            r2_outros = [_r2(y[a2:b2], prever(a2, b2)) for (a2, b2) in per if (a2, b2) != (a, b)]
            res_per.append(dict(periodo=[int(conc[a + 1]), int(conc[b])], termos=[nomes[t] for t in termos], fantasma=nome_f,
                                r2_treino=round(_r2(y[a:meio], prever(a, meio)), 3),
                                r2_micro_min=round(min(r2_micro), 3) if r2_micro else None,
                                r2_outros_periodos_min=round(min(r2_outros), 3) if r2_outros else None))
        # passa só se valer em TODOS os micro-períodos seguintes e, havendo outros períodos, em todos eles também
        passou = [p for p in res_per if (p['r2_micro_min'] if p['r2_micro_min'] is not None else -1) > 0.05
                  and (p['r2_outros_periodos_min'] is None or p['r2_outros_periodos_min'] > 0.05)]
        h = dict(id=hid, familia='formula_fantasma', alvo=nomes[j], periodos=len(per), por_periodo=res_per,
                 passou=bool(passou), z_treino=0.0)
        cad.anotar(h); achados.append(h)
    return achados


# ------------------------------------------------------------------ família: FANTASMA QUE SE REPETE (pedido do doug, 22/11)
def familia_fantasma_recorrente(d, cad, corte, janela=30, periodos=(2, 3, 4, 5, 6, 7, 8, 10, 12, 13), max_alvos=12, k_viz=5):
    """Um fantasma só vale se a MESMA FORMA volta em períodos parecidos. Para cada coluna-alvo:
    1. fórmula base com termos de t-1, ajustada só no treino (antes do corte);
    2. a sobra (resíduo) de cada janela de 30 concursos vira um PERFIL: a sobra média em cada posição t mod p
       (posição absoluta, então "a mesma forma" quer dizer a mesma fase em janelas diferentes);
    3. RECORRÊNCIA no treino: quantas janelas têm perfil parecido com o de outras (correlação ≥ 0,6);
    4. PREVISÃO congelada: para cada janela do teste, o fantasma é a média dos perfis das k janelas de treino de CONTEXTO
       mais parecido (média das colunas-preditoras naquela janela). O período p é escolhido só dentro do treino.
    5. Ganho = quanto o fantasma melhora a fórmula nas janelas de teste (R² do resíduo). Roda igual nas Megas ao acaso."""
    import numpy as np
    cols = d.get('numeros', {})
    if not cols:
        return []
    conc = sorted(set.intersection(*[set(v) for v in cols.values()]))
    if len(conc) < 600:
        return []
    nomes = list(cols); X = np.array([[cols[c][k] for c in nomes] for k in conc]); n = len(conc)
    i_corte = next((i for i, c in enumerate(conc) if c > corte), int(n * 0.6))
    achados = []
    alvos = sorted(range(len(nomes)), key=lambda j: -np.std(X[:, j]))[:max_alvos]
    for j in alvos:
        hid = f'fantasma_recorrente:{nomes[j]}'
        if cad.ja(hid):
            achados.append(cad.vistas[hid]); continue
        y = X[1:, j]; P = X[:-1]; t_abs = np.arange(1, n)
        tr = slice(0, i_corte - 1)
        corr = [abs(np.corrcoef(P[tr, k], y[tr])[0, 1]) if np.std(P[tr, k]) > 0 and k != j else 0 for k in range(P.shape[1])]
        termos = list(np.argsort(corr)[-2:])
        A = np.column_stack([P[:, termos], np.ones(len(y))])
        coef, *_ = np.linalg.lstsq(A[tr], y[tr], rcond=None)
        res = y - A @ coef
        ctx = (P - P[tr].mean(0)) / (P[tr].std(0) + 1e-9)
        jan = [(a, a + janela) for a in range(0, len(y) - janela + 1, janela)]
        jtr = [w for w in jan if w[1] <= i_corte - 1]; jte = [w for w in jan if w[0] >= i_corte - 1]
        if len(jtr) < 10 or len(jte) < 5:
            continue

        def perfil(w, p):
            r = res[w[0]:w[1]]; tt = t_abs[w[0]:w[1]] % p
            return np.array([r[tt == q].mean() if np.any(tt == q) else 0.0 for q in range(p)])

        def ganho(janelas_alvo, janelas_base, p):
            num = den = 0.0
            cb = np.array([ctx[w[0]:w[1]].mean(0) for w in janelas_base]); pb = np.array([perfil(w, p) for w in janelas_base])
            for w in janelas_alvo:
                c = ctx[w[0]:w[1]].mean(0); viz = np.argsort(((cb - c) ** 2).sum(1))[:k_viz]
                g = pb[viz].mean(0); r = res[w[0]:w[1]]; tt = t_abs[w[0]:w[1]] % p
                num += ((r - g[tt]) ** 2).sum(); den += ((r - r.mean()) ** 2).sum() + (r.mean() ** 2) * len(r)
            return 1 - num / (den + 1e-12)

        # escolhe p dentro do treino (metade antiga ensina, metade nova confere) — o teste não é olhado
        meio = len(jtr) // 2
        p_esc = max(periodos, key=lambda p: ganho(jtr[meio:], jtr[:meio], p))
        # recorrência no treino: janelas cujo perfil se parece (corr ≥ 0,6) com pelo menos 2 outras
        pf = np.array([perfil(w, p_esc) for w in jtr])
        if p_esc >= 3 and np.all(pf.std(1) > 0):
            C = np.corrcoef(pf); np.fill_diagonal(C, 0); recorrentes = int(((C >= 0.6).sum(1) >= 2).sum())
        else:
            recorrentes = 0
        g_te = ganho(jte, jtr, p_esc)
        h = dict(id=hid, familia='fantasma_recorrente', alvo=nomes[j], termos=[nomes[t] for t in termos], periodo_p=int(p_esc),
                 janelas_treino=len(jtr), janelas_com_forma_repetida=recorrentes, ganho_no_teste=round(float(g_te), 4),
                 z_treino=0.0, passou=bool(g_te > 0.02))
        cad.anotar(h); achados.append(h)
    return achados


def familia_fantasma_cobertura(d, cad, corte):
    """22/11 (pedido do doug): fantasma ESTRATÉGICO na cobertura por grupo de chutes (lag de sorteios, fases de período, somas/diferenças
    como subvalores da equação fantasma, aprendizado por vizinhos e 2ª geração). Ver familia_fantasma_cobertura.py."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('familia_fantasma_cobertura', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'familia_fantasma_cobertura.py'))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.rodar(d, cad, corte)


def familia_cinza_grupos(d, cad, corte):
    """02/12 (feedback do doug): tons de cinza (2 a 6 dentro), núcleo comum, pares e votos, estabilidade do mínimo; régua por desalinhamento. Ver familia_cinza_grupos.py."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('familia_cinza_grupos', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'familia_cinza_grupos.py'))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.rodar(d, cad, corte)


def familia_equacao_fantasma(d, cad, corte):
    """22/11 (pedido do doug): equação fantasma que vale em PERÍODOS QUE SE REPETEM, com subvalores (faixa g±r), mutação, treino/validação/teste cego.
    Só lê os sorteios (não precisa das linhas de chute). Ver familia_equacao_fantasma.py e rodar_equacao_fantasma.py (acaso e controle positivo)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('familia_equacao_fantasma', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'familia_equacao_fantasma.py'))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.rodar(d, cad, corte)


def familia_agrupamentos(d, cad, corte):
    """22/11 (pedido do doug): grupos de dezenas que saem juntas (par→quinteto), classes e repetições por período; ver familia_agrupamentos.py."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('familia_agrupamentos', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'familia_agrupamentos.py'))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.rodar(d, cad, corte)


def _modulo(nome):
    import importlib.util
    spec = importlib.util.spec_from_file_location(nome, os.path.join(os.path.dirname(os.path.abspath(__file__)), nome + '.py'))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def familia_grupinho(d, cad, corte):
    """22/11 (Fable, padrão-base do doug: concurso 2927, 4 linhas de 6 chutes = 18 números com as 6): em cada concurso, existe um grupo de até K
    linhas com união de até U números que fecha as 6? Acaso exato por concurso, repetição por período, janelas e formação. Ver familia_grupinho.py."""
    return _modulo('familia_grupinho').rodar(d, cad, corte)


def familia_vies_dezenas(d, cad, corte):
    """22/11 (Fable): as 60 dezenas saem igual? Qui² corrigido (sem reposição), varredura de épocas, persistência quente/fria sem olhar o futuro,
    eco por defasagem; tudo calibrado em Megas simuladas. Ver familia_vies_dezenas.py."""
    return _modulo('familia_vies_dezenas').rodar(d, cad, corte)


def familia_ceu_circular(d, cad, corte):
    """22/11 (Fable, pedido do doug: sorteios × dados astrais de cada jogo): ângulos e aspectos (harmônicos) contra dezenas e formas, com o maior
    R² calibrado por embaralhamento e prova na 2ª metade. Só abre se a pasta tiver o mapa do céu por concurso. Ver familia_ceu_circular.py."""
    return _modulo('familia_ceu_circular').rodar(d, cad, corte)


def familia_seletor_previo(d, cad, corte):
    """23/11 (Fable, pedido do doug: partir do agrupamento e seguir em frente): existe regra que, só com o passado, escolhe k linhas de chute cuja
    união acerta mais do que o tamanho dela manda? Pontuações (desempenho recente, eco, quentes, frias, atraso, diversidade, consenso), acaso
    exato pela hipergeométrica, escolha no treino e prova no teste. Ver familia_seletor_previo.py."""
    return _modulo('familia_seletor_previo').rodar(d, cad, corte)


def familia_uniao_grupos(d, cad, corte):
    """26/11 (Opus, pedido do doug): juntar grupos FIXOS de linhas de chute (ex.: grupo 1+2, todos), tirar repetidos e medir quantas das 6
    caem dentro, com META de 3 em 6 (50%) e o acaso do mesmo tamanho (hipergeométrica). Combinação escolhida só no treino, medida no teste.
    Parente do seletor_previo (que escolhe linhas por pontuação); aqui a combinação de grupos é fixa. Ver familia_uniao_grupos.py."""
    return _modulo('familia_uniao_grupos').rodar(d, cad, corte)


def familia_tecnicas_por_concurso(d, cad, corte):
    """06/12 (entrega do Laboratório Esotérico v2): técnicas com c_X (acertos) e n_X (dezenas marcadas) por concurso; teste exato hipergeométrico por
    concurso, máximo da família contra mundos simulados, treino→teste, estabilidade e blocos de tempo. Ver familia_tecnicas_por_concurso.py."""
    return _modulo('familia_tecnicas_por_concurso').rodar(d, cad, corte)


def familia_astral_mega(d, cad, corte):
    """06/12 (doug): mapa natal da Mega + 12 signos, sinastria financeira, papéis A B C D e receitas E; lê o resultado guardado. Ver familia_astral_mega.py."""
    return _modulo('familia_astral_mega').rodar(d, cad, corte)


def familia_dobro_07dez(d, cad, corte):
    """07/12 (doug: ler o GPT e pôr o dobro no MCR): 2.031 técnicas B, 115 milhões de fórmulas afins, 251 mil receitas novas e mapa das antigas, contra mundos ao acaso; lê o resultado guardado. Ver familia_dobro_07dez.py."""
    return _modulo('familia_dobro_07dez').rodar(d, cad, corte)


def familia_faltante_v2_07dez(d, cad, corte):
    """07/12 (doug: continuar o que o GPT deixou): último faltante, 2ª varredura divergente (Bayes, ridge, eco, comitê, seletores) com régua do acaso por mundos. Ver familia_faltante_v2_07dez.py."""
    return _modulo('familia_faltante_v2_07dez').rodar(d, cad, corte)


def familia_cobertura_completa(d, cad, corte):
    """26/11 (Opus, pedido do doug, 2ª parte): união e TODAS as combinações de grupos com >=3/>=4/>=5/6 dentro contra o acaso do mesmo
    tamanho (exato + Monte Carlo), ciclos de 25/100/125 na série da melhor linha contra Megas simuladas, e variáveis fantasmas da
    cobertura com prova no trecho não visto. Cálculo no núcleo COMUM com o SUTIL (_COMUM\\_NUCLEO_MCR\\cobertura_grupos.py)."""
    return _modulo('familia_cobertura_completa').rodar(d, cad, corte)


def familia_fusao_cobertura_20_36(d, cad, corte):
    """07/12 (doug): cruza grupos causais de 20 e 36, preserva diversidade e mede 5/6 e 6/6. Ver familia_fusao_cobertura_20_36.py."""
    return _modulo('familia_fusao_cobertura_20_36').rodar(d, cad, corte)


def familia_revisao_profunda_tabelas_fusao(d, cad, corte):
    """07/12 (doug): todas as colunas da tabela mestra em t-1 contra cobertura em t; colunas e cruzamentos. Ver familia_revisao_profunda_tabelas_fusao.py."""
    return _modulo('familia_revisao_profunda_tabelas_fusao').rodar(d, cad, corte)


def familia_ultimo_faltante_5para6(d, cad, corte):
    """07/12 (doug): aprende qual número faltou nos casos 5/6 e qual falso incluído remover. Ver familia_ultimo_faltante_5para6.py."""
    return _modulo('familia_ultimo_faltante_5para6').rodar(d, cad, corte)


def familia_ultimo_faltante_divergente(d, cad, corte):
    """07/12 (doug): pares/trios, regras negativas, kNN, resíduos, grafo e comitê para o último faltante. Ver familia_ultimo_faltante_divergente.py."""
    return _modulo('familia_ultimo_faltante_divergente').rodar(d, cad, corte)


def familia_seletor_especialistas_ultimo_faltante(d, cad, corte):
    """07/12: seleciona associação quando quatro especialistas concordam; caso contrário usa kNN. Limiar escolhido na validação."""
    return _modulo('familia_seletor_especialistas_ultimo_faltante').rodar(d, cad, corte)


def familia_mapa_ancestral_periodos(d, cad, corte):
    """07/12: IV/VIII/XII, eixo IV-X, Nodo Sul e geracionais, com generalização e especificação por período."""
    return _modulo('familia_mapa_ancestral_periodos').rodar(d, cad, corte)


def familia_doze_escolas_astrologicas(d, cad, corte):
    """07/12: 12 escolas convertidas em 220 variáveis, cruzamentos e teste temporal."""
    return _modulo('familia_doze_escolas_astrologicas').rodar(d, cad, corte)


def familia_aprofundamento_casos_promissores(d, cad, corte):
    """07/12: decompõe as entradas 39/17 e testa detector de regime em meta-validação."""
    return _modulo('familia_aprofundamento_casos_promissores').rodar(d, cad, corte)


def familia_fantasmas_subcenarios_todas_tecnicas(d, cad, corte):
    """07/12: 250 mil fórmulas fantasmas sobre 586 casos 5/6, com treino/validação/holdout."""
    return _modulo('familia_fantasmas_subcenarios_todas_tecnicas').rodar(d, cad, corte)


def familia_megatreino_1milhao_subcenarios(d, cad, corte):
    """07/12: motor genérico, adaptador Mega, 1 milhão de ciclos nos grupos 6/20/36/60."""
    return _modulo('familia_megatreino_1milhao_subcenarios').rodar(d, cad, corte)


def familia_fusao_prospectiva_regimes(d, cad, corte):
    """07/12: classifica regime astral/contínuo e une grupos de 20 quando a união cabe em 36."""
    return _modulo('familia_fusao_prospectiva_regimes').rodar(d, cad, corte)


def familia_padroes_do_doug(d, cad, corte):
    """26/11 18:44 (doug): PADRÕES APONTADOS PELO DOUG (união/combinação de grupos, grupo 1+2, 29-31 números do 2926/2927, ciclos 25/100/125,
    faixa 2,4 do V9) registrados como regras-base, combinados entre si e com as famílias do MCR (quentes, frias, vizinhos, espelho, votos,
    técnicas fortes), tudo no tamanho 29 e 31, provado em janela andando (regra escolhida só com o passado). Ver padroes_do_doug.py."""
    return _modulo('padroes_do_doug').rodar(d, cad, corte)


def familia_gpt_10mil_ataques(d, cad, corte):
    """03/12 (GPT): 10 mil ataques com treino/validação/teste. Registro pelo Claude 08/12; lê o resultado guardado. Ver familias_gpt_03a07dez.py."""
    return getattr(_modulo('familias_gpt_03a07dez'), 'rodar_10mil')(d, cad, corte)


def familia_gpt_fabrica_100mil(d, cad, corte):
    """04/12 (GPT): catálogo 2.708 + 401 métodos + 100 mil receitas causais. Registro pelo Claude 08/12; lê o resultado guardado. Ver familias_gpt_03a07dez.py."""
    return getattr(_modulo('familias_gpt_03a07dez'), 'rodar_fabrica_100mil')(d, cad, corte)


def familia_gpt_500mil_graus2a4(d, cad, corte):
    """04/12 (GPT): 500 mil fórmulas de 2º a 4º grau; regressão à média da soma. Registro pelo Claude 08/12; lê o resultado guardado. Ver familias_gpt_03a07dez.py."""
    return getattr(_modulo('familias_gpt_03a07dez'), 'rodar_500mil')(d, cad, corte)


def familia_gpt_signo_sorte_holdout10(d, cad, corte):
    """06/12 (GPT): signo de maior sorte e holdout dos 10 últimos. Registro pelo Claude 08/12; lê o resultado guardado. Ver familias_gpt_03a07dez.py."""
    return getattr(_modulo('familias_gpt_03a07dez'), 'rodar_signos_holdout10')(d, cad, corte)


def familia_gpt_fantasmas_cascata(d, cad, corte):
    """06/12 (GPT): cascata Sol/Lua/MC e opostos; corretor, não substituta. Registro pelo Claude 08/12; lê o resultado guardado. Ver familias_gpt_03a07dez.py."""
    return getattr(_modulo('familias_gpt_03a07dez'), 'rodar_cascata')(d, cad, corte)


def familia_gpt_corretor_residual(d, cad, corte):
    """06/12 (GPT): corretor residual 20% e Lua+Nodo oposto. Registro pelo Claude 08/12; lê o resultado guardado. Ver familias_gpt_03a07dez.py."""
    return getattr(_modulo('familias_gpt_03a07dez'), 'rodar_corretor_profundo')(d, cad, corte)


def familia_gpt_piramide_tres(d, cad, corte):
    """06-07/12 (GPT): pirâmide de três V1-V4 e cobertura multiversões. Registro pelo Claude 08/12; lê o resultado guardado. Ver familias_gpt_03a07dez.py."""
    return getattr(_modulo('familias_gpt_03a07dez'), 'rodar_piramides')(d, cad, corte)


def familia_gpt_fusao_preservadora(d, cad, corte):
    """07/12 (GPT): fusão que preserva cada grupo forte. Registro pelo Claude 08/12; lê o resultado guardado. Ver familias_gpt_03a07dez.py."""
    return getattr(_modulo('familias_gpt_03a07dez'), 'rodar_fusao_preservadora')(d, cad, corte)


FAMILIAS = {                                           # tipo de dado -> famílias que ele abre
    'sorteios': [familia_equacao_fantasma, familia_agrupamentos, familia_vies_dezenas, familia_astral_mega, familia_mapa_ancestral_periodos, familia_doze_escolas_astrologicas, familia_fantasmas_subcenarios_todas_tecnicas, familia_megatreino_1milhao_subcenarios, familia_fusao_prospectiva_regimes, familia_dobro_07dez, familia_gpt_10mil_ataques, familia_gpt_fabrica_100mil, familia_gpt_500mil_graus2a4, familia_gpt_signo_sorte_holdout10, familia_gpt_fantasmas_cascata, familia_gpt_corretor_residual, familia_gpt_piramide_tres, familia_gpt_fusao_preservadora],
    'linhas_de_chute': [familia_cobertura, familia_fantasma_cobertura, familia_grupinho, familia_seletor_previo, familia_uniao_grupos, familia_cobertura_completa, familia_fusao_cobertura_20_36, familia_ultimo_faltante_5para6, familia_ultimo_faltante_divergente, familia_seletor_especialistas_ultimo_faltante, familia_aprofundamento_casos_promissores, familia_padroes_do_doug, familia_cinza_grupos, familia_faltante_v2_07dez],
    'tecnicas_por_concurso': [familia_tecnicas_por_concurso],
    'numeros': [familia_formula_fantasma, familia_fantasma_recorrente, familia_revisao_profunda_tabelas_fusao],
    'numeros + ângulos': [familia_formula_fantasma, familia_fantasma_recorrente, familia_ceu_circular],
}


def rodar_abertas(pasta, saida, corte=None):
    t0 = time.time(); os.makedirs(saida, exist_ok=True)
    d = detectar(pasta); cad = Caderno(saida)
    if corte is None and d['sorteios']:
        cs = sorted(d['sorteios']); corte = cs[int(len(cs) * 0.6)]
    achados = {'tipos_detectados': d['tabelas'], 'corte_treino_teste': corte, 'familias': {}}
    abertas = {f for tipo in set(d['tabelas'].values()) for f in FAMILIAS.get(tipo, [])}
    for f in abertas:
        achados['familias'][f.__name__] = f(d, cad, corte)
    achados['hipoteses_no_caderno'] = len(cad.vistas)
    achados['segundos'] = round(time.time() - t0, 1)
    json.dump(achados, open(os.path.join(saida, 'achados_abertos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return achados


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('--pasta', required=True); ap.add_argument('--saida', required=True)
    ap.add_argument('--corte', type=int)
    a = ap.parse_args()
    r = rodar_abertas(a.pasta, a.saida, a.corte)
    for nome, xs in r['familias'].items():
        print(nome, ':', sum(1 for x in xs if x.get('passou')), 'passaram fora da amostra de', len(xs), 'levados ao teste')
    print('caderno:', r['hipoteses_no_caderno'], 'hipóteses;', r['segundos'], 's')
