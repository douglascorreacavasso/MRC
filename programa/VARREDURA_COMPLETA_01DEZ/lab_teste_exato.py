# -*- coding: utf-8 -*-
"""Teste EXATO por concurso das 99 técnicas do Laboratório Esotérico (versão 2 da entrega, com n_<técnica> por concurso). Claude, 01/12/2026.
Para cada técnica e concurso: acertos h ~ Hipergeométrica(60, n marcadas, 6 sorteadas): média n/10, variância n·(6/60)·(54/60)·(60−n)/59.
z = Σ(h − média) / √Σvariância  (3.089 concursos, normal é segura); 4 blocos de tempo; 1ª e 2ª metade; Bonferroni pelas 99 técnicas.
Saídas: lab_teste_exato.csv e a seção 'Laboratório (teste exato)' em VARREDURA_CRUA.md."""
import csv
import math

import numpy as np

LAB = "E:/PROJETOS/LABORATORIO ESOTERICO/PROGRAMA_V1/SAIDA/para_o_MCR/tecnicas_por_concurso.csv"
S = "E:/PROJETOS/MCR - padro de dados massivos/VARREDURA_COMPLETA_01DEZ"
rows = list(csv.DictReader(open(LAB, encoding="utf-8"), delimiter=";"))
tec = [k[2:] for k in rows[0] if k.startswith("c_")]
N = len(rows)
res = []
for t in tec:
    h = np.array([float(r["c_" + t]) for r in rows])
    n = np.array([float(r["n_" + t]) for r in rows])
    mu = n / 10.0
    var = n * (6 / 60) * (54 / 60) * (60 - n) / 59
    z = float((h - mu).sum() / math.sqrt(var.sum()))
    blocos = [float((h[a:b] - mu[a:b]).sum() / math.sqrt(var[a:b].sum())) for a, b in zip(np.linspace(0, N, 5).astype(int)[:-1], np.linspace(0, N, 5).astype(int)[1:])]
    meio = N // 2
    z1 = float((h[:meio] - mu[:meio]).sum() / math.sqrt(var[:meio].sum()))
    z2 = float((h[meio:] - mu[meio:]).sum() / math.sqrt(var[meio:].sum()))
    p = math.erfc(abs(z) / math.sqrt(2))
    res.append((abs(z), t, z, p, float(h.mean()), float(mu.mean()), blocos, z1, z2))
res.sort(reverse=True)
lim_bonf = 3.35                                                    # z bilateral com Bonferroni para 99 técnicas (alfa 0,05)
with open(S + "/lab_teste_exato.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["tecnica", "z", "p_bilateral", "media_acertos", "esperado_medio", "z_bloco1", "z_bloco2", "z_bloco3", "z_bloco4", "z_1a_metade", "z_2a_metade", "passa_bonferroni_99"])
    for a, t, z, p, m, e, bl, z1, z2 in res:
        w.writerow([t, round(z, 2), f"{p:.3g}", round(m, 4), round(e, 4)] + [round(x, 2) for x in bl] + [round(z1, 2), round(z2, 2), "SIM" if a > lim_bonf else "não"])
n_sim = sum(1 for r in res if r[0] > lim_bonf)
n2 = sum(1 for r in res if r[0] > 2)
L = ["", "## Laboratório Esotérico: teste exato por concurso (versão 2 da entrega)", "",
     f"- {len(tec)} técnicas × {N} concursos; esperado e variância pela hipergeométrica de cada concurso (n marcadas por concurso). Tabela: `lab_teste_exato.csv`.",
     f"- Passam do limite de Bonferroni para 99 técnicas (|z| > {lim_bonf}): **{n_sim}**. Com |z| > 2: {n2} (o acaso daria cerca de {0.0455 * len(tec):.1f}).",
     f"- Maior |z|: {res[0][0]:.2f} ({res[0][1]}); média de acertos {res[0][4]:.4f} contra {res[0][5]:.4f} esperado."]
for a, t, z, p, m, e, bl, z1, z2 in res[:8]:
    L.append(f"  - {t}: z {z:+.2f} (blocos {', '.join(f'{x:+.1f}' for x in bl)}; 1ª metade {z1:+.1f}, 2ª metade {z2:+.1f})")
texto = open(S + "/VARREDURA_CRUA.md", encoding="utf-8").read()
ini = texto.index("## Família própria: Laboratório Esotérico")
open(S + "/VARREDURA_CRUA.md", "w", encoding="utf-8").write(texto[:ini] + "## Família própria: Laboratório Esotérico (o teste exato abaixo substitui o provisório de antes, que usava o esperado típico do catálogo antigo)" + "\n".join(L))
print("\n".join(L))
