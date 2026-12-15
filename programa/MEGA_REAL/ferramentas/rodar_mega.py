# -*- coding: utf-8 -*-
"""Roda o MCR v5 (sem alterar o mcr5.py) na Mega real, no controle embaralhado e nas loterias simuladas.
Retoma de onde parou: pula cada rodada que já tem achados.json. Estado em MEGA_REAL/ESTADO.json (Claude, 20/11/2026).
Uso: python rodar_mega.py <MEGA_REAL>"""
import os, sys, json, time, traceback
base = sys.argv[1]
sys.path.insert(0, os.path.join(base, '..', 'MCR_V4'))
import mcr5

ent, sai = os.path.join(base, 'entradas'), os.path.join(base, 'saidas')
fila = [('real', 'real', False), ('real', 'real_embaralhado', True)]
fila += [(d, d, False) for d in sorted(os.listdir(ent)) if d.startswith('sim_')]
est_arq = os.path.join(base, 'ESTADO.json')

def gravar_estado(e):
    tmp = est_arq + '.tmp'; json.dump(e, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, est_arq)

estado = dict(inicio=time.strftime('%Y-%m-%d %H:%M:%S'), total=len(fila), prontas=[], erros=[], rodando=None)
for entrada, nome, emb in fila:
    destino = os.path.join(sai, nome)
    if os.path.exists(os.path.join(destino, 'achados.json')):
        estado['prontas'].append(nome); continue
    estado['rodando'] = nome; estado['desde'] = time.strftime('%H:%M:%S'); gravar_estado(estado)
    try:
        rel, _ = mcr5.rodar(os.path.join(ent, entrada), destino, 60, emb)
        estado['prontas'].append(nome); print(nome, rel['segundos'], 's', flush=True)
    except Exception:
        estado['erros'].append(dict(rodada=nome, erro=traceback.format_exc()[-1500:])); print('ERRO', nome, flush=True)
    gravar_estado(estado)
estado['rodando'] = None; estado['fim'] = time.strftime('%Y-%m-%d %H:%M:%S'); gravar_estado(estado)
print('FIM', len(estado['prontas']), 'de', len(fila), flush=True)
