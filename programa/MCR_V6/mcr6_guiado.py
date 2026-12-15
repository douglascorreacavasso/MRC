# -*- coding: utf-8 -*-
"""MCR v6 · INVESTIGAÇÃO GUIADA, PADRÃO DENTRO DE PADRÃO e BIBLIOTECA com estados (Claude, 22/11/2026). Fora do Nerael, sem modelo de IA.

Investigação guiada (DESENHO do item 15): o doug mostra um pedaço (coluna + intervalo). O MCR NÃO procura só a cópia idêntica; procura
as 10 formas de o MESMO padrão voltar: amplitude diferente, tempo esticado/encolhido, atraso, inversão, espelhado, incompleto, outra coluna,
transformação monótona. O que acha vai para 5 gavetas: confirmadas · variações estruturais · quase (não confirmadas) · pendentes (o que NÃO foi tentado)
· hipóteses fantasmas (o desenho bate, mas a amplitude oscila de um jeito que pede variável oculta). Nunca declara "não existe"."""
import json
import math
import os
import time

import numpy as np
from scipy import stats

from mcr6_ferramentas import ALFA, NS, ar1_de, nulos_adapt, achado, p_max, surr_fase, z, _rebaixa, _forca_dobra

ESCALAS_TEMPO = (0.5, 2 / 3, 1.5, 2.0, 3.0)


def _transformacoes(t):
    T = [("idêntico (qualquer amplitude)", z(t)), ("invertido (de cabeça para baixo)", z(-t)), ("espelhado no tempo", z(t[::-1]))]
    for f in ESCALAS_TEMPO:
        T.append((f"tempo ×{f:.2g}" if f >= 1 else f"tempo ÷{1 / f:.2g}", z(_rebaixa(t, f))))
    L = len(t)
    T.append(("incompleto: só o começo (60%)", z(t[: int(L * 0.6)])))
    T.append(("incompleto: só o fim (60%)", z(t[-int(L * 0.6):])))
    return T


def _melhores(v, modelo, ignora=None):
    """correlação de Pearson do modelo com todas as janelas de v; devolve a melhor posição fora da zona 'ignora' e a lista inteira"""
    L = len(modelo)
    if len(v) < L + 2:
        return -1.0, 0, np.array([])
    idx = np.arange(L)[None, :] + np.arange(len(v) - L + 1)[:, None]
    W = v[idx]
    W = W - W.mean(1, keepdims=True)
    s = W.std(1, keepdims=True)
    W = np.where(s > 1e-12, W / np.maximum(s, 1e-12), 0)
    c = W @ modelo / L
    if ignora is not None:
        a, b = ignora
        c[max(0, a - L + 1): b] = -2
    k = int(np.argmax(c))
    return float(c[k]), k, c


def investigar_pista(X, nomes, pista, rng):
    """pista = dict(coluna=int, ini=int, fim=int)  ou  dict(vetor=[...])  """
    n, m = X.shape
    if "vetor" in pista:
        t, j0, ign = np.asarray(pista["vetor"], float), None, None
    else:
        j0 = int(pista["coluna"])
        t = X[pista["ini"]: pista["fim"], j0].astype(float)
        ign = (pista["ini"], pista["fim"])
    T = _transformacoes(t)
    cols = [z(X[:, j]) for j in range(m)]
    # nulo: a MESMA busca (todas as transformações em todas as colunas) em substitutos por fase aleatória
    nulos = []
    for _ in range(99):
        mx = -1.0
        for j in range(m):
            s = surr_fase(cols[j], rng)
            for nome, mod in T:
                mx = max(mx, _melhores(s, mod)[0])
        nulos.append(mx)
    lim = float(np.quantile(nulos, 0.98))
    confirmadas, variacoes, quase = [], [], []
    for j in range(m):
        for nome, mod in T:
            c, k, todos = _melhores(cols[j], mod, ign if (j == j0) else None)
            if len(todos) == 0:
                continue
            L = len(mod)
            # várias ocorrências por coluna: máximos locais separados por L/2
            ordem = np.argsort(-todos)
            usados = []
            for i in ordem[:200]:
                if todos[i] < 0.8 * lim:
                    break
                if all(abs(i - u) > L // 2 for u in usados):
                    usados.append(int(i))
                if len(usados) >= 6:
                    break
            for i in usados:
                oc = dict(coluna=nomes[j], posicao=int(i), transformacao=nome, correlacao=float(todos[i]), p=p_max(float(todos[i]), nulos))
                if todos[i] >= lim:
                    (confirmadas if nome.startswith("idêntico") else variacoes).append(oc)
                else:
                    quase.append(oc)
    tentadas = {nome for nome, _ in T}
    pendentes = ["rotação/inclinação do desenho (só existe em imagem 2D)", "ocorrência 'encoberta' pela soma de dois fenômenos (usar decompor_ciclos antes)",
                 "padrão distribuído em vários arquivos com atrasos diferentes (usar episodios)", "transformação NÃO monótona (usar mic_relacoes)"]
    if j0 is None:
        pendentes.append("pista sem coluna de origem: sem região a excluir")
    # hipótese fantasma: o desenho bate, mas a AMPLITUDE oscila de ocorrência para ocorrência (precisa de variável oculta que multiplica)
    fant = []
    if len(confirmadas) + len(variacoes) >= 3:
        L = len(t)
        amps = []
        for oc in confirmadas + variacoes:
            j = nomes.index(oc["coluna"])
            seg = X[oc["posicao"]: oc["posicao"] + L, j]
            amps.append(float(np.std(seg)))
        amps = np.array(amps)
        if len(amps) >= 3 and amps.std() / (amps.mean() + 1e-12) > 0.3:
            fant.append(dict(descricao="o desenho volta, mas a altura muda de uma vez para outra (CV %.2f): hipótese de variável oculta que multiplica" % (amps.std() / amps.mean()), alturas=amps.tolist()))
    return dict(modelo_comprimento=int(len(t)), limite_correlacao=lim, confirmadas=confirmadas, variacoes_estruturais=variacoes, quase_nao_confirmadas=quase[:10],
                hipoteses_fantasmas=fant, buscas_pendentes=pendentes, transformacoes_tentadas=sorted(tentadas))


# ------------------------------------------------------------------ padrão DENTRO de padrão
def _rajadas(v, limiar):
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
        if min(p_reg, p_rit) > 0.06:                                                           # claramente acaso: não gasta mais tempo
            continue
        par += nulos(2400)
        p_reg = p_max(sreg, [a for a, _ in par])
        p_rit = p_max(srit, [b for _, b in par])
        padj = min(p_reg, p_rit) * 2 * m
        if padj <= ALFA:
            mediana = float(np.median(iv))
            out.append(achado("padrao_de_padrao", "ritmo_das_rajadas", f"{nomes[j]}: as rajadas (nível 1) voltam de {mediana:g} em {mediana:g} (regularidade CV {-sreg:.2f}; acaso {-np.mean([a for a, _ in par]):.2f}) — padrão dentro do padrão",
                              1 / max(-sreg, 1e-3), padj, coluna=nomes[j], intervalo_mediano=mediana, cv=float(-sreg), rajadas=int(len(on))))
    return out


# ------------------------------------------------------------------ BIBLIOTECA com estados e aprendizado incremental
ALFA_CONF = 0.05
ESTADOS = ("observado", "hipotese", "suportado", "confirmado", "acaso", "refutado", "vazamento")


class Biblioteca:
    """JSONL: um padrão = fonte, cálculo, evidência e estado. 'confirmado' SÓ com dado futuro que o padrão nunca viu."""

    def __init__(self, caminho):
        self.caminho = caminho
        self.itens = {}
        if os.path.exists(caminho):
            for l in open(caminho, encoding="utf-8"):
                try:
                    d = json.loads(l)
                    self.itens[d["id"]] = d
                except Exception:
                    pass

    def _gravar(self):
        with open(self.caminho, "w", encoding="utf-8") as f:
            for d in self.itens.values():
                f.write(json.dumps(d, ensure_ascii=False) + "\n")

    def registrar(self, ach, origem="busca_livre", estado="suportado"):
        hid = f"{ach['ferramenta']}:{ach['descricao'][:90]}"
        d = self.itens.get(hid) or dict(id=hid, ferramenta=ach["ferramenta"], tipo=ach["tipo"], descricao=ach["descricao"], spec=ach["detalhes"], p_achado=ach["p"],
                                        origem=origem, estado=estado, historico=[], confirmacoes=0, falhas=0)
        d["historico"].append(dict(quando=time.strftime("%Y-%m-%d %H:%M"), evento="registrado", estado=estado))
        self.itens[hid] = d
        self._gravar()
        return hid

    def reavaliar(self, Xnovo, nomes, rng):
        """aprendizado incremental: usa SÓ as linhas novas. Padrão que se repete nelas sobe para 'confirmado'; que falha 2 vezes vira 'refutado'."""
        from mcr6_ferramentas import ciclos_multiescala, direcao_causal
        resultados = {}
        n = len(Xnovo)
        for hid, d in self.itens.items():
            sp, ok = d["spec"], None
            try:
                if d["tipo"] == "ciclo" and sp["coluna"] in nomes:
                    v = z(Xnovo[:, nomes.index(sp["coluna"])])
                    f = _forca_dobra(v, int(sp["periodo"]))
                    nul = [_forca_dobra(rng.permutation(v), int(sp["periodo"])) for _ in range(NS)]
                    ok = p_max(f, nul) <= ALFA_CONF
                elif d["tipo"] in ("direcao",) and sp["de"] in nomes and sp["para"] in nomes:
                    a, b, l = Xnovo[:, nomes.index(sp["de"])], Xnovo[:, nomes.index(sp["para"])], int(sp["atraso"])
                    da, db = np.diff(a), np.diff(b)
                    r = np.corrcoef(da[: len(da) - l], db[l:])[0, 1]
                    nul = [abs(np.corrcoef(np.roll(da, int(rng.integers(3, len(da) - 3)))[: len(da) - l], db[l:])[0, 1]) for _ in range(NS)]
                    ok = p_max(abs(r), nul) <= ALFA_CONF
                elif d["tipo"] == "relacao_nao_linear" and sp["a"] in nomes and sp["b"] in nomes:
                    from mcr6_ferramentas import mic
                    a, b = Xnovo[:, nomes.index(sp["a"])], Xnovo[:, nomes.index(sp["b"])]
                    mv = mic(a, b)
                    nul = [mic(a, np.roll(b, int(rng.integers(1, n)))) for _ in range(NS)]
                    ok = p_max(mv, nul) <= ALFA_CONF
            except Exception:
                ok = None
            if ok is None:
                resultados[hid] = "não reavaliável com os dados novos"
                continue
            d["confirmacoes" if ok else "falhas"] += 1
            if ok and d["estado"] in ("suportado", "hipotese", "observado"):
                d["estado"] = "confirmado"
            elif not ok and d["falhas"] >= 2:
                d["estado"] = "refutado"
            d["historico"].append(dict(quando=time.strftime("%Y-%m-%d %H:%M"), evento="reavaliado com dado novo", resultado="repetiu" if ok else "não repetiu", estado=d["estado"]))
            resultados[hid] = "repetiu" if ok else "não repetiu"
        self._gravar()
        return resultados
