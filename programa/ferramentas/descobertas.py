"""Base de descobertas com ciclo de vida (MRC 0.1.19).

Cada achado dos cruzamentos automáticos vira um registro com: tipo, descrição, regra (antecedente → alvo), métricas na
DESCOBERTA (primeiros 70% dos concursos avaliáveis), na RESERVA (30% finais, nunca usados para escolher) e no FUTURO
(concursos que saíram DEPOIS do registro). Estados:
  candidata            passou a correção por múltiplos testes (FDR 5%) na descoberta
  confirmada_reserva   repetiu na reserva (mesmo sentido, p < 0,05)
  confirmada_futuro    repetiu nos concursos posteriores ao registro (≥ 20 casos, p < 0,05)
  caiu                 reserva ou futuro no sentido contrário / sem efeito com amostra suficiente
A cada concurso novo, reavaliar() recalcula a parte FUTURO de todas. O histórico de avaliações fica guardado.
Arquivo: <MEGA_DATA>/automatico/descobertas.sqlite
"""
import contextlib
import hashlib
import json
import sqlite3
import time
from pathlib import Path


def _db(e):
    p = Path(e.MEGA_DATA) / "automatico"
    p.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(p / "descobertas.sqlite", timeout=60)
    db.execute("""CREATE TABLE IF NOT EXISTS descobertas(chave TEXT PRIMARY KEY, tipo TEXT, descricao TEXT, regra TEXT,
                  descoberta TEXT, reserva TEXT, futuro TEXT, estado TEXT, criado_em TEXT, criado_no_concurso INTEGER,
                  atualizado_em TEXT, historico TEXT)""")
    return db


def chave(tipo, regra):
    return hashlib.sha256(json.dumps([tipo, regra], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:24]


def registrar(e, achados, ultimo_concurso):
    """achados: dicts com tipo, descricao, regra, descoberta, reserva, estado. Não sobrescreve o FUTURO já medido."""
    agora = time.strftime("%Y-%m-%d %H:%M:%S")
    novos = 0
    with contextlib.closing(_db(e)) as db, db:
        for a in achados:
            k = chave(a["tipo"], a["regra"])
            row = db.execute("SELECT estado, historico FROM descobertas WHERE chave=?", (k,)).fetchone()
            if row is None:
                db.execute("INSERT INTO descobertas VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (k, a["tipo"], a["descricao"], json.dumps(a["regra"], ensure_ascii=False),
                            json.dumps(a.get("descoberta"), ensure_ascii=False), json.dumps(a.get("reserva"), ensure_ascii=False),
                            None, a["estado"], agora, ultimo_concurso, agora,
                            json.dumps([{"em": agora, "estado": a["estado"]}])))
                novos += 1
            else:
                hist = json.loads(row[1] or "[]")
                if row[0] != "confirmada_futuro" and row[0] != a["estado"]:
                    hist.append({"em": agora, "estado": a["estado"]})
                    db.execute("UPDATE descobertas SET estado=?, descoberta=?, reserva=?, atualizado_em=?, historico=? WHERE chave=?",
                               (a["estado"], json.dumps(a.get("descoberta")), json.dumps(a.get("reserva")), agora,
                                json.dumps(hist), k))
    return novos


def reavaliar(e, avaliar_regra):
    """avaliar_regra(regra, depois_de) -> dict {n, acertos, taxa_base, p, sentido_ok} ou None."""
    agora = time.strftime("%Y-%m-%d %H:%M:%S")
    mudou = 0
    with contextlib.closing(_db(e)) as db, db:
        for k, regra, criado, estado, hist in db.execute(
                "SELECT chave, regra, criado_no_concurso, estado, historico FROM descobertas").fetchall():
            r = avaliar_regra(json.loads(regra), criado)
            if r is None:
                continue
            novo = estado
            if r["n"] >= 20:
                if r["p"] < 0.05 and r["sentido_ok"]:
                    novo = "confirmada_futuro"
                elif not r["sentido_ok"] or r["p"] > 0.5:
                    novo = "caiu"
            h = json.loads(hist or "[]")
            if novo != estado:
                h.append({"em": agora, "estado": novo, "futuro": r})
                mudou += 1
            db.execute("UPDATE descobertas SET futuro=?, estado=?, atualizado_em=?, historico=? WHERE chave=?",
                       (json.dumps(r), novo, agora, json.dumps(h[-50:]), k))
    return mudou


def listar(e, limite=500, estado=None):
    with contextlib.closing(_db(e)) as db:
        q = "SELECT chave,tipo,descricao,regra,descoberta,reserva,futuro,estado,criado_em,criado_no_concurso,atualizado_em FROM descobertas"
        args = ()
        if estado:
            q += " WHERE estado=?"
            args = (estado,)
        q += " ORDER BY CASE estado WHEN 'confirmada_futuro' THEN 0 WHEN 'confirmada_reserva' THEN 1 WHEN 'candidata' THEN 2 ELSE 3 END, atualizado_em DESC LIMIT ?"
        out = []
        for r in db.execute(q, args + (limite,)):
            d = dict(zip(("chave", "tipo", "descricao", "regra", "descoberta", "reserva", "futuro", "estado", "criado_em",
                          "criado_no_concurso", "atualizado_em"), r))
            for c in ("regra", "descoberta", "reserva", "futuro"):
                d[c] = json.loads(d[c]) if d[c] else None
            out.append(d)
        resumo = dict(db.execute("SELECT estado, COUNT(*) FROM descobertas GROUP BY estado").fetchall())
    return {"resumo": resumo, "descobertas": out}


def saida_padrao(e, limite=500):
    """PLANO-MELHORIAS-2026-12-21: descobertas no contrato comum MRC/MRCF 'padroes-v1' (só reorganiza o que já está gravado).
    MRC = generalista (volume grande, 3.000+ concursos); MRCF = especialista em amostras pequenas."""
    base = listar(e, limite)
    achados = []
    for d in base["descobertas"]:
        m = d.get("descoberta") or {}
        achados.append(dict(grupo=d["estado"], familia=d["tipo"], titulo=d["descricao"], regra=d["regra"],
                            n=m.get("n") if isinstance(m, dict) else None,
                            p=m.get("p") if isinstance(m, dict) else None,
                            q=m.get("q") if isinstance(m, dict) else None,
                            estado=d["estado"], metricas=dict(descoberta=d.get("descoberta"), reserva=d.get("reserva"), futuro=d.get("futuro")),
                            criado_no_concurso=d.get("criado_no_concurso")))
    return dict(contrato="padroes-v1", produtor="MRC", especialidade="volume grande / generalista",
                tipo_entrada="mega", origem=str(Path(e.MEGA_DATA) / "automatico" / "descobertas.sqlite"),
                data=time.strftime("%Y-%m-%dT%H:%M:%S"), tamanho_amostra=None, testes=None, ajuste="FDR 5% na descoberta; reserva 30% e futuro",
                confianca=dict(metodo="estado do ciclo de vida: confirmada_futuro > confirmada_reserva > candidata > caiu",
                               resumo=base["resumo"]),
                padroes_achados=achados)
