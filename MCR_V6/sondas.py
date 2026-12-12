# -*- coding: utf-8 -*-
"""MCR v6 · SONDAS DO INVENTÁRIO (Claude, 22/11/2026). Cada sonda planta UM padrão conhecido num dado de ruído e diz se o MCR o reencontrou.
Cada sonda tem uma versão CONTROLE (mesmo ruído, sem o padrão): o MCR tem de responder "nada". O gabarito nunca é dado ao MCR."""
import numpy as np

from mcr6_ferramentas import z


def ruido(n, m, rng, phi=0.4):
    X = np.zeros((n, m))
    e = rng.standard_normal((n, m))
    for t in range(1, n):
        X[t] = phi * X[t - 1] + e[t]
    return X


def nomes_(m):
    return [f"c{j + 1:02d}" for j in range(m)]


# cada sonda: gerar(rng, plantado: bool) -> (X, nomes, extra)   e   checar(res, extra) -> bool
def s_atraso(rng, plantado, n=700, m=8):
    X = ruido(n, m, rng)
    if plantado:
        X[9:, 4] = 0.9 * X[:-9, 1] + 0.5 * X[9:, 4]
    return X, nomes_(m), {}


def c_atraso(res, ex):
    return any(a["detalhes"].get("de") == "c02" and a["detalhes"].get("para") == "c05" and a["detalhes"].get("atraso") == 9 for a in res.get("direcao_causal", []))


def s_motivo(rng, plantado, n=900, m=6):
    X = ruido(n, m, rng, 0.3)
    t = np.linspace(0, 1, 40)
    forma = np.sin(2 * np.pi * t) * np.exp(-3 * (t - 0.5) ** 2) * 4 + 2 * t
    ex = {}
    if plantado:
        for pos, amp, esc in ((100, 1.0, 1.0), (400, 1.8, 1.0), (700, 1.2, 1.5)):
            f = np.interp(np.linspace(0, 1, int(40 * esc)), t, forma) * amp
            X[pos: pos + len(f), 2] += f
        ex = dict(pos=[100, 400, 700])
    return X, nomes_(m), ex


def c_motivo(res, ex):
    return any(a["detalhes"].get("coluna") == "c03" for a in res.get("perfil_matriz", []))


def s_ritmo(rng, plantado, n=700, m=8):
    X = ruido(n, m, rng)
    if plantado:
        X[::7, 3] += 2.2                                         # um pico a cada 7 (não é senoide)
    return X, nomes_(m), {}


def c_ritmo(res, ex):
    return any(a["detalhes"].get("coluna") == "c04" and a["detalhes"].get("periodo") in (7, 14, 21) for a in res.get("ciclos_multiescala", []))


def s_episodio(rng, plantado, n=900, m=8):
    X = ruido(n, m, rng)
    if plantado:
        t = 20
        while t < n - 20:
            t += int(rng.integers(25, 45))
            if rng.random() < 0.8:
                X[t: t + 2, 0] += 4.0
                X[t + 5: t + 7, 3] += 4.0
                X[t + 8: t + 10, 6] += 4.0
    return X, nomes_(m), {}


def c_episodio(res, ex):
    return any("c01" in a["descricao"] and "c04" in a["descricao"] for a in res.get("episodios", []))


def s_grupos(rng, plantado, n=600, m=10):
    X = ruido(n, m, rng)
    if plantado:
        f1, f2 = rng.standard_normal(n).cumsum() * 0.3, rng.standard_normal(n).cumsum() * 0.3
        for j in (0, 1, 2, 3):
            X[:, j] += 1.2 * np.gradient(f1) * 3 + f1 * 0.2
        for j, s in ((5, 1), (6, 1), (7, -1)):
            X[:, j] += s * 1.2 * np.gradient(f2) * 3 + s * f2 * 0.2
    return X, nomes_(m), {}


def c_grupos(res, ex):
    for a in res.get("grupos", []):
        cols = set(a["detalhes"]["colunas"])
        if {"c01", "c02", "c03", "c04"} <= cols or {"c06", "c07", "c08"} <= cols:
            return True
    return False


def s_fator(rng, plantado, n=600, m=12):
    X = ruido(n, m, rng)
    if plantado:
        f = rng.standard_normal(n)
        for j in range(8):
            X[:, j] += (0.9 + 0.2 * rng.random()) * f
    return X, nomes_(m), {}


def c_fator(res, ex):
    return any(len(a["detalhes"]["cargas"]) >= 6 for a in res.get("fatores_latentes", []))


def s_soma_ciclos(rng, plantado, n=700, m=6):
    X = ruido(n, m, rng)
    if plantado:
        t = np.arange(n)
        X[:, 2] += 1.5 * np.sin(2 * np.pi * t / 5) + 1.2 * np.sin(2 * np.pi * t / 13)
    return X, nomes_(m), {}


def c_soma_ciclos(res, ex):
    for a in res.get("decompor_ciclos", []):
        if a["detalhes"].get("coluna") == "c03":
            ps = [c[0] for c in a["detalhes"]["componentes"]]
            if any(abs(p - 5) < 0.3 for p in ps) and any(abs(p - 13) < 0.7 for p in ps):
                return True
    return False


def s_previsao(rng, plantado, n=700, m=5):
    X = ruido(n, m, rng, 0.0)
    if plantado:
        for t in range(3, n):
            X[t, 1] = 0.6 * X[t - 1, 1] + 0.6 * X[t - 3, 3] + 0.5 * rng.standard_normal()
    return X, nomes_(m), {}


def c_previsao(res, ex):
    return any(a["detalhes"]["coluna"] == "c02" and 0.8 <= a["detalhes"]["cobertura"] <= 0.98 for a in res.get("previsao_conformal", []))


def s_mic(rng, plantado, n=600, m=6):
    X = ruido(n, m, rng, 0.1)
    if plantado:
        x = rng.uniform(-2, 2, n)
        X[:, 0] = x
        X[:, 1] = x ** 2 + 0.2 * rng.standard_normal(n)         # relação em U: correlação ≈ 0
    return X, nomes_(m), {}


def c_mic(res, ex):
    return any({a["detalhes"]["a"], a["detalhes"]["b"]} == {"c01", "c02"} and a["tipo"] == "relacao_nao_linear" for a in res.get("mic_relacoes", []))


def s_formula(rng, plantado, n=600, m=12):
    X = ruido(n, m, rng, 0.0) + 0.0
    X[:, :] = X + 3.0
    if plantado:
        X[:, 0] = 3 + rng.standard_normal(n) * 0.5
        X[:, 1] = 3 + rng.standard_normal(n) * 0.5
        X[:, 11] = X[:, 0] * X[:, 1] + 0.15 * rng.standard_normal(n)
    return X, nomes_(m), {"alvo": 11}


def c_formula(res, ex):
    return any(any("c01×c02" in t or "c02×c01" in t for t in a["detalhes"]["termos"]) for a in res.get("gerar_variaveis_beam", []))


def s_vazamento(rng, plantado, n=500, m=8):
    X = ruido(n, m, rng)
    if plantado:
        X[:, 5] = X[:, 2] * 2.0 + 1.0                            # duplicata linear
        X[:-4, 6] = X[4:, 0]                                    # coluna que só sabe do alvo depois (vazamento)
        X[:, 7] = X[:, 1] + X[:, 3]                              # derivada exata
    return X, nomes_(m), {"alvo": 0}


def c_vazamento(res, ex):
    papeis = {a["papel"] for a in res.get("fontes_papeis", [])}
    return {"duplicata", "derivada"} <= papeis and any(a["papel"] in ("vazamento", "cópia deslocada") for a in res.get("fontes_papeis", []))


def s_padrao_de_padrao(rng, plantado, n=900, m=6):
    X = ruido(n, m, rng, 0.3)
    if plantado:
        t = 30
        while t < n - 15:
            X[t: t + 6, 4] += np.array([3, 4, 5, 4, 3, 2.5])
            t += 40 + int(rng.integers(-2, 3))
    return X, nomes_(m), {}


def c_padrao_de_padrao(res, ex):
    return any(a["detalhes"]["coluna"] == "c05" and 36 <= a["detalhes"]["intervalo_mediano"] <= 44 for a in res.get("padrao_de_padrao", []))


SONDAS = {
    "relação com atraso e quem puxa quem (contrafactual)": (s_atraso, c_atraso),
    "mesmo desenho com escala e tempo esticado (perfil de matriz)": (s_motivo, c_motivo),
    "ritmo de 7 em 7 em forma de pico (ciclo multiescala)": (s_ritmo, c_ritmo),
    "sequência de eventos A→B→C com atraso (mineração de episódios)": (s_episodio, c_episodio),
    "grupos de colunas que andam juntas (e um oposto)": (s_grupos, c_grupos),
    "fator oculto que move 8 colunas (variável latente)": (s_fator, c_fator),
    "padrão grande = soma de dois ciclos (decomposição)": (s_soma_ciclos, c_soma_ciclos),
    "previsão com intervalo de confiança": (s_previsao, c_previsao),
    "relação em U sem correlação (MIC)": (s_mic, c_mic),
    "fórmula com produto entre 12 colunas (variáveis geradas + feixe)": (s_formula, c_formula),
    "coluna duplicada, derivada e vazamento do futuro": (s_vazamento, c_vazamento),
    "ritmo das rajadas (padrão dentro de padrão)": (s_padrao_de_padrao, c_padrao_de_padrao),
}


# ---- variantes com força maior: mede-se o LIMITE (a mesma ferramenta, o mesmo padrão, amplitude ×2,5)
def s_motivo_forte(rng, plantado, n=900, m=6):
    X, nm, ex = s_motivo(rng, False, n, m)
    if plantado:
        t = np.linspace(0, 1, 40)
        forma = (np.sin(2 * np.pi * t) * np.exp(-3 * (t - 0.5) ** 2) * 4 + 2 * t) * 2.5
        for pos, amp, esc in ((100, 1.0, 1.0), (400, 1.8, 1.0), (700, 1.2, 1.5)):
            f = np.interp(np.linspace(0, 1, int(40 * esc)), t, forma) * amp
            X[pos: pos + len(f), 2] += f
    return X, nm, ex


SONDAS["mesmo desenho, FORTE (amplitude ×2,5): limite do perfil de matriz"] = (s_motivo_forte, c_motivo)
