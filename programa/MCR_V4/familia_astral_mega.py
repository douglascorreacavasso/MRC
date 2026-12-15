# -*- coding: utf-8 -*-
"""MCR · família "ASTRAL DA MEGA" (Claude, 06/12/2026; método explicado pelo doug): mapa natal da Mega (11/03/1996) + 12 signos nascidos no mesmo ano e lugar,
sinastria financeira sob o céu de cada sorteio, papéis A (melhor cruzado), B (melhor sozinho), C (pior cruzado), D (pior sozinho) e E (números dos signos em
receitas dinâmicas + conjuntos diretos), régua do acaso por deslocamento circular que refaz a procura, teste cego em janelas de 10 concursos e períodos micro/grandes.
Código e resultado: ASTRAL_X_MEGA\MAPA_SORTE_06DEZ\ (analisar_sinastria.py -> sinastria_resultado.json). Esta família LÊ o resultado guardado (rodar o
script leva ~40 s; defina MCR_ASTRAL_REFAZER=1 para refazer). Só abre se a pasta analisada tiver os sorteios até o 3.000 ou mais. Fora do Nerael."""
import json, os, subprocess

PASTA = r"E:/PROJETOS/MCR - padro de dados massivos/ASTRAL_X_MEGA/MAPA_SORTE_06DEZ"
PY = r"C:/Users/Douglas/Downloads/ARCH-NEURAL 3D-MNLS v3/.venv/Scripts/python.exe"


def rodar(d, cad, corte):
    if len(d.get('sorteios', {})) < 3000:
        return []
    arq = os.path.join(PASTA, "sinastria_resultado.json")
    if os.environ.get("MCR_ASTRAL_REFAZER") == "1" or not os.path.exists(arq):
        subprocess.run([PY, "-X", "utf8", "-I", os.path.join(PASTA, "analisar_sinastria.py")], cwd=PASTA, check=True, capture_output=True)
    r = json.load(open(arq, encoding="utf-8"))
    out = []
    m, a = r["maximo"], r["andada_positiva"]
    out.append(dict(id="astral_mega:maximo_das_receitas", familia="astral_mega", z_treino=m["z"], z_teste=0.0, passou=bool(m["chance"] <= 0.01), p_desalinhado=m["chance"], hipoteses=r["hipoteses"], nulo_media=m["nulo_media"]))
    out.append(dict(id="astral_mega:andada_10_em_10", familia="astral_mega", z_treino=a["z"], z_teste=a["z"], passou=bool(a["chance"] <= 0.01), p_desalinhado=a["chance"], janelas=a["janelas"]))
    out.append(dict(id="astral_mega:ultimos_10_sem_olhar", familia="astral_mega", z_treino=r["ultimos_10"]["z_no_passado"], z_teste=r["ultimos_10"]["z"], passou=False, regra=r["ultimos_10"]["regra"]))
    p = r["periodos"]
    out.append(dict(id="astral_mega:periodos_micro_e_grandes", familia="astral_mega", z_treino=p["maior_forca"], z_teste=0.0, passou=bool(p["chance"] <= 0.01), p_desalinhado=p["chance"], periodo=p["periodo"]))
    for pp in r["por_papel"]:
        out.append(dict(id=f"astral_mega:papel_{pp['papel'][0]}:{pp['nome']}", familia="astral_mega", z_treino=pp["z_total"], z_teste=pp["z_teste"], passou=False))
    for h in out:
        if cad is not None:
            cad.anotar(h)
    return out
