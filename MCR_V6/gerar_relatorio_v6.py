# -*- coding: utf-8 -*-
r"""Gera o RELATORIO.md do MCR v6 a partir de INVENTARIO_22NOV\final25nov_b\inventario_resultado.json e conserta o atalho em Feedbacks."""
import json
import os

B = r"E:\PROJETOS\MCR - padro de dados massivos"
SAIDA = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\25NOV_mcr_v6_ferramentas"
d = json.load(open(B + r"\INVENTARIO_22NOV\final25nov_b\inventario_resultado.json", encoding="utf-8"))
L = ["# MCR v6: ferramentas de padrão para qualquer massa de dados (25/11/2026)", "",
     "Claude (infraestrutura minha, fora do Nerael, sem modelo de IA dentro). Código: `" + B + r"\MCR_V6`. Usar: `mcr6.py --pasta X --saida Y` (automático) ou com `--pista COLUNA:INI:FIM` / `--foco` (dirigido).", "",
     "## Medido por prova (padrão plantado × só ruído, %d repetições)" % d["R"], "",
     "| Padrão plantado | v6 achou | alarme falso | v5 de antes (critério generoso) |", "|---|---|---|---|"]
for k, v in d["v6"].items():
    v5 = d["v5"].get(k, {})
    a = ("achou" if v5.get("plantado", {}).get("achou") else "não achou") + (" (alarme no controle)" if v5.get("controle", {}).get("achou") else "")
    L.append(f"| {k} | {v['acertos']} de {v['plantados']} | {v['alarmes']} de {v['controles']} | {a} |")
tot = sum(v["alarmes"] for v in d["v6"].values())
n = sum(v["controles"] for v in d["v6"].values())
L += ["", f"Alarme falso em qualquer ferramenta nos controles: {tot} de {n}.", "", "## Imagem, áudio e vídeo (sinais sintéticos)", "", "| Teste | achou | alarme falso |", "|---|---|---|"]
for k, v in d["multimodal"].items():
    L.append(f"| {k} | {v['acertos']} de {v['plantados']} | {v['alarmes']} de {v['controles']} |")
b = d["bateria_acaso"]
L += ["", f"Bateria do acaso: {b['alarme_falso_em_loterias_justas']} alarme falso em {b['loterias']} loterias justas; {b['acertos_em_loterias_viciadas']} acertos em {b['loterias']} viciadas (poder baixo).", "",
      "## Defeitos achados e corrigidos pelo próprio inventário",
      "- Perfil de matriz: o substituto da coluna com padrão forte inflava a régua e escondia o padrão (0 de 6 passou para 6 de 6, também no forte).",
      "- Grupos de colunas: deslocamentos de passo fixo subamostravam a régua (alarme falso de cerca de 8% passou para cerca de 0,5%).", "",
      "## O que falta",
      "- Áudio e vídeo dão alarme falso no ruído (precisam de régua própria); imagem não achou o desenho repetido.",
      "- Telas do v6; teste contra o Fable com gabarito lacrado; arquivos reais do doug.",
      "- Documento de domingo: seção \"15 – MCR v6: ferramentas de padrão...\" acrescentada em 25/11 (backup em E:\\BACKUPS_CLAUDE\\LISTA_DOMINGO_antes_mcr_v6_25nov.docx).",
      "- SUTIL: famílias F9 a F14 ligadas, 19 de 19 testes; GEP: E:\\NERAEL_GEP\\mcr.gep.sqlite."]
os.makedirs(SAIDA, exist_ok=True)
open(SAIDA + r"\RELATORIO.md", "w", encoding="utf-8").write("\n".join(L))

p = r"C:\Users\Douglas\Downloads\Feedbacks\_montar\montar_feedbacks.py"
s = open(p, encoding="utf-8").read()
ini = s.index('   ("MCR v6 ferramentas de padrao - RELATORIO (25.11)"')
fim = s.index("\n", ini) + 1
certo = ('   ("MCR v6 ferramentas de padrao - RELATORIO (25.11)", R + r"\\25NOV_mcr_v6_ferramentas\\RELATORIO.md", '
         '"o mais novo: 14 ferramentas para qualquer massa de dados, medidas por padrão plantado; documento de domingo atualizado"),\n').replace("r\"\\\\", "r\"\\").replace("\\\\RELATORIO", "\\RELATORIO")
open(p, "w", encoding="utf-8").write(s[:ini] + certo + s[fim:])
print("ok")
