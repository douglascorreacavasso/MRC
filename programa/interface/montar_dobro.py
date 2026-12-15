# -*- coding: utf-8 -*-
"""Monta dados_dobro.js (tela 'Dobro 07/12' do APP_V3) a partir dos resultados medidos. Claude, 07/12/2026. Só lê; nada é inventado."""
import json, os
AQUI = os.path.dirname(os.path.abspath(__file__)); MCR = os.path.dirname(AQUI)
PESQUISAS = os.path.join(MCR, "pesquisas") if os.path.isdir(os.path.join(MCR, "pesquisas")) else MCR
DB = os.path.join(PESQUISAS, "DOBRO_07DEZ"); FD = os.path.join(PESQUISAS, "FALTANTE_DIVERGENTE_07DEZ")
J = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
R = J(DB, "RESULTADO_DOBRO.json"); R["B"].pop("nulos", None)
conf = J(DB, "conferencia_3095.json"); prev = J(DB, "PREVISAO_3096_CONGELADA.json")
V = J(FD, "RESULTADO_V2.json"); W = J(FD, "PESOS_AO_VIVO.json")
V["pesos"] = {**W, "classes_ordem": None}
V["signos"] = ["Áries", "Touro", "Gêmeos", "Câncer", "Leão", "Virgem", "Libra", "Escorpião", "Sagitário", "Capricórnio", "Aquário", "Peixes"]
V.pop("holdout_casos", None)
conj = [
    dict(nome="Previsão congelada do 3096 (jogos de 6)", itens=[dict(nome=l["nome"], dezenas=l["jogo6"]) for l in prev["linhas"]]),
    dict(nome="Previsão congelada do 3096 (grupos de 20)", itens=[dict(nome=l["nome"], dezenas=l["grupo20"]) for l in prev["linhas"]]),
    dict(nome="Palpites do 3095 (jogos)", itens=[dict(nome=p["nome"], dezenas=p["dezenas"]) for p in conf["palpites"]]),
    dict(nome="Grupos de 20 do 3095", itens=[dict(nome=g["nome"], dezenas=g["dezenas"]) for g in conf["grupos"]]),
]
leitura = ("Mais de 2.000 técnicas, 115 milhões de fórmulas e 251 mil receitas depois, nada passa da régua do acaso com folga: o melhor de cada bloco fica no que o acaso acha procurando entre tantas hipóteses "
           "(a régua refaz toda a procura em mundos sorteados). Fica registrado como pista fraca, sem rótulo automático, o que repete; a prova é a previsão congelada do 3096 e os próximos concursos.")
out = dict(resumo=R, conjuntos=conj, faltante=V, leitura=leitura)
open(os.path.join(AQUI, "dados_dobro.js"), "w", encoding="utf-8").write("window.MCR_DOBRO=" + json.dumps(out, ensure_ascii=False) + ";\n")
print("ok", os.path.getsize(os.path.join(AQUI, "dados_dobro.js")))
