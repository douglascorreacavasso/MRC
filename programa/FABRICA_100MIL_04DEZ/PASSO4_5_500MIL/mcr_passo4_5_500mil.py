#!/usr/bin/env python3
"""Passos 4 e 5 do MCR: 500 mil probabilidades polinomiais e varredura total.

Cada fórmula prevê um evento binário do concurso t usando exclusivamente dados
conhecidos até t-1 e o calendário já conhecido de t. Graus exatos: 2, 3 e 4.
A avaliação de Brier/correlação usa momentos suficientes; é algebricamente igual
a percorrer cada fórmula em cada concurso, sem gravar 1,5 bilhão de previsões.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import shutil
import sqlite3
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

MCR = Path(r"E:\PROJETOS\MCR - padro de dados massivos")
BASE = MCR / "FABRICA_100MIL_04DEZ/PASSO4_5_500MIL"
SORTEIOS = MCR / "MEGA_REAL/entradas/real/sorteios.csv"
EVENTOS = Path(r"E:\PROJETOS\ASTRAL\PROGRAMA_V1\astral\eventos_mega.json")
N_FORMULAS = 500_000
TERMOS_POR_GRAU = 256
SEMENTE = 20261204
PRIMOS = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59}

ALVOS = [
    "soma_subiu", "centro_x_subiu", "centro_y_subiu", "amplitude_subiu",
    "quatro_ou_mais_baixas", "quatro_ou_mais_impares", "dois_ou_mais_primos",
    "repetiu_alguma", "teve_consecutiva", "massa_superior_subiu",
    "inercia_subiu", "entropia_grupos_subiu",
]
COEFS = np.array([-3, -2, -1, 1, 2, 3], dtype=np.float32)


def carregar() -> tuple[list[int], np.ndarray, dict[int, datetime]]:
    concursos, draws = [], []
    with SORTEIOS.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            concursos.append(int(r["concurso"])); draws.append([int(r[f"d{i}"]) for i in range(1, 7)])
    ordem = np.argsort(concursos)
    concursos = [concursos[int(i)] for i in ordem]
    draws = np.asarray(draws, dtype=np.int16)[ordem]
    raw = json.loads(EVENTOS.read_text(encoding="utf-8-sig"))
    datas = {int(c): datetime.fromisoformat(d) for c, d in raw["sorteios"]}
    return concursos, draws, datas


def entropia(contagens: np.ndarray) -> float:
    p = contagens[contagens > 0] / max(1.0, float(contagens.sum()))
    return float(-(p * np.log(p)).sum())


def metricas_draw(draw: np.ndarray, anterior: np.ndarray | None) -> np.ndarray:
    d = np.sort(draw.astype(float)); x = (d - 1) % 10; y = (d - 1) // 10
    ang = 2 * np.pi * (d - 1) / 60.0
    xyz = np.column_stack([np.cos(ang), np.sin(ang), (d - 30.5) / 30.0])
    centro3 = xyz.mean(0); inercia = float(((xyz - centro3) ** 2).sum())
    grupos = np.bincount(((d - 1) // 10).astype(int), minlength=6)
    rep = 0 if anterior is None else len(set(map(int, d)) & set(map(int, anterior)))
    gaps = np.diff(d)
    return np.array([
        d.sum(), d.mean(), d.std(), d[-1] - d[0], (d <= 30).sum(), (d % 2 == 1).sum(),
        sum(int(v) in PRIMOS for v in d), rep, (gaps == 1).any(), x.mean(), y.mean(),
        centro3[0], centro3[1], centro3[2], inercia, entropia(grupos),
        gaps.mean(), gaps.std(), grupos[:3].sum(), grupos[3:].sum(),
    ], dtype=np.float64)


def montar_base(concursos: list[int], draws: np.ndarray, datas: dict[int, datetime]):
    met = np.vstack([metricas_draw(d, draws[i - 1] if i else None) for i, d in enumerate(draws)])
    nomes = []
    linhas, targets, usados = [], [], []
    escalas = np.array([100, 20, 10, 30, 3, 3, 3, 2, 1, 3, 2, 1, 1, 1, 4, 1, 10, 8, 3, 3], float)
    janelas = (3, 5, 13, 25, 50, 100)
    for t in range(1, len(draws)):
        dt = datas.get(concursos[t], datetime(2000, 1, 1))
        prev = met[t - 1]
        feats, fn = [], []
        for j, nome in enumerate(("soma", "media", "desvio", "amplitude", "baixas", "impares", "primos", "repetidas", "consecutiva", "centro_x_grade", "centro_y_grade", "helix_x", "helix_y", "helix_z", "inercia", "entropia", "gap_media", "gap_desvio", "massa_baixa", "massa_alta")):
            feats.append(math.tanh((prev[j] - met[:t, j].mean()) / escalas[j])); fn.append("anterior_" + nome)
        vel = met[t - 1] - met[max(0, t - 2)]
        acel = vel - (met[max(0, t - 2)] - met[max(0, t - 3)])
        for j in (0, 3, 9, 10, 11, 12, 13, 14, 15, 18, 19):
            feats += [math.tanh(vel[j] / escalas[j]), math.tanh(acel[j] / escalas[j])]
            fn += [f"velocidade_massa_{j}", f"aceleracao_massa_{j}"]
        for w in janelas:
            h = met[max(0, t - w):t]
            for j in (0, 3, 4, 5, 6, 7, 9, 10, 14, 15, 18, 19):
                feats += [math.tanh((h[:, j].mean() - met[:t, j].mean()) / escalas[j]), math.tanh(h[:, j].std() / escalas[j])]
                fn += [f"media{w}_m{j}", f"volatilidade{w}_m{j}"]
        # Calendário conhecido antes do sorteio: ciclos lineares e espaciais.
        cal = [(dt.weekday(), 7, "dia_semana"), (dt.day, 31, "dia_mes"), (dt.month, 12, "mes"),
               (dt.timetuple().tm_yday, 366, "dia_ano"), (dt.year, 19, "ano_ciclo19"), (concursos[t], 60, "concurso60")]
        for valor, periodo, nome in cal:
            feats += [math.sin(2 * math.pi * valor / periodo), math.cos(2 * math.pi * valor / periodo)]
            fn += [f"{nome}_sen", f"{nome}_cos"]
        linhas.append(feats); usados.append(concursos[t])
        cur, ant = met[t], met[t - 1]
        targets.append([cur[0] > ant[0], cur[9] > ant[9], cur[10] > ant[10], cur[3] > ant[3],
                        cur[4] >= 4, cur[5] >= 4, cur[6] >= 2, cur[7] >= 1, cur[8] >= 1,
                        cur[19] > ant[19], cur[14] > ant[14], cur[15] > ant[15]])
        if not nomes:
            nomes = fn
    X = np.clip(np.asarray(linhas, dtype=np.float32), -1, 1)
    Y = np.asarray(targets, dtype=np.float32)
    return X, Y, usados, nomes


def termos_polinomiais(X: np.ndarray, nomes: list[str]):
    rng = np.random.default_rng(SEMENTE)
    valores, defs = {}, {}
    p = X.shape[1]
    for grau in (2, 3, 4):
        vistos, combinacoes = set(), []
        while len(combinacoes) < TERMOS_POR_GRAU:
            idx = tuple(sorted(map(int, rng.choice(p, size=grau, replace=False))))
            if idx not in vistos:
                vistos.add(idx); combinacoes.append(idx)
        Z = np.ones((len(X), TERMOS_POR_GRAU), dtype=np.float32)
        for k, idx in enumerate(combinacoes):
            for j in idx:
                Z[:, k] *= X[:, j]
        valores[grau] = Z
        defs[grau] = [{"id": k, "grau": grau, "indices": list(idx), "formula": " * ".join(nomes[j] for j in idx)} for k, idx in enumerate(combinacoes)]
    return valores, defs


def particoes(n: int):
    a, b = int(n * .60), int(n * .80)
    partes = {"treino": np.arange(0, a), "validacao": np.arange(a, b), "teste": np.arange(b, n)}
    bordas = np.linspace(0, n, 7, dtype=int)
    for i in range(6):
        partes[f"bloco{i+1}"] = np.arange(bordas[i], bordas[i + 1])
    return partes


def momentos(valores: dict, Y: np.ndarray, partes: dict):
    out = {}
    for grau, Z in valores.items():
        for nome, ii in partes.items():
            A, B = Z[ii].astype(np.float64), Y[ii].astype(np.float64)
            out[(grau, nome)] = {
                "m": A.mean(0), "G": A.T @ A / len(ii), "H": B.T @ A / len(ii), "ym": B.mean(0), "n": len(ii)
            }
    return out


def avaliar_lote(graus, alvos, idx, pesos, mom, p0):
    n = len(graus); met = {k: np.empty(n, np.float32) for k in ("gtr", "gva", "gte", "ctr", "cva", "cte")}
    estabilidade = np.zeros(n, np.int8)
    for grau in (2, 3, 4):
        for alvo in range(len(ALVOS)):
            sel = np.where((graus == grau) & (alvos == alvo))[0]
            if not len(sel): continue
            ix, w = idx[sel], pesos[sel]
            for part, kg, kc in (("treino", "gtr", "ctr"), ("validacao", "gva", "cva"), ("teste", "gte", "cte")):
                s = mom[(grau, part)]; m = np.sum(w * s["m"][ix], axis=1)
                gsub = s["G"][ix[:, :, None], ix[:, None, :]]
                q = np.einsum("bi,bij,bj->b", w, gsub, w)
                sy = np.sum(w * s["H"][alvo][ix], axis=1)
                brier = .25 + .49 * m + .2401 * q - .98 * sy
                base = p0[alvo] ** 2 - 2 * p0[alvo] * s["ym"][alvo] + s["ym"][alvo]
                met[kg][sel] = base - brier
                vary = max(1e-12, s["ym"][alvo] * (1 - s["ym"][alvo])); vars_ = np.maximum(1e-12, q - m * m)
                met[kc][sel] = (sy - m * s["ym"][alvo]) / np.sqrt(vars_ * vary)
            est = np.zeros(len(sel), np.int8)
            for bi in range(1, 7):
                s = mom[(grau, f"bloco{bi}")]; m = np.sum(w * s["m"][ix], axis=1)
                gsub = s["G"][ix[:, :, None], ix[:, None, :]]; q = np.einsum("bi,bij,bj->b", w, gsub, w)
                sy = np.sum(w * s["H"][alvo][ix], axis=1)
                br = .25 + .49 * m + .2401 * q - .98 * sy
                base = p0[alvo] ** 2 - 2 * p0[alvo] * s["ym"][alvo] + s["ym"][alvo]
                est += (base - br > 0).astype(np.int8)
            estabilidade[sel] = est
    return met, estabilidade


def main():
    inicio = time.time(); BASE.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(__file__), BASE / Path(__file__).name)
    concursos, draws, datas = carregar(); X, Y, usados, nomes = montar_base(concursos, draws, datas)
    valores, defs = termos_polinomiais(X, nomes); partes = particoes(len(X)); mom = momentos(valores, Y, partes)
    p0 = Y[partes["treino"]].mean(0).astype(np.float64)
    (BASE / "TERMOS_POLINOMIAIS.json").write_text(json.dumps(defs, ensure_ascii=False, indent=1), encoding="utf-8")
    banco = BASE / "formulas_500mil_resultados.sqlite"
    if banco.exists(): banco.unlink()
    db = sqlite3.connect(banco)
    db.execute("PRAGMA journal_mode=WAL"); db.execute("PRAGMA synchronous=NORMAL")
    db.execute("CREATE TABLE formulas(id TEXT PRIMARY KEY, ordinal INTEGER UNIQUE, grau INTEGER, alvo TEXT, termos TEXT, pesos TEXT, formula TEXT, ganho_treino REAL, ganho_validacao REAL, ganho_teste REAL, corr_treino REAL, corr_validacao REAL, corr_teste REAL, blocos_positivos INTEGER, passou_funil INTEGER, status TEXT)")
    db.execute("CREATE INDEX idx_funil ON formulas(passou_funil, ganho_validacao DESC)")
    db.execute("CREATE INDEX idx_grau_alvo ON formulas(grau, alvo)")
    rng = np.random.default_rng(SEMENTE); restantes = {2: 166_667, 3: 166_667, 4: 166_666}
    ordinal = 0; batch = 10_000
    gz = gzip.open(BASE / "FORMULAS_500MIL.jsonl.gz", "wt", encoding="utf-8")
    while ordinal < N_FORMULAS:
        n = min(batch, N_FORMULAS - ordinal)
        graus = np.empty(n, np.int8)
        for i in range(n):
            disponiveis = [g for g in (2, 3, 4) if restantes[g] > 0]
            g = disponiveis[(ordinal + i) % len(disponiveis)]; graus[i] = g; restantes[g] -= 1
        alvos = (np.arange(ordinal, ordinal + n) % len(ALVOS)).astype(np.int8)
        idx = rng.integers(0, TERMOS_POR_GRAU, size=(n, 4), dtype=np.int16)
        # Garante quatro termos distintos por fórmula.
        for j in range(1, 4):
            colide = np.any(idx[:, j:j+1] == idx[:, :j], axis=1)
            while colide.any():
                idx[colide, j] = rng.integers(0, TERMOS_POR_GRAU, size=int(colide.sum()), dtype=np.int16)
                colide = np.any(idx[:, j:j+1] == idx[:, :j], axis=1)
        pesos_i = rng.choice(COEFS, size=(n, 4)); pesos = pesos_i / np.abs(pesos_i).sum(1, keepdims=True)
        met, est = avaliar_lote(graus, alvos, idx, pesos, mom, p0)
        passou = (met["gva"] > 0) & (met["gte"] > 0) & (est >= 4) & (np.sign(met["cva"]) == np.sign(met["cte"]))
        linhas = []
        for i in range(n):
            o = ordinal + i + 1; g = int(graus[i]); alvo = ALVOS[int(alvos[i])]
            termos = [int(x) for x in idx[i]]; ws = [round(float(x), 6) for x in pesos[i]]
            expr = " + ".join(f"({ws[j]:+.6f})*T{g}_{termos[j]:03d}" for j in range(4))
            formula = f"P({alvo}@t)=0.5+0.49*({expr}); dados<=t-1; grau={g}"
            fid = "P" + hashlib.sha256(formula.encode()).hexdigest()[:16].upper()
            status = "candidata_funil" if passou[i] else "rejeitada_ou_instavel"
            row = (fid, o, g, alvo, json.dumps(termos), json.dumps(ws), formula,
                   *[float(met[k][i]) for k in ("gtr", "gva", "gte", "ctr", "cva", "cte")],
                   int(est[i]), int(passou[i]), status)
            linhas.append(row)
            gz.write(json.dumps({"id": fid, "ordinal": o, "grau": g, "alvo": alvo, "termos": termos, "pesos": ws, "formula": formula}, ensure_ascii=False) + "\n")
        db.executemany("INSERT INTO formulas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", linhas); db.commit()
        ordinal += n
        if ordinal % 50_000 == 0: print(f"PROGRESSO {ordinal}/{N_FORMULAS}", flush=True)
    gz.close()
    resumo_grau = [dict(grau=r[0], formulas=r[1], validacao_positiva=r[2], teste_positivo=r[3], passaram_funil=r[4], melhor_validacao=r[5], teste_da_melhor_validacao=r[6]) for r in db.execute("""
        SELECT grau,COUNT(*),SUM(ganho_validacao>0),SUM(ganho_teste>0),SUM(passou_funil),MAX(ganho_validacao),
               (SELECT ganho_teste FROM formulas f2 WHERE f2.grau=f1.grau ORDER BY ganho_validacao DESC LIMIT 1)
        FROM formulas f1 GROUP BY grau ORDER BY grau""")]
    resumo_alvo = [dict(alvo=r[0], formulas=r[1], passaram_funil=r[2], melhor_validacao=r[3], teste_da_melhor_validacao=r[4]) for r in db.execute("""
        SELECT alvo,COUNT(*),SUM(passou_funil),MAX(ganho_validacao),
               (SELECT ganho_teste FROM formulas f2 WHERE f2.alvo=f1.alvo ORDER BY ganho_validacao DESC LIMIT 1)
        FROM formulas f1 GROUP BY alvo ORDER BY alvo""")]
    top = [dict(id=r[0], grau=r[1], alvo=r[2], ganho_validacao=r[3], ganho_teste=r[4], corr_teste=r[5], blocos_positivos=r[6], formula=r[7]) for r in db.execute("SELECT id,grau,alvo,ganho_validacao,ganho_teste,corr_teste,blocos_positivos,formula FROM formulas ORDER BY ganho_validacao DESC LIMIT 100")]
    totais = db.execute("SELECT COUNT(*),COUNT(DISTINCT id),SUM(ganho_validacao>0),SUM(ganho_teste>0),SUM(passou_funil) FROM formulas").fetchone()
    db.close()
    resumo = {"gerado_em": datetime.now().astimezone().isoformat(), "concursos_origem": [concursos[0], concursos[-1]],
              "concursos_calculados": len(usados), "primeiro_calculado": usados[0], "ultimo_calculado": usados[-1],
              "features_base": len(nomes), "termos_polinomiais": 3 * TERMOS_POR_GRAU,
              "formulas": totais[0], "ids_unicos": totais[1], "validacao_positiva": totais[2], "teste_positivo": totais[3], "passaram_funil": totais[4],
              "separacao": {k: [int(usados[v[0]]), int(usados[v[-1]]), len(v)] for k, v in partes.items() if k in ("treino", "validacao", "teste")},
              "por_grau": resumo_grau, "por_alvo": resumo_alvo, "top100_escolhido_por_validacao": top,
              "metrica": "ganho de Brier contra probabilidade constante aprendida no treino; positivo é melhor",
              "limite": "funil exploratório; correção final por múltiplos testes e três concursos prospectivos ainda obrigatórias",
              "segundos": round(time.time() - inicio, 2)}
    (BASE / "RESULTADO_RESUMIDO.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    with (BASE / "TOP100.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=top[0].keys(), delimiter=";"); w.writeheader(); w.writerows(top)
    linhas = ["# MCR — Passos 4 e 5: 500 mil fórmulas probabilísticas", "",
              f"Foram calculadas **{totais[0]:,}** fórmulas únicas sobre **{len(usados):,}** concursos calculáveis ({usados[0]}–{usados[-1]}).".replace(",", "."),
              "Cada fórmula é de grau exato 2, 3 ou 4 e usa apenas dados até t−1.", "",
              "## Funil", "", f"- validação melhor que a base: **{totais[2]:,}**".replace(",", "."),
              f"- teste cego melhor que a base: **{totais[3]:,}**".replace(",", "."),
              f"- positivos nos dois + sinal estável + ≥4/6 blocos: **{totais[4]:,}**".replace(",", "."), "",
              "## Interpretação", "", "Ganho positivo significa Brier menor que a probabilidade constante aprendida no treino. O funil ainda é exploratório: com 500 mil tentativas, nenhum candidato vira regra sem correção por múltiplos testes e três concursos futuros.", "",
              "## Por grau", ""]
    for x in resumo_grau:
        linhas.append(f"- grau {x['grau']}: {x['formulas']:,} fórmulas; {x['passaram_funil']:,} passaram o funil; teste da campeã de validação = {x['teste_da_melhor_validacao']:.6g}".replace(",", "."))
    linhas += ["", "## Padrões por alvo", ""]
    for x in resumo_alvo:
        linhas.append(f"- {x['alvo']}: {x['passaram_funil']:,} passaram; teste da campeã de validação = {x['teste_da_melhor_validacao']:.6g}".replace(",", "."))
    (BASE / "RELATORIO_RESUMIDO.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    (BASE / "LEIA_PRIMEIRO.md").write_text("# Passos 4 e 5\n\n`formulas_500mil_resultados.sqlite` contém todas as fórmulas e métricas. `RESULTADO_RESUMIDO.json`, `RELATORIO_RESUMIDO.md` e `TOP100.csv` trazem a leitura.\n", encoding="utf-8")
    (BASE / "INTERFACE.md").write_text("# Interface\n\nSQLite tabela `formulas`; filtros principais: `grau`, `alvo`, `passou_funil`, `ganho_validacao`, `ganho_teste`.\n", encoding="utf-8")
    (BASE / "ESTADO.md").write_text("# Estado\n\n500 mil fórmulas geradas e avaliadas fora do NERAEL. Candidatos precisam de correção múltipla e teste prospectivo.\n", encoding="utf-8")
    print(json.dumps({k: resumo[k] for k in ("concursos_calculados", "formulas", "ids_unicos", "validacao_positiva", "teste_positivo", "passaram_funil", "segundos")}, ensure_ascii=False))
    print("TERMINOU passos 4 e 5 MCR 500 mil")


if __name__ == "__main__":
    main()
