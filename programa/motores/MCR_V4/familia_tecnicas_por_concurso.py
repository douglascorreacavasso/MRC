# -*- coding: utf-8 -*-
"""MCR · família "TÉCNICAS POR CONCURSO" (Claude, 06/12/2026; pedido da entrega do Laboratório Esotérico v2). Fora do Nerael, só leitura.
Para qualquer tabela com uma linha por concurso e, para cada técnica X, DUAS colunas: c_X = acertos (0 a 6) que a técnica deu e n_X = quantas dezenas
ela marcou naquele concurso (o n muda por concurso nas técnicas de cruzamento), mede:
  1. TESTE EXATO por técnica: h ~ hipergeométrica(60, n, 6), média n/10, variância n·(6/60)·(54/60)·(60−n)/59; z = Σ(h−média)/√Σvariância.
  2. MÁXIMO DA FAMÍLIA contra o acaso: o maior |z| entre as técnicas é comparado com o maior |z| de mundos simulados (hipergeométrica por concurso,
     mesmos n). Isso já desconta olhar muitas técnicas (Bonferroni implícito). Simulação independente entre técnicas = régua conservadora.
  3. TREINO → TESTE: a técnica de maior |z| no treino (concursos < corte) tem de repetir o sinal no teste (um teste só).
  4. ESTABILIDADE: z da 1ª metade × z da 2ª metade, correlação entre técnicas contra mundos simulados.
  5. BLOCOS DE TEMPO: z por quarto da série (sinal que só vive num trecho).
Quando a tabela traz as 6 dezenas (d1..d6) o detector do MCR já as lê como sorteios. Resultado esperado de técnica esotérica: igual ao acaso."""
import math

import numpy as np


def _z(h, mu, var):
    v = var.sum(-1)
    return (h - mu).sum(-1) / np.sqrt(np.where(v > 0, v, 1))


def rodar(d, cad, corte, mundos=500):
    tab = d.get('tecnicas_cn')
    if not tab:
        return []
    nomes = sorted(tab)
    conc = sorted(set.intersection(*(set(tab[t]) for t in nomes)))
    if len(conc) < 300:
        return []
    H = np.array([[tab[t][c][0] for c in conc] for t in nomes], float)
    Nn = np.array([[tab[t][c][1] for c in conc] for t in nomes], float)
    MU = Nn / 10.0
    VAR = Nn * (6 / 60) * (54 / 60) * (60 - Nn) / 59
    T, N = H.shape
    treino = np.array([c < (corte if corte else conc[int(N * 0.6)]) for c in conc])
    meio = N // 2
    blocos = np.linspace(0, N, 5).astype(int)

    def estat(h):
        zt = _z(h, MU, VAR)
        z1 = _z(h[:, :meio], MU[:, :meio], VAR[:, :meio])
        z2 = _z(h[:, meio:], MU[:, meio:], VAR[:, meio:])
        return zt, z1, z2

    zt, z1, z2 = estat(H)
    pers = float(np.corrcoef(z1, z2)[0, 1])
    rng = np.random.default_rng(6)
    max_nulo, pers_nulo = [], []
    ng = np.broadcast_to(Nn, (T, N)).astype(np.int64)
    for _ in range(mundos):
        h = rng.hypergeometric(ng, 60 - ng, 6).astype(float)
        a, b, c = estat(h)
        max_nulo.append(float(np.abs(a).max()))
        pers_nulo.append(float(np.corrcoef(b, c)[0, 1]))
    max_nulo = np.array(max_nulo)
    pers_nulo = np.array(pers_nulo)
    ordem = np.argsort(-np.abs(zt))
    ach = []
    zmax = float(np.abs(zt).max())
    p_max = float((np.sum(max_nulo >= zmax) + 1) / (mundos + 1))
    ach.append(dict(id="tecnicas_por_concurso:maximo_da_familia", familia="tecnicas_por_concurso", z_treino=round(zmax, 2), z_teste=0.0,
                    passou=bool(p_max <= 0.01), p_desalinhado=round(p_max, 4), tecnica=nomes[int(ordem[0])], tecnicas=T, concursos=N,
                    nulo_max_media=round(float(max_nulo.mean()), 2), nulo_max_p95=round(float(np.percentile(max_nulo, 95)), 2)))
    p_pers = float((np.sum(pers_nulo >= pers) + 1) / (mundos + 1))
    ach.append(dict(id="tecnicas_por_concurso:persistencia_1a_2a_metade", familia="tecnicas_por_concurso", z_treino=round(pers, 3), z_teste=0.0,
                    passou=bool(p_pers <= 0.01), p_desalinhado=round(p_pers, 4), nulo_media=round(float(pers_nulo.mean()), 3), nulo_dp=round(float(pers_nulo.std()), 3)))
    zt_tr = _z(H[:, treino], MU[:, treino], VAR[:, treino])
    zt_te = _z(H[:, ~treino], MU[:, ~treino], VAR[:, ~treino])
    j = int(np.argmax(np.abs(zt_tr)))
    zte = float(zt_te[j] * np.sign(zt_tr[j]))
    ach.append(dict(id="tecnicas_por_concurso:melhor_do_treino_no_teste", familia="tecnicas_por_concurso", z_treino=round(float(zt_tr[j]), 2),
                    z_teste=round(zte, 2), passou=bool(zte > 2.33), p_desalinhado=round(float(0.5 * math.erfc(zte / math.sqrt(2))), 4), tecnica=nomes[j]))
    lim = 3.35 if T <= 99 else 3.35 + 0.1 * math.log(T / 99)
    for i in ordem[:15]:
        bl = [float(_z(H[i, a:b][None], MU[i, a:b][None], VAR[i, a:b][None])[0]) for a, b in zip(blocos[:-1], blocos[1:])]
        h = dict(id=f"tecnicas_por_concurso:{nomes[int(i)]}", familia="tecnicas_por_concurso", z_treino=round(float(zt_tr[i]), 2),
                 z_teste=round(float(zt_te[i]), 2), passou=bool(abs(zt[i]) > lim and np.sign(zt_tr[i]) == np.sign(zt_te[i]) and abs(zt_te[i]) > 2),
                 z_total=round(float(zt[i]), 2), z_1a_metade=round(float(z1[i]), 2), z_2a_metade=round(float(z2[i]), 2),
                 z_blocos=[round(x, 2) for x in bl], media_acertos=round(float(H[i].mean()), 4), esperado=round(float(MU[i].mean()), 4))
        if cad is not None:
            cad.anotar(h)
        ach.append(h)
    return ach
