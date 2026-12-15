# -*- coding: utf-8 -*-
"""Confere o cruzamento suspeito ganhadores_6(t) x mar_lon(t+1) (r = -0,18 na varredura). Claude, 01/12/2026."""
import csv, math, warnings
warnings.filterwarnings("ignore")
import numpy as np
from scipy import stats
S = "E:/PROJETOS/MCR - padro de dados massivos/VARREDURA_COMPLETA_01DEZ"
rows = list(csv.reader(open(S + "/tabela_mestra.csv", encoding="utf-8")))
cab = rows[0]; idx = {n: i for i, n in enumerate(cab)}
def col(n):
    return np.array([float(r[idx[n]]) if r[idx[n]] != "" else np.nan for r in rows[1:]])
conc = np.array([int(r[0]) for r in rows[1:]])
g6, g5, g4 = col("caixa_ganhadores_6"), col("caixa_ganhadores_5"), col("caixa_ganhadores_4")
mar = col("ceu_mar_lon"); mar_s, mar_c = np.sin(np.radians(mar)), np.cos(np.radians(mar))
ok = np.isfinite(g6) & np.isfinite(mar)
print("concursos com os dois:", int(ok.sum()), " ganhadores_6: média %.2f, máx %d, %% com 0: %.0f%%" % (np.nanmean(g6), np.nanmax(g6), 100 * np.mean(g6[ok] == 0)))
def lagcorr(a, b, lag):
    x, y = a[:len(a) - lag] if lag else a, b[lag:]
    m = np.isfinite(x) & np.isfinite(y)
    return stats.spearmanr(x[m], y[m]).statistic, stats.pearsonr(x[m], y[m])[0], int(m.sum())
print("\nCorrelação ganhadores_6(t) x mar_lon(t+lag), Spearman (não liga para cauda pesada) e Pearson, lags -6..12 (negativo = Marte antes):")
for lag in list(range(0, 13)):
    s, p, n = lagcorr(g6, mar, lag); print(f"  lag +{lag:2d}: spearman {s:+.3f}  pearson {p:+.3f}  (n {n})")
for lag in range(1, 7):
    s, p, n = lagcorr(mar, g6, lag); print(f"  Marte(t) -> ganhadores_6(t+{lag}): spearman {s:+.3f}  pearson {p:+.3f}")
# 1) sem os extremos
lim = np.nanquantile(g6, 0.99); g6c = np.where(g6 > lim, lim, g6)
print("\nCom ganhadores_6 cortado no percentil 99 (", lim, "):", " ".join("lag+%d pearson %+.3f" % (l, lagcorr(g6c, mar, l)[1]) for l in (0, 1, 2)))
# 2) o que realmente tem: tendência no tempo de ganhadores_6?
t = np.arange(len(g6)); m = np.isfinite(g6)
print("ganhadores_6 contra o tempo: spearman %+.3f; Marte (lon) contra o tempo: spearman %+.3f (ciclo de 687 dias, ~98 concursos)" % (stats.spearmanr(t[m], g6[m]).statistic, stats.spearmanr(t[m], mar[m]).statistic))
# 3) sem a memória lenta: tira média móvel de 101 concursos e repete
def semlento(x, j=101):
    k = np.ones(j) / j; ma = np.convolve(np.nan_to_num(x, nan=np.nanmean(x)), k, mode="same"); return x - ma
a, b = semlento(g6), semlento(mar)
print("sem a parte lenta (média móvel 101): spearman lag+1 %+.3f, lag+0 %+.3f" % (lagcorr(a, b, 1)[0], lagcorr(a, b, 0)[0]))
# 4) permutação por deslocamento circular de Marte (mantém a lentidão): p do lag+1
rng = np.random.default_rng(1); base = lagcorr(g6, mar, 1)[0]; cont = 0; N = 2000; v = []
for _ in range(N):
    sh = np.roll(mar, int(rng.integers(150, len(mar) - 150))); v.append(lagcorr(g6, sh, 1)[0])
v = np.array(v); print("deslocamento circular de Marte (2.000): spearman real %+.3f; p bilateral = %.4f; |r| do acaso: mediana %.3f, máx %.3f" % (base, (np.sum(np.abs(v) >= abs(base)) + 1) / (N + 1), np.median(np.abs(v)), np.abs(v).max()))
# 5) binário: houve ganhador da sena? (0/1) contra seno e cosseno
b6 = (g6 > 0).astype(float); b6[~m] = np.nan
print("houve ganhador da sena (0/1) x seno/cosseno de Marte, lag+1: %+.3f / %+.3f" % (lagcorr(b6, mar_s, 1)[0], lagcorr(b6, mar_c, 1)[0]))
