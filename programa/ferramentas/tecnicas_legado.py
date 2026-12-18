"""Chutes históricos das técnicas do Mega antigo (Machine_Learning_3), recalculados pelo MRC até o último concurso.

Usa o código ORIGINAL copiado para legado_mega/ (sem reescrever a matemática):
  * 16 técnicas TEC_*  → legado_mega/universal.py (mega_chutes_historicos_universal.py), função de cada técnica
  * TEC_IA_COMBINADA  → mesmo voto ponderado do original (média dos acertos das últimas 30 rodadas de cada técnica).
    ATENÇÃO: no original esse peso já inclui o acerto do PRÓPRIO concurso (vazamento). Ela é mantida idêntica para
    bater com a planilha antiga, e o MRC grava também TEC_IA_COMBINADA_SO_PASSADO (peso só com concursos anteriores),
    que é a usada nas análises de fechamento.
  * 30 estratégias VET_* → legado_mega/vetores10.py (mega_formula_vetores_movimento10.py), top-6 de cada uma,
    com o mesmo complemento 1,2,3… do CHUTES_POR_TECNICA.xlsx quando a estratégia devolve menos de 6
Cada chute só enxerga concursos anteriores (walk-forward), do concurso 11 em diante, mais o próximo.

INCREMENTAL: o que já está em legado/tecnicas_chutes.csv não é recalculado. Na próxima execução só entram os
concursos novos (as técnicas TEC são funções do passado; a IA retoma o desempenho das 30 últimas linhas gravadas;
as VET reconstroem o contexto só registrando sorteios, sem recalcular as estratégias antigas).

Saídas em <MEGA_DATA>/entradas/real/legado/:
  tecnicas_chutes.csv  concurso;tecnica;n1..n6;acertos       (longo, uma linha por concurso × técnica)
  tecnicas_cn.csv      concurso;d1..d6;c_<tecnica>;n_<tecnica> (formato lido pela família "técnicas por concurso")
  tecnicas_proximo.json chutes de cada técnica para o próximo concurso
"""
import csv
import json
import os
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

PISO = 10  # o original começa no índice 10 (concurso 11)


def _modulos():
    try:
        from .legado_mega import universal as U, vetores10 as V
    except ImportError:
        from legado_mega import universal as U, vetores10 as V
    return U, V


def _sorteios(mega_data):
    rows = csv.DictReader((Path(mega_data) / "entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").splitlines(),
                          delimiter=";")
    hist = {int(r["concurso"]): sorted(int(r[f"d{i}"]) for i in range(1, 7)) for r in rows}
    return hist, sorted(hist)


def _top6_vet(sc):
    ch = sorted(int(n) for n in sorted(sc, key=lambda n: -sc.get(n, 0))[:6])
    if len(ch) < 6:  # mesmo complemento visto no CHUTES_POR_TECNICA.xlsx (ex.: 9,20,26,48,1,2)
        ch = ch + [n for n in range(1, 61) if n not in ch][:6 - len(ch)]
    return ch


def nomes_tecnicas():
    U, V = _modulos()
    return (["TEC_" + n for n, _ in U.TECNICAS] + ["TEC_IA_COMBINADA", "TEC_IA_COMBINADA_SO_PASSADO"]
            + ["VET_" + n for n, _ in V.construir_lista_estrategias(0)])


def _ler_existente(arq):
    feito = defaultdict(dict)
    if arq.is_file():
        for r in csv.DictReader(arq.read_text(encoding="utf-8").splitlines(), delimiter=";"):
            feito[int(r["concurso"])][r["tecnica"]] = ([int(r[f"n{i}"]) for i in range(1, 7)],
                                                       None if r["acertos"] == "" else int(r["acertos"]))
    return feito


def calcular(mega_data, progress=None, log=print):
    try:
        from .dados_legado_mega import trava
    except ImportError:
        from dados_legado_mega import trava
    with trava(Path(mega_data) / "entradas/real/legado", "tecnicas_legado") as minha:
        if not minha:
            log("tecnicas_legado: outro processo já está atualizando; nada feito agora")
            return {"ocupado": True}
        return _calcular(mega_data, progress=progress, log=log)


def _calcular(mega_data, progress=None, log=print):
    U, V = _modulos()
    mega_data = Path(mega_data)
    pasta = mega_data / "entradas/real/legado"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / "tecnicas_chutes.csv"
    hist, concs = _sorteios(mega_data)
    todas = nomes_tecnicas()
    feito = _ler_existente(arq)
    # só concursos com sorteio conhecido e com TODAS as técnicas gravadas contam como feitos
    completos = {c for c, d in feito.items() if c in hist and all(t in d for t in todas)}
    alvo = [concs[i] for i in range(PISO, len(concs)) if concs[i] not in completos]
    t0 = time.time()
    novos = {}

    # --- TEC + IA_COMBINADA
    desemp = {n: [] for n, _ in U.TECNICAS}
    primeiro_novo = concs.index(alvo[0]) if alvo else len(concs)
    for idx in range(PISO, primeiro_novo):  # retoma o desempenho das linhas já gravadas
        c = concs[idx]
        for n, _ in U.TECNICAS:
            desemp[n].append(feito[c]["TEC_" + n][1])
    for j, c in enumerate(alvo):
        idx = concs.index(c)
        real = set(hist[c])
        cc = {}
        for n, fn in U.TECNICAS:
            try:
                ch = [int(x) for x in fn(hist, concs, idx)]
            except Exception:
                ch = sorted(range(1, 7))
            desemp[n].append(len(set(ch) & real))
            cc[n] = ch
            novos.setdefault(c, {})["TEC_" + n] = ch
        voto = Counter()
        for n, ch in cc.items():
            w = np.mean(desemp[n][-30:]) if desemp[n] else 0.6
            for x in ch:
                voto[x] += w
        novos[c]["TEC_IA_COMBINADA"] = sorted(int(x) for x, _ in voto.most_common(6))
        # [MRC] mesma IA, mas o peso usa só concursos ANTERIORES (no original o acerto do próprio concurso já entra)
        voto = Counter()
        for n, ch in cc.items():
            w = np.mean(desemp[n][-31:-1]) if len(desemp[n]) > 1 else 0.6
            for x in ch:
                voto[x] += w
        novos[c]["TEC_IA_COMBINADA_SO_PASSADO"] = sorted(int(x) for x, _ in voto.most_common(6))
        if progress and j % 50 == 0:
            progress(j, len(alvo) * 2, f"técnicas TEC: concurso {c}")

    # --- VET (contexto incremental do original)
    if alvo:
        ctx = V.Contexto(hist)
        for c in concs[:primeiro_novo]:
            ctx.registrar(c)
        for j, c in enumerate(concs[primeiro_novo:]):
            if c in alvo:
                for nome, fn in V.construir_lista_estrategias(c):
                    try:
                        try:
                            sc = fn(ctx, c)
                        except TypeError:
                            sc = fn(ctx)
                        novos[c]["VET_" + nome] = _top6_vet(sc)
                    except Exception:
                        novos[c]["VET_" + nome] = list(range(1, 7))
            ctx.registrar(c)
            if progress and j % 50 == 0:
                progress(len(alvo) + j, len(alvo) * 2, f"estratégias VET: concurso {c}")

    # --- próximo concurso (sempre recalculado: depende do último sorteio)
    prox = concs[-1] + 1
    fut = {}
    idx_f = len(concs)
    for n, fn in U.TECNICAS:
        try:
            fut["TEC_" + n] = [int(x) for x in fn(hist, concs, idx_f)]
        except Exception:
            fut["TEC_" + n] = list(range(1, 7))
    voto = Counter()
    for n, _ in U.TECNICAS:
        w = np.mean(desemp[n][-30:]) if desemp[n] else 0.6
        for x in fut["TEC_" + n]:
            voto[x] += w
    fut["TEC_IA_COMBINADA"] = sorted(int(x) for x, _ in voto.most_common(6))
    fut["TEC_IA_COMBINADA_SO_PASSADO"] = fut["TEC_IA_COMBINADA"]   # para o próximo os dois pesos já são só do passado
    ctx = V.Contexto(hist)
    for c in concs:
        ctx.registrar(c)
    for nome, fn in V.construir_lista_estrategias(prox):
        try:
            try:
                sc = fn(ctx, prox)
            except TypeError:
                sc = fn(ctx)
            fut["VET_" + nome] = _top6_vet(sc)
        except Exception:
            fut["VET_" + nome] = list(range(1, 7))

    # --- grava tudo (existente + novo), atômico
    for c, d in novos.items():
        for t, ch in d.items():
            feito[c][t] = (ch, len(set(ch) & set(hist[c])))
    linhas = sorted((c, t) for c in feito if c in hist for t in feito[c])
    tmp = arq.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(("concurso", "tecnica", "n1", "n2", "n3", "n4", "n5", "n6", "acertos"))
        for c, t in linhas:
            ch, ac = feito[c][t]
            w.writerow([c, t] + list(ch) + [ac])
    tmp.replace(arq)
    cn = pasta / "tecnicas_cn.csv"
    tmp = cn.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["concurso", "d1", "d2", "d3", "d4", "d5", "d6"] + [p + t for t in todas for p in ("c_", "n_")])
        for c in sorted(feito):
            if c not in hist or not all(t in feito[c] for t in todas):
                continue
            w.writerow([c] + hist[c] + [v for t in todas for v in (feito[c][t][1], 6)])
    tmp.replace(cn)
    (pasta / "tecnicas_proximo.json").write_text(json.dumps(
        {"concurso": prox, "chutes": fut, "gerado_em": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    info = {"tecnicas": len(todas), "concursos_novos": len(alvo), "ja_feitos": len(completos),
            "primeiro": concs[PISO], "ultimo": concs[-1], "proximo": prox, "segundos": round(time.time() - t0, 1)}
    log(f"técnicas do legado: {info}")
    return info


def conferir_com_planilha(mega_data, xlsx, log=print):
    """Compara o que o MRC calculou com o CHUTES_POR_TECNICA.xlsx antigo (mesmos concursos). Devolve divergências."""
    import openpyxl
    feito = _ler_existente(Path(mega_data) / "entradas/real/legado/tecnicas_chutes.csv")
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    res = {}
    for aba in wb.sheetnames:
        if not aba.startswith(("TEC_", "VET_")):
            continue
        iguais = dif = 0
        exemplos = []
        for r in wb[aba].iter_rows(min_row=2, values_only=True):
            if not r or not isinstance(r[0], int) or r[0] not in feito or aba not in feito[r[0]]:
                continue
            if list(r[1:7]) == list(feito[r[0]][aba][0]):
                iguais += 1
            else:
                dif += 1
                if len(exemplos) < 3:
                    exemplos.append((r[0], list(r[1:7]), feito[r[0]][aba][0]))
        res[aba] = {"iguais": iguais, "diferentes": dif, "exemplos": exemplos}
    wb.close()
    tot_i = sum(v["iguais"] for v in res.values())
    tot_d = sum(v["diferentes"] for v in res.values())
    log(f"conferência com a planilha antiga: {tot_i} iguais, {tot_d} diferentes")
    return {"iguais": tot_i, "diferentes": tot_d, "por_aba": res}


if __name__ == "__main__":
    import sys
    raiz = Path(__file__).resolve().parents[1]
    md = Path(os.environ.get("MRC_MEGA_DATA", raiz / "pesquisas/MEGA_REAL"))
    calcular(md)
    if len(sys.argv) > 1:
        r = conferir_com_planilha(md, sys.argv[1])
        print(json.dumps({k: v for k, v in r.items() if k != "por_aba"}))
