# -*- coding: utf-8 -*-
"""Mapa astral de CADA sorteio da Mega (concursos 1..3095) para a ideia do doug: signo de maior sorte, números do signo.
O mapa usa SÓ a data e a hora do sorteio (20:00 de Brasília, com horário de verão) e a cidade (São Paulo): nenhuma dezena sorteada entra nele.
Cálculo: motor do ASTRAL (efemerides.py: posições, casas Placidus, fuso). Claude, 06/12/2026."""
import csv, json, math, os, sys
sys.path.insert(0, r"E:/PROJETOS/ASTRAL/PROGRAMA_V1")
from astral import efemerides as E

AQUI = os.path.dirname(os.path.abspath(__file__))
LAT, LON = -23.5505, -46.6333              # São Paulo (Espaço da Sorte); sorteios antigos foram em outras cidades: aviso no relatório
ev = json.load(open(r"E:/PROJETOS/ASTRAL/PROGRAMA_V1/astral/eventos_mega.json", encoding="utf-8"))["sorteios"]
sorteios = {}
for r in csv.DictReader(open(r"E:/PROJETOS/LABORATORIO ESOTERICO/PROGRAMA_V1/SAIDA/para_o_MCR/tecnicas_por_concurso.csv", encoding="utf-8"), delimiter=";"):
    sorteios[int(r["concurso"])] = [int(r["d%d" % i]) for i in range(1, 7)]
for r in csv.DictReader(open(r"E:/PROJETOS/MCR - padro de dados massivos/MEGA_REAL/entradas/real/sorteios_caixa_detalhe.csv", encoding="utf-8-sig"), delimiter=";"):
    c = int(r["concurso"])
    if c not in sorteios:
        sorteios[c] = [int(x) for x in r["ordem_de_saida"].split()]
CORPOS = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu", "nod")
cols = ["concurso", "data", "fuso", "d1", "d2", "d3", "d4", "d5", "d6"] + [c + "_lon" for c in CORPOS] + ["asc_lon", "mc_lon", "parte_fortuna_lon", "diurno", "dia_semana"]
out = []
for c, data in ev:
    a, m, d = [int(x) for x in data.split("-")]
    fu, _ = E.fuso_brasil(a, m, d, 20.0)
    jd = E.jd_de(a, m, d, 20.0 - fu)
    pos = E.posicoes(jd)
    cs = E.casas(jd, LAT, LON)
    asc, mc, cusp = cs["asc"], cs["mc"], cs["cuspides"]
    diurno = E.casa_de(pos["sol"][0], cusp) >= 7          # Sol acima do horizonte = casas 7 a 12
    pf = (asc + pos["lua"][0] - pos["sol"][0]) % 360 if diurno else (asc + pos["sol"][0] - pos["lua"][0]) % 360
    s = sorteios.get(c, [0] * 6)
    import datetime
    out.append([c, data, fu] + s + [round(pos[k][0], 4) for k in CORPOS] + [round(asc, 4), round(mc, 4), round(pf, 4), int(diurno), datetime.date(a, m, d).weekday()])
with open(os.path.join(AQUI, "mapas_sorte.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(cols); w.writerows(out)
print(len(out), "concursos; com sorteio:", sum(1 for r in out if r[3] > 0), "ultimo com sorteio:", max(r[0] for r in out if r[3] > 0), "ultimo mapa:", out[-1][:3])
