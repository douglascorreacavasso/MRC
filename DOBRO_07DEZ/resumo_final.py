# -*- coding: utf-8 -*-
"""Junta tudo (B, fantasmas, receitas novas e antigas) em RESULTADO_DOBRO.json, com a régua do acaso."""
import json, glob, os
import numpy as np
import base

S = base.SAIDA
out = {"gerado": "07/12/2026", "concursos": 3095}
# ---- B
B = json.load(open(S / "B_resumo.json", encoding="utf-8"))
out["B"] = B
# ---- fantasmas
g = json.load(open(S / "ghost_resultado.json", encoding="utf-8"))
out["ghost"] = {k: dict(n_formulas=v["n_formulas"], max_hits=v["max_hits_60"], z_max=v["z_max_60"], nulos_max=sorted(x["max60"] for x in v["nulos"]),
                         p=v["p_max_60"], treino_teste_z=v["treino_melhor"]["z_teste"], p_treino_teste=v["p_treino_teste"], top=v["top"][:5]) for k, v in g.items()}
out["ghost_total_formulas"] = int(sum(v["n_formulas"] for v in g.values()))
# ---- A novas
OPS = ["soma", "dif", "prod", "max", "min", "cond"]
sp = json.load(open(S / "A_novas_specs.json"))
ks, specs = sp["chaves"], sp["specs"]
Z = np.load(S / "A_novas_Z_0.npy")
a = np.abs(Z[:, 0])


def desc(i):
    its, lg, op = specs[i]
    parts = []
    for q in range(4):
        if its[q] < 0: break
        s, tr, w, ag = ks[its[q]]
        parts.append(f"{ag}({tr}({s}), janela {w}) atraso {lg[q]}")
    return " | ".join(f"{p} [{OPS[op[k]]}]" if k < len(parts) - 1 else p for k, p in enumerate(parts))


graus = np.array([sum(1 for x in sp_[0] if x >= 0) for sp_ in specs])
A = dict(n=int(len(Z)), max_abs=float(a.max()), n3=int((a > 3).sum()), n35=int((a > 3.5).sum()), n4=int((a > 4).sum()),
         por_grau={int(gr): dict(n=int((graus == gr).sum()), max_abs=float(a[graus == gr].max())) for gr in (1, 2, 3, 4)},
         top=[dict(z_rs=float(Z[i, 0]), z6=float(Z[i, 1]), z20=float(Z[i, 3]), h1=float(Z[i, 4]), h2=float(Z[i, 5]), ult10_h6=int(Z[i, 7]), grau=int(graus[i]), receita=desc(i)) for i in np.argsort(-a)[:20]])
j = int(np.argmax(np.abs(Z[:, 4])))
A["melhor_1a_metade_na_2a"] = dict(z_1a=float(Z[j, 4]), z_2a=float(Z[j, 5] * np.sign(Z[j, 4])), receita=desc(j))
sub = [dict(max_abs=float(a[o::8].max()), n3=int((a[o::8] > 3).sum()), n35=int((a[o::8] > 3.5).sum()), n4=int((a[o::8] > 4).sum())) for o in range(8)]
A["subamostras_reais"] = sub
nul = []
for f in sorted(glob.glob(str(S / "A_novas_Z_*.npy"))):
    m = int(os.path.basename(f).split("_")[-1].split(".")[0])
    if m == 0: continue
    z = np.load(f)
    nul.append(dict(mundo=m, n=int(len(z)), max_abs=float(np.abs(z[:, 0]).max()), n3=int((np.abs(z[:, 0]) > 3).sum()), n35=int((np.abs(z[:, 0]) > 3.5).sum()), n4=int((np.abs(z[:, 0]) > 4).sum())))
A["nulos"] = nul
if nul:
    for k in ("max_abs", "n3", "n35", "n4"):
        ps = [(1 + sum(n[k] >= s_[k] for n in nul)) / (1 + len(nul)) for s_ in sub]
        A[f"p_{k}"] = float(np.mean(ps))
        A[f"nulo_media_{k}"] = float(np.mean([n[k] for n in nul])); A[f"real_media_sub_{k}"] = float(np.mean([s_[k] for s_ in sub]))
out["A_novas"] = A
# ---- A antigas
f = S / "A_antigas_Z_0.npy"
if f.exists():
    Za = np.load(f); aa = np.abs(Za[:, 0])
    aud = json.load(open(S / "A_antigas_auditoria.json", encoding="utf-8"))
    out["A_antigas"] = dict(auditoria=aud, executadas=int(len(Za)), max_abs=float(aa.max()), n3=int((aa > 3).sum()), n35=int((aa > 3.5).sum()),
                            melhor=dict(z_rs=float(Za[np.argmax(aa), 0]), z20=float(Za[np.argmax(aa), 3])))
    na = []
    for g_ in sorted(glob.glob(str(S / "A_antigas_Z_*.npy"))):
        m = int(os.path.basename(g_).split("_")[-1].split(".")[0])
        if m == 0: continue
        z = np.abs(np.load(g_)[:, 0]); na.append(dict(mundo=m, max_abs=float(z.max()), n3=int((z > 3).sum())))
    out["A_antigas"]["nulos"] = na
json.dump(out, open(S / "RESULTADO_DOBRO.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: (v if not isinstance(v, dict) else "…") for k, v in out.items()}, ensure_ascii=False)[:400])
print("A novas:", {k: A[k] for k in ("n", "max_abs", "n3", "n35", "n4")}, A.get("p_max_abs"), A.get("p_n3"))
if "A_antigas" in out:
    print("A antigas:", out["A_antigas"]["auditoria"]["stat"], out["A_antigas"]["max_abs"])
