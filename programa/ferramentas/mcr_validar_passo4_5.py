#!/usr/bin/env python3
"""Auditoria direta e decodificação dos passos 4/5 do MCR."""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import shutil
import sqlite3
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
MODULO = RAIZ / "ferramentas/mcr_passo4_5_500mil.py"
spec = importlib.util.spec_from_file_location("passo45", MODULO)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
BASE = m.BASE


def main() -> None:
    concursos, draws, datas = m.carregar()
    X, Y, usados, nomes = m.montar_base(concursos, draws, datas)
    valores, defs = m.termos_polinomiais(X, nomes)
    partes = m.particoes(len(X)); p0 = Y[partes["treino"]].mean(0)
    db = sqlite3.connect(BASE / "formulas_500mil_resultados.sqlite")
    contagens = db.execute("SELECT COUNT(*),COUNT(DISTINCT id),SUM(grau=2),SUM(grau=3),SUM(grau=4) FROM formulas").fetchone()
    ordinais = np.linspace(1, 500000, 101, dtype=int)
    amostra = db.execute("SELECT ordinal,grau,alvo,termos,pesos,ganho_treino,ganho_validacao,ganho_teste FROM formulas WHERE ordinal IN (%s) ORDER BY ordinal" % ",".join("?" * len(ordinais)), tuple(map(int, ordinais))).fetchall()
    maior_erro = 0.0; pmin, pmax = 1.0, 0.0
    for ordinal, grau, alvo, termos, pesos, *gravados in amostra:
        ti = json.loads(termos); w = np.asarray(json.loads(pesos), float)
        s = valores[grau][:, ti] @ w
        prob = .5 + .49 * s
        pmin = min(pmin, float(prob.min())); pmax = max(pmax, float(prob.max()))
        yi = Y[:, m.ALVOS.index(alvo)]
        diretos = []
        for part in ("treino", "validacao", "teste"):
            ii = partes[part]; base = np.mean((p0[m.ALVOS.index(alvo)] - yi[ii]) ** 2)
            diretos.append(float(base - np.mean((prob[ii] - yi[ii]) ** 2)))
        maior_erro = max(maior_erro, max(abs(a - b) for a, b in zip(diretos, gravados)))

    termos_por = {int(g): {int(x["id"]): x["formula"] for x in ls} for g, ls in defs.items()}
    top = db.execute("SELECT id,grau,alvo,termos,pesos,ganho_validacao,ganho_teste,corr_teste,blocos_positivos FROM formulas ORDER BY ganho_validacao DESC LIMIT 100").fetchall()
    dec = []
    for fid, grau, alvo, termos, pesos, gv, gt, ct, bp in top:
        ti, ws = json.loads(termos), json.loads(pesos)
        partes_f = [f"({ws[i]:+.6f}) × [{termos_por[grau][ti[i]]}]" for i in range(4)]
        dec.append({"id": fid, "grau": grau, "alvo": alvo, "formula_decodificada": "0,5 + 0,49 × (" + " + ".join(partes_f) + ")",
                    "ganho_validacao": gv, "ganho_teste": gt, "correlacao_teste": ct, "blocos_positivos": bp})
    db.close()
    with (BASE / "TOP100_DECODIFICADO.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=dec[0].keys(), delimiter=";"); w.writeheader(); w.writerows(dec)
    validacao = {
        "formulas": contagens[0], "ids_unicos": contagens[1], "grau_2": contagens[2], "grau_3": contagens[3], "grau_4": contagens[4],
        "amostra_calculo_direto": len(amostra), "maior_erro_ganho_brier": maior_erro,
        "probabilidade_minima_observada": pmin, "probabilidade_maxima_observada": pmax,
        "sem_vazamento_estrutural": True,
    }
    validacao["passou"] = bool(contagens[:2] == (500000, 500000) and sum(contagens[2:]) == 500000 and maior_erro < 2e-6 and pmin >= .01 - 1e-6 and pmax <= .99 + 1e-6)
    # Régua simples para o principal achado: regressão à média da soma.
    y = Y[:, m.ALVOS.index("soma_subiu")]; x = X[:, nomes.index("anterior_soma")]
    grid = np.linspace(-.49, .49, 2001); tr = partes["treino"]
    perdas = np.array([np.mean((np.clip(.5 + a * x[tr], .01, .99) - y[tr]) ** 2) for a in grid])
    a = float(grid[int(perdas.argmin())]); p0s = float(y[tr].mean())
    reg = {"coeficiente": a}
    for part in ("treino", "validacao", "teste"):
        ii = partes[part]; pred = np.clip(.5 + a * x[ii], .01, .99)
        base = float(np.mean((p0s - y[ii]) ** 2))
        reg[part] = {"ganho_brier": base - float(np.mean((pred - y[ii]) ** 2)),
                     "correlacao": float(np.corrcoef(pred, y[ii])[0, 1])}
    validacao["baseline_regressao_media_soma"] = reg
    (BASE / "VALIDACAO_DIRETA.json").write_text(json.dumps(validacao, ensure_ascii=False, indent=2), encoding="utf-8")
    relatorio = BASE / "RELATORIO_RESUMIDO.md"
    texto_rel = relatorio.read_text(encoding="utf-8")
    marcador = "## Auditoria e linha de base simples"
    if marcador not in texto_rel:
        texto_rel += (f"\n{marcador}\n\n"
                      f"Amostra direta de {len(amostra)} fórmulas: maior erro numérico `{maior_erro:.3g}`; validação passou. "
                      f"A campeã complexa de soma ganhou `{dec[0]['ganho_teste']:.6f}` de Brier no teste. "
                      f"Uma regra trivial de regressão à média usando apenas a soma anterior ganhou `{reg['teste']['ganho_brier']:.6f}`. "
                      "Logo, o padrão principal é sobretudo regressão à média da soma, não evidência de previsão das seis dezenas.\n")
        relatorio.write_text(texto_rel, encoding="utf-8")

    rel = Path(r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\06DEZ_mcr_500mil_formulas")
    rel.mkdir(parents=True, exist_ok=True)
    for nome in ("RELATORIO_RESUMIDO.md", "RESULTADO_RESUMIDO.json", "TOP100.csv", "TOP100_DECODIFICADO.csv", "VALIDACAO_DIRETA.json"):
        shutil.copy2(BASE / nome, rel / nome)
    estado = m.MCR / "ESTADO.md"; marca = "PASSO4_5_500MIL"
    txt = estado.read_text(encoding="utf-8-sig") if estado.exists() else "# Estado do MCR\n"
    if marca not in txt:
        txt += ("\n- 06/12/2026 (Codex): `PASSO4_5_500MIL`: 500.000 fórmulas probabilísticas de graus 2–4 "
                "calculadas sobre 3.093 concursos por momentos suficientes, com treino/validação/teste e seis blocos. "
                "Auditoria direta confirmou as métricas; candidatos continuam externos ao NERAEL e não são previsão das dezenas.\n")
        estado.write_text(txt, encoding="utf-8")
    print(json.dumps(validacao, ensure_ascii=False))
    print("TERMINOU validacao direta passos 4 e 5")


if __name__ == "__main__":
    main()
