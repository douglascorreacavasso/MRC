# -*- coding: utf-8 -*-
r"""MCR · família GRUPINHO QUE FECHA (Claude Fable, 22/11/2026, pedido do doug). Infraestrutura do Claude, fora do Nerael.

O PADRÃO-BASE que o doug apontou (11/08/2026, conversa da outra conta): na planilha
  D:\PROGRAMAS\MY_AI\MEGA SENA\...\Machine_Learning_2\Resultado\CHUTES_MEGA_SENA.xlsx, aba MegaFormula_Combinado,
concurso alvo 2927 (sorteio 11 27 34 55 56 58): 9 linhas de 6 chutes do "Debate IA"; juntando 4 delas e tirando os
repetidos sobram 18 números e as 6 sorteadas estão dentro.

Esta família mede isso do jeito certo, para QUALQUER fonte de linhas de chute:
  1. EVENTO do concurso: existe um grupo de até K linhas cuja união (sem repetir) tem até U números e contém as 6?
     Guarda também o menor tamanho e QUAIS linhas formaram o grupo (a "formação").
  2. ACASO EXATO por concurso: as linhas existem antes do sorteio; então a chance de um sorteio qualquer ser fechado por
     elas é uma conta (amostragem dentro da união total, com peso C(|T|,6)/C(60,6)). Somando dá o esperado.
  3. REPETE EM PERÍODOS? fases (concurso mod 2..13, dia da semana, mês, fase da Lua) escolhidas no treino e medidas no
     teste; janelas onde os eventos se amontoam; formação (quais linhas entram) contra o esperado.
  4. PROCEDIMENTO INTEIRO NO ACASO: o mesmo é refeito em Megas simuladas (evento ~ Bernoulli(p do concurso)), e em
     simuladas com regra PLANTADA (controle positivo: mede a força mínima que ele enxerga).
Nada aqui prevê dezenas; mede se o grupinho acontece mais do que a conta do acaso manda."""
import itertools
import json
import math
import os

import numpy as np

C606 = math.comb(60, 6)


def mascara(ns):
    m = 0
    for d in ns:
        m |= 1 << int(d)
    return m


def dezenas(m):
    return [d for d in range(1, 61) if m >> d & 1]


def fechamento(masks, alvo, K=4, U=20):
    """Menor união (até U números) de até K linhas que contém o alvo. Devolve (tamanho, índices das linhas) ou None.
    Busca em profundidade: cada linha nova tem de cobrir a primeira dezena ainda descoberta (acha todo grupo mínimo)."""
    por_bit = {}
    falta0 = alvo
    while falta0:
        b = falta0 & -falta0
        por_bit[b] = [(i, m) for i, m in enumerate(masks) if m & b]
        if not por_bit[b]:
            return None
        falta0 ^= b
    melhor = [None]

    def rec(u, usados, falta, k):
        if not falta:
            t = u.bit_count()
            if t <= U and (melhor[0] is None or t < melhor[0][0]):
                melhor[0] = (t, tuple(sorted(usados)))
            return
        if k == 0:
            return
        t = u.bit_count()
        if t > U or (melhor[0] is not None and t >= melhor[0][0]):
            return
        b = falta & -falta
        for i, m in por_bit[b]:
            if i not in usados:
                rec(u | m, usados + (i,), falta & ~m, k - 1)

    rec(0, (), alvo, K)
    return melhor[0]


def analisar_fonte(chutes, sorteios, K=4, U=20, M=400, semente=22112026, concursos=None):
    """chutes: {concurso: {nome_da_linha: conjunto de 6}}; sorteios: {concurso: conjunto de 6}.
    Devolve por concurso: evento real, tamanho, formação, p do acaso e amostras do acaso (para simular a formação)."""
    rng = np.random.default_rng(semente)
    conc = sorted(c for c in (concursos or chutes) if c in chutes and c in sorteios and len(chutes[c]) >= 2)
    saida = []
    for c in conc:
        nomes = sorted(chutes[c])
        masks = [mascara(chutes[c][n]) for n in nomes]
        T = 0
        for m in masks:
            T |= m
        tl = dezenas(T)
        alvo = mascara(sorteios[c])
        real = fechamento(masks, alvo, K, U) if alvo & T == alvo else None
        pT = math.comb(len(tl), 6) / C606
        amostras = []
        ok = 0
        if len(tl) >= 6:
            tarr = np.array(tl)
            for _ in range(M):
                d = mascara(rng.choice(tarr, 6, replace=False))
                f = fechamento(masks, d, K, U)
                if f is not None:
                    ok += 1
                    amostras.append(f)
        saida.append(dict(concurso=c, nomes=nomes, n_linhas=len(nomes), uniao_total=len(tl), fecha_uniao_total=bool(alvo & T == alvo),
                          p_uniao_total=pT, evento=real is not None, tamanho=real[0] if real else None,
                          formacao=[nomes[i] for i in real[1]] if real else None, p=pT * ok / M if M else 0.0, amostras=amostras))
    return saida


# ------------------------------------------------------------------ réguas
def _sf_poisson(k, lam):
    """P(X >= k) para Poisson(lam)."""
    if k <= 0:
        return 1.0
    termo = math.exp(-lam)
    acum = termo
    for i in range(1, k):
        termo *= lam / i
        acum += termo
    return max(0.0, 1.0 - acum)


def _z_de_p(p):
    from statistics import NormalDist
    p = min(max(p, 1e-300), 1 - 1e-16)
    return -NormalDist().inv_cdf(p)


def _fases(conc, calendario=None, periodos=range(2, 14)):
    """Devolve (nomes das fases, matriz fases × concursos de pertencimento)."""
    nomes, linhas = [], []
    c = np.array(conc)
    for p in periodos:
        for q in range(p):
            v = (c % p) == q
            if v.sum() >= 12:
                nomes.append(f'fase {p}:{q}')
                linhas.append(v)
    if calendario:
        for chave in ('dia_semana', 'mes', 'lua_oitavo', 'estacao'):
            vals = [calendario.get(x, {}).get(chave) for x in conc]
            for v0 in sorted({v for v in vals if v is not None}, key=str):
                v = np.array([x == v0 for x in vals])
                if v.sum() >= 12:
                    nomes.append(f'{chave}={v0}')
                    linhas.append(v)
    return nomes, (np.array(linhas) if linhas else np.zeros((0, len(conc)), bool))


def _prova_periodos(E, P, F, n_tr, z_min=2.0):
    """E: sims × concursos (0/1); P: p por concurso; F: fases × concursos. Escolhe no treino (z >= z_min), mede no teste.
    Devolve por simulação: (maior z de treino, nº levados ao teste, nº que passaram no teste, índice e z do melhor)."""
    Ftr, Fte = F[:, :n_tr].astype(float), F[:, n_tr:].astype(float)
    esp_tr, esp_te = Ftr @ P[:n_tr], Fte @ P[n_tr:]
    var_tr = Ftr @ (P[:n_tr] * (1 - P[:n_tr]))
    obs_tr = E[:, :n_tr].astype(float) @ Ftr.T
    obs_te = E[:, n_tr:].astype(float) @ Fte.T
    ztr = (obs_tr - esp_tr) / np.sqrt(np.maximum(var_tr, 1e-12))
    out = []
    for s in range(E.shape[0]):
        lev = np.flatnonzero((ztr[s] >= z_min) & (obs_tr[s] >= 2))
        passou = 0
        for j in lev:
            p = _sf_poisson(int(obs_te[s, j]), float(esp_te[j]))
            if p < 0.05 / max(1, len(lev)) and obs_te[s, j] >= 2:
                passou += 1
        jm = int(np.argmax(ztr[s])) if ztr.shape[1] else -1
        out.append((float(ztr[s, jm]) if jm >= 0 else 0.0, int(len(lev)), passou, jm))
    return out, dict(esp_tr=esp_tr, esp_te=esp_te, obs_tr=obs_tr, obs_te=obs_te, ztr=ztr)


def _janelas(E, P, larguras=(5, 10, 20, 50)):
    """Para cada simulação e largura: maior excesso (observado − esperado)/raiz(esperado) numa janela de concursos seguidos."""
    res = np.zeros((E.shape[0], len(larguras)))
    cp = np.concatenate([[0.0], np.cumsum(P)])
    ce = np.concatenate([np.zeros((E.shape[0], 1)), np.cumsum(E, axis=1)], axis=1)
    for j, w in enumerate(larguras):
        if w >= len(P):
            continue
        esp = cp[w:] - cp[:-w]
        obs = ce[:, w:] - ce[:, :-w]
        res[:, j] = np.max((obs - esp) / np.sqrt(np.maximum(esp, 1e-9)), axis=1)
    return res


def provar(dados, calendario=None, sims=2000, semente=7, treino=0.6, plantar=(0.02, 0.05, 0.1, 0.2, 0.4)):
    """Roda as provas de repetição em cima da saída de analisar_fonte."""
    rng = np.random.default_rng(semente)
    conc = [d['concurso'] for d in dados]
    n = len(conc)
    P = np.array([d['p'] for d in dados])
    E_real = np.array([[1 if d['evento'] else 0 for d in dados]])
    obs, esp = int(E_real.sum()), float(P.sum())
    E_sim = (rng.random((sims, n)) < P).astype(np.int8)
    tot = E_sim.sum(1)
    res = dict(concursos=n, primeiro=conc[0] if conc else None, ultimo=conc[-1] if conc else None,
               eventos=obs, esperado_pelo_acaso=round(esp, 3),
               p_acaso_contagem=round(float((np.sum(tot >= obs) + 1) / (sims + 1)), 4),
               lista_eventos=[dict(concurso=d['concurso'], tamanho=d['tamanho'], formacao=d['formacao']) for d in dados if d['evento']])
    # união de todas as linhas (sem escolher grupo)
    pu = np.array([d['p_uniao_total'] for d in dados])
    ou = sum(1 for d in dados if d['fecha_uniao_total'])
    res['uniao_de_todas'] = dict(fechou=ou, esperado=round(float(pu.sum()), 2), tamanho_medio=round(float(np.mean([d['uniao_total'] for d in dados])), 1),
                                 z=round((ou - pu.sum()) / math.sqrt(max(1e-9, float((pu * (1 - pu)).sum()))), 2))
    if n < 40:
        return res
    # 1) períodos: escolhe no treino, mede no teste
    n_tr = int(n * treino)
    nomes_f, F = _fases(conc, calendario)
    if len(nomes_f):
        real, det = _prova_periodos(E_real, P, F, n_tr)
        sim, _ = _prova_periodos(E_sim, P, F, n_tr)
        zmax_r, lev_r, pas_r, jm = real[0]
        res['periodos'] = dict(fases_testadas=len(nomes_f), treino=[conc[0], conc[n_tr - 1]], teste=[conc[n_tr], conc[-1]],
                               melhor_fase_treino=nomes_f[jm], z_treino=round(zmax_r, 2),
                               treino_obs_esp=[int(det['obs_tr'][0, jm]), round(float(det['esp_tr'][jm]), 2)],
                               teste_obs_esp_da_melhor=[int(det['obs_te'][0, jm]), round(float(det['esp_te'][jm]), 2)],
                               levadas_ao_teste=lev_r, passaram_no_teste=pas_r,
                               simuladas_z_treino_media=round(float(np.mean([s[0] for s in sim])), 2),
                               p_acaso_z_treino=round(float((sum(1 for s in sim if s[0] >= zmax_r) + 1) / (sims + 1)), 4),
                               simuladas_com_alguma_passando=round(float(np.mean([s[2] > 0 for s in sim])), 4))
        # controle positivo: regra plantada numa fase 7:3 (evento forçado com força f)
        alvo_f = nomes_f.index('fase 7:3') if 'fase 7:3' in nomes_f else 0
        poder = []
        for f in plantar:
            Pp = P.copy()
            Pp[F[alvo_f]] = Pp[F[alvo_f]] + f * (1 - Pp[F[alvo_f]])
            Ep = (rng.random((300, n)) < Pp).astype(np.int8)
            sp, dp = _prova_periodos(Ep, P, F, n_tr)
            ach = 0
            for s in range(300):
                lev = np.flatnonzero((dp['ztr'][s] >= 2.0) & (dp['obs_tr'][s] >= 2))
                if alvo_f in lev and _sf_poisson(int(dp['obs_te'][s, alvo_f]), float(dp['esp_te'][alvo_f])) < 0.05 / max(1, len(lev)):
                    ach += 1
            poder.append(dict(forca=f, fase=nomes_f[alvo_f], achou_a_fase_certa=round(ach / 300, 3)))
        res['periodos']['controle_plantado'] = poder
    # 2) eventos amontoados em janelas (o "período X")
    larg = (5, 10, 20, 50)
    jr = _janelas(E_real.astype(float), P, larg)[0]
    js = _janelas(E_sim.astype(float), P, larg)
    res['janelas'] = [dict(largura=w, maior_excesso_z=round(float(jr[i]), 2), p_acaso=round(float((np.sum(js[:, i] >= jr[i]) + 1) / (sims + 1)), 4))
                      for i, w in enumerate(larg) if w < n]
    res['janelas_p_global'] = round(float((np.sum(np.max(js / np.maximum(js.std(0), 1e-9), axis=1) >= np.max(jr / np.maximum(js.std(0), 1e-9))) + 1) / (sims + 1)), 4)
    # 3) formação: quais linhas entram no grupo, contra o esperado pelo acaso
    nomes_l = sorted({nm for d in dados for nm in d['nomes']})
    idx = {nm: i for i, nm in enumerate(nomes_l)}
    esp_l = np.zeros(len(nomes_l))
    esp_tam, peso = 0.0, 0.0
    for d in dados:
        if d['amostras']:
            w = d['p'] / len(d['amostras'])
            for tam, comp in d['amostras']:
                esp_tam += w * tam
                peso += w
                for i in comp:
                    esp_l[idx[d['nomes'][i]]] += w
    obs_l = np.zeros(len(nomes_l))
    for d in dados:
        if d['evento']:
            for nm in d['formacao']:
                obs_l[idx[nm]] += 1
    if obs > 0 and peso > 0:
        esc = obs / max(1e-9, esp)                      # condiciona no número de eventos: compara só a composição
        qui = float(np.sum((obs_l - esp_l * esc) ** 2 / np.maximum(esp_l * esc, 1e-9)))
        # régua: sorteia 'obs' eventos do acaso (concurso com peso p, formação das amostras) e refaz a conta
        pc = P / P.sum()
        com = [d for d in dados]
        quis = []
        for _ in range(min(sims, 1000)):
            o = np.zeros(len(nomes_l))
            for ci in rng.choice(n, obs, p=pc):
                am = com[ci]['amostras']
                if am:
                    for i in am[rng.integers(len(am))][1]:
                        o[idx[com[ci]['nomes'][i]]] += 1
            quis.append(float(np.sum((o - esp_l * esc) ** 2 / np.maximum(esp_l * esc, 1e-9))))
        res['formacao'] = dict(linhas=[dict(linha=nm, entrou=int(obs_l[i]), esperado=round(float(esp_l[i] * esc), 2)) for i, nm in enumerate(nomes_l)],
                               qui2=round(qui, 2), p_acaso=round(float((np.sum(np.array(quis) >= qui) + 1) / (len(quis) + 1)), 4),
                               tamanho_medio_real=round(float(np.mean([d['tamanho'] for d in dados if d['evento']])), 2),
                               tamanho_medio_acaso=round(esp_tam / peso, 2))
    return res


def rodar(d, cad, corte, K=4, U=20, M=120):
    """Entrada pelo registro das famílias abertas (familias_abertas.py). Uma hipótese por (K, U) vai ao caderno."""
    ch, so = d['chutes'], d['sorteios']
    if not ch or not so:
        return []
    achados = []
    for (k, u) in ((K, U), (3, 18)):
        hid = f'grupinho:K{k}:U{u}:n{len(ch)}'
        if cad.ja(hid):
            achados.append(cad.vistas[hid])
            continue
        dados = analisar_fonte(ch, so, k, u, M)
        r = provar(dados, sims=1000)
        per = r.get('periodos', {})
        h = dict(id=hid, familia='grupinho', K=k, U=u, eventos=r['eventos'], esperado=r['esperado_pelo_acaso'], p_acaso=r['p_acaso_contagem'],
                 z_treino=per.get('z_treino', 0.0), melhor_fase=per.get('melhor_fase_treino'), passaram_no_teste=per.get('passaram_no_teste', 0),
                 passou=bool(per.get('passaram_no_teste', 0) > 0 or r['p_acaso_contagem'] < 0.001), resumo=r)
        cad.anotar(h)
        achados.append(h)
    return achados


def salvar(caminho, obj):
    def padrao(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        if isinstance(o, (set, frozenset, tuple)):
            return list(o)
        return str(o)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, default=padrao)
