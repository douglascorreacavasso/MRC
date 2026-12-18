"""Quais concursos cada cálculo concluído já fechou (grupos de até 20). Guarda em cache por trabalho.

Fontes:
  * legado/cobertura_levas.json — levas 2, 3 e 4 já calculadas (recalculadas dos arquivos de resultado baixados);
  * trabalhos de COBERTURA (tabela cobertura do próprio trabalho);
  * trabalhos de períodos astrais que não sejam a leva 4 já registrada (lê os bits de fechamento);
  * trabalhos de perfis (levas 2/3) só se não estiverem no arquivo acima (recalcula as fórmulas que fecharam).
Cache: <MEGA_DATA>/automatico/cobertura_jobs/<id>.json, refeito só quando o trabalho avança.
"""
import contextlib
import json
import sqlite3
from pathlib import Path

GRUPOS = (12, 16, 20)


def _cache_dir(e):
    p = Path(e.MEGA_DATA) / "automatico/cobertura_jobs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def semente(e):
    p = Path(e.MEGA_DATA) / "entradas/real/legado/cobertura_levas.json"
    if not p.is_file():
        return {}
    return {k: set(v) for k, v in json.loads(p.read_text(encoding="utf-8"))["fontes"].items()}


def _do_trabalho(e, s):
    kind, job = s.get("kind"), s["id"]
    out = {}
    path = e.job_path(job) / "job.sqlite"
    if kind == "cobertura":
        with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='cobertura'").fetchone():
                for k, g in db.execute("SELECT concurso, grupo FROM cobertura WHERE receitas>0 AND grupo<=20"):
                    out.setdefault(f"cobertura_{job[:8]}_g{g}", []).append(k)
        return out
    if kind == "periodos_astrais":
        try:
            from . import periodos_mega as per, seis_periodos as sp
        except ImportError:
            import periodos_mega as per
            import seis_periodos as sp
        import numpy as np
        for row in per.results(e, job):
            c, r = row["calculo"], row["resultado"]
            if c["grupo"] in GRUPOS and r.get("fechamentos"):
                m = sp._bits(r["fechamentos_bits"], r["n"])
                ks = (int(r["inicio_concurso"]) + np.flatnonzero(m)).tolist()
                out.setdefault(f"periodos_{job[:8]}_g{c['grupo']}", []).extend(ks)
        return {k: sorted(set(v)) for k, v in out.items()}
    if kind == "perfis":
        try:
            from . import catalogos_mrc as cat, seis_periodos as sp
        except ImportError:
            import catalogos_mrc as cat
            import seis_periodos as sp
        lea = int(s["leva"])
        rows = (r for r in cat.results(e, lea) if r["calculo"]["grupo"] in GRUPOS and r["resultado"].get("fechamentos"))
        sel = sp.selecionar(rows, grupos=GRUPOS, minimo={12: 1, 16: 1, 20: 1}, limite=10 ** 9)
        ids, draws, ages, atrasadas, _ = sp.contexto(e)
        sp.concursos_fechados(sel, ids, draws, ages, atrasadas)
        for x in sel:
            if x.get("concursos"):
                out.setdefault(f"leva{lea}_perfis_g{x['grupo']}", []).extend(x["concursos"])
        return {k: sorted(set(v)) for k, v in out.items()}
    return out


def atualizar(e, log=print):
    sem = semente(e)
    tem_leva = {k.split("_")[0] for k in sem}            # leva2, leva3, leva4
    pasta = _cache_dir(e)
    fontes = dict(sem)
    for s in e.jobs("mega"):
        kind = s.get("kind")
        if kind not in ("cobertura", "periodos_astrais", "perfis") or not s.get("finished"):
            continue
        if kind == "perfis" and f"leva{s.get('leva')}" in tem_leva:
            continue
        if kind == "periodos_astrais" and "leva4" in tem_leva and int(s["total"]) == 10_000_000:
            continue
        arq = pasta / f"{s['id']}.json"
        marca = f"{s['finished']}|{s['state']}"
        dados = None
        if arq.is_file():
            d = json.loads(arq.read_text(encoding="utf-8"))
            if d.get("marca") == marca:
                dados = d["fontes"]
        if dados is None:
            if kind != "cobertura" and s["state"] != "concluido":
                continue                                  # bits/perfis só quando terminar
            log(f"cobertura: lendo {kind} {s['id'][:12]}")
            dados = _do_trabalho(e, s)
            arq.write_text(json.dumps({"marca": marca, "fontes": dados}), encoding="utf-8")
        for k, v in dados.items():
            fontes[k] = set(fontes.get(k, set())) | set(v)
    return fontes
