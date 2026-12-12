# -*- coding: utf-8 -*-
"""Pós-processo do cru (Claude, 01/12/2026): acrescenta em cruzamentos_com_atraso.csv duas colunas de LEITURA, sem apagar nenhuma linha:
 - r_no_mesmo_instante: correlação das mesmas duas colunas no MESMO concurso (se for grande, o 'atraso' pode ser só eco dela);
 - lenta_ou_calendario: SIM se alguma das duas é lenta (autocorrelação da própria série > 0,98) ou de calendário (mês, ramo do mês): duas séries lentas se cruzam por tendência em comum.
Gera também RESUMO_DA_LEITURA.md com quantas das linhas 'acima do acaso' sobram depois dessas duas marcas."""
import csv
import numpy as np

S = "E:/PROJETOS/MCR - padro de dados massivos/VARREDURA_COMPLETA_01DEZ"
rows = list(csv.reader(open(S + "/tabela_mestra.csv", encoding="utf-8")))
cab = rows[0][1:]
dados = rows[1:]
idx = {n: i for i, n in enumerate(cab)}
conc = [int(r[0]) for r in dados]
usar = [k for k, c in enumerate(conc) if 17 <= c <= 3010 and not (2933 <= c <= 2955)]


def serie(n):
    v = np.array([float(dados[k][idx[n] + 1]) if dados[k][idx[n] + 1] != "" else np.nan for k in usar])
    return v


def branco(x):
    x = x - np.nanmean(x)
    A = np.column_stack([x[1:-1], x[:-2]])
    c, *_ = np.linalg.lstsq(A, x[2:], rcond=None)
    r = x[2:] - A @ c
    return (r - r.mean()) / (r.std() + 1e-12)


cache = {}


def W(n):
    if n not in cache:
        cache[n] = branco(serie(n))
    return cache[n]


lenta = {}


def eh_lenta(n):
    if n not in lenta:
        x = serie(n)
        x = x - np.nanmean(x)
        ac = float(np.nansum(x[:-1] * x[1:]) / (np.nansum(x * x) + 1e-12))
        lenta[n] = ac > 0.98 or n in ("caixa_mes", "ceu_mes_ramo") or n.endswith("_dia_pessoal") or "mes" in n
    return lenta[n]


ent = list(csv.reader(open(S + "/cruzamentos_com_atraso.csv", encoding="utf-8")))
saida = [ent[0] + ["r_no_mesmo_instante", "lenta_ou_calendario"]]
sim, sobra = 0, []
for r in ent[1:]:
    a, b = r[2], r[3]
    r0 = float(np.mean(W(a) * W(b)))
    ln = "SIM" if (eh_lenta(a) or eh_lenta(b)) else "não"
    saida.append(r + [round(r0, 3), ln])
    if r[6] == "SIM":
        sim += 1
        if ln == "não":
            sobra.append((r, r0))
with open(S + "/cruzamentos_com_atraso.csv", "w", newline="", encoding="utf-8") as fh:
    csv.writer(fh).writerows(saida)
L = ["# Leitura do cru (marcas, sem apagar nada)", "",
     f"- Linhas 'acima do acaso' com atraso: {sim}.",
     f"- Sobram {len(sobra)} depois de tirar as que envolvem coluna lenta ou de calendário (duas séries lentas se cruzam por tendência em comum).",
     f"- Dessas, com correlação no mesmo instante pequena (|r0| < 0,10, ou seja, não é só eco do mesmo concurso): {sum(1 for r, r0 in sobra if abs(r0) < 0.10)}.", "",
     "## As que sobram com |r no mesmo instante| < 0,10 (as mais limpas)", "", "| |r| | atraso | A (t) | B (t+atraso) | r | z | r no mesmo instante |", "|---|---|---|---|---|---|---|"]
for r, r0 in [x for x in sobra if abs(x[1]) < 0.10][:40]:
    L.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r0:+.3f} |")
open(S + "/RESUMO_DA_LEITURA.md", "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))
