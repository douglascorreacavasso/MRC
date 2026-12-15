# -*- coding: utf-8 -*-
def trocar(p, velho, novo):
    s = open(p, encoding="utf-8").read()
    assert velho in s, (p, velho[:70])
    open(p, "w", encoding="utf-8").write(s.replace(velho, novo, 1))

G = "mcr6_guiado.py"
trocar(G, """        par = nulos(99)
        p_reg = p_max(sreg, [a for a, _ in par])
        p_rit = p_max(srit, [b for _, b in par])
        if min(p_reg, p_rit) * 2 * m > ALFA * 10:
            continue
        par += nulos(150)""", """        par = nulos(99)
        p_reg = p_max(sreg, [a for a, _ in par])
        p_rit = p_max(srit, [b for _, b in par])
        if min(p_reg, p_rit) > 0.06:                                                           # claramente acaso: não gasta mais tempo
            continue
        par += nulos(2400)""")

F = "mcr6_ferramentas.py"
s = open(F, encoding="utf-8").read()
a = s.index("    est, pr = tudo(cols)\n    real_max")
b = s.index("    return out\n", a)
novo = '''    est, pr = tudo(cols)
    real_c = max(e[0] for e in est)
    real_p = max(pr) if pr else -2.0
    nc, npr = [], []

    def um_nulo():
        est_s, pr_s = tudo([surr_fase(v, rng) for v in cols])
        nc.append(max(e[0] for e in est_s))
        npr.append(max(pr_s) if pr_s else -2.0)

    for _ in range(NS):
        um_nulo()
    if min(p_max(real_c, nc), p_max(real_p, npr)) <= 0.10:
        for _ in range(NS2):
            um_nulo()
    out = []
    for j, e in enumerate(est):
        s_, w, f, i, k, c = e
        p = p_max(s_, nc)                              # colunas sozinhas e pares de colunas têm réguas SEPARADAS (par tem muito mais comparações)
        if p <= ALFA:
            out.append(achado("perfil_matriz", "motivo", f"{nomes[j]}: o mesmo desenho (janela {w}) volta nas posições {i * passo} e {k * passo}"
                              + ("" if f == 1.0 else f", com o tempo esticado ×{1 / f:.2g}"), s_, p, coluna=nomes[j], janela=w, escala=f, pos=[i * passo, k * passo], correlacao=c))
    for (a_, b_), s_ in zip(pares, pr):
        p = p_max(s_, npr)
        if p <= ALFA:
            c, i, k = _melhor_par(cols[a_], cols[b_], wp, False)
            out.append(achado("perfil_matriz", "motivo_entre_colunas", f"{nomes[a_]} e {nomes[b_]}: mesmo desenho (janela {wp}) nas posições {i * passo} e {k * passo}", s_, p,
                              colunas=[nomes[a_], nomes[b_]], janela=wp, pos=[i * passo, k * passo], correlacao=c))
'''
s = s[:a] + novo + s[b:]
open(F, "w", encoding="utf-8").write(s)
print("ok")
