"""Fila do cruzamento total: um de cada vez, em segundo plano, com posição visível na tela.

Posição 1 = é o próximo (ou o que está rodando agora). A fila é salva em disco por projeto,
então sobrevive ao fechamento da janela; ao reabrir o MRC, a fila continua de onde parou.
"""
import hashlib
import json
import threading
import time
import traceback

try:
    from . import cruzamento_total
except ImportError:
    import cruzamento_total

_LOCK = threading.Lock()
_WORKER = {"thread": None}
_PROGRESS = {}


def _root(e):
    p = e.HOME.parent / "cruzamentos"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _folder(e, project):
    p = _root(e) / hashlib.sha256(project.encode()).hexdigest()[:24]
    p.mkdir(parents=True, exist_ok=True)
    return p


def _load(e, project):
    f = _folder(e, project) / "fila.json"
    if f.is_file():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    return {"projeto": project, "fila": [], "estado": {}}


def _save(e, project, data):
    f = _folder(e, project) / "fila.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(f)


def _projects(e):
    out = []
    for f in _root(e).glob("*/fila.json"):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8"))["projeto"])
        except (ValueError, OSError, KeyError):
            continue
    return out


def enqueue(e, project, job):
    s = e.status(job)
    if s.get("project") != project:
        raise ValueError("Cálculo não pertence ao projeto")
    if s.get("state") != "concluido":
        raise ValueError("Conclua o cálculo antes do cruzamento total")
    with _LOCK:
        data = _load(e, project)
        if job not in data["fila"]:
            data["fila"].append(job)
            data["estado"][job] = {"estado": "na fila", "pedido": time.time()}
        _save(e, project, data)
        pos = data["fila"].index(job) + 1
    _ensure_worker(e)
    return {"posicao": pos}


def cancel(e, project, job):
    with _LOCK:
        data = _load(e, project)
        if job in data["fila"] and data["estado"].get(job, {}).get("estado") != "executando":
            data["fila"].remove(job)
            data["estado"].pop(job, None)
            _save(e, project, data)
            return {"cancelado": True}
    return {"cancelado": False}


def status(e, project):
    with _LOCK:
        data = _load(e, project)
    fila = [{"id": j, "posicao": i + 1, **data["estado"].get(j, {}), "progresso": _PROGRESS.get(j, "")}
            for i, j in enumerate(data["fila"])]
    prontos = {}
    for j, st in data["estado"].items():
        if st.get("estado") in ("concluido", "erro") and j not in data["fila"]:
            prontos[j] = st
    return {"fila": fila, "prontos": prontos}


def report(e, project, job):
    f = _folder(e, project) / f"{job}.json"
    if not f.is_file():
        raise ValueError("Cruzamento ainda não concluído")
    return json.loads(f.read_text(encoding="utf-8"))


def _ensure_worker(e):
    with _LOCK:
        t = _WORKER["thread"]
        if t and t.is_alive():
            return
        t = threading.Thread(target=_loop, args=(e,), name="mrc-cruzamento-total", daemon=True)
        _WORKER["thread"] = t
        t.start()


def resume(e):
    """Chamado na abertura do servidor: retoma filas pendentes."""
    for p in _projects(e):
        if _load(e, p)["fila"]:
            _ensure_worker(e)
            return


def _next(e):
    with _LOCK:
        for p in _projects(e):
            data = _load(e, p)
            if data["fila"]:
                return p, data["fila"][0]
    return None, None


def _loop(e):
    while True:
        project, job = _next(e)
        if not job:
            return
        with _LOCK:
            data = _load(e, project)
            data["estado"][job] = {**data["estado"].get(job, {}), "estado": "executando", "inicio": time.time()}
            _save(e, project, data)

        def progress(msg, job=job):
            _PROGRESS[job] = msg
        try:
            rep = cruzamento_total.run(e, project, job, progress)
            out = _folder(e, project) / f"{job}.json"
            tmp = out.with_suffix(".tmp")
            tmp.write_text(json.dumps(rep, ensure_ascii=False, default=str), encoding="utf-8")
            tmp.replace(out)
            resumo = {"linhas": rep["linhas_lidas"],
                      "significativos": rep["efeitos_parametros"]["significativos_fdr_5pct"] + rep["efeitos_pares"]["significativos_fdr_5pct"]
                      + rep["eventos_por_concurso_x_bases"].get("significativos_fdr_5pct", 0),
                      "testes": rep["efeitos_parametros"]["testes"] + rep["efeitos_pares"]["testes"] + rep["eventos_por_concurso_x_bases"].get("testes", 0)}
            final = {"estado": "concluido", "fim": time.time(), "resumo": resumo}
            try:
                e.aprendizado.refresh_project(e, project)
            except Exception:
                pass
        except Exception as exc:
            final = {"estado": "erro", "fim": time.time(), "erro": str(exc)[:500], "detalhe": traceback.format_exc()[-1500:]}
        with _LOCK:
            data = _load(e, project)
            if job in data["fila"]:
                data["fila"].remove(job)
            data["estado"][job] = {**data["estado"].get(job, {}), **final}
            _save(e, project, data)
        _PROGRESS.pop(job, None)
