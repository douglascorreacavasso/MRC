# -*- coding: utf-8 -*-
"""Compara o que o MCR v5 achou na Mega REAL com o que ele achou nas loterias SIMULADAS (justas) e no controle embaralhado.
Regra: um achado só conta como "além do acaso" se for do tipo que poderia prever o sorteio (atraso >= 1 apontando para
as dezenas ou para as contas das dezenas) E aparecer na real bem mais do que nas simuladas. (Claude, 20/11/2026)
Uso: python comparar_mega.py <MEGA_REAL>  -> grava COMPARACAO.json e COMPARACAO.md em <MEGA_REAL>"""
import os, sys, json, glob, math
from collections import Counter

base = sys.argv[1]; sai = os.path.join(base, 'saidas')
DO_SORTEIO = {'pares', 'primos', 'repetidas_do_anterior', 'soma', 'desvio', 'mult3', 'fibonacci', 'moldura', 'amplitude', 'maior_salto',
              'menor_salto', 'consecutivos', 'soma_digitos', 'terminacoes_repetidas', 'primeira_dezena', 'ultima_dezena', 'baixas_1a30'}

def col(nome): return nome.split('›')[-1].strip()

def grupo(c): return 'sorteio' if col(c) in DO_SORTEIO else 'externo'

def chaves(a):
    """Cada achado vira (categoria, chave). Categoria diz que tipo de coisa é; a chave permite procurar o mesmo achado nas simuladas."""
    out = []
    for x in a.get('atraso', []):
        o, d, l = col(x['origem']), col(x['destino']), x['atraso']
        go, gd = grupo(x['origem']), grupo(x['destino'])
        if l >= 1 and gd == 'sorteio': cat = 'PREVÊ O SORTEIO (coluna antiga -> conta do sorteio seguinte)'
        elif go == gd == 'sorteio': cat = 'conta do próprio sorteio (matemática, mesmo concurso)'
        elif l >= 1 and gd == 'externo': cat = 'coluna antiga -> prêmio/lua de concursos depois'
        elif go == gd == 'externo': cat = 'prêmio/ganhadores/lua entre si'
        else: cat = 'sorteio x prêmio no mesmo concurso (comportamento dos apostadores)'
        out.append((cat, f"relação {o} -> {d} atraso {l} ({x['tipo']})"))
    for f in a.get('formulas', []):
        alvo = col(f['alvo']); termos = ' '.join(f['termos'])
        atrasada = '(t-' in termos
        cat = 'PREVÊ O SORTEIO (fórmula com termo atrasado)' if (atrasada and alvo in DO_SORTEIO) else \
              ('conta do próprio sorteio (matemática, mesmo concurso)' if alvo in DO_SORTEIO else 'fórmula de prêmio/ganhadores')
        out.append((cat, f'fórmula para {alvo}'))
    for g in a.get('gatilhos', []):
        alvo = col(g['alvo']); lags = [int(c.split('(t-')[1].rstrip(')')) for c in (g['cond1'], g['cond2'])]
        cat = 'PREVÊ O SORTEIO (gatilho atrasado)' if (alvo in DO_SORTEIO and max(lags) >= 1) else 'gatilho no mesmo concurso'
        out.append((cat, f"gatilho {alvo} | {col(g['cond1'])} E {col(g['cond2'])}"))
    for g in a.get('fantasmas', []):
        out.append(('fantasma (hipótese)', f"fantasma {col(g['alvo'])} {g['tipo']}"))
    for o in a.get('ondas', []):
        out.append(('onda lenta compartilhada', f"onda {col(o['a'])} ~ {col(o['b'])}"))
    for m in a.get('motivos', []):
        out.append(('mesmo desenho repetido numa coluna', f"motivo {col(m['coluna'])}"))
    s = a.get('sorteios') or {}
    for r in s.get('condicionadas', []): out.append(('PREVÊ O SORTEIO (regra de dezena)', f"'{r['gatilho']}' -> {r['dezena']:02d} em +{r['atraso']}"))
    for r in s.get('combinados', []): out.append(('PREVÊ O SORTEIO (regra de dezena combinada)', f"'{r['gatilho']}' -> {r['dezena']:02d} em +{r['atraso']}"))
    for r in s.get('contas', []): out.append(('PREVÊ O SORTEIO (conta entre dezenas)', r['regra']))
    for r in s.get('marginais', []): out.append(('dezena sai mais/menos que o esperado (contagem)', f"dezena {r['dezena']:02d}"))
    return out

def carregar(nome):
    p = os.path.join(sai, nome, 'achados.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

real = carregar('real'); emb = carregar('real_embaralhado')
sims = {os.path.basename(os.path.dirname(p)): json.load(open(p, encoding='utf-8')) for p in sorted(glob.glob(os.path.join(sai, 'sim_*', 'achados.json')))}
if real is None or not sims:
    print('faltam rodadas: real', real is not None, 'simuladas', len(sims)); sys.exit(1)

kr = chaves(real['achados']); ks = {n: chaves(d['achados']) for n, d in sims.items()}
cats = sorted({c for c, _ in kr} | {c for v in ks.values() for c, _ in v})
tabela = []
for c in cats:
    nr = sum(1 for cc, _ in kr if cc == c); ns = [sum(1 for cc, _ in v if cc == c) for v in ks.values()]
    p = (1 + sum(1 for x in ns if x >= nr)) / (1 + len(ns))
    tabela.append(dict(categoria=c, real=nr, simuladas_media=round(sum(ns) / len(ns), 2), simuladas_max=max(ns), simuladas_com_algum=sum(1 for x in ns if x > 0),
                       p_empirico=round(p, 3)))
# cada achado da real: em quantas simuladas aparece igual?
detalhe = []
for c, k in kr:
    em = sum(1 for v in ks.values() if any(kk == k for _, kk in v))
    detalhe.append(dict(categoria=c, achado=k, aparece_em_simuladas=f'{em} de {len(ks)}'))
res = dict(simuladas=len(ks), embaralhado=None if emb is None else Counter(c for c, _ in chaves(emb['achados'])),
           resumo_real=real['resumo'], categorias=tabela, achados_real=detalhe)
json.dump(res, open(os.path.join(base, 'COMPARACAO.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

L = ['# MCR v5 na Mega real × loterias simuladas', '', f"Real: {real['resumo']['linhas']} concursos, {real['resumo']['colunas']} colunas, {real['resumo']['segundos']} s. Simuladas (sorteio justo feito pelo computador, mesmas colunas de prêmio e lua): {len(ks)}.", '',
     '| Tipo de achado | Real | Simuladas (média) | Simuladas (máximo) | Simuladas com algum | Chance de acaso (p) |', '|---|---|---|---|---|---|']
for t in tabela: L.append(f"| {t['categoria']} | {t['real']} | {t['simuladas_media']} | {t['simuladas_max']} | {t['simuladas_com_algum']} de {len(ks)} | {t['p_empirico']} |")
L += ['', '## Cada achado da Mega real', '']
for d in detalhe: L.append(f"- [{d['categoria']}] {d['achado']} — igual em {d['aparece_em_simuladas']} simuladas")
if emb is not None:
    L += ['', '## Controle embaralhado (ordem dos concursos e colunas misturadas)', ''] + [f'- {c}: {n}' for c, n in res['embaralhado'].items()] if res['embaralhado'] else ['', '## Controle embaralhado', '', '- nenhum achado']
open(os.path.join(base, 'COMPARACAO.md'), 'w', encoding='utf-8').write('\n'.join(L))
print('\n'.join(L[:12 + len(tabela)]))
