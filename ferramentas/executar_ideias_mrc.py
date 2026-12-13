"""Executa combinações compatíveis da lista sobre a bancada histórica Mega."""
import argparse
import json
import sqlite3
import sys
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from MCR_V4.perfis_recorrentes import auditar_recorrencia


def id_receita(control, stress, metric, treatment, application):
    """Identificador fixo de cada receita da fila."""
    return str(1 + (((((control * 10 + stress) * 5 + metric) * 10 + treatment) * 10) * 10 + application))


UNIVERSO = len({id_receita(control, stress, metric, treatment, application)
                for control in (0, 2, 5, 4) for stress in (0, 1, 4)
                for metric in (0, 1, 2) for treatment in (0, 1, 2, 3, 5)
                for application in (0, 2, 7)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("historico", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("--fila", type=Path, help="Arquivo SQLite persistente das 500 mil ideias")
    args = parser.parse_args()
    db = sqlite3.connect(args.fila) if args.fila else None
    reports = {}
    if db is not None:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS ideias (id INTEGER PRIMARY KEY, resultado TEXT)")
            db.executemany("INSERT OR IGNORE INTO ideias(id) VALUES (?)",
                           ((idea,) for idea in range(1, 500_001)))
        reports = {str(idea): json.loads(result) for idea, result in
                   db.execute("SELECT id, resultado FROM ideias WHERE resultado IS NOT NULL")}
    ja_executadas = len(reports)
    rows = sorted(json.loads(args.historico.read_bytes()), key=lambda r: r["concurso"])
    ids = np.array([r["concurso"] for r in rows])
    eye = np.eye(60, dtype=bool)
    truth = eye[np.array([r["resultado"] for r in rows]) - 1].any(axis=1)
    engines = ["voto_ponderado", "nucleo", "ponte", "contraste", "consenso"]
    coverage = eye[np.array([[r["fusoes"][f"36_{e}"]["numeros"] for e in engines]
                             for r in rows]) - 1].any(axis=2)
    i = np.arange(len(rows))
    base = coverage[:, 0]
    prefix = np.vstack((np.zeros(60, dtype=int), truth.cumsum(axis=0)))
    freq = (prefix[i] - prefix[np.maximum(i - 60, 0)]) / 60
    tie = (np.arange(60) - ids[:, None]) % 60
    blocks = [ids // 200 == b for b in sorted(set(ids[240:] // 200))]
    valid = i >= 240
    apoio = coverage.sum(axis=1)
    variacao = (coverage[:, 0] != coverage[:, 1]).sum(axis=1)
    perfis = [(int(v > 2), int((a == 5).sum() >= 32))
              for v, a in zip(variacao[valid], apoio[valid])]
    rng = np.random.default_rng(3097)
    for stress in (0, 1, 4):
        fontes = coverage[:, :-1] if stress == 0 else coverage
        last = np.full(fontes.shape[1:], -1)
        ages = np.empty(fontes.shape, dtype=int)
        for t in i:
            past = t - (2 if stress == 1 else 1)
            if past >= 0:
                last = np.where(fontes[past], past, last)
            ages[t] = t - 1 - last
        raw = ages.mean(axis=1)
        transformed = {}
        for treatment in (0, 1, 2, 3, 5):
            score = np.zeros_like(raw)
            for t in i[240:]:
                past = raw[max(0, t - (120 if stress == 4 else 240)):t]
                if treatment == 0:
                    score[t] = (past <= raw[t]).mean(axis=0)
                elif treatment == 1:
                    peso = len(past) / (len(past) + 60)
                    score[t] = peso * raw[t] + (1 - peso) * past.mean()
                elif treatment == 2:
                    score[t] = past[-30:].mean(axis=0) - past.mean(axis=0)
                elif treatment == 3:
                    x = freq[t - len(past):t]
                    centered = x - x.mean(axis=0)
                    slope = (centered * (past - past.mean(axis=0))).sum(axis=0)
                    slope /= (centered ** 2).sum(axis=0) + 1e-6
                    score[t] = raw[t] - past.mean(axis=0) - slope * (freq[t] - x.mean(axis=0))
                else:
                    low, high = np.quantile(past, [.05, .95], axis=0)
                    score[t] = np.clip(raw[t], low, high)
            transformed[treatment] = score
        for treatment, application, control in product(transformed, (0, 2, 7), (0, 2, 5, 4)):
            size = {0: 6, 2: 20, 7: 40}[application]
            score = transformed[treatment]
            # O controle restrito sorteia apenas as vagas que a receita pode
            # alterar. Na extensão, são quatro dezenas fora do grupo base.
            random_score = (np.random.default_rng(3097 + application).random(score.shape)
                            if control == 4 else rng.random(score.shape))
            reference = {0: random_score, 2: freq, 4: random_score, 5: raw}[control]
            ids_receita = {metric: id_receita(control, stress, metric, treatment, application)
                           for metric in (0, 1, 2)}
            if all(idea in reports and "perfis" in reports[idea] for idea in ids_receita.values()):
                continue

            def group(values, extend):
                if extend:
                    values = values + base * (np.ptp(values) + 1)
                order = np.lexsort((tie, -values), axis=1)[:, :size]
                return eye[order].any(axis=1)

            chosen = group(score, application == 7)
            comparison = group(reference, application == 7 and control != 0)
            hits = (chosen & truth).sum(axis=1)
            ref_hits = (comparison & truth).sum(axis=1)
            close = hits == 6
            ref_close = ref_hits == 6
            inserted = int((chosen & ~comparison & truth)[valid].sum())
            expelled = int((comparison & ~chosen & truth)[valid].sum())
            novos = {}
            perfil = auditar_recorrencia(perfis, close[valid], ref_close[valid])
            for metric, result in {
                0: {"ganhos": int((valid & close & ~ref_close).sum()),
                    "perdas": int((valid & ~close & ref_close).sum())},
                1: {"vagas_alteradas": int((chosen & ~comparison)[valid].sum()),
                    "acertos_inseridos": inserted, "acertos_expulsos": expelled},
                2: [int((hits - ref_hits)[block & valid].sum()) for block in blocks],
            }.items():
                idea = ids_receita[metric]
                if idea not in reports:
                    novos[idea] = {"medicao": result, "fechamentos": int(close[valid].sum()),
                                   "fechamentos_controle": int(ref_close[valid].sum()),
                                   "perfis": perfil}
                elif "perfis" not in reports[idea]:
                    novos[idea] = {**reports[idea], "perfis": perfil,
                                   "perfis_recalculados": True}
            if db is not None:
                with db:
                    db.executemany("UPDATE ideias SET resultado = ? WHERE id = ? AND "
                                   "(resultado IS NULL OR json_type(resultado, '$.perfis') IS NULL)",
                                   ((json.dumps(result, ensure_ascii=False), int(idea))
                                    for idea, result in novos.items()))
            reports.update(novos)
    document = {
        "origem": str(args.historico), "concursos_avaliados": int(valid.sum()),
        "executadas": len(reports), "universo": UNIVERSO, "pendentes": 500_000 - len(reports), "sem_receita": 500_000 - UNIVERSO, "resultados": reports,
        "limites": "Bancada externa ao núcleo. Os grupos de origem são históricos. "
                   "As variantes que exigem proveniência, versões ou séries adicionais seguem pendentes.",
    }
    args.saida.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
    if db is not None:
        db.close()
    print(f"Universo do executor: {UNIVERSO} receitas; {500_000 - UNIVERSO} IDs da fila sem receita.")
    print(f"{len(reports) - ja_executadas} novas, {len(reports)} com resultado em "
          f"{valid.sum()} concursos, {document['pendentes']} sem receita habilitada.")


if __name__ == "__main__":
    main()
