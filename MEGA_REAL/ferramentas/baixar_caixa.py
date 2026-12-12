# -*- coding: utf-8 -*-
r"""MCR · baixar resultados da Mega-Sena do serviço público da Caixa (Claude Fable, 23/11/2026).
AUTORIZAÇÃO: doug, 23/11/2026 16:51 ("Sim, você pode baixar"), para os sorteios depois do 3033.
O que faz:
  - pede um concurso por vez a https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/<n> (0,5 s entre pedidos, sem nenhum dado do doug);
  - guarda a resposta crua em MEGA_REAL\caixa_json\<n>.json (não baixa de novo o que já tem);
  - acrescenta os concursos novos em MEGA_REAL\entradas\real\sorteios.csv (cópia de segurança antes, uma só);
  - grava MEGA_REAL\entradas\real\sorteios_caixa_detalhe.csv com data, ordem de saída das bolas, local, acumulou, ganhadores e prêmios.
Uso: python baixar_caixa.py [--de 3034] [--ate ULTIMO] [--so-detalhe 2933-2955,3011-3033]"""
import argparse
import csv
import json
import os
import shutil
import sys
import time
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
MEGA = os.path.dirname(AQUI)
CRU = os.path.join(MEGA, 'caixa_json')
SORTEIOS = os.path.join(MEGA, 'entradas', 'real', 'sorteios.csv')
DETALHE = os.path.join(MEGA, 'entradas', 'real', 'sorteios_caixa_detalhe.csv')
URL = 'https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/'


def pedir(n=''):
    req = urllib.request.Request(URL + str(n), headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    for tent in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:
            erro = e
            time.sleep(2 + 3 * tent)
    raise RuntimeError(f'concurso {n}: {erro}')


def obter(n):
    arq = os.path.join(CRU, f'{n}.json')
    if os.path.exists(arq):
        return json.load(open(arq, encoding='utf-8')), False
    j = pedir(n)
    if int(j.get('numero') or 0) != n or len(j.get('listaDezenas') or []) != 6:
        raise RuntimeError(f'concurso {n}: resposta estranha')
    json.dump(j, open(arq, 'w', encoding='utf-8'), ensure_ascii=False)
    time.sleep(0.5)
    return j, True


def faixas(txt):
    out = []
    for p in (txt or '').split(','):
        if '-' in p:
            a, b = p.split('-')
            out += list(range(int(a), int(b) + 1))
        elif p.strip():
            out.append(int(p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--de', type=int)
    ap.add_argument('--ate', type=int)
    ap.add_argument('--so-detalhe', default='', help='concursos antigos de que só falta o detalhe (data, ordem, local)')
    a = ap.parse_args()
    os.makedirs(CRU, exist_ok=True)
    tem = {}
    with open(SORTEIOS, encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter=';'):
            tem[int(r['concurso'])] = [int(r[f'd{i}']) for i in range(1, 7)]
    ultimo = int(pedir()['numero'])
    de = a.de or max(tem) + 1
    ate = min(a.ate or ultimo, ultimo)
    baixados, novos, diverg = 0, [], []
    for n in list(range(de, ate + 1)) + faixas(a.so_detalhe):
        j, novo = obter(n)
        baixados += novo
        dz = sorted(int(x) for x in j['listaDezenas'])
        if n in tem:
            if sorted(tem[n]) != dz:
                diverg.append(n)
        else:
            novos.append((n, dz))
    if novos:
        bk = SORTEIOS + '.antes_caixa_23nov'
        if not os.path.exists(bk):
            shutil.copy2(SORTEIOS, bk)
        with open(SORTEIOS, 'a', newline='', encoding='utf-8') as f:
            w = csv.writer(f, delimiter=';')
            for n, dz in sorted(novos):
                w.writerow([n] + dz)
    linhas = []
    for arq in os.listdir(CRU):
        j = json.load(open(os.path.join(CRU, arq), encoding='utf-8'))
        d = j.get('dataApuracao') or ''
        rateio = {int(x.get('faixa') or 0): x for x in (j.get('listaRateioPremio') or [])}
        linhas.append([int(j['numero']), f'{d[6:10]}-{d[3:5]}-{d[0:2]}' if len(d) == 10 else '', ' '.join(j.get('dezenasSorteadasOrdemSorteio') or []),
                       (j.get('localSorteio') or '').strip(), (j.get('nomeMunicipioUFSorteio') or '').strip(), int(bool(j.get('acumulado'))),
                       rateio.get(1, {}).get('numeroDeGanhadores', ''), rateio.get(2, {}).get('numeroDeGanhadores', ''), rateio.get(3, {}).get('numeroDeGanhadores', ''),
                       rateio.get(1, {}).get('valorPremio', ''), rateio.get(2, {}).get('valorPremio', ''), rateio.get(3, {}).get('valorPremio', ''), j.get('valorArrecadado', '')])
    with open(DETALHE, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['concurso', 'data', 'ordem_de_saida', 'local', 'cidade', 'acumulou', 'ganhadores_6', 'ganhadores_5', 'ganhadores_4', 'premio_6', 'premio_5', 'premio_4', 'arrecadado'])
        w.writerows(sorted(linhas))
    print(json.dumps(dict(ultimo_na_caixa=ultimo, pedidos_feitos_agora=baixados, concursos_novos_no_sorteios_csv=len(novos), primeiro_novo=novos[0][0] if novos else None,
                          ultimo_novo=novos[-1][0] if novos else None, divergentes_do_que_ja_havia=diverg, linhas_no_detalhe=len(linhas)), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
