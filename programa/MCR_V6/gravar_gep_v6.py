# -*- coding: utf-8 -*-
r"""Grava no GEP do MCR (E:\NERAEL_GEP\mcr.gep.sqlite) o que o MCR v6 aprendeu sobre as próprias ferramentas: um nó por ferramenta, uma variável com a taxa de
reencontro medida (poder) e a de alarme falso, e a regra "limite do MCR: efeito fraco escapa". Infraestrutura do Claude (origem claude_infraestrutura)."""
import json
import sys

sys.path.insert(0, r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS")
from gep import GEP

INV = r"E:\PROJETOS\MCR - padro de dados massivos\INVENTARIO_22NOV\final25nov_b\inventario_resultado.json"
O = "claude_infraestrutura"
FERRAMENTA_DA_SONDA = {
    "relação com atraso": "direcao_causal", "mesmo desenho com escala": "perfil_matriz", "mesmo desenho, FORTE": "perfil_matriz", "ritmo de 7": "ciclos_multiescala",
    "sequência de eventos": "episodios", "grupos de colunas": "grupos", "fator oculto": "fatores_latentes", "soma de dois ciclos": "decompor_ciclos", "previsão": "previsao_conformal",
    "relação em U": "mic_relacoes", "fórmula com produto": "gerar_variaveis_beam", "coluna duplicada": "fontes_papeis", "ritmo das rajadas": "padrao_de_padrao"}

inv = json.load(open(INV, encoding="utf-8"))
g = GEP("mcr", r"E:\NERAEL_GEP\mcr.gep.sqlite", versao_programa="MCR_V6_25nov", autor="claude_infraestrutura")
regra = g.no("regra_achado_so_vale_se_vence_o_acaso_da_familia", "regra: achado só vale se a busca inteira em substitutos não acha igual (máximo da família)", tipo="regra", camada="regras", origem=O)
limite = g.no("limite_efeito_fraco_escapa", "limite medido: padrão fraco demais não se separa do acaso (nem pelo MCR nem por modelo de linguagem)", tipo="regra", camada="regras", origem=O)
n = 0
for nome, v in inv["v6"].items():
    chave = next((f for k, f in FERRAMENTA_DA_SONDA.items() if k in nome), None)
    if not chave:
        continue
    no = g.no("ferramenta_" + chave, f"ferramenta v6: {chave}", tipo="procedimento", camada="ferramentas", origem=O, fatos={"arquivo": r"E:\PROJETOS\MCR - padro de dados massivos\MCR_V6"})
    g.variavel(f"poder_{chave}_{n}", round(v["acertos"] / max(1, v["plantados"]), 3), minimo=0.0, maximo=1.0, unidade="taxa de reencontro", de=no, origem=O)
    g.variavel(f"alarme_falso_{chave}_{n}", round(v["alarmes"] / max(1, v["controles"]), 3), minimo=0.0, maximo=1.0, unidade="controles com alarme", de=no, origem=O)
    g.aresta(no, regra, "usa", 1.0, origem=O)
    g.aresta(no, limite, "parte_de", 0.5, origem=O)
    n += 1
g.episodio(entrada="25/11: inventário por prova do MCR v6", nos=[regra, limite])
g.fechar()
print("GEP v6 gravado:", n, "ferramentas")
