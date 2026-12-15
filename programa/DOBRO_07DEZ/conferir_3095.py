# -*- coding: utf-8 -*-
"""Confere TODOS os palpites congelados antes do concurso 3095 (06/12 20:00): 33 36 44 46 47 60."""
import json, math
from math import comb
SAI = {33, 36, 44, 46, 47, 60}
def p_ge(h, n):  # chance de >= h acertos com n dezenas (hipergeométrica 6 de 60)
    return sum(comb(6, k) * comb(54, n - k) for k in range(h, min(6, n) + 1)) / comb(60, n)
P = [
 ("Codex · astral (jogo 6)", "astral_signo", [10,11,19,23,35,47]),
 ("Codex · numérico (jogo 6)", "numerico", [33,34,41,43,53,56]),
 ("Codex · combinado (jogo 6)", "combinado", [33,34,41,42,45,56]),
 ("Codex · pirâmide V2 (jogo 6)", "v2", [1,5,10,19,23,35]),
 ("Codex · pirâmide V3 (jogo 6)", "v3", [10,11,19,23,35,47]),
 ("Codex · pirâmide V1 (jogo experimental)", "v1", [10,20,22,28,49,52]),
 ("Codex · rodada contínua (10 mil ataques)", "rodada", [13,21,25,35,42,49]),
 ("Claude · mapa de sorte (Áries)", "aries", [1,13,25,37,49]),
 ("Claude · método astral da Mega (1 dezena)", "metodo", [36]),
 ("Claude · triângulo, Sol (1 dezena)", "tri_sol", [10]),
 ("Claude · triângulo, Ascendente (1 dezena)", "tri_asc", [1]),
]
G = [
 ("Codex · astral (20)", [1,5,10,11,19,23,28,30,32,33,34,35,36,40,41,45,46,47,49,56]),
 ("Codex · numérico (20)", [5,10,11,13,16,33,34,35,37,41,42,43,45,46,49,50,51,53,54,56]),
 ("Codex · combinado (20)", [7,8,13,32,33,34,37,41,42,43,45,46,49,50,51,52,53,54,56,60]),
 ("Codex · pirâmide V2 (20)", [1,5,10,11,19,20,23,28,30,32,33,34,35,36,40,45,46,49,53,56]),
 ("Codex · pirâmide V3 (20)", [1,5,7,10,11,19,23,28,30,32,33,35,36,40,41,45,46,49,52,56]),
 ("Codex · rodada contínua (20)", [2,7,9,11,13,15,21,23,25,33,35,42,44,45,46,49,53,55,56,60]),
]
out = {"sorteio": sorted(SAI), "palpites": [], "grupos": []}
print("Sorteio 3095:", sorted(SAI))
for nome, k, d in P:
    h = len(SAI & set(d)); out["palpites"].append(dict(nome=nome, dezenas=d, acertos=h, chance_ao_acaso=round(p_ge(h, len(d)), 4)))
    print(f"{nome:46s} {d} -> {h} acerto(s)  (chance de >= isso ao acaso: {p_ge(h,len(d)):.3f})")
for nome, d in G:
    h = len(SAI & set(d)); out["grupos"].append(dict(nome=nome, dezenas=d, acertos=h, chance_ao_acaso=round(p_ge(h, 20), 4), esperado=2.0))
    print(f"{nome:46s} 20 dezenas -> {h} (esperado 2,0; chance de >= isso: {p_ge(h,20):.3f})")
json.dump(out, open("conferencia_3095.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
