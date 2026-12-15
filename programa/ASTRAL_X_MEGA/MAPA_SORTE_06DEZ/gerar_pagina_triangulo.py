# -*- coding: utf-8 -*-
"""Página de avaliação do TRIÂNGULO DE RASTREIO ASTRAL (06/12/2026). Claude."""
import html, json, os
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\06DEZ_mcr_mapa_astral_sorte"
R = json.load(open(os.path.join(AQUI, "triangulo_resultado.json"), encoding="utf-8"))
e = html.escape
f2 = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
itens = []
def item(i, t, c):
    itens.append(f'<div class="item" data-id="{i}"><h2>{t}</h2>{c}</div>')
ZS = {"sol": "signo do Sol", "asc": "signo do Ascendente"}
fmt = lambda v: " ".join(str(x).zfill(2) for x in v) if v else "nenhuma"

item("metodo", "0. O método do triângulo, como eu apliquei",
 """<p>Do jeito que você explicou, para <b>cada sorteio</b>: (1) o mapa do sorteio dá o <b>signo do sorteio</b>; (2) cruzo com os outros 11 signos <b>naquele dia</b> e acho o de <b>maior valor positivo</b>; (3) o de <b>maior valor negativo</b>; (4) o <b>terceiro elemento, que pode ou não existir</b>: os <b>números astronômicos</b> desses signos, postos em fórmula, batem com as dezenas sorteadas? Os números não vêm de uma tabela fixa: são calculados para cada dia e cada signo.</p>
<p><b>Como defini cada parte</b> (tudo fixado no código antes de olhar o resultado; é a minha leitura, e você pode corrigir):</p><ul>
<li><b>Signo do sorteio:</b> testei duas leituras, o signo do <b>Sol</b> e o signo do <b>Ascendente</b>, no mapa de 20:00 de Brasília, em São Paulo.</li>
<li><b>Valor do signo no dia:</b> geometria até o signo do sorteio (trígono +1, sextil +0,7, quadratura −1, oposição −1) mais metade da soma da natureza dos planetas que estão nele naquele dia (Júpiter +3, Vênus +2, Sol e Lua +1, Urano −1, Marte, Saturno e Plutão −2).</li>
<li><b>Números astronômicos de um signo:</b> a dezena de cada planeta dentro dele (a longitude dividida em 60 partes de 6°), o grau dentro do signo (1 a 30), a dezena do regente e o índice do signo. Mais as dezenas do Sol, da Lua, do Ascendente, do Meio do Céu e da Parte da Fortuna.</li>
<li><b>Fórmulas:</b> cada número sozinho e, para cada par de números, a soma, o produto (resto por 60) e a diferença. São 600 receitas por leitura do signo do sorteio, mais 10 conjuntos diretos (as dezenas dos signos T, P, N e as uniões). Cada receita produz uma dezena, esperado 0,1 acerto por sorteio.</li></ul>
<p>Sem contaminação: o mapa usa só data, hora e cidade; as receitas são fixas; nos testes cegos, cada escolha usa só o que veio antes.</p>""")

l = ""
for c in ("2926", "2927", "3094", "3095"):
    x = R["sol"]["exemplos"][c]
    l += f"<tr><td>{c}</td><td>{x['signo_do_sorteio']}</td><td>{x['positivo']}</td><td>{x['negativo']}</td><td>{fmt(x['numeros_P']['dezenas'])} (regente {x['numeros_P']['regente']})</td><td>{fmt(x['numeros_N']['dezenas'])} (regente {x['numeros_N']['regente']})</td><td>{fmt(x['sorteadas']) if x['sorteadas'] else 'ainda não saiu'}</td></tr>"
item("exemplos", "1. O triângulo de alguns sorteios (leitura pelo signo do Sol)",
 f"""<div class="tw"><table><tr><th>concurso</th><th>signo do sorteio</th><th>positivo</th><th>negativo</th><th>números do positivo</th><th>números do negativo</th><th>dezenas sorteadas</th></tr>{l}</table></div>
<p class="s">Os triângulos de todos os 3.095 sorteios estão no arquivo de apoio (rodando <code>analisar_triangulo.py</code>); triângulos mais comuns (positivo/negativo): {', '.join(f"{a} ({b})" for a, b in R['sol']['triangulos_mais_comuns'][:3])}.</p>""")

for k in ("sol", "asc"):
    r = R[k]
    top = "".join(f"<tr><td>{e(t['nome'])}</td><td>{t['z_total']}</td><td>{t['z_treino']}</td><td>{t['z_teste']}</td><td>{f2(t['media'], 4)} / {f2(t['esperado'], 4)}</td></tr>" for t in r["top"][:8])
    cj = "".join(f"<tr><td>{e(t['nome'])}</td><td>{t['z_total']}</td><td>{t['z_teste']}</td><td>{f2(t['media'], 3)} / {f2(t['esperado'], 3)}</td></tr>" for t in r["conjuntos_diretos"])
    a, m, u = r["andada_positiva"], r["maximo"], r["ultimos_10"]
    item("res_" + k, f"{2 if k == 'sol' else 3}. Resultado com o {ZS[k]} como signo do sorteio",
     f"""<p>{r['hipoteses']} hipóteses ({r['formulas']} fórmulas e {r['conjuntos']} conjuntos diretos), {r['concursos']:,} concursos.</p>
<p><b>Melhor de todas:</b> z {m['z']}. Em mundos ao acaso (os sorteios deslocados em círculo contra os mesmos mapas) o melhor entre {r['hipoteses']} dá em média {m['nulo_media']} (95%: {m['nulo_p95']}). <b>Chance de o acaso dar um melhor: {f2(m['chance'])}</b>.</p>
<p><b>Teste cego, 129 janelas de 10 concursos</b> (cada janela escolhe a receita só com o passado): {a['acertos']} acertos contra {a['esperado']} esperados; z {a['z']}; no acaso o z dessa conta é {a['nulo_media']} ± {a['nulo_dp']} (chance de dar mais que o nosso: {a['chance']}).</p>
<p><b>Os 10 concursos seguintes sem olhar</b> (3085 a 3094, receita escolhida com o passado até o 3084): <code>{e(u['regra'])}</code>, acertos por concurso {' '.join(str(x) for x in u['acertos'])}; esperado {u['esperado']}; z {u['z']}.</p>
<h3>As receitas de maior |z| (inclusive as negativas: "sai menos que o acaso")</h3>
<div class="tw"><table><tr><th>receita</th><th>z total</th><th>z treino</th><th>z teste</th><th>acertos / esperado por sorteio</th></tr>{top}</table></div>
<h3>O terceiro elemento direto: os números dos signos T, P e N como conjunto</h3>
<div class="tw"><table><tr><th>conjunto</th><th>z total</th><th>z teste</th><th>acertos / esperado por sorteio</th></tr>{cj}</table></div>""")

c1, c2 = R["sol"]["congelado_3095"], R["asc"]["congelado_3095"]
item("futuro", "4. Prova de verdade: o triângulo do concurso 3095 (hoje, 06/12, 20:00)",
 f"""<p>Registrado antes do sorteio, com a receita de maior z positivo em todo o passado: leitura pelo Sol <code>{e(c1['regra'])}</code> (z {c1['z_no_passado']}) dá a dezena <b>{fmt(c1['dezenas'])}</b>; leitura pelo Ascendente <code>{e(c2['regra'])}</code> (z {c2['z_no_passado']}) dá a dezena <b>{fmt(c2['dezenas'])}</b>. Cada uma vale 0,1 acerto esperado; uma prova só mostra algo somando 30 a 60 concursos.</p>""")

item("meu_feedback", "5. Meu feedback",
 f"""<p><b>Resultado:</b> o triângulo, nas minhas definições, não passa do acaso. O melhor de 600 receitas tem z 3,44 (leitura pelo Sol) e z 3,09 (Ascendente), e em mundos ao acaso o melhor de 600 dá 3,24 e 3,33. O teste cego de 129 janelas dá z {R['sol']['andada_positiva']['z']} (Sol) e <b>{R['asc']['andada_positiva']['z']}</b> (Ascendente; chance 0,085 de o acaso dar mais). O Ascendente é o único que chega perto, e ele depende da hora (mudar 1 hora muda o signo), por isso eu não chamo de pista: chamo de <b>candidato fraco a vigiar</b>.</p>
<p><b>O que ainda é minha interpretação e pode estar diferente da sua:</b></p><ul>
<li>A conta do <b>valor positivo e negativo de cada signo</b> (a minha mistura de geometria dos signos e natureza dos planetas). Se você usa outra, como pontos de dignidade, aspectos exatos com graus ou o "valor" da nota do ASTRAL, eu troco e rodo de novo.</li>
<li>Quais são os <b>números astronômicos</b> de um signo (eu usei dezena do grau, grau do signo, regente e índice).</li>
<li>A <b>fórmula</b>: usei soma, produto e diferença por 60. Se você tem uma receita específica, eu a coloco como a primeira e testo sozinha.</li></ul>
<p>Os dois testes dão o mesmo recado: nada se sustenta quando a escolha é feita só com o passado.</p>""")

css = open(os.path.join(AQUI, "gerar_pagina_sorte.py"), encoding="utf-8").read().split('css = """')[1].split('"""')[0]
pag = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MCR: triângulo de rastreio astral</title><style>{css}</style></head><body><main>
<h1>MCR · triângulo de rastreio astral (06/12/2026)</h1>
<p class="s">Feito por Claude, fora do Nerael. Em cada bloco: ✅ aprovado / ❌ reprovado / 🟡 revisar, etiquetas, texto ou 🎤. O salvamento é automático.</p>
{''.join(itens)}</main></body></html>"""
open(os.path.join(SAIDA, "AVAL_TRIANGULO_ASTRAL.html"), "w", encoding="utf-8").write(pag)
print(len(pag))
