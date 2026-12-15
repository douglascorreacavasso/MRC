# -*- coding: utf-8 -*-
"""26/11: régua própria para sinais de mídia (AR de ordem maior) e nulo da imagem sem o brilho extremo"""
def trocar(p, velho, novo):
    s = open(p, encoding="utf-8").read()
    assert velho in s, (p, velho[:70])
    open(p, "w", encoding="utf-8").write(s.replace(velho, novo, 1))

F = "mcr6_ferramentas.py"
trocar(F, '''def ar1_de(v, rng, n=None):
    v = np.asarray(v, float)
    phi = float(np.clip(np.corrcoef(v[:-1], v[1:])[0, 1], -0.95, 0.99)) if len(v) > 3 else 0.0
    n = n or len(v)
    e = rng.standard_normal(n + 50)
    x = signal.lfilter([1.0], [1.0, -phi], e)
    return x[50:]''', '''ORDEM_AR = 1                                     # 1 = AR(1) (tabelas); sinais de mídia usam ordem maior (textura espectral própria)


def ar1_de(v, rng, n=None):
    """série aleatória com a MESMA autocorrelação de v (AR de ordem ORDEM_AR por Yule–Walker; o nome ficou por compatibilidade)"""
    v = np.asarray(v, float)
    n = n or len(v)
    if ORDEM_AR > 1 and len(v) > 6 * ORDEM_AR:
        try:
            from scipy.linalg import solve_toeplitz
            x = v - v.mean()
            r = np.array([np.dot(x[:len(x) - k], x[k:]) / len(x) for k in range(ORDEM_AR + 1)])
            phi = solve_toeplitz(r[:-1], r[1:])
            if np.all(np.abs(np.roots(np.r_[1.0, -phi])) < 0.995):             # raízes dentro do círculo: filtro estável
                e = rng.standard_normal(n + 300)
                y = signal.lfilter([1.0], np.r_[1.0, -phi], e)[300:]
                return y * (v.std() / (y.std() + 1e-12))
        except Exception:
            pass
    phi = float(np.clip(np.corrcoef(v[:-1], v[1:])[0, 1], -0.95, 0.99)) if len(v) > 3 else 0.0
    e = rng.standard_normal(n + 50)
    x = signal.lfilter([1.0], [1.0, -phi], e)
    return x[50:]''')

M = "mcr6.py"
trocar(M, "def rodar_matriz(X, nomes, rng=None, alvo=None, so=None):", "def rodar_matriz(X, nomes, rng=None, alvo=None, so=None, ordem_ar=1):")
trocar(M, '''    rng = rng or np.random.default_rng(0)
    X = np.asarray(X, float)
    ok =''', '''    rng = rng or np.random.default_rng(0)
    FE.ORDEM_AR = int(ordem_ar)                  # mídia (áudio/vídeo/imagem): substituto AR de ordem maior, senão a textura do sinal vira "padrão"
    X = np.asarray(X, float)
    ok =''')
s = open(M, encoding="utf-8").read()
s = s.replace('so={"perfil_matriz", "episodios", "ciclos_multiescala", "grupos", "decompor_ciclos", "padrao_de_padrao"})', 'so={"perfil_matriz", "episodios", "ciclos_multiescala", "grupos", "decompor_ciclos", "padrao_de_padrao"}, ordem_ar=8)')
s = s.replace('so={"perfil_matriz", "ciclos_multiescala", "decompor_ciclos"})', 'so={"perfil_matriz", "ciclos_multiescala", "decompor_ciclos"}, ordem_ar=8)')
open(M, "w", encoding="utf-8").write(s)

I = "inventario_mcr.py"
s = open(I, encoding="utf-8").read()
s = s.replace('so={"ciclos_multiescala", "perfil_matriz"})', 'so={"ciclos_multiescala", "perfil_matriz"}, ordem_ar=8)')
open(I, "w", encoding="utf-8").write(s)

E = "mcr6_extratores.py"
trocar(E, "    nulos = nulos_adapt(real[0], lambda: busca(_phase_random_2d(g, rng))[0])",
       "    lo, hi = np.percentile(g, [5, 95])                   # nulo SEM o brilho extremo: um desenho forte deixava o substituto estruturado demais e escondia a repetição\n    gw = np.clip(g, lo, hi)\n    nulos = nulos_adapt(real[0], lambda: busca(_phase_random_2d(gw, rng))[0])")
print("ok")
