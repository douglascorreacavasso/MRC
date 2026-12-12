# -*- coding: utf-8 -*-
"""aplica ajustes (nulos em 2 etapas, eventos dilatados) no crivo e no guiado"""
import re

def trocar(p, velho, novo, vezes=1):
    s = open(p, encoding="utf-8").read()
    assert velho in s, (p, velho[:60])
    open(p, "w", encoding="utf-8").write(s.replace(velho, novo, vezes))

# crivo: nulos baratos com mais amostras e ALFA importado
trocar("mcr6_crivo.py", """    nul = []
    for _ in range(NS):
        yy = np.roll(yz[cut:], int(rng.integers(5, n - cut - 5)))
        nul.append(1 - np.sum((yy - pred) ** 2) / np.sum((yy - yz[:cut].mean()) ** 2))""",
       """    nul = []
    for _ in range(999):
        yy = np.roll(yz[cut:], int(rng.integers(5, n - cut - 5)))
        nul.append(1 - np.sum((yy - pred) ** 2) / np.sum((yy - yz[:cut].mean()) ** 2))""")
# guiado: padrao_de_padrao com eventos dilatados e 2 etapas
s = open("mcr6_guiado.py", encoding="utf-8").read()
a = s.index("def padrao_de_padrao")
b = s.index("# ------------------------------------------------------------------ BIBLIOTECA")
novo = '''def padrao_de_padrao(X, nomes, rng, limiar=1.8):
    """as rajadas de cada coluna (nível 1) viram uma nova série de eventos (nível 2): o intervalo entre rajadas é regular? há ritmo nele?"""
    n, m = X.shape
    out = []
    for j in range(m):
        v = z(X[:, j] - np.convolve(X[:, j], np.ones(25) / 25, mode="same"))
        e = np.abs(v) > limiar
        e = np.convolve(e.astype(float), np.ones(9), mode="same") > 0                      # une pedaços da mesma rajada
        on = np.flatnonzero(e & ~np.roll(e, 1))
        if len(on) < 6:
            continue
        iv = np.diff(on)
        cv = float(iv.std() / iv.mean())
        pm = int(min(60, max(3, np.median(iv) * 2)))
        ind = np.zeros(n)
        ind[on] = 1
        f_real = max(_forca_dobra(ind, p) for p in range(2, pm))

        def nulo(k):
            pos = np.sort(rng.choice(n, len(on), replace=False))
            ii = np.zeros(n)
            ii[pos] = 1
            return -float(np.diff(pos).std() / np.diff(pos).mean()), max(_forca_dobra(ii, p) for p in range(2, pm))

        par = [nulo(0) for _ in range(299)]
        p_reg = p_max(-cv, [a for a, _ in par])
        p_rit = p_max(f_real, [b for _, b in par])
        if min(p_reg, p_rit) * 2 * m > ALFA * 20:                                                # só aprofunda o que é promissor
            continue
        par += [nulo(0) for _ in range(2200)]
        p_reg = p_max(-cv, [a for a, _ in par])
        p_rit = p_max(f_real, [b for _, b in par])
        padj = min(p_reg, p_rit) * 2 * m
        if padj <= ALFA:
            mediana = float(np.median(iv))
            out.append(achado("padrao_de_padrao", "ritmo_das_rajadas", f"{nomes[j]}: as rajadas (nível 1) voltam de {mediana:g} em {mediana:g} (regularidade CV {cv:.2f}; acaso {-np.mean([a for a, _ in par]):.2f}) — padrão dentro do padrão",
                              1 / max(cv, 1e-3), padj, coluna=nomes[j], intervalo_mediano=mediana, cv=cv, rajadas=int(len(on))))
    return out


'''
s = s[:a] + novo + s[b:]
s = s.replace("from mcr6_ferramentas import ALFA, NS,", "from mcr6_ferramentas import ALFA, NS, nulos_adapt,")
# biblioteca: confirmação com dado novo é UMA hipótese: alfa 0,05
s = s.replace('ESTADOS = (', 'ALFA_CONF = 0.05\nESTADOS = (')
bi = s.index("class Biblioteca")
s = s[:bi] + s[bi:].replace("<= ALFA", "<= ALFA_CONF")
# investigar_pista: 99 substitutos, limiar no percentil 98
s = s.replace("""    for _ in range(NS):
        mx = -1.0
        for j in range(m):""", """    for _ in range(99):
        mx = -1.0
        for j in range(m):""")
s = s.replace("lim = float(np.quantile(nulos, 0.95))", "lim = float(np.quantile(nulos, 0.98))")
open("mcr6_guiado.py", "w", encoding="utf-8").write(s)
print("ok")
