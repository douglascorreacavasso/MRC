p='mcr6_ferramentas.py'; s=open(p,encoding='utf-8').read()
velho='''def p_max(real, nulos):
    nulos = np.asarray(nulos, float)
    return float((np.sum(nulos >= real) + 1) / (len(nulos) + 1))'''
novo='''def p_max(real, nulos):
    """p empírico (b+1)/(S+1). Se o real passa de TODOS os substitutos, a cauda é estimada por uma Gumbel ajustada aos máximos (estatísticas de máximo
    seguem Gumbel); vale o MENOR dos dois, mas nunca abaixo de 1e-6"""
    nulos = np.asarray(nulos, float)
    p_emp = float((np.sum(nulos >= real) + 1) / (len(nulos) + 1))
    if p_emp <= 1.0 / (len(nulos) + 1) + 1e-12 and len(nulos) >= 30:
        try:
            loc, esc = stats.gumbel_r.fit(nulos)
            pg = float(stats.gumbel_r.sf(real, loc=loc, scale=max(esc, 1e-9)))
            return float(min(p_emp, max(pg * 2.0, 1e-6)))                     # o fator 2 deixa a estimativa de cauda conservadora
        except Exception:
            return p_emp
    return p_emp'''
assert velho in s
s=s.replace(velho,novo)
s=s.replace("NS2 = 260                                         # 2ª etapa, só se a 1ª estiver promissora (p ≤ 0,10): total 299 => p mínimo 0,0033","NS2 = 60                                          # 2ª etapa, só se a 1ª estiver promissora (p ≤ 0,10): total 99; a cauda vem da Gumbel ajustada")
s=s.replace("mais 260 (poupa","mais 60 (poupa")
open(p,'w',encoding='utf-8').write(s); print('ok')
