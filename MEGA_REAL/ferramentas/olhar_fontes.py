# -*- coding: utf-8 -*-
"""Só leitura: mostra abas, cabeçalhos e tamanho das fontes da Mega (Claude, 20/11/2026)."""
import sys, openpyxl
for c in sys.argv[1:]:
    wb = openpyxl.load_workbook(c, read_only=True, data_only=True)
    print('=====', c)
    for ws in wb.worksheets:
        it = ws.iter_rows(values_only=True)
        cab = next(it, None); l1 = next(it, None); l2 = next(it, None)
        n = 2 + sum(1 for _ in it)
        print('--- aba', ws.title, 'linhas~', n, 'colunas', len(cab or []))
        print('cab:', list(cab or [])[:80])
        print('l1 :', list(l1 or [])[:80])
        print('l2 :', list(l2 or [])[:40])
    wb.close()
