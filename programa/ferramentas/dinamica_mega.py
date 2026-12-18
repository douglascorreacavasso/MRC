"""MRC 0.1.19 — três camadas novas por concurso (incrementais, gravadas em <MEGA_DATA>/entradas/real/legado/):

1. QUÂNTICO (arch_modulo41_quantico da Machine_Learning_3, código original em legado_mega/):
   caminhada quântica de Hadamard em ciclo de 60, iniciada no sorteio anterior (+ meio peso no de 2 atrás), para
   T = 5, 10, 20, 30, 50, 100. Walk-forward. Grava:
     quantico_chutes.csv  → QUANT_T<T>: os 6 mais prováveis (entram nos grupos de técnicas, no placar e na previsão)
     colunas pos_quant_T<T>_fecha_<K> (K = 12, 16, 20, 36) em dinamica_por_concurso.csv
2. MOVIMENTAÇÃO EM MASSA (só com concursos anteriores — colunas pre_massa_*):
   entropia da distribuição das 60 dezenas em janelas de 10/30/100, divergência (Jensen-Shannon) entre a janela
   recente e a anterior, centro de massa e sua velocidade/aceleração, fluxo entre as 6 linhas do volante,
   "temperatura" (variância das frequências) e a caminhada quântica aplicada à MASSA inteira (amplitudes = raiz das
   frequências dos últimos 100 concursos): entropia e concentração do resultado.
3. MAPA DE POSIÇÕES (depois do sorteio — colunas pos_rank_*): posição (1..60) de cada um dos 6 sorteados no ranking
   dos perfis de referência (os que mais fecharam nas levas 2/3/4), menor/maior/mediana, amplitude e a faixa ótima:
   menor início s em que um grupo de 20 começando na (s+1)ª colocada contém os 6 (-1 se não couber em 20).
"""
import csv
import json
import math
import time
from pathlib import Path

import numpy as np

TS = (5, 10, 20, 30, 50, 100)
KS = (12, 16, 20, 36)
INICIO_QUANT = 50                    # o original começa o walk-forward no índice 50
PERFIS_REFERENCIA = ((11, 44, 300, 5, 9), (4, 56, 280, 5, 1), (4, 48, 280, 20, 6), (5, 44, 300, 30, 6),
                     (2, 28, 280, 5, 9), (8, 56, 120, 10, 5))
WARMUP = 300


def _q():
    try:
        from .legado_mega import arch_modulo41_quantico as Q
    except ImportError:
        from legado_mega import arch_modulo41_quantico as Q
    return Q


def _legacy():
    try:
        from . import mrc_duas_levas as L
    except ImportError:
        import mrc_duas_levas as L
    return L


def _hist(mega_data):
    rows = csv.DictReader((Path(mega_data) / "entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").splitlines(),
                          delimiter=";")
    h = {int(r["concurso"]): sorted(int(r[f"d{i}"]) for i in range(1, 7)) for r in rows}
    return h, sorted(h)


def quantico(hist, concs, idx, T):
    Q = _q()
    prob = Q.caminhada_quantica(hist[concs[idx - 1]], T=T, seed2=hist[concs[idx - 2]] if idx > 1 else None)
    return prob


def _js(p, q):
    m = (p + q) / 2

    def kl(a, b):
        a = np.where(a > 0, a, 1e-12)
        b = np.where(b > 0, b, 1e-12)
        return float(np.sum(a * np.log(a / b)))
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def massa(D, i):
    """Métricas só com concursos [0, i) (o concurso i ainda não saiu)."""
    out = {}
    num = np.arange(1, 61)
    for w in (10, 30, 100):
        if i < 2 * w:
            continue
        f = D[i - w:i].sum(axis=0).astype(float)
        g = D[i - 2 * w:i - w].sum(axis=0).astype(float)
        p, q = f / f.sum(), g / g.sum()
        nz = p[p > 0]
        out[f"pre_massa_entropia_{w}"] = round(float(-(nz * np.log(nz)).sum()), 5)
        out[f"pre_massa_js_{w}"] = round(_js(p, q), 6)
        cm, cm0 = float((p * num).sum()), float((q * num).sum())
        out[f"pre_massa_centro_{w}"] = round(cm, 3)
        out[f"pre_massa_vel_centro_{w}"] = round(cm - cm0, 3)
        out[f"pre_massa_temperatura_{w}"] = round(float(f.var()), 4)
        linhas_f = f.reshape(6, 10).sum(axis=1)
        linhas_g = g.reshape(6, 10).sum(axis=1)
        out[f"pre_massa_fluxo_linhas_{w}"] = round(float(np.abs(linhas_f - linhas_g).sum() / max(1, f.sum())), 4)
        out[f"pre_massa_linha_dominante_{w}"] = int(np.argmax(linhas_f))
    if i >= 3:
        c1 = float((D[i - 1] * num).sum() / 6)
        c2 = float((D[i - 2] * num).sum() / 6)
        c3 = float((D[i - 3] * num).sum() / 6)
        out["pre_massa_acel_centro_ult3"] = round(c1 - 2 * c2 + c3, 3)
    if i >= 100:
        Q = _q()
        f = D[i - 100:i].sum(axis=0).astype(float)
        amp = np.sqrt(f / f.sum())
        psi = np.zeros((60, 2), dtype=complex)
        psi[:, 0] = amp
        psi[:, 1] = 1j * amp
        psi /= np.sqrt((np.abs(psi) ** 2).sum())
        H = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
        for _ in range(30):                               # mesma evolução da caminhada do módulo 41
            psi = psi @ H.T
            novo = np.zeros_like(psi)
            novo[:, 0] = np.roll(psi[:, 0], 1)
            novo[:, 1] = np.roll(psi[:, 1], -1)
            psi = novo
        prob = (np.abs(psi) ** 2).sum(axis=1)
        prob /= prob.sum()
        nz = prob[prob > 0]
        out["pre_massa_quantica_entropia"] = round(float(-(nz * np.log(nz)).sum()), 5)
        out["pre_massa_quantica_top6_massa"] = round(float(np.sort(prob)[-6:].sum()), 5)
        out["pre_massa_quantica_linha_top"] = int(np.argmax(prob.reshape(6, 10).sum(axis=1)))
        _ = Q  # módulo carregado (a evolução acima repete caminhada_quantica sobre a massa)
    return out


def calcular(mega_data, log=print):
    try:
        from .dados_legado_mega import trava
    except ImportError:
        from dados_legado_mega import trava
    pasta = Path(mega_data) / "entradas/real/legado"
    with trava(pasta, "dinamica_mega") as minha:
        if not minha:
            log("dinamica_mega: outro processo já está atualizando")
            return {"ocupado": True}
        return _calcular(Path(mega_data), pasta, log)


def _calcular(mega_data, pasta, log):
    t0 = time.time()
    hist, concs = _hist(mega_data)
    n = len(concs)
    D = np.zeros((n, 60), dtype=np.int8)
    for i, c in enumerate(concs):
        D[i, np.array(hist[c]) - 1] = 1
    arq_q = pasta / "quantico_chutes.csv"
    arq_d = pasta / "dinamica_por_concurso.csv"
    feitos = set()
    if arq_d.is_file():
        feitos = {int(r["concurso"]) for r in csv.DictReader(arq_d.read_text(encoding="utf-8").splitlines(), delimiter=";")}
    antigos_q = arq_q.read_text(encoding="utf-8").splitlines()[1:] if arq_q.is_file() else []
    antigos_d = list(csv.DictReader(arq_d.read_text(encoding="utf-8").splitlines(), delimiter=";")) if arq_d.is_file() else []
    novos_q, novos_d = [], []
    # ranking dos perfis de referência (para o mapa de posições)
    L = _legacy()
    rankings = []
    try:
        dig, draws, ages = L.preparar_draws()
        atr = (ages >= 10).sum(axis=1)
        bases, cache = {}, {}
        for a, cu, lo, reg, p in PERFIS_REFERENCIA:
            s, _ = L.pontuar(draws, ages, atr, a, cu, lo, reg, p, p > 10, bases, cache)
            rankings.append(np.argsort(np.argsort(-s, axis=1, kind="stable"), axis=1) + 1)   # posição de cada dezena
    except Exception as exc:
        log(f"mapa de posições indisponível: {exc}")
    for i, c in enumerate(concs):
        if c in feitos:
            continue
        linha = {"concurso": c}
        if i >= INICIO_QUANT:
            real = set(hist[c])
            for T in TS:
                prob = quantico(hist, concs, i, T)
                Q = _q()
                p6 = sorted(int(x) for x in Q.pool_de(prob, 6))
                novos_q.append(f"{c};QUANT_T{T};" + ";".join(map(str, p6)) + f";{len(set(p6) & real)}")
                for K in KS:
                    linha[f"pos_quant_T{T}_fecha_{K}"] = int(real <= set(int(x) for x in Q.pool_de(prob, K)))
        linha.update(massa(D, i))
        if rankings and i >= WARMUP:
            pos = np.array([[r[i, d - 1] for d in hist[c]] for r in rankings])     # perfis × 6
            mn, mx = pos.min(axis=1), pos.max(axis=1)
            linha["pos_rank_min_mediana"] = float(np.median(mn))
            linha["pos_rank_max_mediana"] = float(np.median(mx))
            linha["pos_rank_amplitude_mediana"] = float(np.median(mx - mn))
            linha["pos_rank_media"] = round(float(pos.mean()), 2)
            ini = [int(a - 1) if b - a < 20 else -1 for a, b in zip(mn, mx)]
            linha["pos_faixa_otima20_perfil1"] = ini[0]
            validos = [x for x in ini if x >= 0]
            linha["pos_faixa_otima20_mediana"] = int(np.median(validos)) if validos else -1
            linha["pos_cabe_em_20_perfis"] = len(validos)
        novos_d.append(linha)
    if not novos_d:
        log("dinâmica: nada novo")
        return {"novos": 0}
    todas = antigos_d + [{k: str(v) for k, v in l.items()} for l in novos_d]
    campos = ["concurso"] + sorted({k for l in todas for k in l if k != "concurso"})
    tmp = arq_d.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos, delimiter=";", restval="")
        w.writeheader()
        for l in sorted(todas, key=lambda x: int(x["concurso"])):
            w.writerow(l)
    tmp.replace(arq_d)
    tmp = arq_q.with_suffix(".tmp")
    tmp.write_text("\n".join(["concurso;tecnica;n1;n2;n3;n4;n5;n6;acertos"] + antigos_q + novos_q) + "\n", encoding="utf-8")
    tmp.replace(arq_q)
    # próximo
    prox = {}
    Q = _q()
    for T in TS:
        prob = quantico(hist, concs, n, T)
        prox[f"QUANT_T{T}"] = {str(K): sorted(int(x) for x in Q.pool_de(prob, K)) for K in (6,) + KS}
    (pasta / "quantico_proximo.json").write_text(json.dumps({"concurso": concs[-1] + 1, "pools": prox,
                                                             "massa_antes": massa(D, n)}, ensure_ascii=False, indent=1),
                                                 encoding="utf-8")
    info = {"novos": len(novos_d), "segundos": round(time.time() - t0, 1)}
    log(f"dinâmica (quântico, massa, posições): {info}")
    return info


if __name__ == "__main__":
    import os
    raiz = Path(__file__).resolve().parents[1]
    calcular(Path(os.environ.get("MRC_MEGA_DATA", raiz / "pesquisas/MEGA_REAL")))
