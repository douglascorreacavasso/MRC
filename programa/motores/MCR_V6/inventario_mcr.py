# -*- coding: utf-8 -*-
"""MCR · INVENTÁRIO POR PROVA (Claude, 22/11/2026). Em vez de "dizer" que uma técnica existe, planta o padrão e mede se o MCR o acha.
 - v6: cada sonda roda R vezes com o padrão plantado (taxa de acerto) e R vezes só no ruído (taxa de ALARME FALSO de qualquer ferramenta).
 - v5 (antes): a mesma sonda dada ao mcr5.py (versão anterior) por tabela CSV; critério GENEROSO (basta o v5 citar a coluna plantada).
Uso: python inventario_mcr.py --saida <pasta> [--R 6] [--so v6|v5|multimodal]"""
import argparse
import json
import multiprocessing as mp
import os
import sys
import tempfile
import time
import warnings

warnings.filterwarnings("ignore")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "MCR_V4"))
import mcr6
import mcr6_crivo as CR
import mcr6_extratores as EX
import sondas


def _uma(args):
    nome, i, plantado, semente = args
    g, c = sondas.SONDAS[nome]
    rng = np.random.default_rng(semente)
    X, nm, ex = g(rng, plantado)
    res = mcr6.rodar_matriz(X, nm, np.random.default_rng(semente + 1), alvo=ex.get("alvo"))
    ach = [a for a in mcr6._achados(res)]
    return nome, plantado, bool(c(res, ex)), len(ach), [a["ferramenta"] for a in ach]


def rodar_v6(R, pool):
    tarefas = []
    for ni, nome in enumerate(sondas.SONDAS):
        for i in range(R):
            for plantado in (True, False):
                tarefas.append((nome, i, plantado, 1000 * ni + 10 * i + (3 if plantado else 7)))
    saidas = pool.map(_uma, tarefas, chunksize=1)
    resumo = {}
    for nome, plantado, ok, n_ach, ferrs in saidas:
        r = resumo.setdefault(nome, dict(acertos=0, plantados=0, alarmes=0, controles=0, ferramentas_alarme=[]))
        if plantado:
            r["plantados"] += 1
            r["acertos"] += ok
        else:
            r["controles"] += 1
            r["alarmes"] += n_ach > 0
            r["ferramentas_alarme"] += ferrs
    return resumo


def rodar_v5(saida):
    """a MESMA sonda dada ao mcr5.py (CSV em pasta). critério generoso: o v5 cita a coluna plantada em algum achado"""
    import mcr5
    colunas = {"relação com atraso": ["c02", "c05"], "mesmo desenho": ["c03"], "ritmo de 7": ["c04"], "sequência de eventos": ["c01", "c04", "c07"], "grupos de colunas": ["c01", "c02", "c03", "c04"],
               "fator oculto": ["c01", "c02", "c03"], "soma de dois ciclos": ["c03"], "previsão": ["c02"], "relação em U": ["c01", "c02"], "fórmula com produto": ["c01", "c02", "c12"],
               "coluna duplicada": ["c06", "c08"], "ritmo das rajadas": ["c05"]}
    out = {}
    for ni, (nome, (g, c)) in enumerate(sondas.SONDAS.items()):
        rr = {}
        for plantado in (True, False):
            rng = np.random.default_rng(1000 * ni + (3 if plantado else 7))
            X, nm, ex = g(rng, plantado)
            pasta = tempfile.mkdtemp(prefix="sonda_v5_")
            with open(os.path.join(pasta, "tabela.csv"), "w", encoding="utf-8") as f:
                f.write(";".join(nm) + "\n")
                for lin in X:
                    f.write(";".join(f"{v:.5f}" for v in lin) + "\n")
            try:
                rel, a = mcr5.rodar(pasta, os.path.join(saida, f"v5_{ni}_{int(plantado)}"))
                texto = json.dumps({k: v for k, v in a.items() if k != "abertas"}, ensure_ascii=False, default=str)
                chave = next(k for k in colunas if k in nome)
                citou = [col for col in colunas[chave] if col in texto]
                n_ach = sum(len(v) for k, v in a.items() if isinstance(v, list))
                rr[plantado] = dict(citou=citou, achados=n_ach, achou=len(citou) >= max(1, len(colunas[chave]) // 2))
            except Exception as ex_:
                rr[plantado] = dict(erro=f"{type(ex_).__name__}: {ex_}", achou=False, achados=0)
        out[nome] = dict(plantado=rr[True], controle=rr[False])
    return out


def rodar_multimodal(R=4):
    out = {}
    rng0 = np.random.default_rng(5)

    def imagem(plantado, rng):
        import cv2
        g = cv2.GaussianBlur(rng.standard_normal((128, 128)).astype(np.float32), (0, 0), 1.5) * 20 + 120
        if plantado:
            m = np.zeros((22, 22), np.float32)
            cv2.line(m, (2, 2), (19, 19), 1, 2)
            cv2.line(m, (2, 19), (19, 2), 1, 2)
            cv2.circle(m, (11, 11), 5, 1, 2)
            for (y, x, esc, br) in ((10, 10, 1.0, 90), (60, 90, 1.0, 70), (90, 30, 0.7, 80)):
                mm = m if esc == 1.0 else cv2.resize(m, None, fx=esc, fy=esc)
                h, w = mm.shape
                g[y:y + h, x:x + w] += mm * br
        return g

    def audio(plantado, rng, sr=16000, seg=10):
        y = rng.standard_normal(sr * seg) * 0.05
        if plantado:
            t = np.arange(int(sr * 0.12)) / sr
            golpe = np.sin(2 * np.pi * 90 * t) * np.exp(-t * 35) * 0.9
            for k in range(0, seg * 2):
                p = int((k * 0.5 + rng.normal(0, 0.01)) * sr)
                if 0 <= p < len(y) - len(golpe):
                    y[p: p + len(golpe)] += golpe
        return y, sr

    def video(plantado, rng, n=220, lado=48):
        Q = []
        for t in range(n):
            q = rng.normal(100, 6, (lado, lado, 3))
            if plantado and t % 12 == 0:
                q += 35
            x = int(rng.integers(0, lado - 8))                      # quadrado em posição ALEATÓRIA (sem ciclo escondido no controle)
            q[20:28, x:x + 8] += 60
            Q.append(np.clip(q, 0, 255))
        return Q

    for nome, fn in (("imagem: o mesmo desenho repetido, um deles menor", "img"), ("áudio: batida de 0,5 em 0,5 s escondida em ruído", "aud"), ("vídeo: clarão a cada 12 quadros", "vid")):
        ac = al = 0
        for i in range(R):
            for plantado in (True, False):
                rng = np.random.default_rng(300 + i + (0 if plantado else 50))
                if fn == "img":
                    g = imagem(plantado, rng)
                    achados = EX.motivos_2d(g, np.random.default_rng(i)) + EX.simetria_2d(g, np.random.default_rng(i))
                    ok = any(a["ferramenta"] == "motivos_2d" for a in achados)
                    n_alarme = len(achados)
                elif fn == "aud":
                    X, nm, _ = EX.extrair_audio(audio(plantado, rng))
                    res = mcr6.rodar_matriz(X, nm, np.random.default_rng(i), so={"ciclos_multiescala", "perfil_matriz"}, ordem_ar=8)
                    ach = mcr6._achados(res)
                    ok = any(a["ferramenta"] == "ciclos_multiescala" and a["detalhes"]["periodo"] % 25 in (0, 1, 24) for a in ach)
                    n_alarme = len(ach)
                else:
                    X, nm, _ = EX.extrair_video(video(plantado, rng))
                    res = mcr6.rodar_matriz(X, nm, np.random.default_rng(i), so={"ciclos_multiescala", "perfil_matriz"}, ordem_ar=8)
                    ach = mcr6._achados(res)
                    ok = any(a["ferramenta"] == "ciclos_multiescala" and a["detalhes"]["periodo"] % 12 == 0 for a in ach)
                    n_alarme = len(ach)
                if plantado:
                    ac += ok
                else:
                    al += n_alarme > 0
        out[nome] = dict(acertos=ac, plantados=R, alarmes=al, controles=R)
    return out


def rodar_bateria(R=20):
    justa = diferente = 0
    for i in range(R):
        rng = np.random.default_rng(900 + i)
        S = np.array([np.sort(rng.choice(60, 6, replace=False) + 1) for _ in range(1500)])
        justa += CR.bateria_acaso(S, rng=rng)["veredito"].startswith("DIFERE")
        peso = np.ones(60)
        peso[6] = 1.25
        peso /= peso.sum()
        S2 = np.array([np.sort(rng.choice(60, 6, replace=False, p=peso) + 1) for _ in range(1500)])
        diferente += CR.bateria_acaso(S2, rng=rng)["veredito"].startswith("DIFERE")
    return dict(loterias=R, alarme_falso_em_loterias_justas=justa, acertos_em_loterias_viciadas=diferente)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--R", type=int, default=6)
    ap.add_argument("--so", default="v6,v5,multimodal,bateria")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    t0 = time.time()
    res = dict(versao="inventario_mcr_22nov", R=a.R)
    if "v6" in a.so:
        with mp.Pool(a.procs) as pool:
            res["v6"] = rodar_v6(a.R, pool)
        print("v6 pronto", round(time.time() - t0), "s", flush=True)
    if "v5" in a.so:
        res["v5"] = rodar_v5(a.saida)
        print("v5 pronto", round(time.time() - t0), "s", flush=True)
    if "multimodal" in a.so:
        res["multimodal"] = rodar_multimodal(max(3, a.R // 2))
        print("multimodal pronto", round(time.time() - t0), "s", flush=True)
    if "bateria" in a.so:
        res["bateria_acaso"] = rodar_bateria()
        print("bateria pronta", round(time.time() - t0), "s", flush=True)
    res["segundos"] = round(time.time() - t0)
    json.dump(res, open(os.path.join(a.saida, "inventario_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("PRONTO", res["segundos"], "s")
