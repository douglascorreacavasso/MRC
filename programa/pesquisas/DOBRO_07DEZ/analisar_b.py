# -*- coding: utf-8 -*-
import json, glob, numpy as np, sys
import base
nomes = json.load(open(base.SAIDA/"B_nomes.json", encoding="utf-8"))
cat = json.load(open(base.SAIDA/"B_catalogo.json", encoding="utf-8"))
mundos = sorted(int(f.split("_Z_")[1].split(".")[0]) for f in map(str, base.SAIDA.glob("B_Z_*.npy")))
Z = {i: np.load(base.SAIDA/f"B_Z_{i}.npy") for i in mundos}
C = {i: json.load(open(base.SAIDA/f"B_comite_{i}.json")) for i in mundos}
def resumo(z, com):
    zr = z[:, 0]; z20 = z[:, 3]
    i1 = np.argmax(np.abs(z[:, 4]))                    # melhor |z| na 1ª metade
    teste = float(np.sign(z[i1, 4]) * z[i1, 5])        # mesmo sinal, na 2ª metade
    return dict(max_abs_rs=float(np.abs(zr).max()), max_rs=float(zr.max()), max_abs_z20=float(np.abs(z20).max()),
                n2=int((np.abs(zr) > 2).sum()), n3=int((np.abs(zr) > 3).sum()),
                treino_teste=teste, comite_max=max(r["z_rs"] for r in com), comite_max_abs=max(abs(r["z_rs"]) for r in com),
                comite_ult10_melhor=max(r["ult10_h6"] for r in com))
res = {i: resumo(Z[i], C[i]) for i in mundos}
real = res[0]; nulos = [res[i] for i in mundos if i != 0]
print("mundos ao acaso:", len(nulos), "| técnicas:", len(nomes))
out = {"n_tecnicas": len(nomes), "n_nulos": len(nulos), "real": real, "p": {}, "nulos": nulos}
for k in real:
    v = [n[k] for n in nulos]
    p = (1 + sum(x >= real[k] for x in v)) / (1 + len(v))
    out["p"][k] = p
    print(f"{k:22s} real {real[k]:8.2f} | acaso média {np.mean(v):7.2f} máx {np.max(v):7.2f} | chance de o acaso igualar: {p:.3f}")
z = Z[0]; idx = np.argsort(-np.abs(z[:, 0]))[:25]
top = []
for i in idx:
    top.append(dict(nome=nomes[i], familia=cat[i]["familia"], z_rs=float(z[i, 0]), z6=float(z[i, 1]), z10=float(z[i, 2]), z20=float(z[i, 3]),
                    h1=float(z[i, 4]), h2=float(z[i, 5]), ult10_z=float(z[i, 6]), ult10_h6=int(z[i, 7])))
    print(f"{nomes[i][:70]:70s} z_rs {z[i,0]:+.2f} z20 {z[i,3]:+.2f} | 1ªmetade {z[i,4]:+.2f} 2ªmetade {z[i,5]:+.2f} | últimos10: {int(z[i,7])} acertos top6")
out["top"] = top
# por família: máximo |z|, comparado com a média dos máximos do acaso
fam = {}
for i, c in enumerate(cat):
    fam.setdefault(c["familia"], []).append(i)
fr = {}
for f, ids in fam.items():
    mr = float(np.abs(z[ids, 0]).max())
    mn = [float(np.abs(Z[w][ids, 0]).max()) for w in mundos if w != 0]
    fr[f] = dict(n=len(ids), max_abs_rs=mr, acaso_media=float(np.mean(mn)), acaso_max=float(np.max(mn)), p=(1 + sum(x >= mr for x in mn)) / (1 + len(mn)))
    print(f"{f:14s} n={len(ids):5d} máx|z_rs| {mr:5.2f}  acaso {np.mean(mn):5.2f} (máx {np.max(mn):5.2f})  p={fr[f]['p']:.3f}")
out["familias"] = fr
com = sorted(C[0], key=lambda r: -r["z_rs"])[:5]
out["comite_top"] = com
for r in com: print("comitê", r)
json.dump(out, open(base.SAIDA/"B_resumo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
