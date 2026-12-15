# -*- coding: utf-8 -*-
def trocar(p, velho, novo):
    s = open(p, encoding="utf-8").read()
    assert velho in s, (p, velho[:70])
    open(p, "w", encoding="utf-8").write(s.replace(velho, novo, 1))

F = "mcr6_ferramentas.py"
# ajudante de deslocamento separado por coluna
trocar(F, "def p_max(real, nulos):", '''def desloca_colunas(M, rng, grupo=1):
    """substituto por deslocamento circular COLUNA A COLUNA com afastamento mínimo n/m entre as colunas (grupo = linhas por coluna, p.ex. 3 tipos de evento).
    Evita que um deslocamento sortudo realinhe de novo as colunas que realmente andam juntas e contamine a régua do acaso."""
    M = np.asarray(M)
    n = M.shape[1] if M.ndim == 2 and grupo > 1 else M.shape[0]
    if grupo > 1:                                  # M: (linhas = colunas*grupo, n)
        m = M.shape[0] // grupo
        sep = max(1, n // m)
        offs = (int(rng.integers(0, n)) + rng.permutation(m) * sep) % n
        return np.array([np.roll(M[i], int(offs[i // grupo])) for i in range(M.shape[0])])
    m = M.shape[1]
    sep = max(1, n // m)
    offs = (int(rng.integers(0, n)) + rng.permutation(m) * sep) % n
    return np.column_stack([np.roll(M[:, j], int(offs[j])) for j in range(m)])


def p_max(real, nulos):''')
# perfil
trocar(F, "janelas=(24, 48), escalas=(1.0, 0.5, 2.0), cruzado=True, max_n=600, ns=None", "janelas=(20, 40), escalas=(1.0, 0.5, 2.0), cruzado=True, max_n=1200, ns=None")
# episodios
trocar(F, "        Es = np.array([np.roll(e, int(rng.integers(1, n))) for e in E])\n        return float(np.where(tri, _escore_pares(Es, dmax), 0.0).max())",
          "        Es = desloca_colunas(E, rng, grupo=3)\n        return float(np.where(tri, _escore_pares(Es, dmax), 0.0).max())")
# grupos e fatores
trocar(F, "        S = np.array([np.roll(Yz[:, j], int(rng.integers(1, len(Yz)))) for j in range(m)]).T\n        Rs = S.T @ S / len(S)",
          "        S = desloca_colunas(Yz, rng)\n        Rs = S.T @ S / len(S)")
trocar(F, "        S = np.array([np.roll(Yz[:, j], int(rng.integers(1, len(Yz)))) for j in range(m)]).T\n        nulo.append(",
          "        S = desloca_colunas(Yz, rng)\n        nulo.append(")
# direcao causal
trocar(F, "        Ds = np.array([np.roll(D[:, j], int(rng.integers(1, n - 1))) for j in range(m)]).T\n        return maxfora(corrs(Ds))",
          "        return maxfora(corrs(desloca_colunas(D, rng)))")
# previsao: ganho mínimo de 25% sobre o melhor ingênuo
trocar(F, "if p <= ALFA and mae < 0.9 * min(ingenuo, media):", "if p <= ALFA and mae < 0.75 * min(ingenuo, media):")

G = "mcr6_guiado.py"
s = open(G, encoding="utf-8").read()
a = s.index("def padrao_de_padrao")
b = s.index("# ------------------------------------------------------------------ BIBLIOTECA")
novo = '''def _rajadas(v, limiar):
    e = np.abs(v) > limiar
    e = np.convolve(e.astype(float), np.ones(9), mode="same") > 0                      # une pedaços da mesma rajada
    return np.flatnonzero(e & ~np.roll(e, 1))


def _estat_rajadas(x, limiar, n):
    v = z(x - np.convolve(x, np.ones(25) / 25, mode="same"))
    on = _rajadas(v, limiar)
    if len(on) < 6:
        return None
    iv = np.diff(on)
    cv = float(iv.std() / iv.mean())
    pm = int(min(60, max(3, np.median(iv) * 2)))
    ind = np.zeros(n)
    ind[on] = 1
    return -cv, max(_forca_dobra(ind, p) for p in range(2, pm)), on, iv


def padrao_de_padrao(X, nomes, rng, limiar=1.8):
    """as rajadas de cada coluna (nível 1) viram uma nova série de eventos (nível 2): o intervalo entre rajadas é regular? há ritmo nele?
    O acaso aqui é a MESMA detecção de rajadas aplicada a séries AR(1) de mesma textura (nada de colocar eventos soltos: a detecção já impõe espaçamento mínimo)."""
    n, m = X.shape
    out = []
    for j in range(m):
        r = _estat_rajadas(X[:, j], limiar, n)
        if r is None:
            continue
        sreg, srit, on, iv = r
        base = z(X[:, j])

        def nulos(k):
            res = []
            for _ in range(k):
                q = _estat_rajadas(ar1_de(base, rng), limiar, n)
                res.append(q[:2] if q else (-1.0, 0.0))
            return res

        par = nulos(99)
        p_reg = p_max(sreg, [a for a, _ in par])
        p_rit = p_max(srit, [b for _, b in par])
        if min(p_reg, p_rit) * 2 * m > ALFA * 10:
            continue
        par += nulos(150)
        p_reg = p_max(sreg, [a for a, _ in par])
        p_rit = p_max(srit, [b for _, b in par])
        padj = min(p_reg, p_rit) * 2 * m
        if padj <= ALFA:
            mediana = float(np.median(iv))
            out.append(achado("padrao_de_padrao", "ritmo_das_rajadas", f"{nomes[j]}: as rajadas (nível 1) voltam de {mediana:g} em {mediana:g} (regularidade CV {-sreg:.2f}; acaso {-np.mean([a for a, _ in par]):.2f}) — padrão dentro do padrão",
                              1 / max(-sreg, 1e-3), padj, coluna=nomes[j], intervalo_mediano=mediana, cv=float(-sreg), rajadas=int(len(on))))
    return out


'''
s = s[:a] + novo + s[b:]
s = s.replace("from mcr6_ferramentas import ALFA, NS, nulos_adapt,", "from mcr6_ferramentas import ALFA, NS, ar1_de, nulos_adapt,")
open(G, "w", encoding="utf-8").write(s)
print("ok")
