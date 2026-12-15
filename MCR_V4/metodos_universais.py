# -*- coding: utf-8 -*-
"""MCR (GROSSO) · métodos universais em matemática pura. Claude, 08/12/2026, pedido do doug:
"esses padrões... são generalizados e usados para qualquer outro tipo de pesquisa de padrões ou projetos futuros...
é só converter os outros em matemática pura".

Origem das ideias: conversa do doug com o GPT/Codex (03–07/12: 10 mil ataques, 100 mil e 500 mil fórmulas, signo de maior
sorte, fantasmas em cascata, corretor residual, Pirâmide de Três, lista "10×": detector de regimes, fantasma de substituição,
Bayes por origem, exatidão angular, pirâmide recursiva, comitê de concordância, validação andando no tempo, biblioteca de erros)
e do próprio MCR. Este arquivo é a versão GENÉRICA, escrita por mim (infraestrutura; não é aprendizado do Nerael).

CONTRATO ÚNICO (qualquer projeto vira isto):
  A[t, k]  = máscara casos × itens (bool): o item k apareceu no caso t.  Mega: 60 dezenas; texto: palavras;
             imagem: faixas de cor/região; áudio: faixas de frequência; vídeo: eventos por quadro; bolsa: alta/baixa por ativo.
  X[t, j]  = matriz casos × atributos (float), opcional (calendário, céu, soma, sensores...).
  Os casos estão em ordem (tempo ou outra ordem natural). Nada aqui conhece loteria.

Lado GROSSO: trabalha com a massa inteira, por amostragem grande e mundos ao acaso (embaralha o que pode ser embaralhado e
refaz TODO o caminho, inclusive a escolha). O lado FINO (MCRF/SUTIL) tem a sua própria implementação, separada, e revisa.
"""
from __future__ import annotations
import math
import numpy as np

# ---------------------------------------------------------------- régua
def esperado_hiper(K, k_verdadeiros, tamanho):
    """Quantos verdadeiros cabem, ao acaso, num grupo de `tamanho` escolhido entre K itens com k verdadeiros."""
    return tamanho * k_verdadeiros / K


def p_mundos(real, nulos):
    """p = (1 + nº de mundos ao acaso tão bons quanto o real) / (1 + W)."""
    nulos = np.asarray(nulos, float)
    return (1 + int((nulos >= real - 1e-12).sum())) / (1 + len(nulos))


def embaralhar_casos(A, rng):
    """Nulo uniforme: preserva contagens por caso, mas não as frequências por item nem dependência temporal."""
    # Nulo uniforme por linha: preserva a contagem de cada caso, não as marginais por item.
    T, K = A.shape
    n = A.sum(1)
    B = np.zeros_like(A, dtype=bool)
    for t in range(T):
        B[t, rng.choice(K, int(n[t]), replace=False)] = True
    return B


# ---------------------------------------------------------------- fontes genéricas de ordenação (só passado: até t-1)
def fontes_genericas(A):
    """Devolve dict nome -> S[t, k] (nota de cada item no caso t usando só os casos < t). Vetorizado."""
    T, K = A.shape
    C = np.vstack([np.zeros((1, K)), np.cumsum(A, 0)])          # C[t] = contagem até t-1
    def janela(w):
        Cw = np.vstack([np.zeros((w, K)), C[:-w]]) if w < T + 1 else np.zeros_like(C)
        return (C - Cw[:C.shape[0]])[:T]
    ult = np.full(K, -1.0); atraso = np.zeros((T, K))
    for t in range(T):
        atraso[t] = np.where(ult < 0, t + 1, t - ult)
        ult[A[t]] = t
    eco1 = np.vstack([np.zeros((1, K)), A[:-1]]).astype(float)
    eco2 = np.zeros((T,K),float)
    if T>2: eco2[2:]=A[:-2]
    return {"freq_10": janela(10), "freq_25": janela(25), "freq_100": janela(100), "freq_total": C[:T],
            "atraso": atraso, "frio_100": -janela(100), "eco_1": eco1, "eco_2": eco2}


def topk(S, k, rng=None):
    """Índices dos k maiores por linha (desempate ao acaso para não favorecer itens baixos)."""
    T, K = S.shape
    if not 0<=k<=K or not np.isfinite(S).all(): raise ValueError("ranking inválido")
    ruido = (rng if rng is not None else np.random.default_rng(0)).random((T,K))
    return np.lexsort((ruido,-S),axis=1)[:, :k]


def acertos(A, idx):
    return A[np.arange(A.shape[0])[:, None], idx].sum(1)


# ---------------------------------------------------------------- detector de regime (mudança de média)
def detector_regime(serie, minimo=30, limiar=3.0):
    """Segmentação binária: corta onde a diferença de médias passa `limiar` erros-padrão. Devolve lista de (ini, fim)."""
    y = np.asarray(serie, float)
    cortes = []
    def corta(a, b):
        if b - a < 2 * minimo:
            return
        melhor, onde = 0, None
        cs = np.cumsum(y[a:b]); tot = cs[-1]; n = b - a; sd = y[a:b].std() + 1e-12
        for i in range(minimo, n - minimo):
            m1 = cs[i - 1] / i; m2 = (tot - cs[i - 1]) / (n - i)
            z = abs(m1 - m2) / (sd * math.sqrt(1 / i + 1 / (n - i)))
            if z > melhor:
                melhor, onde = z, a + i
        if onde is not None and melhor >= limiar:
            cortes.append(onde); corta(a, onde); corta(onde, b)
    corta(0, len(y))
    pts = [0] + sorted(cortes) + [len(y)]
    return list(zip(pts[:-1], pts[1:]))


# ---------------------------------------------------------------- Bayes por origem com encolhimento
def bayes_por_origem(acertos_fonte, tentativas_fonte, taxa_base, forca=50.0):
    """Razão de verossimilhança encolhida: (a + forca·base) / (n + forca) ÷ base. Pouca ocorrência → perto de 1."""
    a = np.asarray(acertos_fonte, float); n = np.asarray(tentativas_fonte, float)
    return ((a + forca * taxa_base) / (n + forca)) / taxa_base


# ---------------------------------------------------------------- exatidão angular
def exatidao_angular(distancia_graus, sigma=2.0):
    """Peso de um aspecto pela distância ao exato: e^(-d²/2σ²). Serve para qualquer atributo circular (ângulo, hora, mês)."""
    d = np.asarray(distancia_graus, float)
    return np.exp(-d * d / (2 * sigma * sigma))


# ---------------------------------------------------------------- comitê de concordância mínima
def comite(rankings_top, K, minimo):
    """rankings_top: lista de arrays T×m (itens escolhidos por cada fonte). Devolve votos T×K e máscara dos itens com >= minimo votos."""
    T = rankings_top[0].shape[0]
    V = np.zeros((T, K), int)
    for R in rankings_top:
        np.add.at(V, (np.arange(T)[:, None], R), 1)
    return V, V >= minimo


# ---------------------------------------------------------------- fantasma de substituição G(a→b)
def fantasma_substituicao(principal, nota, votos, minimo_votos, max_trocas=1):
    """Troca o item mais fraco do grupo principal pelo mais forte de fora só quando o de fora tem >= minimo_votos.
    G(a→b) = P(b) − P(a), aqui estimado pela nota. Devolve novo grupo T×m e lista de trocas (t, saiu, entrou, ganho)."""
    T, m = principal.shape
    novo = principal.copy(); trocas = []
    for t in range(T):
        dentro = set(novo[t].tolist())
        for _ in range(max_trocas):
            fora = [k for k in np.argsort(-nota[t]) if k not in dentro and votos[t, k] >= minimo_votos]
            if not fora:
                break
            b = fora[0]
            pos = min(range(m), key=lambda i: nota[t, novo[t, i]])
            a = novo[t, pos]
            ganho = float(nota[t, b] - nota[t, a])
            if ganho <= 0:
                break
            novo[t, pos] = b; dentro.discard(a); dentro.add(b); trocas.append((t, int(a), int(b), ganho))
    return novo, trocas


def biblioteca_de_erros(A, trocas):
    """Classifica cada troca: correto retirado / incorreto retirado / correto acrescentado / incorreto acrescentado."""
    cont = {"troca_boa": 0, "troca_ruim": 0, "troca_neutra_erro": 0, "troca_neutra_acerto": 0}
    for t, a, b, _ in trocas:
        sa, sb = bool(A[t, a]), bool(A[t, b])
        cont["troca_boa" if (sb and not sa) else "troca_ruim" if (sa and not sb) else "troca_neutra_acerto" if sa else "troca_neutra_erro"] += 1
    return cont


# ---------------------------------------------------------------- Pirâmide de Três generalizada
def piramide_tres(A, fontes, t, faltantes, X=None, operadores=("soma", "diferenca", "ponto_medio")):
    """Positivo = fonte com mais acertos nos 60 casos antes de t; oposto = a mesma fonte invertida (o fim da fila);
    origem = combinações exatas de atributos de X[t] (mod K) que reproduzem cada faltante. Devolve onde cada faltante caiu."""
    K = A.shape[1]
    ini = max(0, t - 60)
    placar = {n: float(acertos(A[ini:t], topk(S[ini:t], 6)).sum()) for n, S in fontes.items()}
    pos = max(placar, key=placar.get)
    S = fontes[pos][t]
    rank = np.argsort(-S)
    positivo, oposto = set(rank[:20].tolist()), set(rank[-20:].tolist())
    saida = []
    for f in faltantes:
        lugar = "positivo" if f in positivo else "oposto" if f in oposto else "fora_dos_dois"
        origens = []
        if X is not None:
            v = np.mod(np.rint(X[t]), K).astype(int)
            n = len(v)
            for i in range(n):
                if v[i] == f:
                    origens.append(("exato", i))
                for j in range(i + 1, n):
                    if "soma" in operadores and (v[i] + v[j]) % K == f: origens.append(("soma", i, j))
                    if "diferenca" in operadores and ((v[i] - v[j]) % K == f or (v[j] - v[i]) % K == f): origens.append(("diferenca", i, j))
                    if "ponto_medio" in operadores and ((v[i] + v[j]) // 2) % K == f: origens.append(("ponto_medio", i, j))
        saida.append(dict(item=int(f), lugar=lugar, origens=len(origens), exemplo=origens[:3]))
    return dict(positivo=pos, placar=placar, faltantes=saida)


# ---------------------------------------------------------------- fusão limitada
def fusao_limitada(grupo_a, grupo_b, limite):
    """União de dois grupos quando cabe no limite; senão devolve None (quem chama escolhe pelo placar recente)."""
    u = sorted(set(grupo_a) | set(grupo_b))
    return u if len(u) <= limite else None


# ---------------------------------------------------------------- estado da pista (política permanente)
def estado_pista(real, base, futuros_vencidos=0):
    """nova, promissora, confirmada (3 futuros congelados vencidos), contradita_sem_apagar. Nunca apaga."""
    if futuros_vencidos >= 3:
        return "confirmada"
    if real > base:
        return "promissora"
    if real < base:
        return "contradita_sem_apagar"
    return "nova"


# ---------------------------------------------------------------- caminho completo andando no tempo
def caminho_10x(A, inicio, m=6, minimo_votos=3, rng=None):
    """O conjunto "10×" do GPT, genérico: fontes → seletor por regime (fonte com melhor placar recente, encolhido por Bayes)
    → grupo principal → comitê → fantasma de substituição. Tudo com o passado (até t−1). Devolve vetores por caso."""
    rng = rng or np.random.default_rng(0)
    T, K = A.shape
    F = fontes_genericas(A)
    nomes = list(F)
    tops = {n: topk(F[n], m, rng) for n in nomes}
    h = {n: acertos(A, tops[n]) for n in nomes}
    base = m * A.sum(1).mean() / K
    escolha = np.zeros((T, m), int); fonte_usada = []
    for t in range(inicio, T):
        a = np.array([h[n][max(0, t - 120):t].sum() for n in nomes]); n_ = min(120, t)
        lr = bayes_por_origem(a, n_ * m, base / m, forca=200)
        melhor = nomes[int(np.argmax(lr))]
        escolha[t] = tops[melhor][t]; fonte_usada.append(melhor)
    V, _ = comite([topk(F[n], 20, rng) for n in nomes], K, minimo_votos)
    nota = sum((F[n] - F[n].mean(1, keepdims=True)) / (F[n].std(1, keepdims=True) + 1e-9) for n in nomes)
    novo, trocas = fantasma_substituicao(escolha[inicio:], nota[inicio:], V[inicio:], minimo_votos)
    Ai = A[inicio:]
    return dict(base=base, principal=acertos(Ai, escolha[inicio:]), substituido=acertos(Ai, novo),
                comite20=acertos(Ai, topk(V[inicio:].astype(float), 20, rng)),
                erros=biblioteca_de_erros(Ai, [(t, a, b, g) for t, a, b, g in trocas]), fontes=fonte_usada)


# ---------------------------------------------------------------- autoteste: acha o plantado, não acha no acaso
def autoteste(semente=1):
    rng = np.random.default_rng(semente)
    T, K = 900, 40
    A = np.zeros((T, K), bool)
    for t in range(T):
        A[t, rng.choice(K, 5, replace=False)] = True
        if t % 3 == 0:                           # padrão plantado: item 7 aparece a cada 3 casos (eco de 3)
            A[t, 7] = True
    Aac = embaralhar_casos(A, rng)
    r1 = caminho_10x(A, 300, m=5, rng=rng); r0 = caminho_10x(Aac, 300, m=5, rng=rng)
    reg = detector_regime(np.r_[rng.normal(0, 1, 300), rng.normal(1.2, 1, 300)])
    return dict(plantado_media=float(r1["principal"].mean()), acaso_media=float(r0["principal"].mean()), base=float(r1["base"]),
                regimes_achados=len(reg), corte=reg[0][1] if len(reg) > 1 else None)


if __name__ == "__main__":
    import json
    print(json.dumps(autoteste(), ensure_ascii=False, indent=1))
