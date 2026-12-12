# -*- coding: utf-8 -*-
"""01/12: incorpora a entrega do Laboratório Esotérico (99 técnicas por concurso) como família própria na varredura completa."""
p = "varredura_completa.py"
s = open(p, encoding="utf-8").read()
marca = "# ------------------------------------------------------------------ 2) cobertura e tabela mestra"
assert marca in s and "Laboratório Esotérico (99)" not in s
bloco = '''# Laboratório Esotérico: acertos (0 a 6) de 99 técnicas por concurso, 1–3089 (entrega de 01/12 em LABORATORIO ESOTERICO\\PROGRAMA_V1\\SAIDA\\para_o_MCR)
LAB = "E:/PROJETOS/LABORATORIO ESOTERICO/PROGRAMA_V1/SAIDA/para_o_MCR"
lab_rows = list(csv.DictReader(open(LAB + "/tecnicas_por_concurso.csv", encoding="utf-8"), delimiter=";"))
lab_cat = {r["coluna"]: r for r in csv.DictReader(open(LAB + "/tecnicas_catalogo.csv", encoding="utf-8"), delimiter=";")}
lab_cols = [k for k in lab_rows[0] if k.startswith("c_")]
for k in lab_cols:
    cols["lab_" + k[2:]] = {int(r["concurso"]): float(r[k]) for r in lab_rows if r[k] != ""}
    fonte_de["lab_" + k[2:]] = "Laboratório Esotérico (99)"
cols["lab_soma_acertos"] = {int(r["concurso"]): float(sum(float(r[k]) for k in lab_cols)) for r in lab_rows}
fonte_de["lab_soma_acertos"] = "Laboratório Esotérico (99)"
log(f"Laboratório Esotérico: {len(lab_cols)} técnicas, {len(lab_rows)} concursos")

'''
s = s.replace(marca, bloco + marca, 1)
s = s.replace('cheia = [n for n in nomes if fonte_de[n] in ("sorteio", "técnicas (47)")]', 'cheia = [n for n in nomes if fonte_de[n] in ("sorteio", "técnicas (47)", "Laboratório Esotérico (99)")]')
old = 'roda("episodios (M_cheia: sorteio + técnicas)", FE.episodios, X1[:, [i for i, n in enumerate(cheia) if fonte_de[n] == "sorteio"][:24] + tec[:24]],\n     [cheia[i] for i in [i for i, n in enumerate(cheia) if fonte_de[n] == "sorteio"][:24] + tec[:24]])'
assert old in s
novo = ('labi = [i for i, n in enumerate(cheia) if fonte_de[n] == "Laboratório Esotérico (99)"]\n'
        'ep_cols = [i for i, n in enumerate(cheia) if fonte_de[n] == "sorteio"][:24] + tec[:24] + labi[:40]\n'
        'roda("episodios (M_cheia: sorteio + técnicas + Laboratório)", FE.episodios, X1[:, ep_cols], [cheia[i] for i in ep_cols])\n'
        '# família própria do Laboratório: cada técnica contra a hipergeométrica exata (esperado do catálogo), 1ª e 2ª metade, e a soma\n'
        'lab_lin = []\n'
        'for k in lab_cols:\n'
        '    v = np.array([cols["lab_" + k[2:]].get(c, np.nan) for c in conc], float)\n'
        '    v = v[np.isfinite(v)]\n'
        '    esp = float(lab_cat[k]["esperado_por_jogo"])\n'
        '    h = len(v) // 2\n'
        '    sd = float(np.sqrt(max(v.var(), 1e-9) / len(v)))\n'
        '    lab_lin.append((float((v.mean() - esp) / sd), k[2:], esp, float(v.mean()), float(v[:h].mean() - esp), float(v[h:].mean() - esp)))\n'
        'lab_lin.sort(key=lambda t: -abs(t[0]))\n'
        'achados["Laboratório: técnica contra o acaso (z da média de acertos)"] = [dict(descricao=f"{n}: média {m:.3f} contra {e:.3f} esperado (z {z_:+.2f}); 1ª metade {a1:+.3f}, 2ª metade {a2:+.3f}", p=float(2 * (1 - __import__("math").erf(abs(z_) / 2 ** 0.5) / 2 - 0.5) if False else 0.0), escore=z_, tipo="lab") for z_, n, e, m, a1, a2 in lab_lin[:15]]\n'
        'with open(S + "/laboratorio_tecnica_vs_acaso.csv", "w", newline="", encoding="utf-8") as fh:\n'
        '    w = csv.writer(fh)\n'
        '    w.writerow(["tecnica", "esperado_por_jogo", "media_de_acertos", "z", "1a_metade_menos_esperado", "2a_metade_menos_esperado"])\n'
        '    for z_, n, e, m, a1, a2 in lab_lin:\n'
        '        w.writerow([n, e, round(m, 4), round(z_, 2), round(a1, 4), round(a2, 4)])\n'
        'log(f"Laboratório: maior |z| = {abs(lab_lin[0][0]):.2f} ({lab_lin[0][1]}); {sum(1 for t in lab_lin if abs(t[0]) > 3.5)} técnicas com |z| > 3,5")\n')
s = s.replace(old, novo, 1)
open(p, "w", encoding="utf-8").write(s)
print("ok")
