"""Base única por concurso (MRC 0.1.19): uma linha por concurso com tudo o que o MRC sabe dele.

Colunas e momento (para não usar resultado como se fosse informação prévia):
  pre_  conhecido ANTES do sorteio (céu, Lua 20h, calendário, numerologia, regime de atraso, massa/quântico do passado)
  pos_  só depois do sorteio (características do resultado, ganhadores, acertos das técnicas, fechamentos, posições)
Fontes: seis_periodos.contexto (céu, calendário, financeiro, ordem de saída), legado/*.csv (Lua 20h, financeiro bruto,
dinâmica), acertos de todas as séries de chutes, cobertura (técnicas e levas).
Saída: <MEGA_DATA>/automatico/base_concursos.csv + base_colunas.json. Refeita inteira (leva segundos).
"""
import csv
import json
import time
from pathlib import Path

# chaves do contexto que dependem do resultado do próprio concurso
POS_CTX = {"acumulou", "baixas_1_30", "consecutivas", "finais_distintos", "pares", "soma_faixa_20",
           "fin_ganhadores_6", "fin_acumulados_seguidos", "fin_arrecadado_quintil", "fin_uf_ganhador",
           "fin_premio_5_quintil", "fin_premio_4_quintil", "fin_valor_acumulado_quintil", "tecnicas_com_3_ou_mais",
           "tecnicas_melhor_acerto"}
IGNORAR = {"arrecadado", "premio_5", "premio_4", "valor_acumulado", "estimativa_proximo", "ganhadores_5", "ganhadores_4",
           "lua_fase_angulo"}
SERIES = ("tecnicas_chutes.csv", "formulas_ml3_chutes.csv", "formulas_ml3_lab_chutes.csv", "quantico_chutes.csv",
          "chutes_planilha_ml3.csv", "geradores_ger.csv", "astro8_chutes.csv", "massas_quantico_chutes.csv",
          "juncao_total_chutes.csv")


def _ctx_extra(ctx, ids):
    """Céu extra: ingresso de signo desde o concurso anterior, estação aproximada, temporada de eclipse."""
    ant = None
    for k in ids:
        c = ctx.get(k)
        if c is None:
            continue
        if ant is not None:
            for a in ("sol", "lua", "mer", "ven", "mar", "jup", "sat", "ura", "net", "plu"):
                if f"{a}_signo" in c and f"{a}_signo" in ant:
                    c[f"ingresso_{a}"] = int(c[f"{a}_signo"] != ant[f"{a}_signo"])
        if "setor_sol" in c:
            c["estacao_br"] = ("verao", "verao", "verao", "outono", "outono", "outono", "inverno", "inverno",
                               "inverno", "primavera", "primavera", "primavera")[(int(c["setor_sol"]) + 9) % 12]
        if "setor_sol" in c and "nod_signo" in c:
            try:
                d = abs(int(c["setor_sol"]) - int(c["nod_signo"])) % 12
                c["temporada_eclipse"] = int(min(d, 12 - d) in (0, 6) or min(abs(d - 6), 12 - abs(d - 6)) == 0)
            except (TypeError, ValueError):
                pass
        ant = c


def _ler(p):
    if not p.is_file():
        return {}
    return {int(r["concurso"]): r for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines(), delimiter=";")}


def _levas_mq(e):
    return ["cobertura_" + s["id"][:8] for s in e.jobs("mega") if "catalogo_massas_quantico" in (s.get("manifesto") or "")]


def construir(e, log=print):
    t0 = time.time()
    try:
        from . import seis_periodos as sp, cobertura_jobs as cj, tecnicas_fechamento as tf
    except ImportError:
        import seis_periodos as sp
        import cobertura_jobs as cj
        import tecnicas_fechamento as tf
    mega = Path(e.MEGA_DATA)
    leg = mega / "entradas/real/legado"
    ids, draws, ages, atrasadas, ctx = sp.contexto(e)
    _ctx_extra(ctx, ids)
    linhas = {k: {"concurso": k} for k in ids}
    momento = {}
    for k, c in ctx.items():
        for col, v in c.items():
            if col in IGNORAR or v is None or col.startswith("concurso"):
                continue
            depois = col in POS_CTX or col.startswith(("ordem_", "tecnicas_")) or (
                col.startswith("fin_") and col not in ("fin_local_sorteio", "fin_cidade_sorteio"))
            nome = ("pos_" if depois else "pre_") + col
            linhas[k][nome] = v
            momento[nome] = nome[:3]
    # financeiro do concurso ANTERIOR (publicado antes deste sorteio: estimativa, acumulado, sequência de acumulados)
    for i, k in enumerate(ids[1:], 1):
        ant = ctx.get(ids[i - 1], {})
        for col in ("fin_estimativa_proximo_quintil", "fin_valor_acumulado_quintil", "fin_acumulados_seguidos", "acumulou"):
            if ant.get(col) is not None:
                linhas[k]["pre_anterior_" + col] = ant[col]
    # sorteio (só depois)
    for i, k in enumerate(ids):
        for n in range(60):
            if draws[i, n]:
                linhas[k][f"pos_dezena_{n + 1:02d}"] = 1
    # dinâmica e mapas das 08:00 (0.1.20, astro_mapas) — já vêm com pre_/pos_
    for k, r in list(_ler(leg / "dinamica_por_concurso.csv").items()) + list(_ler(leg / "astro8_por_concurso.csv").items()) + list(
            _ler(leg / "massas_quantico_por_concurso.csv").items()):      # 0.1.22: massas, acúmulo e períodos
        if k in linhas:
            for col, v in r.items():
                if col != "concurso" and v not in ("", None):
                    linhas[k][col] = v
                    momento[col] = col[:3]
    # Lua 20h bruta e financeiro numérico
    for arq, pref, momento_arq in (("lua_sp_20h.csv", "pre_lua20h_raw_", "pre"), ("financeiro_completo.csv", "pos_fin_raw_", "pos")):
        for k, r in _ler(leg / arq).items():
            if k in linhas:
                for col, v in r.items():
                    if col in ("concurso", "data", "fonte") or v in ("", None):
                        continue
                    try:
                        linhas[k][pref + col] = float(v)
                    except ValueError:
                        continue
                    momento[pref + col] = momento_arq
    # acertos de cada série de chutes
    for arq in SERIES:
        p = leg / arq
        if not p.is_file():
            continue
        dez = {k: {n + 1 for n in range(60) if draws[i, n]} for i, k in enumerate(ids)}
        for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines(), delimiter=";"):
            k = int(r["concurso"])
            if k in linhas:
                ns = {int(r[f"n{i}"]) for i in range(1, 7)}
                linhas[k]["pos_acertos_" + r["tecnica"]] = len(ns & dez[k])
    # cobertura
    fontes = cj.atualizar(e, log=log)
    try:
        ch, so = tf.carregar(mega)
        ks = sorted(k for k in ch if k in so and len(ch[k]) >= 40)
        fech = tf._por_concurso(ch, so, ks)
        fontes["tecnicas_ml3"] = set(fech)
        for k, v in fech.items():
            if k in linhas:
                linhas[k]["pos_tecnicas_k_min"] = v[0]
    except Exception as exc:
        log(f"base: grupos de técnicas indisponíveis ({exc})")
    mq_ids = _levas_mq(e)                # 0.1.22: guarda também como era antes da leva de massas × quântico
    antes = set().union(*[ks for nome, ks in fontes.items() if not any(j in nome for j in mq_ids)]) if fontes else set()
    for k, l in linhas.items():
        l["pos_fechado_sem_mq"] = int(k in antes)
    for nome, ks in fontes.items():
        for k in ks:
            if k in linhas:
                linhas[k]["pos_fechado_" + nome] = 1
    for k, l in linhas.items():
        l["pos_fechado_levas"] = int(any(c.startswith("pos_fechado_") and not c.endswith("tecnicas_ml3") and c not in ("pos_fechado_levas", "pos_fechado_sem_mq")
                                         for c in l))
        l["pos_fechado_qualquer"] = int(any(c.startswith("pos_fechado_") and c not in ("pos_fechado_levas", "pos_fechado_qualquer", "pos_fechado_sem_mq")
                                            for c in l))
    cols = sorted({c for l in linhas.values() for c in l if c != "concurso"})
    pasta = mega / "automatico"
    pasta.mkdir(parents=True, exist_ok=True)
    tmp = pasta / "base_concursos.tmp"
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["concurso"] + cols, delimiter=";", restval="")
        w.writeheader()
        for k in ids:
            w.writerow(linhas[k])
    tmp.replace(pasta / "base_concursos.csv")
    meta = {c: {"momento": "pos" if c.startswith("pos_") else "pre"} for c in cols}
    (pasta / "base_colunas.json").write_text(json.dumps({"colunas": meta, "concursos": len(ids), "ultimo": ids[-1],
                                                         "fontes_cobertura": {k: len(v) for k, v in fontes.items()},
                                                         "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S")},
                                                        ensure_ascii=False, indent=1), encoding="utf-8")
    info = {"concursos": len(ids), "colunas": len(cols), "segundos": round(time.time() - t0, 1),
            "fechados_qualquer": sum(l["pos_fechado_qualquer"] for l in linhas.values())}
    log(f"base única: {info}")
    return info


def carregar(e):
    p = Path(e.MEGA_DATA) / "automatico/base_concursos.csv"
    rows = list(csv.DictReader(p.read_text(encoding="utf-8").splitlines(), delimiter=";"))
    return rows
