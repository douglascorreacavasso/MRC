"""Processa as levas locais na ordem e persiste os pontos de retomada."""
import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
import msvcrt
from itertools import product
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from MCR_V4.perfis_recorrentes import auditar_recorrencia
DATA = ROOT / "MEGA_REAL"
FIRST = DATA / "fila_ideias.sqlite"
SECOND = DATA / "fila_ideias_leva2.sqlite"
THIRD = DATA / "fila_ideias_leva3.sqlite"
HIST = ROOT / "SIGNO_SORTE_HOLDOUT10_06DEZ/FUSAO_HISTORICA_20_36/CONCURSO_A_CONCURSO.json"
DRAWS = DATA / "entradas/real/sorteios.csv"
REPORT = DATA / "RELATORIO_DUAS_LEVAS.md"
AXES = (range(2, 12), range(24, 64, 4), range(120, 320, 20),
        range(5, 55, 5), range(1, 11), (6, 12, 16, 20, 24, 28, 32, 36, 40, 44))
TOTAL = 1_000_000


def write_report(first, second, state, final_details=""):
    temporary = REPORT.with_suffix(".tmp")
    temporary.write_text(
        f"# MRC — Relatório das duas levas\n\n"
        f"- Primeira leva: {first:,} de 500.000 com resultado.\n"
        f"- Segunda leva: {second:,} de 1.000.000 com resultado.\n"
        f"- Estado: {state}\n"
        "- Catálogo da segunda leva: incidência após sequências de ausência por dezena, "
        "contrastada com frequência de longo prazo, com IDs fixos por produto cartesiano.\n"
        f"{final_details}",
        encoding="utf-8",
    )
    temporary.replace(REPORT)


def create_catalog(db, third=False):
    axes = (*AXES[:4], range(11, 61), AXES[-1]) if third else AXES
    total = 5 * TOTAL if third else TOTAL
    first_id = 1_500_001 if third else 500_001
    db.execute("CREATE TABLE IF NOT EXISTS catalogo (id INTEGER PRIMARY KEY, "
               "ausencia INTEGER, janela_curta INTEGER, janela_longa INTEGER, "
               "regularizacao INTEGER, peso INTEGER, grupo INTEGER, resultado TEXT)")
    if db.execute("SELECT count(*) FROM catalogo").fetchone()[0] != total:
        db.executemany("INSERT OR IGNORE INTO catalogo VALUES (?, ?, ?, ?, ?, ?, ?, NULL)",
                       ((i, *params) for i, params in enumerate(product(*axes), first_id)))
    db.commit()
    db.execute("CREATE INDEX IF NOT EXISTS catalogo_pendentes ON catalogo(id) WHERE resultado IS NULL")
    db.commit()


def cumulative(matrix, window):
    prefix = np.vstack((np.zeros(matrix.shape[1], dtype=np.int32),
                        matrix.cumsum(axis=0, dtype=np.int32)))
    i = np.arange(len(matrix))
    return prefix[i] - prefix[np.maximum(i - window, 0)]


def run_second(db, third=False):
    content = DRAWS.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    db.execute("CREATE TABLE IF NOT EXISTS fonte (sha256 TEXT PRIMARY KEY)")
    origin = db.execute("SELECT sha256 FROM fonte").fetchone()
    if origin and origin[0] != digest:
        raise RuntimeError("A base mudou durante a segunda leva. A retomada exige a base original.")
    db.execute("INSERT OR IGNORE INTO fonte VALUES (?)", (digest,))
    db.commit()
    rows = list(csv.DictReader(content.decode("utf-8-sig").splitlines(), delimiter=";"))
    numbers = np.array([[int(row[f"d{i}"]) - 1 for i in range(1, 7)] for row in rows])
    draws = np.eye(60, dtype=bool)[numbers].any(axis=1)
    ages = np.zeros_like(draws, dtype=np.int32)
    for i in range(1, len(draws)):
        ages[i] = np.where(draws[i - 1], 0, ages[i - 1] + 1)
    sizes = AXES[-1]
    # Estados reconhecíveis antes do concurso, a partir do histórico numérico.
    atrasadas = (ages >= 10).sum(axis=1)
    perfis = [(int(n >= 17), int(n >= 23)) for n in atrasadas[300:]]
    completed = db.execute("SELECT count(resultado) FROM catalogo").fetchone()[0]
    while True:
        batch = db.execute("SELECT id, ausencia, janela_curta, janela_longa, regularizacao, peso, grupo "
                           "FROM catalogo WHERE resultado IS NULL ORDER BY id LIMIT 200").fetchall()
        if not batch:
            break
        output = []
        cache = {}
        for idea, absence, short, long, shrink, weight, size in batch:
            key = (absence, short, long, shrink, weight)
            if key not in cache:
                condition = ages >= absence
                count = cumulative(condition, short)
                hit = cumulative(condition & draws, short)
                baseline = cumulative(draws, long) / long
                conditional = (hit + shrink * baseline) / (count + shrink)
                blend = weight / 11
                if third:
                    family, strength = divmod(weight - 11, 10)
                    memberships = np.clip((atrasadas - 14) / 12, 0, 1)
                    # Perfis mistos recebem pesos intermediários.
                    factors = (memberships, 1 - memberships, 4 * memberships * (1 - memberships),
                               memberships ** 2, (1 - memberships) ** 2)
                    blend = ((strength + 1) / 11 * factors[family])[:, None]
                score = baseline + blend * condition * (conditional - baseline)
                order = np.argsort(-score[300:], axis=1, kind="stable")[:, :max(sizes)]
                index_base = np.argsort(-baseline[300:], axis=1, kind="stable")[:, :max(sizes)]
                cache[key] = (
                    np.take_along_axis(draws[300:], order, axis=1).cumsum(axis=1),
                    np.take_along_axis(draws[300:], index_base, axis=1).cumsum(axis=1),
                )
            hits, controls = (array[:, size - 1] for array in cache[key])
            result = {"n": len(hits), "acertos": int(hits.sum()),
                      "fechamentos": int((hits == 6).sum()),
                      "perfis": auditar_recorrencia(perfis, hits == 6, controls == 6)}
            output.append((json.dumps(result), idea))
        with db:
            db.executemany("UPDATE catalogo SET resultado = ? WHERE id = ? AND resultado IS NULL", output)
        completed += len(output)
        if third:
            write_report(500_000, TOTAL, f"Terceira leva em execução: {completed:,} de 5.000.000.")
        else:
            write_report(500_000, completed, "Segunda leva em execução.")
    details = "\n## Melhor resultado por tamanho de grupo\n\n"
    for size in sizes:
        best = db.execute(
            "SELECT id, resultado FROM catalogo WHERE grupo = ? "
            "ORDER BY json_extract(resultado, '$.fechamentos') DESC, id LIMIT 1", (size,)
        ).fetchone()
        details += (f"- Grupo {size}: ideia {best[0]}, "
                    f"{json.loads(best[1])['fechamentos']} fechamentos retrospectivos.\n")
    state = "Três levas concluídas." if third else "Duas levas concluídas. Preparando terceira leva."
    write_report(500_000, TOTAL, state, details)


def run_first():
    subprocess.run([sys.executable, str(Path(__file__).with_name("executar_ideias_mrc.py")),
                    str(HIST), str(DATA / "EXECUCAO_IDEIAS_LOCAL.json"), "--fila", str(FIRST)],
                   check=True, cwd=ROOT)


def process():
    run_first()
    executor = Path(__file__).with_name("executar_ideias_mrc.py")
    version = executor.stat().st_mtime_ns
    with sqlite3.connect(FIRST) as first, sqlite3.connect(SECOND) as second:
        create_catalog(second)
        while True:
            done = first.execute("SELECT count(resultado) FROM ideias").fetchone()[0]
            done_second = second.execute("SELECT count(resultado) FROM catalogo").fetchone()[0]
            if done == 500_000:
                run_second(second)
                with sqlite3.connect(THIRD) as third:
                    create_catalog(third, third=True)
                    run_second(third, third=True)
                return
            write_report(done, done_second,
                         f"Aguardando implementação ou dados para {500_000-done:,} receitas da primeira leva. "
                         "A segunda começa após a conclusão da primeira.")
            if "--verificar" in sys.argv:
                return
            time.sleep(300)
            current = executor.stat().st_mtime_ns
            if version != current:
                run_first()
                version = current


def main():
    with (DATA / "duas_levas.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            print("O trabalhador da fila já está em execução.")
            return
        process()


if __name__ == "__main__":
    main()
