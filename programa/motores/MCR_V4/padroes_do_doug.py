# -*- coding: utf-8 -*-
r"""MCR - PADRÕES APONTADOS PELO DOUG + combinação + prova fora da amostra (Claude Opus 5.5, 26/11/2026).

Papel (doug, 26/11 18:44): o MCR não segue contexto, só procura padrão. O doug (e o Claude) apontam padrões; o MCR junta com os
que já procura, combina, cria padrões novos e entrega um resumo mastigado. A meta do doug: as 6 dentro de ~30-31 números em
100% dos concursos (o acaso dá 1,5%).

Como funciona:
  1. REGISTRO: cada padrão vira uma "regra-base" que, para o concurso X, dá uma NOTA para cada dezena 1..60 usando SÓ o que se
     sabia antes do sorteio X (sorteios até X-1 e as linhas de chute feitas PARA o X). Padrões do doug + famílias do MCR.
  2. COMBINAÇÃO: o MCR soma as notas (votos) de 1, 2 ou 3 regras e fica com as N dezenas mais votadas (N = 29 e 31, os tamanhos
     do doug). Assim toda regra combinada tem o MESMO tamanho e a régua do acaso é justa.
  3. PROVA (janela andando): em cada concurso X a combinação usada é a que foi melhor nos concursos ANTES de X; mede-se no X,
     que ela nunca viu. Ao lado: a mesma escolha feita olhando a história inteira (dentro da amostra) e o "oráculo" (a melhor
     combinação de CADA concurso, escolhida depois de ver o sorteio = o que é ajuste ao passado puro).
  4. Régua: conjunto ao acaso do mesmo tamanho (conta exata hipergeométrica): % com 6, >=5, >=4 dentro.
Cálculo de acaso do núcleo comum: E:\PROJETOS\_COMUM\_NUCLEO_MCR\cobertura_grupos.py."""
import itertools
import os
import sys

import numpy as np

_AQUI = os.path.dirname(os.path.abspath(__file__))
for _c in (os.path.join(_AQUI, '..', '..', '_COMUM', '_NUCLEO_MCR'), r'E:\PROJETOS\_COMUM\_NUCLEO_MCR'):
    if os.path.exists(os.path.join(_c, 'cobertura_grupos.py')):
        sys.path.insert(0, os.path.abspath(_c)); break
import cobertura_grupos as CG  # noqa: E402

# ------------------------------------------------------------------ 1. registro dos padrões apontados
PADROES_APONTADOS = [
    dict(id='D1', quem='doug 26/11', nome='união de todos os grupos (CHUTES_MEGA_SENA, Debate IA)', regra='uniao_grupos',
         onde='CHUTES_MEGA_SENA.xlsx, aba MegaFormula_Combinado / DATASET1'),
    dict(id='D2', quem='doug 26/11', nome='grupo 1 + grupo 2 (aba MegaFormula_Combinado: 4 números no 2927)', regra='grupo_1_2',
         onde='MegaFormula_Combinado, linhas 1 e 2 do Debate IA'),
    dict(id='D3', quem='doug 26/11', nome='combinações de grupos (1+2, 1+3, ..., todas)', regra='combinacoes_grupos', onde='idem'),
    dict(id='D4', quem='doug 26/11', nome='os 29-31 números do 2926/2927 (grupos 1..8 = 29; 1..9 = 31)', regra='prefixo_8_e_9', onde='idem'),
    dict(id='D5', quem='doug 26/11', nome='ciclo de 25 concursos (MEGA_V9, períodos 1-5)', regra='eco25', onde='MEGA_V9_PERIODOS.xlsx'),
    dict(id='D6', quem='doug 26/11', nome='ciclo de 100 e de 100+25 concursos', regra='eco100 / eco125', onde='MEGA_V9_PERIODOS.xlsx'),
    dict(id='D7', quem='doug 26/11', nome='faixa de força 2,4 dos blocos de 25 (técnicas fortes do período)', regra='tecnicas_fortes25',
         onde='MEGA_V9_PERIODOS.xlsx'),
    dict(id='D8', quem='doug 26/11', nome='receita do 2926/2927 (a combinação que fechou as 6 no 2927)', regra='receita_2927', onde='Debate IA'),
]
FAMILIAS_MCR = ['quentes25', 'quentes100', 'frias (atraso)', 'vizinhos do anterior', 'espelho 61-n do anterior', 'votos de todas as técnicas',
                'técnicas fortes dos últimos 100', 'eco de todos os ciclos (25..125)']


def _sorteios_bin(cs_todos, sorteios):
    M = np.zeros((len(cs_todos), 61), np.float32)
    for i, c in enumerate(cs_todos):
        M[i, list(sorteios[c])] = 1
    return M


def regras_base(cs, sorteios, linhas=None, nomes_linhas=None):
    """Notas (concursos x 61) de cada regra-base, só com o passado. cs: concursos avaliados (em ordem).
    linhas: array uint64 (len(cs) x T) com as linhas de chute feitas PARA cada concurso (opcional)."""
    todos = sorted(sorteios); pos = {c: i for i, c in enumerate(todos)}
    M = _sorteios_bin(todos, sorteios)                         # sorteio real de cada concurso da história
    cum = np.vstack([np.zeros((1, 61), np.float32), np.cumsum(M, axis=0)])   # cum[j] = soma dos sorteios antes do índice j
    idx = np.array([pos[c] for c in cs])
    R = {}

    def eco(L):
        out = np.zeros((len(cs), 61), np.float32); ok = idx - L >= 0
        out[ok] = M[idx[ok] - L]; return out
    R['eco25'] = eco(25); R['eco100'] = eco(100); R['eco125'] = eco(125)
    R['eco_ciclos'] = sum(eco(L) for L in (25, 50, 75, 100, 125))
    R['quentes25'] = cum[idx] - cum[np.maximum(idx - 25, 0)]
    R['quentes100'] = cum[idx] - cum[np.maximum(idx - 100, 0)]
    # frias: atraso (concursos desde a última saída), até 60
    atraso = np.zeros((len(cs), 61), np.float32)
    ult = np.full(61, -1)
    j = 0
    for i, c in enumerate(cs):
        while j < idx[i]:
            ult[M[j] > 0] = j; j += 1
        atraso[i] = np.where(ult >= 0, np.minimum(idx[i] - ult, 60), 60)
    atraso[:, 0] = 0
    R['frias'] = atraso
    ant = eco(1)
    viz = np.zeros_like(ant); viz[:, 2:] += ant[:, 1:-1]; viz[:, 1:-1] += ant[:, 2:]
    R['vizinhos_anterior'] = viz
    esp = np.zeros_like(ant); esp[:, 1:] = ant[:, 1:][:, ::-1]     # n -> 61-n
    R['espelho_anterior'] = esp
    if linhas is not None and linhas.shape[1] > 0:
        bits = (np.uint64(1) << np.arange(61, dtype=np.uint64))
        B = ((linhas[:, :, None] & bits[None, None, :]) > 0).astype(np.float32)   # concursos x T x 61
        R['votos_tecnicas'] = B.sum(axis=1)
        S = np.array([CG.mascara(sorteios[c]) for c in cs], dtype=np.uint64)
        acert = CG.popcount(linhas & S[:, None]).astype(np.float32)                 # concursos x T (do próprio concurso)
        ac_cum = np.vstack([np.zeros((1, acert.shape[1]), np.float32), np.cumsum(acert, axis=0)])
        for jan, nome in ((25, 'tecnicas_fortes25'), (100, 'tecnicas_fortes100')):
            n = np.arange(len(cs))
            forca = ac_cum[n] - ac_cum[np.maximum(n - jan, 0)]                     # acertos de cada técnica nos 'jan' anteriores
            rank = np.argsort(np.argsort(-forca, axis=1), axis=1)                    # 0 = mais forte
            peso = np.clip(5 - rank, 0, None).astype(np.float32)                     # top 5 técnicas, peso 5..1
            R[nome] = (B * peso[:, :, None]).sum(axis=1)
    for k in R:
        R[k][:, 0] = 0
    return R


def top_n(nota, n, desempate):
    """as n dezenas de maior nota por concurso (empate decidido por um sorteio fixo, para não favorecer ninguém)."""
    x = nota + desempate * 1e-3
    x[:, 0] = -1e9
    ix = np.argsort(-x, axis=1)[:, :n]
    bits = (np.uint64(1) << ix.astype(np.uint64))
    return np.bitwise_or.reduce(bits, axis=1)


def combinar(R, S, n_alvo=31, max_por_comb=3, semente=26):
    """todas as combinações de 1..3 regras (soma de notas normalizadas) -> top n_alvo. Devolve nomes e H (combos x concursos)."""
    rng = np.random.default_rng(semente)
    C = S.shape[0]; desempate = rng.random((C, 61)).astype(np.float32)
    nomes = sorted(R)
    norm = {k: R[k] / np.maximum(R[k].max(axis=1, keepdims=True), 1e-9) for k in nomes}
    combos, H = [], []
    for r in range(1, max_por_comb + 1):
        for comb in itertools.combinations(nomes, r):
            u = top_n(sum(norm[k] for k in comb), n_alvo, desempate)
            combos.append('+'.join(comb)); H.append(CG.popcount(u & S))
    return combos, np.array(H)


def resumo_taxas(h, n):
    h = np.asarray(h); m = len(h)
    if m == 0:
        return {}
    return dict(concursos=m, tamanho=n, media_dentro=round(float(h.mean()), 3), acaso_media=round(6 * n / 60, 2),
                pct_6=round(100 * float((h == 6).mean()), 2), acaso_pct_6=round(100 * CG.p_hits(n, 6), 2),
                pct_5=round(100 * float((h >= 5).mean()), 2), acaso_pct_5=round(100 * CG.p_ao_menos(n, 5), 2),
                pct_4=round(100 * float((h >= 4).mean()), 2), acaso_pct_4=round(100 * CG.p_ao_menos(n, 4), 2),
                conc_6=int((h == 6).sum()), acaso_conc_6=round(m * CG.p_hits(n, 6), 2),
                z_media=round(float((h.sum() - m * 6 * n / 60) / np.sqrt(m * CG.var_hits(n))), 2))


def janela_andando(combos, H, n, inicio=100, criterio='media'):
    """em cada concurso i>=inicio, usa a combinação que foi melhor nos concursos 0..i-1; mede no i."""
    if criterio == 'media':
        sc = H.astype(float)
    else:                                                    # pontos: 6 vale muito, 5 vale, 4 vale pouco
        sc = (H == 6) * 100.0 + (H == 5) * 10.0 + (H == 4) * 1.0
    cum = np.cumsum(sc, axis=1)
    fora, escolhas = [], []
    for i in range(inicio, H.shape[1]):
        b = int(np.argmax(cum[:, i - 1])); escolhas.append(b); fora.append(H[b, i])
    b_dentro = int(np.argmax(sc[:, inicio:].sum(axis=1)))
    dentro = H[b_dentro, inicio:]
    oraculo = H[:, inicio:].max(axis=0)
    mais_usada = max(set(escolhas), key=escolhas.count) if escolhas else 0
    return dict(regras_testadas=len(combos), criterio=criterio,
                fora_da_amostra=resumo_taxas(fora, n),
                dentro_da_amostra=dict(regra=combos[b_dentro], **resumo_taxas(dentro, n)),
                oraculo_ajuste_ao_passado=resumo_taxas(oraculo, n),
                regra_mais_escolhida_na_janela=combos[mais_usada],
                trocas_de_regra=int(sum(1 for a, b in zip(escolhas, escolhas[1:]) if a != b)))


def tabela_regras(combos, H, n, inicio=100, corte_frac=0.6):
    """cada regra fixa: 1ª parte x 2ª parte (a 2ª nunca entrou em escolha nenhuma aqui; serve para ver se a regra se mantém)."""
    m = H.shape[1]; c = inicio + int((m - inicio) * corte_frac)
    out = []
    for k, nome in enumerate(combos):
        a = resumo_taxas(H[k, inicio:c], n); b = resumo_taxas(H[k, c:], n)
        out.append(dict(regra=nome, n_regras=nome.count('+') + 1, media_1a=a['media_dentro'], pct6_1a=a['pct_6'], pct5_1a=a['pct_5'], pct4_1a=a['pct_4'],
                        media_2a=b['media_dentro'], pct6_2a=b['pct_6'], pct5_2a=b['pct_5'], pct4_2a=b['pct_4'],
                        acaso_media=a['acaso_media'], acaso_pct6=a['acaso_pct_6'], acaso_pct5=a['acaso_pct_5'], acaso_pct4=a['acaso_pct_4']))
    out.sort(key=lambda x: -x['media_1a'])
    return out


def rodar(d, cad, corte, tamanhos=(29, 31)):
    """entrada pelo registro de famílias do MCR (linhas de chute + sorteios)."""
    ch, so = d['chutes'], d['sorteios']
    if not ch or not so:
        return []
    cs = sorted(c for c in ch if c in so)
    if len(cs) < 150:
        return []
    hid = f'padroes_do_doug:n{len(cs)}'
    if cad.ja(hid):
        return [cad.vistas[hid]]
    fontes = sorted({f for c in cs for f in ch[c]})
    L = np.array([[CG.mascara(ch[c][f]) if f in ch[c] else 0 for f in fontes] for c in cs], dtype=np.uint64)
    S = np.array([CG.mascara(so[c]) for c in cs], dtype=np.uint64)
    R = regras_base(cs, so, L, fontes)
    res = {}
    for n in tamanhos:
        combos, H = combinar(R, S, n)
        res[n] = janela_andando(combos, H, n)
    fora = res[tamanhos[-1]]['fora_da_amostra']
    passou = bool(fora['z_media'] > 2.33)                    # fora da amostra, acima do acaso do mesmo tamanho com chance < 1%
    h = dict(id=hid, familia='padroes_do_doug', apontados=[p['id'] for p in PADROES_APONTADOS], regras_base=sorted(R), resultado=res, passou=passou)
    cad.anotar(h)
    return [h]
