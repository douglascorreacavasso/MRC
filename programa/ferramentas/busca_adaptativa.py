"""Busca adaptativa (MRC 0.1.19): quando uma leva de cobertura termina, gera sozinha a próxima.

Lê o resumo por parâmetro da leva (quantas receitas de cada valor fecharam concursos-alvo), fica com os valores que
mais fecharam, acrescenta os vizinhos (±passo e além das bordas) e tira os fracos até caber no tamanho pedido.
Os alvos passam a ser só os concursos que continuam sem fechamento (base única: pos_fechado_qualquer = 0, 301–3096).
Grava o JSON em <MEGA_DATA>/proximas_levas/ e coloca na lista de cálculos do projeto mega (sem duplicar).
"""
import contextlib
import json
import math
import sqlite3
import time
from pathlib import Path

TAMANHO_ALVO = 60_000_000


def _resumo(e, job):
    path = e.job_path(job) / "job.sqlite"
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as db:
        return [dict(zip(("eixo", "valor", "grupo", "n", "fech", "fech_controle", "fech_alvo"), r))
                for r in db.execute("SELECT * FROM resumo_param")]


def _ordenar(valores_atuais, stats, eixo):
    taxa = {}
    for s in stats:
        if s["eixo"] == eixo:
            t = taxa.setdefault(s["valor"], [0, 0])
            t[0] += s["n"]
            t[1] += s["fech_alvo"]
    return sorted(valores_atuais, key=lambda v: -(taxa.get(str(v), [1, 0])[1] / max(1, taxa.get(str(v), [1, 0])[0])))


def _vizinhos(ordem, lo, hi, quantos=3):
    if all(isinstance(v, str) for v in ordem):
        return list(ordem)
    vs = sorted(set(ordem))
    passo = min((b - a for a, b in zip(vs, vs[1:])), default=1) or 1
    novos = []
    for v in ordem[:quantos]:
        for d in (-passo, passo, -max(1, passo // 2), max(1, passo // 2)):
            x = v + d
            if lo <= x <= hi and x not in ordem and x not in novos:
                novos.append(x)
    if vs[-1] + passo <= hi:
        novos.append(vs[-1] + passo)          # além da borda de cima
    if vs[0] - passo >= lo:
        novos.append(vs[0] - passo)
    return list(dict.fromkeys(ordem[:max(2, len(ordem) // 2)] + novos + ordem[max(2, len(ordem) // 2):]))


def proxima(e, job, tamanho=TAMANHO_ALVO, log=print):
    try:
        from . import cobertura_mega as cm, base_concursos as bc
    except ImportError:
        import cobertura_mega as cm
        import base_concursos as bc
    s = e.status(job)
    doc = json.loads(s["manifesto"])
    stats = _resumo(e, job)
    novo = {"versao": 2, "tipo": cm.TIPO}
    perfis = {}
    for eixo in cm.PERFIS:
        lo, hi = cm.LIMITES[eixo]
        perfis[eixo] = _vizinhos(_ordenar(doc["perfis"][eixo], stats, eixo), lo, hi)
    astral = None
    if doc.get("astral"):
        astral = {}
        for eixo in cm.ASTRAIS:
            ordem = _ordenar(doc["astral"][eixo], stats, eixo)
            astral[eixo] = ordem if eixo == "astro" else _vizinhos(ordem, *cm.LIMITES[eixo])
    grupos = doc["grupo"]
    fx = _ordenar(cm.faixas_de(doc), stats, "inicio_ranking")
    fx = [v for v in _vizinhos(fx, 0, 60 - max(grupos)) if 0 <= v <= 60 - max(grupos)]

    def total(p, a, f):
        P = math.prod(len(v) for v in p.values())
        A = math.prod(len(v) for v in a.values()) if a else 0
        return P * (1 + A) * len(f) * len(grupos)
    # corta os valores mais fracos (o fim de cada lista) até caber no tamanho
    while total(perfis, astral, fx) > tamanho:
        candidatos = [(len(v), ("p", k)) for k, v in perfis.items() if len(v) > 2]
        if astral:
            candidatos += [(len(v), ("a", k)) for k, v in astral.items() if len(v) > 1]
        if len(fx) > 2:
            candidatos.append((len(fx), ("f", None)))
        if not candidatos:
            break
        _, (tipo, k) = max(candidatos)
        if tipo == "p":
            perfis[k] = perfis[k][:-1]
        elif tipo == "a":
            astral[k] = astral[k][:-1]
        else:
            fx = fx[:-1]
    rows = bc.carregar(e)
    alvo = [int(r["concurso"]) for r in rows if 301 <= int(r["concurso"]) <= 3096 and r.get("pos_fechado_qualquer") != "1"]
    levas = [int(x.get("leva", 0)) for x in e.jobs("mega")]
    fim = max([int(json.loads(x["manifesto"])["inicio"]) + int(x["total"]) for x in e.jobs("mega") if x.get("kind") == "cobertura"]
              + [doc["inicio"] + doc["total"]])
    novo.update({"leva": max(levas + [doc.get("leva", 6)]) + 1, "inicio": fim + 1, "perfis": perfis})
    if astral:
        novo["astral"] = astral
    novo.update({"faixa_ranking": fx, "grupo": grupos, "alvo": alvo, "parar_quando_cobrir": True,
                 "max_receitas_por_concurso": 50, "metodo": "cobertura_seis_v1",
                 "origem": f"busca adaptativa a partir da leva {doc.get('leva')} ({job[:12]})",
                 "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S")})
    novo["total"] = total(perfis, astral, fx)
    cm.validar(novo)
    pasta = Path(e.MEGA_DATA) / "proximas_levas"
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f"MRC_LEVA_{novo['leva']}_COBERTURA_auto.json"
    (pasta / nome).write_text(json.dumps(novo, ensure_ascii=False, indent=1), encoding="utf-8")
    novo_job = e.submit("mega", novo)
    try:
        from . import calculos_servidor as srv
    except ImportError:
        srv = None
    with contextlib.suppress(Exception):
        if srv:
            srv.record_filename(novo_job, nome)
    log(f"busca adaptativa: {nome} com {novo['total']:,} receitas e {len(alvo)} alvos → lista de cálculos")
    return novo_job, nome
