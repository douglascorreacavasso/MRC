# -*- coding: utf-8 -*-
r"""Grava no GEP do MCR (E:\NERAEL_GEP\mcr.gep.sqlite) o que as famílias fantasma/agrupamentos aprenderam e gera o relatório em português.
Infraestrutura do Claude (origem claude_infraestrutura), não aprendizado autônomo do Nerael. Uso: python gravar_gep_e_relatorio.py"""
import json, os, sys
sys.path.insert(0, r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS")
from gep import GEP
BASE = r"E:\PROJETOS\MCR - padro de dados massivos"
EQ = json.load(open(os.path.join(BASE, "EQUACAO_FANTASMA_22NOV", "rodada1", "equacao_fantasma_resultado.json"), encoding="utf-8"))
AG = json.load(open(os.path.join(BASE, "AGRUPAMENTOS_22NOV", "rodada1", "agrupamentos_resultado.json"), encoding="utf-8"))
O = "claude_infraestrutura"
g = GEP("mcr", r"E:\NERAEL_GEP\mcr.gep.sqlite", versao_programa="MCR_V5+familias_22nov", autor="claude_infraestrutura")
fam_eq = g.no("familia_equacao_fantasma", "família: equação fantasma por período que se repete, com subvalores e mutação", tipo="procedimento", camada="familias", origem=O,
              fatos={"arquivo": BASE + r"\MCR_V4\familia_equacao_fantasma.py", "equacoes_geradas": EQ["real"]["equacoes_geradas"], "hipoteses_real": EQ["real"]["hipoteses_testadas"]})
fam_ag = g.no("familia_agrupamentos", "família: grupos de dezenas, classes e repetições por período, com crescimento do grupo", tipo="procedimento", camada="familias", origem=O,
              fatos={"arquivo": BASE + r"\MCR_V4\familia_agrupamentos.py", "hipoteses_real": AG["real"]["hipoteses_testadas"]})
regra_acaso = g.no("regra_so_vale_se_vence_o_acaso_inteiro", "regra: achado só vale se o procedimento inteiro rodado em Megas simuladas não acha igual", tipo="regra", camada="regras", origem=O)
g.aresta(fam_eq, regra_acaso, "usa", 1.0, origem=O); g.aresta(fam_ag, regra_acaso, "usa", 1.0, origem=O)
for nome, R, fam in (("equacao_fantasma", EQ, fam_eq), ("agrupamentos", AG, fam_ag)):
    a = R["acaso"]
    r = g.no(f"resultado_{nome}_mega_real", f"{nome}: Mega real vs {a['simuladas']} simuladas; passou no cego: real {a['passou_cego']['real']}, simuladas {a['passou_cego']['sims_com_algum']}",
             tipo="padrao", camada="resultados", origem=O, fatos={"acaso": a, "veredito": "nível do acaso" if not R["real"]["passou_cego"] else "candidato"})
    g.aresta(fam, r, "gera", 1.0, origem=O)
    for p in R["poder_plantadas"]:
        pass
    v = g.variavel(f"poder_{nome}_forca_minima_detectada", min([p["forca_no_periodo"] for p in R["poder_plantadas"] if p["achou_algo_no_cego"] >= 0.5 * p["sorteios_simulados"]] or [1.0]),
                   minimo=0.0, maximo=1.0, unidade="prob. no período", de=fam, origem=O)
ep = g.episodio(entrada="22/11: pedido do doug, fantasma estratégico e agrupamentos na Mega", nos=[fam_eq, fam_ag, regra_acaso])
g.fechar()
print("GEP gravado em E:/NERAEL_GEP/mcr.gep.sqlite")
