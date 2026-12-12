# -*- coding: utf-8 -*-
"""Página de avaliação do MÉTODO ASTRAL DA MEGA (mapa natal da Mega + sinastria com os 12 signos; A, B, C, D, E). Claude, 06/12/2026."""
import html, json, os
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\06DEZ_mcr_mapa_astral_sorte"
R = json.load(open(os.path.join(AQUI, "sinastria_resultado.json"), encoding="utf-8"))
e = html.escape
f2 = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
fmt = lambda v: " ".join(str(x).zfill(2) for x in v) if v else "nenhuma"
itens = []
def item(i, t, c):
    itens.append(f'<div class="item" data-id="{i}"><h2>{t}</h2>{c}</div>')
CORPOS = ["Sol", "Lua", "Mercúrio", "Vênus", "Marte", "Júpiter", "Saturno", "Urano", "Netuno", "Plutão"]
mn = R["mega_natal"]
item("metodo", "0. Como eu entendi e montei o método (a segunda explicação, a certa)",
 f"""<p>Agora entendi a diferença: <b>não é uma regra fixa para todos os sorteios, é um mapa</b>. A Mega tem um "nascimento" (o primeiro sorteio, 11/03/1996), um signo, um ascendente e uma lua. Cada um dos 12 signos "nasceu" no mesmo ano e no mesmo lugar. Cruzando o mapa da Mega com o de cada signo (sinastria) e olhando o céu do dia e da hora de cada sorteio, sai um resultado financeiro por signo, e os números astronômicos desses signos entram em fórmulas que tentam reproduzir as dezenas. O desenho:</p><ul>
<li><b>Mapa da Mega:</b> {e(mn['data'])}. Sol {f2(mn['lon'][0])}° (Peixes), Lua {f2(mn['lon'][1])}° (Sagitário), Ascendente {f2(mn['asc'])}° (Libra). <b>Hora confirmada por você em 06/12:</b> o horário padrão do 1º sorteio é 20:00.</li>
<li><b>Mapas dos 12 signos:</b> um mapa para cada signo, nascido em 1996, em Brasília, ao meio-dia, com o Sol a 15° do signo.</li>
<li><b>Financeiro:</b> pontos Júpiter, Vênus, Sol, Parte da Fortuna, casas 2 e 8 e Meio do Céu; planetas benéficos (Júpiter, Vênus) somam, Marte, Saturno e Plutão subtraem, aspectos suaves ajudam e aspectos tensos pioram.</li>
<li><b>A</b> = signo <i>cruzado</i> com a Mega de melhor resultado financeiro naquele dia e hora (sinastria + trânsitos sobre o mapa composto). <b>B</b> = o melhor signo <i>sozinho</i>. <b>C</b> = o pior cruzado. <b>D</b> = o pior sozinho.</li>
<li><b>E</b> = os números dos quatro signos (dezena do Sol, da Lua, de Júpiter e de Vênus do mapa do signo, e dezena de Júpiter e Vênus do mapa composto; mais céu do dia e numerologia da data), postos em <b>{R['formulas']:,} receitas dinâmicas</b> (cada número sozinho e, para cada par, soma, produto e diferença por 60), e <b>{R['conjuntos']} conjuntos diretos</b> (as dezenas de A, B, C, D e as uniões, que é o seu "metade de um, metade do outro").</li></ul>
<p><b>Sem contaminação:</b> o mapa usa só data, hora e cidade; as receitas são fixas; nos testes cegos cada escolha usa só o que veio antes. A régua do acaso desloca os sorteios em círculo contra os mapas e <b>refaz toda a procura</b>, inclusive a escolha da melhor receita e a busca de períodos.</p>""")

sin = "".join(f"<tr><td>{s}</td><td>{v}</td></tr>" for s, v in R["sinastria_estatica"].items())
item("sinastria", "1. A sinastria fixa de cada signo com a Mega",
 f"""<p>O quanto o mapa de cada signo "combina financeiramente" com o mapa da Mega, só pela sinastria (positivo = ajuda, negativo = atrapalha). É a parte que não muda de sorteio para sorteio; o que muda é o céu do dia.</p>
<div class="tw"><table><tr><th>signo</th><th>valor financeiro da sinastria</th></tr>{sin}</table></div>
<p>Signo mais frequente em cada papel nos {R['concursos']:,} sorteios: A (melhor cruzado) {R['papel_mais_frequente']['A']}, B (melhor sozinho) {R['papel_mais_frequente']['B']}, C (pior cruzado) {R['papel_mais_frequente']['C']}, D (pior sozinho) {R['papel_mais_frequente']['D']}.</p>""")

l = ""
for c in ("2926", "2927", "3094", "3095"):
    x = R["exemplos"][c]
    l += f"<tr><td>{c}</td>" + "".join(f"<td>{x[r]['signo']}<br><span class='s'>{fmt(x[r]['dezenas_diretas'])}</span></td>" for r in "ABCD") + f"<td>{fmt(x['sorteadas']) if x['sorteadas'] else 'ainda não saiu'}</td></tr>"
item("exemplos", "2. A, B, C e D em alguns sorteios",
 f"""<div class="tw"><table><tr><th>concurso</th><th>A (melhor cruzado)</th><th>B (melhor sozinho)</th><th>C (pior cruzado)</th><th>D (pior sozinho)</th><th>dezenas sorteadas</th></tr>{l}</table></div>
<p class="s">Abaixo do signo: as 6 dezenas diretas dele (Sol, Lua, Júpiter, Vênus do mapa do signo e Júpiter, Vênus do composto).</p>""")

pa = "".join(f"<tr><td>{e(p['papel'])}</td><td>{e(p['nome'])}</td><td>{p['z_total']}</td><td>{p['z_teste']}</td><td>{p['receitas']}</td></tr>" for p in R["por_papel"])
cj = "".join(f"<tr><td>{e(t['nome'])}</td><td>{t['z_total']}</td><td>{t['z_teste']}</td><td>{f2(t['media'], 3)} / {f2(t['esperado'], 3)}</td></tr>" for t in R["conjuntos_diretos"])
m, a, u, pe = R["maximo"], R["andada_positiva"], R["ultimos_10"], R["periodos"]
top = "".join(f"<tr><td>{e(t['nome'])}</td><td>{t['z_total']}</td><td>{t['z_treino']}</td><td>{t['z_teste']}</td><td>{f2(t['media'], 4)} / {f2(t['esperado'], 4)}</td></tr>" for t in R["top"][:8])
item("resultado", "3. Resultado: o melhor de A, B, C, D e E contra o acaso",
 f"""<p><b>Melhor receita de todas:</b> z {m['z']}. Procurando entre {R['hipoteses']:,} hipóteses, o acaso (sorteios deslocados contra os mesmos mapas) dá em média {m['nulo_media']} (95%: {m['nulo_p95']}). <b>Chance de o acaso dar um melhor: {f2(m['chance'])}</b>. Nada passa.</p>
<h3>Comparação entre A, B, C, D e as receitas sem signo</h3>
<div class="tw"><table><tr><th>papel</th><th>melhor receita</th><th>z total</th><th>z teste</th><th>receitas testadas</th></tr>{pa}</table></div>
<p>Os papéis têm quase o mesmo melhor z que as receitas sem signo nenhum (só céu do dia e numerologia): nenhum dos signos A, B, C, D acrescenta informação. A melhor receita sem signo é uma conta de dezenas fixas da Mega (<code>mega_sol×mega_asc</code>), que sempre dá o mesmo número: ela só mede uma dezena que saiu menos que o esperado, uma questão de frequência, nada astral.</p>
<h3>As receitas de maior |z|</h3>
<div class="tw"><table><tr><th>receita</th><th>z total</th><th>z treino</th><th>z teste</th><th>acertos / esperado por sorteio</th></tr>{top}</table></div>
<h3>Os números dos signos como conjunto (o "metade de um, metade do outro")</h3>
<div class="tw"><table><tr><th>conjunto</th><th>z total</th><th>z teste</th><th>acertos / esperado por sorteio</th></tr>{cj}</table></div>
<p>Todos dentro do acaso. Nenhum signo, nem unido a outro, traz mais dezenas sorteadas do que o tamanho do conjunto manda.</p>""")

item("cego", "4. Teste cego e períodos (micro e grandes)",
 f"""<p><b>129 janelas de 10 concursos</b> (do 1.801 em diante; a receita de cada janela é escolhida só com o passado): {a['acertos']} acertos contra {a['esperado']} esperados, z {a['z']}; no acaso esse z é {a['nulo_media']} ± {a['nulo_dp']} (chance de dar mais que o nosso: {a['chance']}).</p>
<p><b>Os 10 seguintes sem olhar</b> (concursos 3085 a 3094, receita escolhida com o passado até o 3084): <code>{e(u['regra'])}</code>, acertos {' '.join(str(x) for x in u['acertos'])}; esperado {u['esperado']}; z {u['z']}.</p>
<p><b>Períodos:</b> procurei ondas nos acertos de cada receita nos períodos micro (2 a 13) e grandes (25, 100 e 125). A onda mais forte (<code>{e(pe['receita'])}</code>, período {pe['periodo']}) tem força {pe['maior_forca']}; entre mundos ao acaso, a mais forte tem em média {pe['nulo_media']} (95%: {pe['nulo_p95']}); chance de o acaso dar mais: {pe['chance']}. Nenhum período.</p>""")

c = R["congelado_3095"]
item("futuro", "5. Prova de verdade: o concurso 3095 (hoje, 06/12, 20:00)",
 f"""<p>Registrado antes do sorteio, com a receita de maior z positivo em todo o passado (<code>{e(c['regra'])}</code>, z {c['z_no_passado']}): dezena <b>{fmt(c['dezenas'])}</b>. A é {R['exemplos']['3095']['A']['signo']}, B é {R['exemplos']['3095']['B']['signo']}, C é {R['exemplos']['3095']['C']['signo']} e D é {R['exemplos']['3095']['D']['signo']}. Uma prova só mostra algo somando 30 a 60 concursos.</p>""")

item("meu_feedback", "6. Meu feedback e o que falta",
 f"""<p><b>Resultado honesto:</b> aplicado como você explicou, com {R['hipoteses']:,} hipóteses cruzando A, B, C, D, o céu do dia e a numerologia, <b>nada passa do acaso</b>. O teste cego dá z {a['z']}, os 10 últimos dão 0 acertos contra {u['esperado']} esperado, e não há período nem receita que se sustente.</p>
<p><b>Isso não prova que o método não funciona:</b> prova que, com a minha leitura de "financeiramente melhor" e com esta biblioteca de receitas, não aparece nada. Os pontos que são escolha minha e que você pode corrigir:</p><ul>
<li>A <b>cidade</b> dos signos (Brasília). O Ascendente muda de signo com poucas horas. (A hora do 1º sorteio, 20:00, você já confirmou.)</li>
<li>O <b>valor financeiro</b> (quais pontos e quais pesos). Se existe outra maneira de ler "área financeira" na sinastria, eu troco.</li>
<li>As <b>receitas</b>: só soma, produto e diferença de dezenas. Fórmulas com a raiz da numerologia, graus e minutos, ou "a metade vem de um, a metade do outro" por regra, podem ser acrescentadas.</li>
<li>Os signos "nascidos no mesmo ano" foram feitos com o Sol a 15° e ao meio-dia; se você prefere datas específicas, eu uso.</li></ul>
<p>A página anterior (triângulo) leu o método de outro jeito, sem o mapa natal da Mega, e esta a substitui.</p>""")

css = open(os.path.join(AQUI, "gerar_pagina_sorte.py"), encoding="utf-8").read().split('css = """')[1].split('"""')[0]
pag = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MCR: método astral da Mega (mapa natal e sinastria)</title><style>{css}</style></head><body><main>
<h1>MCR · método astral da Mega: mapa natal, sinastria e A, B, C, D, E (06/12/2026)</h1>
<p class="s">Feito por Claude, fora do Nerael. Em cada bloco: ✅ aprovado / ❌ reprovado / 🟡 revisar, etiquetas, texto ou 🎤. O salvamento é automático.</p>
{''.join(itens)}</main></body></html>"""
open(os.path.join(SAIDA, "AVAL_METODO_ASTRAL_MEGA.html"), "w", encoding="utf-8").write(pag)
print(len(pag))
