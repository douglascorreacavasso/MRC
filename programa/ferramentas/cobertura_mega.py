"""Leva de COBERTURA (tipo "catalogo_cobertura"): procura fórmulas que fechem os 6 nos concursos que ainda não
foram fechados por nenhuma fórmula/grupo de até 20 dezenas.

Receita = perfil de ausência (mesma conta das levas 2/3: mrc_duas_levas.pontuar) + ajuste astral opcional (mesma
conta da leva 4: setor de 30° do astro no período + regime de atraso no microperíodo, peso intensidade/20)
+ faixa do ranking (de onde começa o grupo: 0 = as primeiras colocadas, como nas levas antigas; 20 = da 21ª em diante…)
+ grupo.
  total = nº de perfis × (1 + nº de combinações astrais) × nº de faixas × nº de grupos
  id    = inicio + ((índice_do_perfil × (1 + A) + índice_astral) × F + índice_da_faixa) × G + índice_do_grupo
          (índice_astral 0 = perfil puro)
Por que a faixa: numa amostra de 2.000 perfis, o grupo de 20 começando na 21ª colocada fechou 62 dos concursos que
nenhuma fórmula tinha fechado; começando na 1ª (como nas levas 2/3/4), 1.
Os eixos vêm do JSON (listas em ordem de prioridade); nada é fixo no código.

Para não gerar centenas de GB, o resultado por receita NÃO é guardado inteiro. Fica no banco do trabalho:
  cobertura(concurso, grupo, receitas, controle)  quantas receitas fecharam cada concurso (e o controle)
  fechos_alvo(id, grupo, concursos)              receitas que fecharam algum concurso-alvo (até N por concurso)
  resumo_param(eixo, valor, grupo, n, fech, fech_controle, fech_alvo)   padrão dos parâmetros que fecham
CONTROLE: a mesma ordenação conferida com o sorteio de 977 concursos adiante (deslocamento circular) — mede quanto
de cobertura aparece só pela quantidade/variedade de receitas.
Usa vários processos (até núcleos-1, máx. 12). Retoma do último perfil concluído.
"""
import base64
import contextlib
import json
import math
import os
import shutil
import sqlite3
import time
import zlib
from itertools import product

import numpy as np

TIPO = "catalogo_cobertura"
KIND = "cobertura"
PERFIS = ("ausencia", "janela_curta", "janela_longa", "regularizacao", "peso")
ASTRAIS = ("astro", "periodo", "microperiodo", "intensidade")
ASTROS = ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu")
LIMITES = {"ausencia": (1, 60), "janela_curta": (2, 600), "janela_longa": (10, 3000), "regularizacao": (1, 500),
           "peso": (1, 60), "periodo": (4, 3000), "microperiodo": (2, 600), "intensidade": (1, 200),
           "grupo": (6, 44)}
WARMUP = 300
DESLOCAMENTO_CONTROLE = 977
MAX_TOTAL = 2_000_000_000


# ------------------------------------------------------------------ manifesto
def _lista(doc, chave, sub):
    v = (doc.get(sub) or {}).get(chave) if sub else doc.get(chave)
    if not isinstance(v, list) or not v or len(v) != len(set(map(str, v))):
        raise ValueError(f"eixo {chave}: lista não vazia e sem repetição")
    if chave == "astro":
        if any(a not in ASTROS for a in v):
            raise ValueError("astro desconhecido")
        return v
    lo, hi = LIMITES[chave]
    if any(type(x) is not int or not lo <= x <= hi for x in v):
        raise ValueError(f"eixo {chave}: inteiros entre {lo} e {hi}")
    return v


def validar(doc):
    if not isinstance(doc, dict) or doc.get("tipo") != TIPO or doc.get("versao") != 2:
        raise ValueError("manifesto de cobertura inválido")
    perfis = {k: _lista(doc, k, "perfis") for k in PERFIS}
    astral = {k: _lista(doc, k, "astral") for k in ASTRAIS} if doc.get("astral") else None
    grupos = _lista(doc, "grupo", None)
    faixas = doc.get("faixa_ranking", [0])
    if (not isinstance(faixas, list) or not faixas or len(set(faixas)) != len(faixas)
            or any(type(x) is not int or x < 0 for x in faixas) or max(faixas) + max(grupos) > 60):
        raise ValueError("faixa_ranking: inteiros ≥ 0, sem repetição, com faixa + grupo ≤ 60")
    P = math.prod(len(v) for v in perfis.values())
    A = math.prod(len(v) for v in astral.values()) if astral else 0
    total = P * (1 + A) * len(faixas) * len(grupos)
    if doc.get("total") != total:
        raise ValueError(f"total declarado {doc.get('total')} difere do produto dos eixos ({total})")
    if total > MAX_TOTAL:
        raise ValueError("catálogo acima de 2 bilhões de receitas")
    if type(doc.get("inicio")) is not int or doc["inicio"] < 1:
        raise ValueError("inicio inválido")
    alvo = doc.get("alvo", [])
    if not isinstance(alvo, list) or any(type(x) is not int for x in alvo):
        raise ValueError("alvo: lista de concursos")
    return perfis, astral, grupos, P, A


def faixas_de(doc):
    return doc.get("faixa_ranking", [0])


def receita(doc, rid):
    perfis, astral, grupos, P, A = validar(doc)
    k = rid - doc["inicio"]
    if not 0 <= k < doc["total"]:
        raise ValueError("id fora do catálogo")
    faixas = faixas_de(doc)
    k, gi = divmod(k, len(grupos))
    k, fi = divmod(k, len(faixas))
    pi, ai = divmod(k, 1 + A)
    out = dict(zip(PERFIS, _decodifica(pi, [perfis[c] for c in PERFIS])))
    if ai:
        out.update(zip(ASTRAIS, _decodifica(ai - 1, [astral[c] for c in ASTRAIS])))
    else:
        out["astro"] = None
    out["inicio_ranking"] = faixas[fi]
    out["grupo"] = grupos[gi]
    out["operacao"] = "cobertura_seis_v1"
    return out


def _decodifica(i, eixos):
    vals = []
    for vs in reversed(eixos):
        i, j = divmod(i, len(vs))
        vals.append(vs[j])
    return list(reversed(vals))


def submit(e, project, doc):
    validar(doc)
    if project != "mega":
        raise ValueError("a leva de cobertura usa a base Mega; selecione o projeto mega")
    try:
        from . import catalogos_mrc as c
    except ImportError:
        import catalogos_mrc as c
    return c.init_job(e, project, doc, doc["total"], KIND, {"leva": doc.get("leva", 6), "manifesto": json.dumps(doc)})


# ------------------------------------------------------------------ cálculo (processos)
_G = {}


def _inicializar(root, mega_data, perfis, astral):
    os.environ["MRC_PROGRAM_ROOT"] = root
    os.environ["MRC_MEGA_DATA"] = mega_data
    try:
        from . import mrc_duas_levas as legacy, periodos_mega as per
    except ImportError:
        import mrc_duas_levas as legacy
        import periodos_mega as per

    class E:
        ROOT = __import__("pathlib").Path(root)
        MEGA_DATA = __import__("pathlib").Path(mega_data)
    ids, draws, ages, atrasadas, regimes, sectors, events, meta = per.read_source(E, legacy)
    _G.update(legacy=legacy, draws=draws, ages=ages, atrasadas=atrasadas, ids=ids,
              teste=draws[WARMUP:], controle=np.roll(draws[WARMUP:], DESLOCAMENTO_CONTROLE, axis=0),
              bases={}, cache={}, perfis=perfis, astral=astral)
    if astral:
        _G["micros"] = per.adjustment(draws, regimes, astral["microperiodo"])
        _G["macros"] = {a: per.adjustment(draws, sectors[:, ASTROS.index(a)], astral["periodo"])
                        for a in astral["astro"]}


def _perfil(args):
    pi, grupos, faixas, alvo_mask = args
    g = _G
    vals = _decodifica(pi, [g["perfis"][c] for c in PERFIS])
    a, c, ll, reg, p = vals
    score, _ = g["legacy"].pontuar(g["draws"], g["ages"], g["atrasadas"], a, c, ll, reg, p, p > 10, g["bases"], g["cache"])
    score = score[WARMUP:]
    n = len(g["teste"])
    cont = np.zeros((len(grupos), n), np.int32)
    ctrl = np.zeros((len(grupos), n), np.int32)
    alvo_hits = []          # (ai, fi, gi, [posições alvo fechadas])
    stats = {}              # (eixo, valor, gi) -> [n, fech, fech_ctrl, fech_alvo]
    zero = np.zeros((n, 1), np.int16)

    def avaliar(s, ai, combo):
        ordem = np.argsort(-s, axis=1, kind="stable")
        h = np.hstack((zero, np.cumsum(np.take_along_axis(g["teste"], ordem, axis=1), axis=1, dtype=np.int16)))
        hc = np.hstack((zero, np.cumsum(np.take_along_axis(g["controle"], ordem, axis=1), axis=1, dtype=np.int16)))
        for fi, off in enumerate(faixas):
            for gi, gr in enumerate(grupos):
                f = (h[:, off + gr] - h[:, off]) == 6
                fc = (hc[:, off + gr] - hc[:, off]) == 6
                cont[gi] += f
                ctrl[gi] += fc
                fa = f & alvo_mask
                na = int(fa.sum())
                if na:
                    alvo_hits.append((ai, fi, gi, np.flatnonzero(fa).tolist()))
                for eixo, valor in combo + [("inicio_ranking", off)]:
                    st = stats.setdefault((eixo, valor, gi), [0, 0, 0, 0])
                    st[0] += 1
                    st[1] += int(f.sum())
                    st[2] += int(fc.sum())
                    st[3] += na
    base_combo = list(zip(PERFIS, vals))
    avaliar(score, 0, base_combo + [("astro", "nenhum")])
    if g["astral"]:
        ax = g["astral"]
        for ai, (astro, per_, mic, w) in enumerate(product(ax["astro"], ax["periodo"], ax["microperiodo"], ax["intensidade"]), 1):
            delta = (g["macros"][astro][per_][WARMUP:] + g["micros"][mic][WARMUP:]) * .5
            avaliar(score + (w / 20) * delta, ai, base_combo + [("astro", astro), ("periodo", per_),
                                                               ("microperiodo", mic), ("intensidade", w)])
    return pi, cont, ctrl, alvo_hits, stats


def _encode(mask):
    return base64.b64encode(zlib.compress(np.packbits(mask, bitorder="little").tobytes(), 1)).decode("ascii")


GB_POR_PROCESSO = 1.5      # 0.1.20: estimativa conservadora por processo da cobertura
RESERVA_GB = 3.0           # deixa memória para o Windows, o ciclo automático e os outros programas
RAM_MINIMA_GB = 1.0        # abaixo disto a leva pausa com checkpoint em vez de estourar (MemoryError)


def ram_livre_gb():
    """Memória física livre (GB) ou None se não der para medir."""
    try:
        if os.name == "nt":
            import ctypes

            class _MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = _MS()
            m.dwLength = ctypes.sizeof(_MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return m.ullAvailPhys / 1024 ** 3
            return None
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1024 ** 3
    except (AttributeError, OSError, ValueError):
        return None


def processos_seguros(pedido=99):
    """0.1.20: no máximo 12, deixa 2 núcleos livres e não passa da RAM livre (evita o MemoryError de 18/12)."""
    n = max(1, min(12, (os.cpu_count() or 2) - 2, pedido))
    livre = ram_livre_gb()
    if livre is not None:
        n = max(1, min(n, int((livre - RESERVA_GB) // GB_POR_PROCESSO)))
    return n


def process(e, job):
    import multiprocessing as mp
    folder = e.job_path(job)
    with e.worker_lock(folder) as own:
        if not own:
            return
        with contextlib.closing(e.connect(folder / "job.sqlite")) as db:
            m = e.meta(db)
            if m["state"] == "concluido":
                return
            try:
                doc = json.loads(m["manifesto"])
                perfis, astral, grupos, P, A = validar(doc)
                faixas = faixas_de(doc)
                por_perfil = (1 + A) * len(faixas) * len(grupos)
                with db:
                    db.execute("CREATE TABLE IF NOT EXISTS cobertura(concurso INTEGER, grupo INTEGER, receitas INTEGER, controle INTEGER, PRIMARY KEY(concurso,grupo))")
                    db.execute("CREATE TABLE IF NOT EXISTS fechos_alvo(id INTEGER PRIMARY KEY, grupo INTEGER, concursos TEXT)")
                    db.execute("CREATE TABLE IF NOT EXISTS resumo_param(eixo TEXT, valor TEXT, grupo INTEGER, n INTEGER, fech INTEGER, fech_controle INTEGER, fech_alvo INTEGER, PRIMARY KEY(eixo,valor,grupo))")
                    e.put(db, state="executando", fase="preparando", backend="CPU (processos)", pid=os.getpid(),
                          updated=time.time(), error="")
                done = int(e.meta(db)["finished"])
                if done % por_perfil:
                    raise ValueError("checkpoint incompatível")
                inicio_pi = done // por_perfil
                root, md = str(e.ROOT), str(e.MEGA_DATA)
                _inicializar(root, md, perfis, astral)          # no processo principal: confere a base
                ids = _G["ids"][WARMUP:]
                alvo = set(doc.get("alvo") or [])
                alvo_mask = np.array([k in alvo for k in ids])
                pos_id = np.asarray(ids)
                max_por = int(doc.get("max_receitas_por_concurso", 50))
                contagem_alvo = {}
                cobertos = 0
                for (cs,) in db.execute("SELECT concursos FROM fechos_alvo"):
                    for k in json.loads(cs):
                        contagem_alvo[k] = contagem_alvo.get(k, 0) + 1
                nproc = processos_seguros(int(doc.get("processos", 99)))
                nproc = max(1, min(nproc, P - inicio_pi))   # 0.1.21: nao abre processo sobrando quando resta pouco
                with db:
                    e.put(db, fase=f"calculando com {nproc} processo(s)", processos=nproc)
                ctx = mp.get_context("spawn")
                tarefas = ((pi, grupos, faixas, alvo_mask) for pi in range(inicio_pi, P))
                with ctx.Pool(nproc, initializer=_inicializar, initargs=(root, md, perfis, astral)) as pool:
                    for pi, cont, ctrl, hits, stats in pool.imap(_perfil, tarefas, chunksize=1):
                        if shutil.disk_usage(folder).free < max(e.RESERVE_BYTES, 512 * 1024 ** 2):
                            raise ValueError("Espaço insuficiente; checkpoint preservado")
                        with db:
                            linhas = []
                            for gi, gr in enumerate(grupos):
                                nz = np.flatnonzero(cont[gi] | ctrl[gi])
                                linhas.extend((int(pos_id[j]), gr, int(cont[gi][j]), int(ctrl[gi][j])) for j in nz)
                            db.executemany("INSERT INTO cobertura VALUES (?,?,?,?) ON CONFLICT(concurso,grupo) DO UPDATE SET receitas=receitas+excluded.receitas, controle=controle+excluded.controle", linhas)
                            novos = []
                            for ai, fi, gi, posicoes in hits:
                                ks = [int(pos_id[j]) for j in posicoes]
                                if all(contagem_alvo.get(k, 0) >= max_por for k in ks):
                                    continue
                                for k in ks:
                                    contagem_alvo[k] = contagem_alvo.get(k, 0) + 1
                                rid = doc["inicio"] + ((pi * (1 + A) + ai) * len(faixas) + fi) * len(grupos) + gi
                                novos.append((rid, grupos[gi], json.dumps(ks)))
                            db.executemany("INSERT OR IGNORE INTO fechos_alvo VALUES (?,?,?)", novos)
                            db.executemany("INSERT INTO resumo_param VALUES (?,?,?,?,?,?,?) ON CONFLICT(eixo,valor,grupo) DO UPDATE SET n=n+excluded.n, fech=fech+excluded.fech, fech_controle=fech_controle+excluded.fech_controle, fech_alvo=fech_alvo+excluded.fech_alvo",
                                           [(ex, str(v), grupos[gi], *st) for (ex, v, gi), st in stats.items()])
                            cobertos = sum(1 for k in alvo if contagem_alvo.get(k))
                            e.put(db, finished=(pi + 1) * por_perfil, updated=time.time(),
                                  fase=f"perfil {pi + 1}/{P} · alvos cobertos {cobertos}/{len(alvo)}")
                        livre = ram_livre_gb()          # 0.1.20: salvaguarda de memória (checkpoint já gravado)
                        if livre is not None and livre < RAM_MINIMA_GB:
                            pool.terminate()
                            with db:
                                e.put(db, state="pausado", updated=time.time(),
                                      fase=f"pausado: memória livre baixa ({livre:.1f} GB); retoma sozinho com menos processos")
                            return
                        if e.meta(db).get("pause") == "1":
                            pool.terminate()
                            with db:
                                e.put(db, state="pausado", fase="pausado", updated=time.time())
                            return
                        if doc.get("parar_quando_cobrir") and alvo and cobertos == len(alvo):
                            pool.terminate()
                            with db:
                                e.put(db, state="concluido", fase="todos os alvos cobertos", updated=time.time())
                            return
                with db:
                    e.put(db, state="concluido", fase="concluído", updated=time.time())
            except Exception as exc:
                with db:
                    e.put(db, state="erro", error=str(exc)[:500], updated=time.time())
                raise


# ------------------------------------------------------------------ leitura
def _doc(e, job):
    return json.loads(e.status(job)["manifesto"])


def results(e, job):
    """Receitas que fecharam algum concurso-alvo, com os concursos (o resto fica só agregado)."""
    doc = _doc(e, job)
    path = e.job_path(job) / "job.sqlite"
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='fechos_alvo'").fetchone():
            return
        for rid, gr, cs in db.execute("SELECT id, grupo, concursos FROM fechos_alvo ORDER BY id"):
            ks = json.loads(cs)
            yield {"id": rid, "calculo": receita(doc, rid),
                   "resultado": {"grupo": gr, "fechamentos": len(ks), "fechamentos_alvo": len(ks), "casos_seis": ks,
                                 "status_cientifico": "retrospectivo; leva de cobertura"}}


def summary(e, job):
    doc = _doc(e, job)
    s = e.status(job)
    path = e.job_path(job) / "job.sqlite"
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='cobertura'").fetchone():
            return {"concluidas": s["finished"], "total": s["total"], "estado": s["state"]}
        alvo = set(doc.get("alvo") or [])
        por_grupo = {}
        for gr, cob, cobc, rec, recc in db.execute(
                "SELECT grupo, SUM(receitas>0), SUM(controle>0), SUM(receitas), SUM(controle) FROM cobertura GROUP BY grupo"):
            por_grupo[gr] = {"concursos_fechados": cob, "controle_concursos": cobc, "fechamentos": rec, "fechamentos_controle": recc}
        cobertos = {k for (k,) in db.execute("SELECT DISTINCT concurso FROM cobertura WHERE receitas>0")}
        param = [dict(zip(("eixo", "valor", "grupo", "n", "fech", "fech_controle", "fech_alvo"), r))
                 for r in db.execute("SELECT * FROM resumo_param ORDER BY eixo, grupo, valor")]
    return {"concluidas": s["finished"], "total": s["total"], "estado": s["state"], "fase": s.get("fase"),
            "alvos": len(alvo), "alvos_cobertos": len(alvo & cobertos), "alvos_faltando": sorted(alvo - cobertos),
            "por_grupo": por_grupo, "parametros": param,
            "controle": f"mesma ordenação contra o sorteio {DESLOCAMENTO_CONTROLE} concursos adiante (circular)"}
