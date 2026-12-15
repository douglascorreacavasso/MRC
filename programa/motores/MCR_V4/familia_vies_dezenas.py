# -*- coding: utf-8 -*-
"""MCR · família VIÉS DAS DEZENAS POR ÉPOCA E PERSISTÊNCIA (Claude Fable, 22/11/2026). Infraestrutura do Claude, fora do Nerael.

Pergunta: as 60 dezenas saem todas com a mesma frequência? E o que saiu mais (ou menos) no passado continua saindo mais
(ou menos) depois? É a única forma física de um sorteio de bolas fugir do acaso (bola, globo ou jogo de bolas diferente).

O que faz:
  1. Qui-quadrado CORRIGIDO para sorteio sem reposição (a conta comum, soma (O−E)²/E, subestima: o certo divide por
     n·p·(1−p)·V/(V−1), que segue qui² com V−1 graus). Tudo, metades e blocos.
  2. VARREDURA DE ÉPOCAS: todas as janelas de vários tamanhos; fica com a mais estranha e mede a chance disso acontecer
     por acaso refazendo a varredura INTEIRA em Megas simuladas (não vale olhar muitos blocos e mostrar o melhor).
  3. PERSISTÊNCIA sem olhar o futuro: em cada concurso, as dezenas mais quentes e mais frias ATÉ o concurso anterior
     (várias janelas); conta os acertos delas no concurso. Quente menos frio, com a régua exata; o máximo entre as
     configurações é calibrado em Megas simuladas.
  4. LISTA CONGELADA: as quentes e frias de hoje ficam gravadas para conferir nos concursos que ainda não aconteceram.
  5. CONTROLE POSITIVO: Megas simuladas com viés plantado (algumas bolas com chance maior) medem o que ele enxerga.
Tamanho do efeito sempre junto: viés pequeno não ajuda a apostar."""
import math

import numpy as np

JANELAS = (0, 1000, 500, 200, 100, 50)          # 0 = toda a história até o concurso anterior
TOPOS = (6, 18)
LARGURAS = (300, 500, 1000, 1500)


def matriz(sorteios, V=60):
    conc = sorted(sorteios)
    M = np.zeros((len(conc), V), np.int8)
    for i, c in enumerate(conc):
        for d in sorteios[c]:
            M[i, d - 1] = 1
    return conc, M


def _sf_qui2(x, k):
    try:
        from scipy import stats
        return float(stats.chi2.sf(x, k))
    except Exception:
        z = ((x / k) ** (1 / 3) - (1 - 2 / (9 * k))) / math.sqrt(2 / (9 * k))
        return 0.5 * math.erfc(z / math.sqrt(2))


def qui2(M, a=0, b=None, k=6):
    b = M.shape[0] if b is None else b
    V = M.shape[1]
    p = k / V
    t = M[a:b].sum(0).astype(float)
    m = b - a
    return float(((t - m * p) ** 2).sum() / (m * p * (1 - p) * V / (V - 1)))


def varredura(M, k=6):
    """menor p entre todas as janelas (larguras fixas, passo 100) e onde ela fica."""
    n, V = M.shape
    cum = np.vstack([np.zeros((1, V)), np.cumsum(M, axis=0)])
    p = k / V
    melhor = (1.0, 0, n, 0.0)
    for w in LARGURAS + (n // 2,):
        if w >= n:
            continue
        ini = np.arange(0, n - w + 1, 100)
        t = cum[ini + w] - cum[ini]
        x = ((t - w * p) ** 2).sum(1) / (w * p * (1 - p) * V / (V - 1))
        j = int(np.argmax(x))
        pv = _sf_qui2(float(x[j]), V - 1)
        if pv < melhor[0]:
            melhor = (pv, int(ini[j]), int(ini[j] + w), float(x[j]))
    return melhor


def persistencia(M, ini=300, k=6, desempate=None):
    """z de (acertos das quentes − acertos das frias), sem olhar o futuro, para cada janela e topo."""
    n, V = M.shape
    cum = np.vstack([np.zeros((1, V), np.int32), np.cumsum(M, axis=0, dtype=np.int32)])
    des = desempate if desempate is not None else (np.arange(V) * 7919 % V) / (10.0 * V)
    idx = np.arange(ini, n)
    res = {}
    for W in JANELAS:
        f = cum[idx] - (cum[np.maximum(idx - W, 0)] if W else 0)        # frequência nos W concursos antes de idx (sem ele)
        ordem = np.argsort(f + des, axis=1, kind='stable')
        alvo = M[idx]
        for t in TOPOS:
            hf = np.take_along_axis(alvo, ordem[:, :t], axis=1).sum()
            hq = np.take_along_axis(alvo, ordem[:, -t:], axis=1).sum()
            m = len(idx)
            esp = m * k * t / V
            sd1 = math.sqrt(m * k * (t / V) * (1 - t / V) * (V - k) / (V - 1))
            sdd = math.sqrt(m * 2 * k * (t / V) * (V - k) / (V - 1))
            res[(W, t)] = dict(janela=W, topo=t, concursos=m, quentes=int(hq), frias=int(hf), esperado=round(esp, 1),
                               z_quentes=round((hq - esp) / sd1, 2), z_frias=round((hf - esp) / sd1, 2), z_diferenca=round((hq - hf) / sdd, 2),
                               ganho_relativo_quentes=round(hq / esp - 1, 4), ganho_relativo_frias=round(hf / esp - 1, 4))
    return res


def simular(n, rng, V=60, k=6, pesos=None, de=0):
    """Mega justa; com 'pesos' (chance relativa por dezena) a partir do concurso 'de', vira Mega com viés plantado."""
    M = np.zeros((n, V), np.int8)
    u = rng.random((n, V))
    if pesos is not None:
        g = -np.log(-np.log(u))                                          # Gumbel: os k maiores de log(peso)+g = amostra sem reposição
        g[de:] += np.log(pesos)
        u = g
    cols = np.argpartition(-u, k, axis=1)[:, :k]
    M[np.arange(n)[:, None], cols] = 1
    return M


def uma_rodada(M):
    pv, a, b, x = varredura(M)
    per = persistencia(M)
    zmax = max(abs(v['z_diferenca']) for v in per.values())
    h = M.shape[0] // 2
    r_met = float(np.corrcoef(M[:h].sum(0), M[h:].sum(0))[0, 1])
    return dict(qui2_tudo=qui2(M), varredura_p=pv, varredura_janela=(a, b), varredura_qui2=x, persistencia=per, persistencia_zmax=zmax, r_metades=r_met)


def estudar(sorteios, sims=300, semente=2211, plantadas=40):
    conc, M = matriz(sorteios)
    n, V = M.shape
    rng = np.random.default_rng(semente)
    real = uma_rodada(M)
    S = [uma_rodada(simular(n, rng)) for _ in range(sims)]
    p_var = (sum(1 for s in S if s['varredura_p'] <= real['varredura_p']) + 1) / (sims + 1)
    p_per = (sum(1 for s in S if s['persistencia_zmax'] >= real['persistencia_zmax']) + 1) / (sims + 1)
    p_tudo = (sum(1 for s in S if s['qui2_tudo'] >= real['qui2_tudo']) + 1) / (sims + 1)
    a, b = real['varredura_janela']
    h = n // 2
    blocos = []
    for i in range(0, n, 500):
        j = min(n, i + 500)
        if j - i >= 200:
            x = qui2(M, i, j)
            blocos.append(dict(de=conc[i], ate=conc[j - 1], qui2=round(x, 1), p=round(_sf_qui2(x, V - 1), 4)))
    t = M.sum(0)
    z = (t - n * 0.1) / math.sqrt(n * 0.09)
    o = np.argsort(z)
    tj = M[a:b].sum(0)
    zj = (tj - (b - a) * 0.1) / math.sqrt((b - a) * 0.09)
    oj = np.argsort(zj)
    # lista congelada para conferir no futuro (frequência em toda a história e nos últimos 1000)
    cong = {}
    des = (np.arange(V) * 7919 % V) / (10.0 * V)
    for nome, f in (('toda_a_historia', M.sum(0)), ('ultimos_1000', M[-1000:].sum(0))):
        od = np.argsort(f + des, kind='stable')
        cong[nome] = dict(quentes_18=sorted(int(i + 1) for i in od[-18:]), frias_18=sorted(int(i + 1) for i in od[:18]),
                          quentes_6=sorted(int(i + 1) for i in od[-6:]), frias_6=sorted(int(i + 1) for i in od[:6]))
    # controle positivo: viés plantado na 2ª metade em 6 dezenas
    poder = []
    for forca in (0.05, 0.10, 0.20, 0.30):
        pes = np.ones(V)
        pes[[4, 9, 26, 36, 45, 52]] = 1 + forca
        v_ok = p_ok = 0
        lim_v = float(np.quantile([s['varredura_p'] for s in S], 0.05))
        lim_p = float(np.quantile([s['persistencia_zmax'] for s in S], 0.95))
        for _ in range(plantadas):
            r = uma_rodada(simular(n, rng, pesos=pes, de=h))
            v_ok += r['varredura_p'] <= lim_v
            p_ok += r['persistencia_zmax'] >= lim_p
        poder.append(dict(vies_plantado_em_6_dezenas=forca, onde='2ª metade', megas=plantadas, varredura_achou=round(v_ok / plantadas, 2), persistencia_achou=round(p_ok / plantadas, 2)))
    per = sorted(real['persistencia'].values(), key=lambda v: -abs(v['z_diferenca']))
    return dict(concursos=n, primeiro=conc[0], ultimo=conc[-1],
                qui2_tudo=dict(valor=round(real['qui2_tudo'], 1), graus=V - 1, p_formula=round(_sf_qui2(real['qui2_tudo'], V - 1), 5), p_simuladas=round(p_tudo, 4)),
                metades=[dict(de=conc[0], ate=conc[h - 1], qui2=round(qui2(M, 0, h), 1), p=round(_sf_qui2(qui2(M, 0, h), V - 1), 5)),
                         dict(de=conc[h], ate=conc[-1], qui2=round(qui2(M, h, n), 1), p=round(_sf_qui2(qui2(M, h, n), V - 1), 5))],
                blocos_de_500=blocos,
                varredura=dict(janela_mais_estranha=[conc[a], conc[b - 1]], qui2=round(real['varredura_qui2'], 1), p_da_janela=float(f"{real['varredura_p']:.2e}"),
                               p_do_procedimento_inteiro=round(p_var, 4), simuladas=sims,
                               dezenas_que_mais_sairam_na_janela=[dict(dezena=int(i + 1), vezes=int(tj[i]), esperado=round((b - a) * 0.1, 1), z=round(float(zj[i]), 2)) for i in oj[-6:][::-1]],
                               dezenas_que_menos_sairam_na_janela=[dict(dezena=int(i + 1), vezes=int(tj[i]), esperado=round((b - a) * 0.1, 1), z=round(float(zj[i]), 2)) for i in oj[:6]]),
                historia_toda=dict(mais_sairam=[dict(dezena=int(i + 1), vezes=int(t[i]), z=round(float(z[i]), 2)) for i in o[-6:][::-1]],
                                   menos_sairam=[dict(dezena=int(i + 1), vezes=int(t[i]), z=round(float(z[i]), 2)) for i in o[:6]], esperado=round(n * 0.1, 1)),
                persistencia=dict(configuracoes=per, maior_z=round(real['persistencia_zmax'], 2), p_do_procedimento_inteiro=round(p_per, 4),
                                  simuladas_maior_z_media=round(float(np.mean([s['persistencia_zmax'] for s in S])), 2)),
                correlacao_entre_metades=dict(real=round(real['r_metades'], 3), simuladas_media=round(float(np.mean([s['r_metades'] for s in S])), 3),
                                              p=round((sum(1 for s in S if s['r_metades'] >= real['r_metades']) + 1) / (sims + 1), 4)),
                lista_congelada_para_o_futuro=dict(feita_ate_o_concurso=conc[-1], listas=cong,
                                                   como_conferir='nos concursos depois deste, contar acertos das 18 quentes e das 18 frias; pelo acaso cada lista acerta 1,8 por concurso'),
                controle_plantado=poder)


# ------------------------------------------------------------------ ECO: a dezena que saiu volta a sair L concursos depois?
# Acrescentado pelo Fable depois de ler a 1ª rodada (22/11/2026): a persistência das quentes vinha de uma faixa de
# defasagens (41 a 50 concursos), não das defasagens curtas. Esta ferramenta mede a autocorrelação de cada dezena em
# cada defasagem (as 60 somadas), procura a faixa de 10 defasagens seguidas mais forte e calibra o procedimento inteiro
# em Megas simuladas. Também separa a história em 3 terços (um eco de verdade aparece nos três).
def autocorrelacao(M, L=150, k=6):
    V = M.shape[1]
    p = k / V
    X = M.astype(float) - p
    n = X.shape[0]
    F = np.fft.rfft(X, n=2 * n, axis=0)
    ac = np.fft.irfft((F * np.conj(F)).sum(1), n=2 * n)[:L + 1]
    return ac / ((n - np.arange(L + 1)) * V * p * (1 - p))


def plantar_eco(M, rng, atraso=45, forca=0.1):
    """controle positivo: com chance 'forca', uma dezena do sorteio de 'atraso' concursos antes entra no sorteio atual."""
    M = M.copy()
    for t in range(atraso, M.shape[0]):
        if rng.random() < forca:
            ant = np.flatnonzero(M[t - atraso])
            d = int(rng.choice(ant))
            if not M[t, d]:
                sai = int(rng.choice(np.flatnonzero(M[t])))
                M[t, sai] = 0
                M[t, d] = 1
    return M


def estudar_eco(sorteios, sims=400, semente=2212, L=150, largura=10, plantadas=30):
    conc, M = matriz(sorteios)
    n = M.shape[0]
    rng = np.random.default_rng(semente)
    nucleo = np.ones(largura) / largura

    def medidas(Mx):
        a = autocorrelacao(Mx, L)
        return a, np.convolve(a[1:], nucleo, 'valid')
    a, mm = medidas(M)
    S = [medidas(simular(n, rng)) for _ in range(sims)]
    SA = np.array([s[0] for s in S])
    SM = np.array([s[1] for s in S])
    za = (a - SA.mean(0)) / np.maximum(SA.std(0), 1e-12)
    zm = (mm - SM.mean(0)) / SM.std(0)
    zs = (SM - SM.mean(0)) / SM.std(0)
    j = int(np.argmax(zm))
    p_proc = (np.sum(zs.max(1) >= zm[j]) + 1) / (sims + 1)
    zl = np.abs((SA - SA.mean(0)) / np.maximum(SA.std(0), 1e-12))[:, 1:].max(1)
    jl = int(np.argmax(np.abs(za[1:])) + 1)
    faixas = ((1, 1), (2, 5), (6, 10), (11, 25), (26, 50), (51, 100), (101, 150))
    por_faixa = []
    for lo, hi in faixas:
        r = float(a[lo:hi + 1].mean())
        s = SA[:, lo:hi + 1].mean(1)
        por_faixa.append(dict(defasagens=[lo, hi], real=round(r, 6), simuladas_media=round(float(s.mean()), 6), z=round((r - s.mean()) / s.std(), 2),
                              p=round(float((np.sum(s >= r) + 1) / (sims + 1)), 4)))
    # a faixa mais forte, medida em cada terço da história (com a régua do terço)
    tercos = []
    for q in range(3):
        ia, ib = q * n // 3, (q + 1) * n // 3
        rq = float(autocorrelacao(M[ia:ib], L)[j + 1:j + 1 + largura].mean())
        sq = np.array([float(autocorrelacao(simular(ib - ia, rng), L)[j + 1:j + 1 + largura].mean()) for _ in range(150)])
        tercos.append(dict(de=conc[ia], ate=conc[ib - 1], valor=round(rq, 6), z=round((rq - sq.mean()) / sq.std(), 2)))
    lim = float(np.quantile(zs.max(1), 0.95))
    poder = []
    for forca in (0.05, 0.1, 0.2, 0.4):
        ach = 0
        for _ in range(plantadas):
            _, mp = medidas(plantar_eco(simular(n, rng), rng, 45, forca))
            ach += float(((mp - SM.mean(0)) / SM.std(0)).max()) >= lim
        poder.append(dict(eco_plantado_no_atraso=45, forca=forca, megas=plantadas, achou=round(ach / plantadas, 2)))
    efeito = float(mm[j]) * 0.9 / 0.1
    return dict(concursos=n, defasagens_testadas=L, largura_da_faixa=largura,
                faixa_mais_forte=dict(defasagens=[j + 1, j + largura], autocorrelacao_media=round(float(mm[j]), 6), z=round(float(zm[j]), 2),
                                      p_do_procedimento_inteiro=round(float(p_proc), 4), simuladas=sims,
                                      em_palavras=f'uma dezena que saiu tem {efeito * 100:+.2f}% de chance relativa a mais de sair de novo em cada concurso dessa faixa'),
                defasagem_isolada_mais_forte=dict(defasagem=jl, z=round(float(za[jl]), 2), p_do_procedimento_inteiro=round(float((np.sum(zl >= abs(za[jl])) + 1) / (sims + 1)), 4)),
                por_faixa=por_faixa, z_por_defasagem_1_a_100=[round(float(x), 1) for x in za[1:101]],
                faixa_mais_forte_em_cada_terco=tercos, controle_plantado=poder)


def eco_fora_da_amostra(sorteios, cortes=(0.5, 2 / 3), sims_escolha=300, sims_prova=2000, semente=404, L=150, largura=10):
    """PROVA HONESTA do eco: a faixa de defasagens é escolhida só com a parte antiga; a parte nova (nunca usada na escolha)
    é medida nessa faixa, com régua de Megas simuladas do mesmo tamanho. Também conta em quantas das 60 dezenas o eco é positivo."""
    conc, M = matriz(sorteios)
    n = M.shape[0]
    rng = np.random.default_rng(semente)
    nucleo = np.ones(largura) / largura
    mm = lambda Mx: np.convolve(autocorrelacao(Mx, L)[1:], nucleo, 'valid')
    provas = []
    for fr in cortes:
        c = int(n * fr)
        A, B = M[:c], M[c:]
        a = mm(A)
        SA = np.array([mm(simular(len(A), rng)) for _ in range(sims_escolha)])
        za = (a - SA.mean(0)) / SA.std(0)
        j = int(za.argmax())
        b = float(autocorrelacao(B, L)[j + 1:j + 1 + largura].mean())
        SB = np.array([float(autocorrelacao(simular(len(B), rng), L)[j + 1:j + 1 + largura].mean()) for _ in range(sims_prova)])
        provas.append(dict(escolha=[conc[0], conc[c - 1]], faixa_escolhida=[j + 1, j + largura], z_na_escolha=round(float(za[j]), 2),
                           prova=[conc[c], conc[-1]], valor_na_prova=round(b, 6), z_na_prova=round(float((b - SB.mean()) / SB.std()), 2),
                           p_na_prova=round(float((np.sum(SB >= b) + 1) / (sims_prova + 1)), 5), passou=bool((np.sum(SB >= b) + 1) / (sims_prova + 1) < 0.05 / len(cortes))))
    j0 = provas[0]['faixa_escolhida'][0]
    X = M.astype(float) - 0.1
    contrib = np.zeros(60)
    for lag in range(j0, j0 + largura):
        contrib += (X[:-lag] * X[lag:]).sum(0) / ((n - lag) * 0.09)
    pos = int((contrib > 0).sum())
    return dict(provas=provas, dezenas_com_eco_positivo=pos, de=60, z_do_sinal=round((pos - 30) / math.sqrt(15), 2),
                aviso='o tipo de conta (média de 10 defasagens seguidas, até 150) foi escolhido depois de olhar a história inteira; a faixa em si é escolhida só na parte antiga')


def eco_larguras(sorteios, sims=1000, semente=2213, L=400, larguras=(5, 10, 20, 40)):
    """Robustez do eco à escolha da conta: procura a faixa mais forte com VÁRIAS larguras e defasagens até 400 de uma vez,
    e calibra esse procedimento maior em Megas simuladas. Responde: 'e se eu não tivesse escolhido largura 10 e limite 150?'"""
    conc, M = matriz(sorteios)
    n = M.shape[0]
    rng = np.random.default_rng(semente)

    def medidas(Mx):
        a = autocorrelacao(Mx, L)[1:]
        return [np.convolve(a, np.ones(w) / w, 'valid') for w in larguras]
    real = medidas(M)
    S = [medidas(simular(n, rng)) for _ in range(sims)]
    out, zreal, zsims = [], [], np.zeros((sims, len(larguras)))
    for i, w in enumerate(larguras):
        A = np.array([s[i] for s in S])
        mu, sd = A.mean(0), A.std(0)
        z = (real[i] - mu) / sd
        j = int(z.argmax())
        zs = ((A - mu) / sd).max(1)
        zsims[:, i] = zs
        zreal.append(float(z[j]))
        out.append(dict(largura=w, faixa_mais_forte=[j + 1, j + w], z=round(float(z[j]), 2), p_com_esta_largura=round(float((np.sum(zs >= z[j]) + 1) / (sims + 1)), 4)))
    p_tudo = (np.sum(zsims.max(1) >= max(zreal)) + 1) / (sims + 1)
    return dict(defasagens_ate=L, larguras=list(larguras), por_largura=out, p_procurando_em_todas_as_larguras_e_defasagens=round(float(p_tudo), 4), simuladas=sims)


def eco_cruzado(sorteios, faixa=(43, 52), sims=300, semente=2214):
    """PADRÃO DENTRO DO PADRÃO: na faixa do eco, quem volta é a MESMA dezena ou uma parente dela? Conta, para cada par (a saiu em t, b saiu
    em t+L), o excesso sobre o acaso, e soma por classe de parentesco: mesma dezena, vizinha (±1), mesmo final, mesma linha do volante
    (dezena), mesma coluna, espelho (61−a) e todas as outras. Cada classe com régua de Megas simuladas."""
    conc, M = matriz(sorteios)
    n = M.shape[0]
    rng = np.random.default_rng(semente)
    lo, hi = faixa
    a = np.arange(1, 61)
    A, B = np.meshgrid(a, a, indexing='ij')
    classes = {'mesma dezena': A == B, 'vizinha (±1)': np.abs(A - B) == 1, 'mesmo final': (A % 10 == B % 10) & (A != B),
               'mesma linha do volante': ((A - 1) // 10 == (B - 1) // 10) & (A != B), 'espelho (61−a)': (A + B == 61),
               'par×par ou ímpar×ímpar': (A % 2 == B % 2) & (A != B)}
    classes['todas as outras'] = ~np.any(np.array(list(classes.values())), axis=0)

    def medir(Mx):
        X = Mx.astype(np.float32) - 0.1
        C = np.zeros((60, 60), np.float64)
        pares = 0
        for lag in range(lo, hi + 1):
            C += X[:-lag].T @ X[lag:]
            pares += n - lag
        return {k: float(C[m].sum() / (pares * m.sum() * 0.09)) for k, m in classes.items()}
    real = medir(M)
    S = [medir(simular(n, rng)) for _ in range(sims)]
    out = []
    for k in classes:
        s = np.array([x[k] for x in S])
        z = (real[k] - s.mean()) / s.std()
        out.append(dict(parentesco=k, pares_de_dezenas=int(classes[k].sum()), valor=round(real[k], 6), z=round(float(z), 2),
                        p_dois_lados=round(float((np.sum(np.abs(s - s.mean()) >= abs(real[k] - s.mean())) + 1) / (sims + 1)), 4)))
    return dict(faixa=list(faixa), classes=out, leitura='só "mesma dezena" acima do acaso = o eco é da própria bola; classe parente acima do acaso = pista de mecanismo (posição, peso, jogo de bolas)')


def eco_por_bloco(sorteios, faixa=(43, 52), bloco=500, sims=200, semente=2215):
    """O eco em cada bloco de concursos (ele aparece em toda a história ou só numa época?)."""
    conc, M = matriz(sorteios)
    n = M.shape[0]
    rng = np.random.default_rng(semente)
    lo, hi = faixa
    out = []
    for i in range(0, n, bloco):
        j = min(n, i + bloco)
        if j - i < 300:
            continue
        v = float(autocorrelacao(M[i:j], hi)[lo:hi + 1].mean())
        s = np.array([float(autocorrelacao(simular(j - i, rng), hi)[lo:hi + 1].mean()) for _ in range(sims)])
        out.append(dict(de=conc[i], ate=conc[j - 1], valor=round(v, 6), z=round(float((v - s.mean()) / s.std()), 2)))
    return dict(faixa=list(faixa), blocos=out, blocos_positivos=sum(1 for b in out if b['valor'] > 0), de=len(out))


def regra_eco_congelada(sorteios, faixa=(41, 50), topo=6):
    """Regra congelada para conferir no futuro: as 'topo' dezenas que mais saíram entre 'faixa' concursos atrás."""
    conc, M = matriz(sorteios)
    lo, hi = faixa
    f = M[len(conc) - hi:len(conc) - lo + 1].sum(0)
    des = (np.arange(60) * 7919 % 60) / 600.0
    od = np.argsort(f + des, kind='stable')
    return dict(feita_depois_do_concurso=conc[-1], para_o_concurso=conc[-1] + 1, faixa_de_defasagens=list(faixa),
                dezenas=sorted(int(i + 1) for i in od[-topo:]), como_conferir='acertos destas dezenas no concurso seguinte; pelo acaso a média é topo × 0,1')


def rodar(d, cad, corte):
    """Entrada pelo registro das famílias abertas. Uma hipótese no caderno (o estudo é um procedimento só)."""
    so = d.get('sorteios') or {}
    if len(so) < 600:
        return []
    hid = f'vies_dezenas:n{len(so)}:ate{max(so)}'
    if cad.ja(hid):
        return [cad.vistas[hid]]
    r = estudar(so, sims=120, plantadas=10)
    h = dict(id=hid, familia='vies_dezenas', z_treino=r['persistencia']['maior_z'], p_varredura=r['varredura']['p_do_procedimento_inteiro'],
             p_persistencia=r['persistencia']['p_do_procedimento_inteiro'], janela=r['varredura']['janela_mais_estranha'],
             passou=bool(r['varredura']['p_do_procedimento_inteiro'] < 0.01 and r['persistencia']['p_do_procedimento_inteiro'] < 0.05), resumo=r)
    cad.anotar(h)
    return [h]
