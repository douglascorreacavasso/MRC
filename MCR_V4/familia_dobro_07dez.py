# -*- coding: utf-8 -*-
"""MCR · família "DOBRO 07/12" (Claude, 07/12/2026; pedido do doug: ler o que o GPT acrescentou, achar melhorias e pôr o dobro de itens no MCR e recalcular tudo).
Lê DOBRO_07DEZ\\RESULTADO_DOBRO.json (código e saídas na mesma pasta): 2.031 técnicas "B" (baldes, sobrevivência, Markov, Hawkes, grafo, kNN, bolsa, Fourier,
complexidade, módulos, grade) com régua de 54 mundos ao acaso refazendo TODO o pipeline; 5 famílias de fórmulas afins/fantasmas (115,7 milhões) com
régua; 251.533 receitas novas da gramática sinal→transformação→janela→agregador→atraso→combinação (graus 1 a 4) com 12 mundos ao acaso; auditoria e
mapa das receitas antigas (100 mil do Codex). Cada item acima da régua do acaso só vira 'passou' se a chance de o acaso igualar for <= 1%.
Só abre se a pasta analisada tiver os sorteios até o 3.000 ou mais. Fora do Nerael."""
import json, os

PASTA = r"E:/PROJETOS/MCR - padro de dados massivos/DOBRO_07DEZ"


def rodar(d, cad, corte):
    if len(d.get('sorteios', {})) < 3000:
        return []
    arq = os.path.join(PASTA, "RESULTADO_DOBRO.json")
    if not os.path.exists(arq):
        return []
    r = json.load(open(arq, encoding="utf-8"))
    out = []
    B = r.get("B", {})
    out.append(dict(id="dobro_07dez:B_2031_tecnicas", familia="dobro_07dez", z_treino=float(B.get("real", {}).get("max_abs_rs", 0.0)), z_teste=0.0,
                    passou=bool(B.get("p", {}).get("max_abs_rs", 1.0) <= 0.01), p_desalinhado=B.get("p", {}).get("max_abs_rs"), n_tecnicas=B.get("n_tecnicas")))
    for k, v in r.get("ghost", {}).items():
        out.append(dict(id=f"dobro_07dez:fantasma_afim_{k}", familia="dobro_07dez", z_treino=float(v.get("z_max", 0.0)), z_teste=float(v.get("treino_teste_z", 0.0)),
                        passou=bool((v.get("p") or 1.0) <= 0.01), p_desalinhado=v.get("p"), n_formulas=v.get("n_formulas")))
    A = r.get("A_novas")
    if A:
        out.append(dict(id="dobro_07dez:A_251mil_receitas_novas", familia="dobro_07dez", z_treino=float(A["max_abs"]), z_teste=float(A["melhor_1a_metade_na_2a"]["z_2a"]),
                        passou=bool((A.get("p_max_abs") or 1.0) <= 0.01), p_desalinhado=A.get("p_max_abs"), n=A["n"]))
    Aa = r.get("A_antigas")
    if Aa:
        out.append(dict(id="dobro_07dez:A_receitas_antigas_mapeadas", familia="dobro_07dez", z_treino=float(Aa["max_abs"]), z_teste=0.0, passou=False, n=Aa.get("executadas")))
    for h in out:
        if cad is not None:
            cad.anotar(h)
    return out
