"""Grupos de técnicas do legado que fecham os 6 números de cada concurso, por período e microperíodo (MRC 0.1.17).

Para cada concurso (do 11 ao último), com os chutes walk-forward das técnicas TEC/VET (tecnicas_legado.py), dos
geradores Mega Formula (formulas_ml3.py) e, onde existem, das séries gravadas na planilha antiga (chutes_planilha_ml3.csv,
até 2955) e dos geradores reais GER_*:
  1. menor grupo de técnicas cuja UNIÃO contém as 6 dezenas sorteadas, com no máximo LIMITE_DEZENAS (20) dezenas
     na união; lista os grupos mínimos (nomes das técnicas) — "grupo pequeno de até 20 que pega os 6";
  2. agrupa por período e microperíodo: blocos de P concursos (P = 60…300, os mesmos tamanhos do catálogo de
     períodos) e, dentro deles, microblocos de m concursos (m = 4…40); conta quais técnicas e quais grupos
     fecham repetidamente no mesmo bloco;
  3. compara com CONTROLE: o mesmo cálculo com os chutes de cada concurso confrontados com o sorteio de outro
     concurso (deslocamento circular), que mantém tudo igual exceto o vínculo chute↔sorteio daquele dia;
  4. cruza os concursos fechados com os detalhes do dia (astros, Lua às 20h, calendário, financeiro, ordem de saída)
     usando o contexto do seis_periodos (lift + binomial + FDR).
Retrospectivo: mede o que aconteceu; não prova previsão.
"""
import csv
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

LIMITE_DEZENAS = 20
MAX_K = 4
PERIODOS = (60, 80, 100, 120, 140, 160, 180, 200, 240, 300)
MICROS = (4, 6, 8, 10, 12, 16, 20, 24, 30, 40)


def carregar(mega_data):
    pasta = Path(mega_data) / "entradas/real/legado"
    chutes = defaultdict(dict)
    for arq in ("tecnicas_chutes.csv", "geradores_ger.csv", "formulas_ml3_chutes.csv", "formulas_ml3_lab_chutes.csv", "chutes_planilha_ml3.csv"):
        p = pasta / arq
        if not p.is_file():
            continue
        for r in csv.DictReader(p.read_text(encoding="utf-8").splitlines(), delimiter=";"):
            if r.get("tecnica") == "TEC_IA_COMBINADA":
                continue   # versão do original usa o acerto do próprio concurso; entra a _SO_PASSADO
            try:
                chutes[int(r["concurso"])][r["tecnica"]] = frozenset(int(r[f"n{i}"]) for i in range(1, 7))
            except (KeyError, ValueError):
                pass
    rows = csv.DictReader((Path(mega_data) / "entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").splitlines(),
                          delimiter=";")
    sorteios = {int(r["concurso"]): frozenset(int(r[f"d{i}"]) for i in range(1, 7)) for r in rows}
    return chutes, sorteios


def grupos_minimos(chutes_do_concurso, sorteio, limite=LIMITE_DEZENAS, max_k=MAX_K, max_listar=12):
    """Menor k e os grupos de k técnicas cuja união contém o sorteio com no máximo `limite` dezenas."""
    nomes = sorted(chutes_do_concurso)
    alvo = sorted(sorteio)
    bit = {n: 1 << i for i, n in enumerate(alvo)}
    cheio = (1 << 6) - 1
    mask = {t: sum(bit[n] for n in chutes_do_concurso[t] if n in bit) for t in nomes}
    uteis = [t for t in nomes if mask[t]]
    # técnicas com a mesma máscara E o mesmo chute são equivalentes; máscara igual com chute diferente muda a união
    for k in range(1, max_k + 1):
        achados, total = [], 0
        # poda: só combinações cuja união das máscaras fecha
        por_mask = defaultdict(list)
        for t in uteis:
            por_mask[mask[t]].append(t)
        ms = sorted(por_mask)
        for combo in combinations(ms, k) if k <= len(ms) else ():
            m = 0
            for x in combo:
                m |= x
            if m != cheio:
                continue
            # expande as técnicas de cada máscara e confere o tamanho da união
            def expandir(i, escolhidas, uniao):
                nonlocal total
                if i == len(combo):
                    if len(uniao) <= limite:
                        total += 1
                        if len(achados) < max_listar:
                            achados.append({"tecnicas": list(escolhidas), "dezenas_no_grupo": len(uniao)})
                    return
                for t in por_mask[combo[i]]:
                    expandir(i + 1, escolhidas + [t], uniao | chutes_do_concurso[t])
            expandir(0, [], frozenset())
        if total:
            return k, total, achados
    return None, 0, []


def _por_concurso(chutes, sorteios, ks, deslocamento=0):
    out = {}
    n = len(ks)
    for i, k in enumerate(ks):
        alvo = sorteios[ks[(i + deslocamento) % n]] if deslocamento else sorteios[k]
        kmin, total, grupos = grupos_minimos(chutes[k], alvo)
        if kmin:
            out[k] = (kmin, total, grupos)
    return out


def _recorrencia(fech, ks):
    """Quantas vezes a mesma técnica / o mesmo grupo mínimo fecha mais de um concurso dentro do mesmo bloco."""
    res = {}
    pos = {k: i for i, k in enumerate(ks)}
    for P in PERIODOS:
        rep_t = rep_g = 0
        blocos = defaultdict(list)
        for k, v in fech.items():
            blocos[pos[k] // P].append(v)
        for vs in blocos.values():
            ct = Counter(t for _, _, gs in vs for t in {t for g in gs for t in g["tecnicas"]})
            cg = Counter(g for _, _, gs in vs for g in {tuple(sorted(g["tecnicas"])) for g in gs})
            rep_t += sum(c - 1 for c in ct.values() if c > 1)
            rep_g += sum(c - 1 for c in cg.values() if c > 1)
        res[P] = (rep_t, rep_g)
    return res


def analisar(mega_data, ctx=None, controles=6, progress=None):
    chutes, sorteios = carregar(mega_data)
    ks = sorted(k for k in chutes if k in sorteios and len(chutes[k]) >= 40)
    fontes = Counter(t.split("_")[0] for k in ks for t in chutes[k])
    if len(ks) < 300:
        return {"erro": "chutes das técnicas do legado ausentes; rode tecnicas_legado.calcular"}
    if progress:
        progress(f"técnicas do legado: grupos mínimos em {len(ks)} concursos")
    fech = _por_concurso(chutes, sorteios, ks)
    dist_k = Counter(v[0] for v in fech.values())
    rec = _recorrencia(fech, ks)
    # controle: deslocamentos circulares grandes (sorteio de outro trecho da série)
    rng = np.random.default_rng(17)
    ctrl_n, ctrl_k, ctrl_rec = [], [], defaultdict(list)
    for j in range(controles):
        s = int(rng.integers(200, len(ks) - 200))
        f2 = _por_concurso(chutes, sorteios, ks, s)
        ctrl_n.append(len(f2))
        ctrl_k.append(Counter(v[0] for v in f2.values()))
        for P, (rt, rg) in _recorrencia(f2, ks).items():
            ctrl_rec[P].append((rt, rg))
        if progress:
            progress(f"técnicas do legado: controle {j + 1}/{controles}")

    def z(obs, xs):
        xs = np.asarray(xs, float)
        sd = xs.std(ddof=1) if len(xs) > 1 else 0
        return round(float((obs - xs.mean()) / sd), 2) if sd > 0 else None

    por_tecnica = Counter(t for _, _, gs in fech.values() for t in {t for g in gs for t in g["tecnicas"]})
    por_grupo = Counter(tuple(sorted(g["tecnicas"])) for _, _, gs in fech.values() for g in gs)
    pos = {k: i for i, k in enumerate(ks)}
    periodos = []
    for P in PERIODOS:
        for m in MICROS:
            if m >= P:
                continue
            blocos = defaultdict(list)
            for k, v in fech.items():
                blocos[(pos[k] // P, (pos[k] % P) // m)].append((k, v))
            for (b, mb), vs in blocos.items():
                if len(vs) < 2:
                    continue
                cg = Counter(g for _, (_, _, gs) in vs for g in {tuple(sorted(x["tecnicas"])) for x in gs})
                g, c = cg.most_common(1)[0]
                if c >= 2:
                    periodos.append({"periodo": P, "microperiodo": m, "bloco": b, "micro": mb,
                                     "concursos": [k for k, _ in vs], "grupo_que_repete": list(g), "vezes": c})
    periodos.sort(key=lambda x: (-x["vezes"], x["periodo"], x["microperiodo"]))
    contextos = None
    if ctx:
        try:
            from . import seis_periodos as sp
        except ImportError:
            import seis_periodos as sp
        sel = [{"id": f"tecnicas_k{kk}", "grupo": 20, "fechamentos": n, "concursos": sorted(k for k, v in fech.items() if v[0] <= kk),
                "calculo": {"k_maximo": kk}} for kk, n in sorted(dist_k.items())]
        # detalhes derivados das próprias técnicas ficam fora (seriam tautológicos)
        sub = {k: {a: b for a, b in ctx[k].items() if not a.startswith("tecnicas_")} for k in ks if k in ctx}
        if sub:
            contextos = {}
            for s in sel:
                if s["concursos"] and len(s["concursos"]) < len(sub) * 0.9:
                    g = sp.agrupar([s], sub)
                    contextos[f"ate_{s['calculo']['k_maximo']}_tecnicas"] = {
                        "concursos": len(s["concursos"]), "testes": g["contextos"]["testes"],
                        "significativos_fdr_5pct": g["contextos"]["significativos_fdr_5pct"],
                        "melhores": g["contextos"]["melhores"][:25]}
    exemplos = sorted(fech.items(), key=lambda kv: (kv[1][0], -kv[1][1]))[:40]
    return {
        "concursos_avaliados": len(ks), "primeiro": ks[0], "ultimo": ks[-1],
        "tecnicas": len({t for k in ks for t in chutes[k]}), "limite_dezenas": LIMITE_DEZENAS, "k_maximo": MAX_K,
        "chutes_por_familia": dict(fontes.most_common()),
        "concursos_nao_fechados": [k for k in ks if k not in fech],
        "concursos_fechados": len(fech),
        "controle_concursos_fechados": {"media": round(float(np.mean(ctrl_n)), 1), "z": z(len(fech), ctrl_n)},
        "menor_numero_de_tecnicas": {str(k): n for k, n in sorted(dist_k.items())},
        "controle_menor_numero": {str(k): round(float(np.mean([c.get(k, 0) for c in ctrl_k])), 1) for k in sorted(dist_k)},
        "tecnicas_que_mais_participam": [{"tecnica": t, "concursos": n} for t, n in por_tecnica.most_common(47)],
        "grupos_que_mais_fecham": [{"tecnicas": list(g), "concursos": n} for g, n in por_grupo.most_common(30)],
        "recorrencia_no_mesmo_periodo": [{"periodo": P, "tecnica_repetida": rt, "grupo_repetido": rg,
                                          "controle_tecnica": round(float(np.mean([x[0] for x in ctrl_rec[P]])), 1),
                                          "z_tecnica": z(rt, [x[0] for x in ctrl_rec[P]]),
                                          "controle_grupo": round(float(np.mean([x[1] for x in ctrl_rec[P]])), 1),
                                          "z_grupo": z(rg, [x[1] for x in ctrl_rec[P]])}
                                         for P, (rt, rg) in rec.items()],
        "periodos_com_grupo_que_repete": periodos[:60],
        "exemplos": [{"concurso": k, "menor_k": v[0], "grupos_minimos": v[1], "grupos": v[2][:6]} for k, v in exemplos],
        "contextos_do_dia": contextos,
        "controle": f"{controles} deslocamentos circulares do sorteio (200+ concursos)",
        "status": "retrospectivo; z compara com o mesmo cálculo sem o vínculo chute↔sorteio do dia",
    }
