"""Ideias 1 a 15 e 75 a 86: as peças das 500 mil ideias e o aprendizado de máquina (MRC 0.1.26). Só com o passado."""
import csv
import json
import math

import numpy as np

try:
    from .ideias_campo import freq
    from .ideias_nucleo import INICIO, _imp, acertos, fdr, frase, julgar, mil, p2, veredito, z_acertos
except ImportError:
    from ideias_campo import freq
    from ideias_nucleo import INICIO, _imp, acertos, fdr, frase, julgar, mil, p2, veredito, z_acertos


def _i5():
    return _imp("ideias_500mil")


def _resumo500(C):
    p = C["md"] / "automatico/ideias_500mil.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def _receitas(C):
    p = C["md"] / "automatico/ideias_500mil_receitas.csv"
    return list(csv.DictReader(p.read_text(encoding="utf-8-sig").splitlines(), delimiter=";")) if p.is_file() else []


ESPERA = {"veredito": "na fila", "resumo": "Espera o cálculo das 500 mil ideias terminar.", "numeros": {}}


def i1(C):
    r = _resumo500(C)
    if not r:
        return ESPERA
    s = r["resumo"]
    return {"veredito": "candidata" if s["confirmadas"] else "igual ao acaso", "resumo": f"{mil(500000)} ideias calculadas ({mil(1000)} receitas): {s['passaram']} passaram no filtro e {s['confirmadas']} se repetiu na reserva. É candidato, não prova.", "numeros": s}


def _preparado(C, fator):
    k = ("preparado", fator)
    if k not in C:
        C[k] = _i5().preparar(C, fator=fator)
    return C[k]


def _sinal(j):
    def f(C):
        i5 = _i5()
        L = []
        for g in (20, 36):
            N = {}
            for nome, fator in (("janelas curtas", .5), ("janelas normais", 1.0), ("janelas longas", 2.0)):
                x = np.asarray(_preparado(C, fator)["sinais"][j], float)
                N[f"{nome}, grupo {g}"], N[f"{nome}, ao contrário, grupo {g}"] = x, -x
            L += julgar(N, C["D"], g)
        for r, q in zip(L, fdr([p2(r["z_descoberta"]) for r in L])):
            r["q"] = round(float(q), 4)
            r["confirmou"] = bool(q < .05 and r["z_descoberta"] > 0 and r["z_reserva"] > 1.645)
        L.sort(key=lambda r: -r["z_descoberta"])
        return {"veredito": veredito(L), "resumo": frase(L, i5.SINAIS[j].capitalize()), "numeros": {"variantes": L}}
    return f


def i12(C):
    R = [r for r in _receitas(C) if r["repetida"] == "0"]
    if not R:
        return ESPERA
    i5 = _i5()
    arq = C["md"] / "automatico/ideias_seguidas.json"
    if arq.is_file():
        esc = json.loads(arq.read_text(encoding="utf-8"))
    else:                                                    # a escolha é feita uma vez; não se troca por outra que "ficou melhor"
        top = sorted(R, key=lambda r: -float(r["z_descoberta"]))[:10]
        esc = {"escolhidas_no_concurso": C["ids"][-1], "receitas": [[i5.SINAIS.index(r["sinal"]), i5.TRATAMENTOS.index(r["tratamento"]), i5.APLICACOES.index(r["aplicacao"])] for r in top]}
        _imp("massas_quantico")._texto(arq, json.dumps(esc))
    A = _preparado(C, 1.0)
    pools = {}
    for s, t, a in esc["receitas"]:
        g = i5.aplicar(i5.tratar(np.asarray(A["sinais"][s], float), t, A), a, A)
        pools[f"RECEITA_S{s + 1}T{t + 1}A{a + 1}"] = [int(x) + 1 for x in np.flatnonzero(g[-1])]
    return {"veredito": "em acompanhamento", "resumo": f"As 10 melhores receitas foram fixadas no concurso {esc['escolhidas_no_concurso']} e entram em toda previsão gravada antes do sorteio.", "numeros": esc, "pools": pools}


def _por_aplicacao(C, quais, texto):
    R = _receitas(C)
    if not R:
        return ESPERA
    i5 = _i5()
    L = []
    for a in quais:
        r = [x for x in R if x["aplicacao"] == i5.APLICACOES[a] and x["repetida"] == "0"]
        z = np.array([float(x["z"]) for x in r])
        zr = np.array([float(x["z_reserva"]) for x in r])
        m = max(r, key=lambda x: float(x["z_descoberta"]))
        L.append({"aplicacao": i5.APLICACOES[a], "receitas": len(r), "z_medio": round(float(z.mean()), 2), "z_medio_reserva": round(float(zr.mean()), 2),
                  "melhor": {k: m[k] for k in ("sinal", "tratamento", "acertos", "acaso", "z_descoberta", "z_reserva", "confirmou")}, "confirmadas": sum(x["confirmou"] == "1" for x in r)})
    k = sum(x["confirmadas"] for x in L)
    return {"veredito": "candidata" if k else "igual ao acaso", "resumo": texto + " " + "; ".join(f"{x['aplicacao']}: melhor {float(x['melhor']['acertos']):.3f} (acaso {float(x['melhor']['acaso']):g})" for x in L) + f". Confirmadas: {k}.", "numeros": {"aplicacoes": L}}


def i13(C):
    return _por_aplicacao(C, (5, 6, 7, 8), f"Grupos de 36 e 40 nas {mil(1000)} receitas.")


def i14(C):
    return _por_aplicacao(C, (3,), "Redução de 36 para 20 protegendo o consenso.")


def i15(C):
    """Troca no máximo duas dezenas por concurso; só troca se a vantagem passar do custo."""
    A = _preparado(C, 1.0)
    nota = np.asarray(A["cons"], float)
    n = C["n"]
    L, trocas = {}, {}
    for custo in (0.0, 0.03, 0.08):
        g = set(np.argsort(-nota[0])[:36].tolist())
        M = np.zeros((n + 1, 60))
        t = 0
        for i in range(n + 1):
            for _ in range(2):
                d = np.array(sorted(g))
                f = np.setdiff1d(np.arange(60), d)
                a, b = f[np.argmax(nota[i, f])], d[np.argmin(nota[i, d])]
                if nota[i, a] - nota[i, b] <= custo:
                    break
                g = (g - {int(b)}) | {int(a)}
                t += 1
            M[i, list(g)] = 1 + nota[i, list(g)] * 1e-3
        L[f"custo {custo:g}"], trocas[f"custo {custo:g}"] = M, round(t / n, 2)
    r = julgar(L, C["D"], 36)
    return {"veredito": veredito(r), "resumo": frase(r, "Grupo de 36 com até duas trocas por concurso"), "numeros": {"variantes": r, "trocas_por_concurso": trocas}}


# ------------------------------------------------------------------ aprendizado
def _motores(C):
    if "motores" not in C:
        C["motores"] = {k: v for k, (_, v) in _i5().motores(C).items()}
        C["perc"] = {k: 1 - _i5()._pos(v) / 59.0 for k, v in C["motores"].items()}
        C["hm"] = np.array([acertos(v, C["D"], inicio=0) for v in C["motores"].values()], float)
    return list(C["motores"]), np.array(list(C["perc"].values())), C["hm"]


def _confianca(C, taxa):
    """Peso de cada motor antes de cada concurso (pesos multiplicativos sobre os acertos passados)."""
    _, P, H = _motores(C)
    G = np.concatenate([np.zeros((len(H), 1)), np.cumsum(H - 2.0, 1)], 1) * taxa
    W = np.exp(G - G.max(0))
    return W / W.sum(0), P


def i75(C):
    nomes, P, H = _motores(C)
    n = C["n"]
    S = np.concatenate([np.zeros((len(H), 1)), np.cumsum(H, 1)], 1)
    L, atual = {}, {}
    i = np.arange(n + 1)
    for w in (20, 100, 500):
        m = (S[:, i] - S[:, np.maximum(i - w, 0)]).argmax(0)
        L[f"confia no melhor dos últimos {w}"] = P[m, i]
        atual[str(w)] = nomes[int(m[-1])]
    r = julgar(L, C["D"])
    return {"veredito": veredito(r), "resumo": frase(r, "Escolher em qual motor confiar"), "numeros": {"variantes": r, "motor_escolhido_agora": atual}, "proximo": {"MOTOR_DA_VEZ": L["confia no melhor dos últimos 100"]}}


def i76(C):
    nomes, _, _ = _motores(C)
    L = {}
    for t in (0.01, 0.05, 0.2):
        W, P = _confianca(C, t)
        L[f"velocidade {t:g}"] = np.einsum("mt,mtd->td", W, P)
    r = julgar(L, C["D"])
    W, _ = _confianca(C, .05)
    o = np.argsort(-W[:, -1])[:5]
    return {"veredito": veredito(r), "resumo": frase(r, "Pesos que mudam com o desempenho"), "numeros": {"variantes": r, "pesos_agora": {nomes[k]: round(float(W[k, -1]), 3) for k in o}}, "proximo": {"PESOS_MOVEIS": L["velocidade 0.05"]}}


def variaveis(C, completas=True):
    """n+1 × 60 × f, padronizadas dentro do concurso, só com o passado."""
    k = ("variaveis", completas)
    if k not in C:
        F = {f"saídas em {w}": freq(C, w) for w in (5, 12, 60, 240)}
        F["atraso"] = np.log1p(C["idade"].astype(float))
        F["média de atraso"] = np.abs(C["idade"] - 10.0)
        F["popularidade"] = C["povo"]
        F["velocidade"] = freq(C, 12) - freq(C, 60)
        if completas:
            mq = _imp("massas_quantico")
            F["quântico"] = np.log(mq.caminhada(C, "massa", 60, "nenhum", 0, 8, [12])[12] + 1e-6)
            for a in ("sol", "lua", "todos"):
                F["céu " + a] = mq.potencial(C, a)
        F["vizinhas quentes"] = np.roll(F["saídas em 60"], 1, 1) + np.roll(F["saídas em 60"], -1, 1)
        F["mesmo final quente"] = sum(np.roll(F["saídas em 60"], 10 * j, 1) for j in range(1, 6))
        X = np.stack([(x - x.mean(1, keepdims=True)) / (x.std(1, keepdims=True) + 1e-6) for x in map(lambda v: np.asarray(v, float), F.values())], 2)
        C[k] = list(F), np.clip(X, -5, 5).astype(np.float32)
    return C[k]


def andar(X, D, ridge=0.05, bloco=100, inicio=300):
    """Regressão refeita a cada bloco só com o passado; devolve a nota de cada dezena em cada concurso."""
    n, p = len(D), X.shape[2]
    out = np.zeros((n + 1, 60))
    A, b = np.zeros((p, p)), np.zeros(p)
    pos = 0
    for a in range(inicio, n + 1, bloco):
        x = X[pos:a].reshape(-1, p).astype(float)
        A += x.T @ x
        b += x.T @ (D[pos:a].reshape(-1) - 0.1)
        pos = a
        w = np.linalg.solve(A + np.eye(p) * ridge * a * 60, b)
        out[a:a + bloco] = X[a:a + bloco] @ w
    return out


def i77(C):
    _, X = variaveis(C)
    n, D = C["n"], C["D"].astype(np.float32)
    N = [X]
    viz = _imp("ideias_campo")._volante()
    viz = viz / viz.sum(1, keepdims=True)
    N.append(np.einsum("ab,tbf->taf", viz, X, optimize=True))                # mensagem dos vizinhos do volante
    Y = np.zeros_like(X)
    for i in range(200, n + 1, 100):                         # mensagem dos parceiros de sorteio, rede refeita com o passado
        W = D[:i].T @ D[:i]
        np.fill_diagonal(W, 0)
        W = np.maximum(W - np.quantile(W, .8, axis=1, keepdims=True), 0)
        Y[i:i + 100] = np.einsum("ab,tbf->taf", W / (W.sum(1, keepdims=True) + 1e-6), X[i:i + 100], optimize=True)
    N += [Y, X * Y]
    L = {"sem rede": andar(X, C["D"]), "rede em grafo, 1 passo": andar(np.concatenate(N[:3], 2), C["D"]), "rede em grafo, 2 passos": andar(np.concatenate(N, 2), C["D"])}
    r = julgar(L, C["D"])
    return {"veredito": veredito(r), "resumo": frase(r, "Rede em grafo (dezenas, parcerias e astros)"), "numeros": {"variantes": r, "variaveis": int(sum(x.shape[2] for x in N))}, "proximo": {"GRAFO": L["rede em grafo, 2 passos"]}}


def i78(C):
    n, D = C["n"], C["D"].astype(float) - .1
    rng = np.random.default_rng(78)
    L = {}
    for memoria in (0.5, 0.9, 0.98):
        N = 240
        W = rng.normal(0, 1, (N, N)) * (rng.random((N, N)) < .1)
        W *= memoria / np.abs(np.linalg.eigvals(W)).max()
        E = rng.normal(0, .6, (N, 60))
        s = np.zeros(N)
        S = np.zeros((n + 1, N))
        for i in range(n):                                   # lê os concursos em ordem; o estado guarda a sequência
            s = np.tanh(W @ s + E @ D[i])
            S[i + 1] = s
        out = np.zeros((n + 1, 60))
        A, b, pos = np.zeros((N, N)), np.zeros((N, 60)), 0
        for a in range(300, n + 1, 100):
            A += S[pos:a].T @ S[pos:a]
            b += S[pos:a].T @ D[pos:a]
            pos = a
            out[a:a + 100] = S[a:a + 100] @ np.linalg.solve(A + np.eye(N) * .3 * a, b)
        L[f"memória {memoria:g}"] = out
    r = julgar(L, C["D"])
    x = {"veredito": veredito(r), "resumo": frase(r, "Rede que lê os concursos em sequência"), "numeros": {"variantes": r, "tipo": "rede recorrente de reservatório, 240 neurônios"}, "proximo": {"SEQUENCIA": L["memória 0.9"]}}
    return x


OPS = {"+": np.add, "-": np.subtract, "x": np.multiply, "menor": np.minimum, "maior": np.maximum}


def _formula(a, nomes):
    return nomes[a] if isinstance(a, int) else f"({_formula(a[1], nomes)} {a[0]} {_formula(a[2], nomes)})"


def _valor(a, X):
    return X[:, :, a] if isinstance(a, int) else np.clip(OPS[a[0]](_valor(a[1], X), _valor(a[2], X)), -9, 9)


def i79(C, populacao=120, geracoes=10):
    nomes, X = variaveis(C)
    n, f = C["n"], X.shape[2]
    c = INICIO + int((n - INICIO) * .7)
    Y = C["D"][INICIO:c] - .1
    T = X[INICIO:c]
    rng = np.random.default_rng(79)

    def nova(p=3):
        return int(rng.integers(f)) if p == 0 or rng.random() < .25 else (str(rng.choice(list(OPS))), nova(p - 1), nova(p - 1))

    def tam(a):
        return 1 if isinstance(a, int) else 1 + tam(a[1]) + tam(a[2])

    def partes(a):
        return [a] if isinstance(a, int) else [a] + partes(a[1]) + partes(a[2])

    def troca(a, b, p=.3):
        if isinstance(a, int) or rng.random() < p:
            return b
        k = 1 + int(rng.integers(2))
        return tuple(troca(x, b, p) if i == k else x for i, x in enumerate(a))
    memo = {}

    def nota(a):
        if a not in memo:
            v = _valor(a, T)
            v = v - v.mean(1, keepdims=True)
            g = (v * Y).sum(1) / np.sqrt((v ** 2).sum(1) + 1e-6)
            memo[a] = float(g.mean() / (g.std() + 1e-9) * math.sqrt(len(g))) - .05 * tam(a)
        return memo[a]
    pop = [nova() for _ in range(populacao)]
    for _ in range(geracoes):
        pop = sorted(set(pop), key=nota, reverse=True)[:populacao // 3]
        filhos = []
        while len(pop) + len(filhos) < populacao:
            a, b = (pop[int(rng.integers(len(pop)))] for _ in range(2))
            s = partes(b)
            x = troca(a, s[int(rng.integers(len(s)))] if rng.random() < .7 else nova(2))
            if tam(x) <= 15:
                filhos.append(x)
        pop += filhos
    top = sorted(set(pop), key=nota, reverse=True)[:5]
    L = {_formula(a, nomes): _valor(a, X) for a in top}
    r = julgar(L, C["D"])
    for x in r:                                              # a busca escolheu olhando a descoberta: só a reserva decide, corrigida por 5
        x["confirmou"] = bool(p2(x["z_reserva"]) * 5 < .05 and x["z_reserva"] > 0)
    m = r[0]
    return {"veredito": veredito(r), "resumo": f"{len(memo)} fórmulas criadas por evolução. A melhor fez z {m['z_descoberta']:+.1f} onde foi criada e {m['z_reserva']:+.1f} na reserva: {m['nome']}. Confirmadas: {sum(x['confirmou'] for x in r)}.",
            "numeros": {"formulas_testadas": len(memo), "melhores": r}, "proximo": {"FORMULA_EVOLUIDA": L[m["nome"]]}}


def i80(C):
    nomes, X = variaveis(C, False)
    n = C["n"]
    c = INICIO + int((n - INICIO) * .7)
    q = np.zeros(X.shape, np.int8)
    for j in range(X.shape[2]):
        q[:, :, j] = np.searchsorted(np.quantile(X[INICIO:c, :, j], [.25, .5, .75]), X[:, :, j])
    Y = C["D"]
    F = ("bem baixo", "baixo", "alto", "bem alto")
    L = []

    def conta(m, t):
        k = m[t].sum()
        return (float((Y[t] * m[t]).sum() - k * .1) / math.sqrt(k * .09), int(k)) if k > 300 else (0.0, int(k))
    d, v = slice(INICIO, c), slice(c, n)
    f = X.shape[2]
    for a in range(f):
        for b in range(a, f):
            for x in range(4):
                for y in (range(4) if b > a else (x,)):
                    m = (q[:n, :, a] == x) & (q[:n, :, b] == y)
                    z, k = conta(m, d)
                    if k > 1500:
                        L.append((z, conta(m, v)[0], k, a, x, b, y))
    qs = fdr([p2(r[0]) for r in L])
    R = [{"regra": f"se {nomes[a]} está {F[x]}" + (f" e {nomes[b]} está {F[y]}" if b != a else "") + (", a dezena sai mais" if z > 0 else ", a dezena sai menos"), "z_descoberta": round(z, 2),
          "z_reserva": round(w, 2), "casos": k, "q": round(float(g), 4), "confirmou": bool(g < .05 and z * w > 0 and abs(w) > 1.96)} for (z, w, k, a, x, b, y), g in zip(L, qs)]
    R.sort(key=lambda r: -abs(r["z_descoberta"]))
    k = sum(r["confirmou"] for r in R)
    return {"veredito": "candidata" if k else "igual ao acaso", "resumo": f"{len(R)} regras de “se isto, então aquilo”. A mais forte: {R[0]['regra']} (z {R[0]['z_descoberta']:+.1f}, reserva {R[0]['z_reserva']:+.1f}). Confirmadas: {k}.", "numeros": {"regras": len(R), "maiores": R[:15]}}


def i81(C):
    R = [r for r in _receitas(C) if r["repetida"] == "0"]
    if not R:
        return ESPERA
    M = np.zeros((len(R), 60))
    for i, r in enumerate(R):
        M[i, [int(x) - 1 for x in r["grupo_do_proximo"].split()]] = 1
    t = M.sum(1)
    I = M @ M.T
    J = I / (t[:, None] + t[None] - I)
    grupo = -np.ones(len(R), int)
    k = 0
    for i in np.argsort([-float(r["z_descoberta"]) for r in R]):
        if grupo[i] < 0:
            grupo[(J[i] >= .7) & (grupo < 0)] = k
            k += 1
    S = np.bincount(grupo)
    Z = np.corrcoef(M - t[:, None] / 60)
    ef = len(R) ** 2 / float((Z ** 2).sum())
    return {"veredito": "ferramenta pronta", "resumo": f"{len(R)} receitas viram {k} ideias diferentes quando se juntam as que indicam 70% ou mais das mesmas dezenas. Em termos de testes independentes, valem cerca de {ef:.0f}.",
            "numeros": {"receitas": len(R), "ideias_distintas": int(k), "maior_familia": int(S.max()), "testes_independentes_aproximados": round(ef, 1)}}


def plantar(n, forca, rng, janela=60):
    """Histórico falso com padrão escondido: a chance de cada dezena sobe com a frequência recente dela."""
    D = np.zeros((n, 60), np.int8)
    f = np.zeros(60)
    for i in range(n):
        z = (f - f.mean()) / (f.std() + 1e-9) if i > janela else np.zeros(60)
        g = np.exp(forca * np.clip(z, -2.5, 2.5)) * rng.exponential(1, 60) ** -1.0
        D[i, np.argpartition(-g, 5)[:6]] = 1
        f += D[i]
        if i >= janela:
            f -= D[i - janela]
    return D


def _falso(C, D):
    n = len(D)
    idade = np.zeros((n + 1, 60), np.int32)
    for i in range(1, n + 1):
        idade[i] = np.where(D[i - 1] == 1, 0, idade[i - 1] + 1)
    return {"n": n, "D": D, "S": np.vstack([np.zeros((1, 60), np.int32), np.cumsum(D, 0, dtype=np.int32)]), "idade": idade, "povo": np.asarray(C["povo"])[:n + 1]}


def achar_plantado(C, forca, semente):
    F = _falso(C, plantar(C["n"], forca, np.random.default_rng(semente)))
    h = acertos(andar(variaveis(F, False)[1], F["D"]), F["D"])
    return float(h.mean()), z_acertos(h)


def i82(C):
    L = []
    for f in (0.0, 0.05, 0.1, 0.2):
        v = [achar_plantado(C, f, 82 + k) for k in range(4)]
        L.append({"forca": f, "acertos_medios": round(float(np.mean([a for a, _ in v])), 3), "achou_em_4": sum(z > 2.6 for _, z in v), "z": [round(z, 1) for _, z in v]})
    real = z_acertos(acertos(andar(variaveis(C, False)[1], C["D"]), C["D"]))
    m = next((x for x in L if x["achou_em_4"] == 4), None)
    return {"veredito": "ferramenta pronta", "resumo": f"O MRC sabe achar: em históricos falsos com padrão escondido, encontrou todos a partir de {m['acertos_medios'] if m else 0:.2f} acertos em 20. Sem padrão, achou {L[0]['achou_em_4']} de 4. Nos sorteios de verdade, o mesmo modelo dá z {real:+.1f}.",
            "numeros": {"plantados": L, "z_no_historico_real": round(real, 2)}}


def i83(C):
    nomes, P, H = _motores(C)
    n = C["n"]
    c = INICIO + int((n - INICIO) * .7)
    R = np.corrcoef(H[:, INICIO:c])
    L = {}
    m0 = int(np.argmax(H[:, INICIO:c].mean(1)))
    for k in (3, 5, 8):                                      # começa no melhor e junta quem erra em concursos diferentes
        s = [m0]
        while len(s) < k:
            s.append(min((j for j in range(len(nomes)) if j not in s), key=lambda j: R[j, s].mean()))
        L[" + ".join(nomes[j] for j in s)] = P[s].mean(0)
    r = julgar(L, C["D"])
    return {"veredito": veredito(r), "resumo": frase(r, "Motores que erram em concursos diferentes"), "numeros": {"variantes": r}, "proximo": {"MOTORES_DIFERENTES": list(L.values())[1]}}


ORGANIZA = ("path", "pasta", "arquivo", "backup", "log", "organiz", "migra", "gui", "interface", "tela", "relatorio", "relatório", "export", "import", "launcher", "config", "instal", "limpa", "baixar", "download", "dashboard", "menu", "valida")
CALCULA = {"rede neural": (77, 78), "lstm": (78,), "transformer": (78,), "gru": (78,), "sequenc": (78,), "graf": (77,), "genétic": (79,), "genetic": (79,), "evolu": (79,), "regra": (80,), "ensemble": (75, 76, 83), "meta": (75, 84),
           "peso": (76,), "quântic": (36, 41), "quantic": (36, 41), "wavelet": (51,), "fourier": (51,), "onda": (51,), "período": (48, 54), "periodo": (48, 54), "ciclo": (48, 57), "lua": (60, 63), "astro": (57, 61), "planet": (57, 62),
           "cluster": (81,), "caos": (53,), "fractal": (51,), "markov": (55,), "entrop": (49,), "cobertura": (87, 88), "fechament": (87, 88), "vizinh": (43,), "gravid": (43,), "massa": (42,), "popular": (16,), "atras": (44,), "frequ": (48, 68)}


def i86(C):
    p = C["md"] / "automatico/experiencia_legado.json"
    if not p.is_file():
        return {"veredito": "na fila", "resumo": "Espera a leitura do legado.", "numeros": {}}
    M = [m for m in json.loads(p.read_text(encoding="utf-8"))["modulos"] if m["estado"] == "novo_experiencia"]
    org, tem, falta = [], {}, []
    for m in M:
        t = (m["modulo"] + " " + (m["resumo"] or "")).lower()
        liga = sorted({i for k, v in CALCULA.items() if k in t for i in v})
        if liga:
            tem[m["modulo"]] = liga
        elif any(k in t for k in ORGANIZA):
            org.append(m["modulo"])
        else:
            falta.append(m["modulo"])
    return {"veredito": "parcial", "resumo": f"Das {len(M)} técnicas do Machine_Learning_2, {len(tem)} tratam de assuntos que agora têm cálculo equivalente nas 110 ideias, {len(org)} são só organização ou tela e {len(falta)} precisam ser lidas uma a uma. "
            "A separação foi feita pelo nome e pela descrição; o código delas não foi copiado.", "numeros": {"com_equivalente": tem, "organizacao": org, "ler_uma_a_uma": falta}}


IDEIAS = {1: i1, **{j + 2: _sinal(j) for j in range(10)}, 12: i12, 13: i13, 14: i14, 15: i15, **{k: globals()[f"i{k}"] for k in (75, 76, 77, 78, 79, 80, 81, 82, 83, 86)}}
