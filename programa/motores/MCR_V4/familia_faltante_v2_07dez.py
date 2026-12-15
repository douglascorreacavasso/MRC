# -*- coding: utf-8 -*-
"""MCR · família "ÚLTIMO FALTANTE v2" (Claude, 07/12/2026; continua a varredura divergente que o GPT/Codex deixou em ferramentas/mcr_ultimo_faltante_varredura_divergente.py):
nos concursos em que um grupo de 36 pegou 5 das 6, qual das 24 dezenas de fora faltou? Métodos novos (votos, Bayes ingênuo, regressão ridge em técnicas/classes/dados do sorteio/tudo,
eco do faltante, comitê) e SELETORES (adaptativo e por regime) que escolhem o método só com os casos anteriores; régua do acaso refazendo todo o pipeline em mundos com o faltante sorteado
entre as 24. Código e resultado: FALTANTE_DIVERGENTE_07DEZ\ (faltante_v2.py -> RESULTADO_V2*.json). Esta família LÊ o resultado guardado. Só passa se a chance do melhor método entre todos for <= 1%. Fora do Nerael."""
import glob, json, os

PASTA = r"E:/PROJETOS/MCR - padro de dados massivos/FALTANTE_DIVERGENTE_07DEZ"


def rodar(d, cad, corte):
    out = []
    for arq in sorted(glob.glob(os.path.join(PASTA, "RESULTADO_V2*.json"))):
        r = json.load(open(arq, encoding="utf-8"))
        g = r.get("grupo", "36_diversidade"); pmax = r["max_entre_metodos"]["z_top3"]["p"]
        for m, v in r["real"].items():
            p = r["por_metodo_p"][m]["z_top3"]
            h = dict(id=f"faltante_v2:{g}:{m}", familia="faltante_v2", z_treino=v["z_top3"], z_teste=v["z_posto"], passou=bool(p <= 0.01 and pmax <= 0.01),
                     p_desalinhado=p, top1=v["top1"], top3=v["top3"], top5=v["top5"], posto_medio=v["posto_medio"], casos=r["validacao"])
            if cad is not None:
                cad.anotar(h)
            out.append(h)
    return out
