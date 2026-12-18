"""Pêndulo triplo e laboratórios da Machine_Learning_3, walk-forward, pelo código original (legado_mega/).

  PENDULO_QUENTE / PENDULO_MEDIANO / PENDULO_FRIO → mega_pendulo_triplo.chute_do_braco(hist, concs, idx, modo)
      (o original escolhia o "braço vencedor" olhando a série inteira; aqui os três braços são gravados separados,
       sem essa escolha — o QUENTE é o que aparece em Pendulo_Triplo_Backtest)
  LAB_DINAMICA → mega_lab_dinamica_complexa.chute_lab
  LAB_EXTRAS   → mega_lab_modulos_extras.chute_extras
Conferido com CHUTES_MEGA_SENA.xlsx (Pendulo_Triplo_Backtest, LAB_Dinamica_Backtest, LAB_Extras_Backtest).
Começa no índice 120 (concurso 121), como os backtests originais exigem. Incremental: só concursos novos.
Saída: <MEGA_DATA>/entradas/real/legado/formulas_ml3_lab_chutes.csv
"""
import csv
import json
from pathlib import Path

NOMES = ("PENDULO_QUENTE", "PENDULO_MEDIANO", "PENDULO_FRIO", "LAB_DINAMICA", "LAB_EXTRAS")
INDICE_MINIMO = 120


def _mods():
    try:
        from .legado_mega import f_pendulo_triplo as PT, f_lab_dinamica as LD, f_lab_extras as LX
    except ImportError:
        from legado_mega import f_pendulo_triplo as PT, f_lab_dinamica as LD, f_lab_extras as LX
    return PT, LD, LX


def _seis(x):
    x = sorted({int(n) for n in x})[:6]
    return x + [n for n in range(1, 61) if n not in x][:6 - len(x)] if len(x) < 6 else x


def chutes(hist, concs, idx):
    PT, LD, LX = _mods()
    out = {}
    for nome, fn in (("PENDULO_QUENTE", lambda: PT.chute_do_braco(hist, concs, idx, PT.modo_de("QUENTE(+)"))),
                     ("PENDULO_MEDIANO", lambda: PT.chute_do_braco(hist, concs, idx, PT.modo_de("MEDIANO(0)"))),
                     ("PENDULO_FRIO", lambda: PT.chute_do_braco(hist, concs, idx, PT.modo_de("FRIO(-)"))),
                     ("LAB_DINAMICA", lambda: LD.chute_lab(hist, None, concs, idx, None)),
                     ("LAB_EXTRAS", lambda: LX.chute_extras(hist, concs, idx))):
        try:
            out[nome] = _seis(fn())
        except Exception:
            out[nome] = list(range(1, 7))
    return out


def calcular(mega_data, log=print):
    try:
        from .dados_legado_mega import trava
    except ImportError:
        from dados_legado_mega import trava
    with trava(Path(mega_data) / "entradas/real/legado", "formulas_ml3_lab") as minha:
        if not minha:
            log("formulas_ml3_lab: outro processo já está atualizando; nada feito agora")
            return {"ocupado": True}
        return _calcular(mega_data, log=log)


def _calcular(mega_data, log=print):
    mega_data = Path(mega_data)
    pasta = mega_data / "entradas/real/legado"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / "formulas_ml3_lab_chutes.csv"
    rows = csv.DictReader((mega_data / "entradas/real/sorteios.csv").read_text(encoding="utf-8-sig").splitlines(), delimiter=";")
    hist = {int(r["concurso"]): sorted(int(r[f"d{i}"]) for i in range(1, 7)) for r in rows}
    concs = sorted(hist)
    feito = {}
    if arq.is_file():
        for r in csv.DictReader(arq.read_text(encoding="utf-8").splitlines(), delimiter=";"):
            feito.setdefault(int(r["concurso"]), {})[r["tecnica"]] = [int(r[f"n{i}"]) for i in range(1, 7)]
    novos = 0
    for idx in range(INDICE_MINIMO, len(concs)):
        c = concs[idx]
        if c in feito and all(n in feito[c] for n in NOMES):
            continue
        feito[c] = chutes(hist, concs, idx)
        novos += 1
    tmp = arq.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(("concurso", "tecnica", "n1", "n2", "n3", "n4", "n5", "n6", "acertos"))
        for c in sorted(feito):
            if c in hist:
                for t in NOMES:
                    if t in feito[c]:
                        w.writerow([c, t] + feito[c][t] + [len(set(feito[c][t]) & set(hist[c]))])
    tmp.replace(arq)
    (pasta / "formulas_ml3_lab_proximo.json").write_text(json.dumps(
        {"concurso": concs[-1] + 1, "chutes": chutes(hist, concs, len(concs))}, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"pêndulo/laboratórios da ML3: {novos} concursos novos")
    return novos


if __name__ == "__main__":
    import os
    raiz = Path(__file__).resolve().parents[1]
    calcular(Path(os.environ.get("MRC_MEGA_DATA", raiz / "pesquisas/MEGA_REAL")))
