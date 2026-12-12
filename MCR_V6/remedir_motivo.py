# remede só as 2 sondas do desenho depois do conserto da régua (R=6) e atualiza inventario_resultado.json
import sys, json, warnings, multiprocessing as mp
warnings.filterwarnings("ignore")
sys.path.insert(0, ".")
import numpy as np, sondas, mcr6
ALVO = [k for k in sondas.SONDAS if "mesmo desenho" in k]

def uma(a):
    nome, i, plant = a
    g, c = sondas.SONDAS[nome]
    rng = np.random.default_rng(5000 + i * 10 + (3 if plant else 7)); X, nm, ex = g(rng, plant)
    res = mcr6.rodar_matriz(X, nm, np.random.default_rng(i), alvo=ex.get("alvo"))
    ach = mcr6._achados(res)
    return nome, plant, bool(c(res, ex)), [a["ferramenta"] for a in ach]

if __name__ == "__main__":
    tarefas = [(n, i, p) for n in ALVO for i in range(6) for p in (True, False)]
    out = [uma(a) for a in tarefas]
    arq = "../INVENTARIO_22NOV/final25nov/inventario_resultado.json"
    d = json.load(open(arq, encoding="utf-8"))
    for n in ALVO:
        r = dict(acertos=0, plantados=0, alarmes=0, controles=0, ferramentas_alarme=[], nota="remedido depois do conserto da régua do perfil de matriz (25/11)")
        for nome, plant, ok, f in out:
            if nome != n: continue
            if plant: r["plantados"] += 1; r["acertos"] += ok
            else: r["controles"] += 1; r["alarmes"] += len(f) > 0; r["ferramentas_alarme"] += f
        d["v6"][n] = r
    json.dump(d, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("remedido", {n: (d["v6"][n]["acertos"], d["v6"][n]["alarmes"]) for n in ALVO})

