# -*- coding: utf-8 -*-
r"""MCR · família UNIÃO DE GRUPOS (Claude Opus, 26/11/2026, pedido do doug). Infraestrutura do Claude, fora do Nerael.

Ideia do doug (26/11): na aba MegaFormula_Combinado do CHUTES_MEGA_SENA.xlsx (concurso 2927) "juntar os grupos e tirar
os repetidos" dá um conjunto (31 números com os 9 grupos; 9 números com os grupos 1+2) que contém boa parte das 6
sorteadas. Meta dele: 50% ou mais (3 das 6 dentro do conjunto) já serve.

O que esta família mede, para QUALQUER fonte de linhas de chute (várias linhas de 6 por concurso):
  1. Para uma combinação fixa de grupos (ex.: grupo 1+2, ou todos), em cada concurso: tamanho do conjunto (k, sem
     repetidos) e quantas das 6 sorteadas caíram dentro (h).
  2. ACASO DO MESMO TAMANHO, exato: um conjunto de k números tirado ao acaso tem em média 6k/60 = k/10 sorteadas dentro,
     e a chance de ter 3 ou mais é a conta hipergeométrica. Nada de "meta" sem a régua do acaso do mesmo tamanho.
  3. TESTE CEGO: a combinação é escolhida só com os concursos do TREINO (os mais antigos) e medida uma vez nos concursos
     do TESTE (os mais novos), que a escolha nunca viu.
Nada aqui inventa dezenas; só mede se juntar grupos põe mais sorteadas dentro do que um conjunto do mesmo tamanho ao acaso."""
import itertools
import math
import os
import sys

# 26/11 (2ª parte): a régua exata agora vem do núcleo COMUM com o SUTIL (mesma conta, sem cópia).
_AQUI = os.path.dirname(os.path.abspath(__file__))
for _c in (os.path.join(_AQUI, '..', '..', '_COMUM', '_NUCLEO_MCR'), r'E:\PROJETOS\_COMUM\_NUCLEO_MCR'):
    if os.path.exists(os.path.join(_c, 'cobertura_grupos.py')):
        sys.path.insert(0, os.path.abspath(_c)); break
from cobertura_grupos import C606, p_hits, p_ao_menos, var_hits  # noqa: E402,F401


def _phi_sup(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


def medir(chutes, sorteios, fontes, concursos, meta=3):
    """chutes {conc: {fonte: set}}; devolve linhas por concurso e o resumo contra o acaso do mesmo tamanho."""
    linhas = []
    for c in concursos:
        g = chutes.get(c, {})
        if c not in sorteios or any(f not in g for f in fontes):
            continue
        u = set().union(*(g[f] for f in fontes))
        k, h = len(u), len(u & set(sorteios[c]))
        linhas.append(dict(concurso=c, k=k, h=h, esperado=6 * k / 60, p_meta=p_ao_menos(k, meta), p6=p_hits(k, 6)))
    return linhas, resumir(linhas, meta)


def resumir(linhas, meta=3):
    n = len(linhas)
    if not n:
        return dict(n=0)
    sh = sum(r['h'] for r in linhas); se = sum(r['esperado'] for r in linhas); sv = sum(var_hits(r['k']) for r in linhas)
    obs_meta = sum(1 for r in linhas if r['h'] >= meta); esp_meta = sum(r['p_meta'] for r in linhas)
    var_meta = sum(r['p_meta'] * (1 - r['p_meta']) for r in linhas)
    obs6 = sum(1 for r in linhas if r['h'] == 6); esp6 = sum(r['p6'] for r in linhas)
    z = (sh - se) / math.sqrt(sv) if sv > 0 else 0.0
    zm = (obs_meta - esp_meta) / math.sqrt(var_meta) if var_meta > 0 else 0.0
    return dict(n=n, tamanho_medio=round(sum(r['k'] for r in linhas) / n, 2),
                acerto_medio=round(sh / n, 3), acaso_mesmo_tamanho=round(se / n, 3),
                taxa_meta=round(obs_meta / n, 4), taxa_meta_acaso=round(esp_meta / n, 4),
                fechou_6=obs6, fechou_6_acaso=round(esp6, 2),
                z_acerto=round(z, 2), p_acerto=round(_phi_sup(z), 4), z_meta=round(zm, 2), p_meta=round(_phi_sup(zm), 4))


def combinacoes(fontes, max_comb=4096):
    """todas as combinações não vazias (se couber), senão só as de tamanho 1, 2 e a de todos."""
    fontes = list(fontes)
    if 2 ** len(fontes) - 1 <= max_comb:
        for r in range(1, len(fontes) + 1):
            yield from itertools.combinations(fontes, r)
    else:
        for r in (1, 2):
            yield from itertools.combinations(fontes, r)
        yield tuple(fontes)


def escolher_no_treino(chutes, sorteios, treino, meta=3, criterio='z_acerto'):
    """escolhe a combinação com maior excesso sobre o acaso do mesmo tamanho, olhando SÓ o treino."""
    comuns = None
    for c in treino:
        if c in chutes and c in sorteios:
            s = set(chutes[c])
            comuns = s if comuns is None else comuns & s
    if not comuns:
        return None, []
    tabela = []
    for comb in combinacoes(sorted(comuns)):
        _, r = medir(chutes, sorteios, comb, treino, meta)
        if r.get('n'):
            tabela.append((comb, r))
    tabela.sort(key=lambda x: -x[1][criterio])
    return (tabela[0][0] if tabela else None), tabela


def rodar(d, cad, corte, meta=3):
    """Entrada pelo registro das famílias abertas (familias_abertas.py)."""
    ch, so = d['chutes'], d['sorteios']
    if not ch or not so:
        return []
    cs = sorted(c for c in ch if c in so)
    if len(cs) < 20:
        return []
    corte = corte if corte and cs[0] < corte <= cs[-1] else cs[int(len(cs) * 0.6)]
    treino = [c for c in cs if c < corte]; teste = [c for c in cs if c >= corte]
    hid = f'uniao_grupos:meta{meta}:n{len(ch)}:corte{corte}'
    if cad.ja(hid):
        return [cad.vistas[hid]]
    comb, tabela = escolher_no_treino(ch, so, treino, meta)
    if not comb:
        return []
    _, r_tr = medir(ch, so, comb, treino, meta)
    _, r_te = medir(ch, so, comb, teste, meta)
    h = dict(id=hid, familia='uniao_grupos', meta=meta, combinacao=list(comb), combinacoes_testadas=len(tabela),
             treino=r_tr, teste=r_te,
             passou=bool(r_te.get('n', 0) >= 20 and r_te['p_acerto'] < 0.01 and r_te['acerto_medio'] > r_te['acaso_mesmo_tamanho']))
    cad.anotar(h)
    return [h]
