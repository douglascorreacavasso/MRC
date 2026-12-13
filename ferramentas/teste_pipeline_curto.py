"""Teste curto do pipeline: calcula um catálogo pequeno, retoma e mede o ritmo."""
import json
import sqlite3
import sys
import tempfile
import time
from itertools import product
from pathlib import Path

FERRAMENTAS = Path(__file__).resolve().parent
sys.path.insert(0, str(FERRAMENTAS.parent))
sys.path.insert(0, str(FERRAMENTAS))

import mrc_duas_levas as m  # noqa: E402

raiz = Path(tempfile.mkdtemp(prefix="teste_levas_"))
m.TOTAL = 400
m.REPORT = raiz / "RELATORIO.md"
m.STATUS = raiz / "status.json"
m.LOG = raiz / "log.txt"
banco = raiz / "fila_teste.sqlite"

chaves = list(product(*m.AXES[:5]))[:40]
with sqlite3.connect(banco) as db:
    db.execute("CREATE TABLE catalogo (id INTEGER PRIMARY KEY, ausencia INTEGER, janela_curta INTEGER, "
               "janela_longa INTEGER, regularizacao INTEGER, peso INTEGER, grupo INTEGER, resultado TEXT)")
    db.execute("CREATE INDEX catalogo_pendentes ON catalogo(id) WHERE resultado IS NULL")
    db.executemany("INSERT INTO catalogo VALUES (?, ?, ?, ?, ?, ?, ?, NULL)",
                   ((500_001 + i * 10 + j, *chaves[i], tamanho)
                    for i in range(40) for j, tamanho in enumerate(m.AXES[-1])))

inicio = time.time()
with sqlite3.connect(banco) as db:
    feitas = m.rodar_segunda(db)
decorrido = time.time() - inicio
print(f"1a passada: {feitas} resultados em {decorrido:.1f} s ({feitas / decorrido:.1f}/s)")

with sqlite3.connect(banco) as db:
    pendentes = db.execute("SELECT count(*) FROM catalogo WHERE resultado IS NULL").fetchone()[0]
    exemplo = json.loads(db.execute("SELECT resultado FROM catalogo WHERE id = 500001").fetchone()[0])
print("pendentes:", pendentes, "| exemplo:", sorted(exemplo), "| perfis:", len(exemplo["perfis"]))

inicio = time.time()
with sqlite3.connect(banco) as db:
    feitas = m.rodar_segunda(db)
print(f"retomada: {feitas} resultados em {time.time() - inicio:.1f} s (nada recalculado)")
print("arquivos:", sorted(p.name for p in raiz.iterdir()))
print("ok")
