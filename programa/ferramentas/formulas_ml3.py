"""Geradores "Mega Formula" da Machine_Learning_3 recalculados concurso a concurso pelo MRC (walk-forward).

Para cada concurso c, roda as funções ORIGINAIS (copiadas para legado_mega/, sem mudar a matemática) com o histórico
cortado em c-1 — é como rodar o script antigo no dia anterior a cada sorteio. Sementes aleatórias são as mesmas do
script original (reiniciadas a cada concurso, como numa execução nova).

Geradores (nome no MRC → função original):
  QP_1..QP_5      mega_formula_5_quase_planetas: planeta_1_inercia … planeta_5_periferia sobre construir_campo
  OND_PICO/VALE   mega_formula_6_ondulacoes: pick_picos / pick_vales do campo de simular_campo_ondulatorio
  OSC_PRINCIPAL/PERIFERIA  mega_formula_7_dezenas_oscilantes: chute_final / chute_periferia de simular_osciladores
  GEO_FISICO/ANALOGIA/COMBINADO  mega_formula_8_linguagem_geometrica: chute_por_altura / chute_por_analogia /
                  combinado 0,6·físico + 0,4·analogia (mesma conta do main original)
  PART_V1/V2      mega_formula_particula_direcional9: o mesmo laço de backtest do main original (V2 com fator
                  crescente/oscilante e feedback dos 10 últimos acertos da V1)
  ESC_1..ESC_4    mega_formula_vizinhanca_escolta: escoltas 1–4 (a 5 depende de planilhas de chutes externas)
  POLO_1/POLO_2   mega_formula_5_polos_set_cover: polo_1_hot / polo_2_cold (3–5 dependem de planilhas externas)
Fora (dependem de planilhas que não existem para todos os concursos): âncora astronômica, polos 3–5, escolta 5.

Incremental: grava em <MEGA_DATA>/entradas/real/legado/formulas_ml3_chutes.csv e só calcula concursos que faltam.
"""
import csv
import json
import math
import random
import time
from collections import Counter, deque
from pathlib import Path

import numpy as np

PRIMEIRO = 42          # o laço da partícula exige 41 concursos de passado; usamos o mesmo início para todos
NOMES = (["QP_%d" % i for i in range(1, 6)] + ["OND_PICO", "OND_VALE", "OSC_PRINCIPAL", "OSC_PERIFERIA",
         "GEO_FISICO", "GEO_ANALOGIA", "GEO_COMBINADO", "PART_V1", "PART_V2"]
         + ["ESC_%d" % i for i in range(1, 5)] + ["POLO_1", "POLO_2"])


def _mods():
    try:
        from .legado_mega import (f5_quase_planetas as QP, f6_ondulacoes as ON, f7_dezenas_oscilantes as OS,
                                  f8_linguagem_geometrica as GE, f9_particula_direcional as PA,
                                  f_vizinhanca_escolta as ES, f5_polos_set_cover as PO)
    except ImportError:
        from legado_mega import (f5_quase_planetas as QP, f6_ondulacoes as ON, f7_dezenas_oscilantes as OS,
                                 f8_linguagem_geometrica as GE, f9_particula_direcional as PA,
                                 f_vizinhanca_escolta as ES, f5_polos_set_cover as PO)
    return QP, ON, OS, GE, PA, ES, PO


def _seis(x):
    x = [int(n) for n in x][:6]
    if len(x) < 6:
        x += [n for n in range(1, 61) if n not in x][:6 - len(x)]
    return sorted(x)


def chutes_do_concurso(hist, c, estado_part):
    """Chutes de todos os geradores para o concurso c usando só concursos < c. estado_part é atualizado fora."""
    QP, ON, OS, GE, PA, ES, PO = _mods()
    h = {k: v for k, v in hist.items() if k < c}
    out = {}

    def tenta(nome, fn):
        try:
            out.update({k: _seis(v) for k, v in fn().items()})
        except Exception:
            for k in nome:
                out[k] = list(range(1, 7))

    def qp():
        random.seed(42)
        np.random.seed(42)
        fg = Counter()
        for v in h.values():
            fg.update(v)
        fr = Counter()
        for k in sorted(h, reverse=True)[:60]:
            fr.update(h[k])
        campo = QP.construir_campo(h)
        p1, _ = QP.planeta_1_inercia(campo, fr)
        p2, _ = QP.planeta_2_reversao(campo, fg, len(h))
        p3, _ = QP.planeta_3_caos(campo)
        p4, vis = QP.planeta_4_consenso(campo)
        p5, _ = QP.planeta_5_periferia(campo, vis)
        return {"QP_1": p1, "QP_2": p2, "QP_3": p3, "QP_4": p4, "QP_5": p5}
    tenta(["QP_%d" % i for i in range(1, 6)], qp)

    def ond():
        _, cf = ON.simular_campo_ondulatorio(h, {})
        return {"OND_PICO": ON.pick_picos(cf, k=6), "OND_VALE": ON.pick_vales(cf, k=6)}
    tenta(["OND_PICO", "OND_VALE"], ond)

    def osc():
        np.random.seed(7)
        cp = OS.matriz_coocorrencia(h)
        _, e, f, _, _ = OS.simular_osciladores(h, {}, cp)
        return {"OSC_PRINCIPAL": OS.chute_final(e, f), "OSC_PERIFERIA": OS.chute_periferia(e)}
    tenta(["OSC_PRINCIPAL", "OSC_PERIFERIA"], osc)

    def geo():
        _, x, v, _, ef, co = GE.simular_superficie(h, {})
        xp, _, _ = GE.extrapolar_proximo(x, v)
        fis = GE.chute_por_altura(xp)
        ana, _ = GE.chute_por_analogia(ef, co, h, x)
        sf = (xp - xp.min()) / (xp.max() - xp.min() + 1e-9)
        sa = np.zeros(60)
        for n in ana:
            sa[GE.IDX[n]] = 1.0
        return {"GEO_FISICO": fis, "GEO_ANALOGIA": ana, "GEO_COMBINADO": GE.chute_por_altura(0.6 * sf + 0.4 * sa)}
    tenta(["GEO_FISICO", "GEO_ANALOGIA", "GEO_COMBINADO"], geo)

    def part():
        passado = sorted(h, reverse=True)
        ultimo = hist[passado[0]]
        v1 = PA.construir_campo(passado, hist, fator_diferencial=1.0)
        c1, _ = PA.gerar_candidatos(v1, ultimo, c)
        estado_part["ciclo"] += 1
        ciclo = estado_part["ciclo"]
        fb = estado_part["feedback"]
        base = 1.0 + 0.5 * ((ciclo % 50) / 50.0)
        osc_ = 1.0 + 0.12 * math.sin(ciclo * 0.3)
        media = sum(fb) / len(fb) if fb else 0.0
        fator = round(base * osc_ * (1.0 + 0.05 * media), 4)
        v2 = PA.construir_campo(passado, hist, fator_diferencial=fator)
        c2, _ = PA.gerar_candidatos(v2, ultimo, c + 500000)
        if c in hist:
            fb.append(len(set(c1) & set(hist[c])))
        return {"PART_V1": c1, "PART_V2": c2}
    tenta(["PART_V1", "PART_V2"], part)

    def esc():
        f = ES.calcular_features(h)
        return {"ESC_1": ES.escolta_1_vizinhos_ultimo(f), "ESC_2": ES.escolta_2_nucleo_quente(f),
                "ESC_3": ES.escolta_3_consecutivos(f), "ESC_4": ES.escolta_4_deslocamento_dezena(f)}
    tenta(["ESC_%d" % i for i in range(1, 5)], esc)

    def polo():
        f = PO.calcular_features({k: set(v) for k, v in h.items()}, None)
        return {"POLO_1": PO.polo_1_hot(f), "POLO_2": PO.polo_2_cold(f)}
    tenta(["POLO_1", "POLO_2"], polo)
    return out


def _sorteios(mega_data):
    rows = csv.DictReader((Path(mega_data) / "entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").splitlines(),
                          delimiter=";")
    return {int(r["concurso"]): sorted(int(r[f"d{i}"]) for i in range(1, 7)) for r in rows}


def calcular(mega_data, limite=None, progress=None, log=print):
    try:
        from .dados_legado_mega import trava
    except ImportError:
        from dados_legado_mega import trava
    with trava(Path(mega_data) / "entradas/real/legado", "formulas_ml3") as minha:
        if not minha:
            log("formulas_ml3: outro processo já está atualizando; nada feito agora")
            return {"ocupado": True}
        return _calcular(mega_data, limite=limite, progress=progress, log=log)


def _calcular(mega_data, limite=None, progress=None, log=print):
    mega_data = Path(mega_data)
    pasta = mega_data / "entradas/real/legado"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / "formulas_ml3_chutes.csv"
    hist = _sorteios(mega_data)
    concs = sorted(hist)
    feito = {}
    if arq.is_file():
        for r in csv.DictReader(arq.read_text(encoding="utf-8").splitlines(), delimiter=";"):
            feito.setdefault(int(r["concurso"]), {})[r["tecnica"]] = [int(r[f"n{i}"]) for i in range(1, 7)]
    completos = sorted(c for c, d in feito.items() if c in hist and all(n in d for n in NOMES))
    # série contínua: continua depois do último concurso completo (a partícula V2 depende da sequência)
    ultimo_ok = completos[-1] if completos else PRIMEIRO - 1
    alvo = [c for c in concs if c > ultimo_ok and c >= PRIMEIRO]
    ant = [c for c in completos if c >= PRIMEIRO]
    estado = {"ciclo": len(ant), "feedback": deque(
        (len(set(feito[c]["PART_V1"]) & set(hist[c])) for c in ant[-10:]), maxlen=10)}
    t0 = time.time()
    feitos_agora = 0
    for c in alvo:
        if limite is not None and feitos_agora >= limite:
            break
        feito[c] = chutes_do_concurso(hist, c, estado)
        feitos_agora += 1
        if progress and feitos_agora % 20 == 0:
            progress(f"fórmulas da Machine_Learning_3: concurso {c}")
        if feitos_agora % 100 == 0:
            _gravar(arq, feito, hist)
    _gravar(arq, feito, hist)
    prox = concs[-1] + 1
    est2 = {"ciclo": estado["ciclo"], "feedback": deque(estado["feedback"], maxlen=10)}
    (pasta / "formulas_ml3_proximo.json").write_text(json.dumps(
        {"concurso": prox, "chutes": chutes_do_concurso(hist, prox, est2)}, ensure_ascii=False, indent=1), encoding="utf-8")
    info = {"geradores": len(NOMES), "concursos_novos": feitos_agora, "ja_feitos": len(completos),
            "ultimo": concs[-1], "segundos": round(time.time() - t0, 1)}
    log(f"fórmulas da Machine_Learning_3: {info}")
    return info


def _gravar(arq, feito, hist):
    tmp = arq.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(("concurso", "tecnica", "n1", "n2", "n3", "n4", "n5", "n6", "acertos"))
        for c in sorted(feito):
            if c not in hist:
                continue
            for t in NOMES:
                if t in feito[c]:
                    ch = feito[c][t]
                    w.writerow([c, t] + list(ch) + [len(set(ch) & set(hist[c]))])
    tmp.replace(arq)


if __name__ == "__main__":
    import os
    import sys
    raiz = Path(__file__).resolve().parents[1]
    md = Path(os.environ.get("MRC_MEGA_DATA", raiz / "pesquisas/MEGA_REAL"))
    calcular(md, limite=int(sys.argv[1]) if len(sys.argv) > 1 else None)
