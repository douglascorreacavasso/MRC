# -*- coding: utf-8 -*-
"""26/11: (1) pares de colunas só contam desenho repetido em TEMPOS diferentes (no mesmo tempo é correlação, não repetição);
(2) sonda de vídeo sem o quadrado que anda em ciclo (era padrão de verdade dentro do "controle")"""
def trocar(p, velho, novo):
    s = open(p, encoding="utf-8").read()
    assert velho in s, (p, velho[:70])
    open(p, "w", encoding="utf-8").write(s.replace(velho, novo, 1))

F = "mcr6_ferramentas.py"
trocar(F, "def _melhor_par(a, b, m, mesmo):", "def _melhor_par(a, b, m, mesmo, banda=None):")
trocar(F, "    if mesmo:\n        i = np.arange(C.shape[0])[:, None]\n        j = np.arange(C.shape[1])[None, :]\n        C[np.abs(i - j) < m] = -2",
          "    if mesmo or banda:                             # mesma série, ou colunas diferentes no MESMO tempo (isso é correlação, não repetição)\n        i = np.arange(C.shape[0])[:, None]\n        j = np.arange(C.shape[1])[None, :]\n        C[np.abs(i - j) < (banda or m)] = -2")
s = open(F, encoding="utf-8").read()
assert s.count("_melhor_par(series[a], series[b], wp, False)") == 1 and s.count("_melhor_par(cols[a_], cols[b_], wp, False)") == 1
s = s.replace("_melhor_par(series[a], series[b], wp, False)", "_melhor_par(series[a], series[b], wp, False, banda=wp)").replace("_melhor_par(cols[a_], cols[b_], wp, False)", "_melhor_par(cols[a_], cols[b_], wp, False, banda=wp)")
open(F, "w", encoding="utf-8").write(s)

I = "inventario_mcr.py"
trocar(I, "            x = (t * 2) % (lado - 8)\n            q[20:28, x:x + 8] += 60", "            x = int(rng.integers(0, lado - 8))                      # quadrado em posição ALEATÓRIA (sem ciclo escondido no controle)\n            q[20:28, x:x + 8] += 60")
print("ok")
