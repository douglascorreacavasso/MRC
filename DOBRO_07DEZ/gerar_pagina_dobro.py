# -*- coding: utf-8 -*-
"""Página de avaliação do DOBRO do MCR (07/12/2026, Claude) + catálogo CSV. Lê RESULTADO_DOBRO.json e conferencia/previsão."""
import csv, html, json, os, shutil
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\07DEZ_mcr_dobro"
os.makedirs(SAIDA, exist_ok=True)
R = json.load(open(os.path.join(AQUI, "RESULTADO_DOBRO.json"), encoding="utf-8"))
CONF = json.load(open(os.path.join(AQUI, "conferencia_3095.json"), encoding="utf-8"))
PREV = json.load(open(os.path.join(AQUI, "PREVISAO_3096_CONGELADA.json"), encoding="utf-8"))
CAT = json.load(open(os.path.join(AQUI, "B_catalogo.json"), encoding="utf-8"))
e = html.escape
f2 = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
fm = lambda v: " ".join(str(x).zfill(2) for x in v)
mi = lambda n: f"{n:,}".replace(",", ".")
B, G, A, Aa = R["B"], R["ghost"], R["A_novas"], R.get("A_antigas")
itens = []
def item(i, t, c):
    itens.append(f'<div class="item" data-id="{i}"><h2>{t}</h2>{c}</div>')

n_nulosA = len(A.get("nulos", []))
pA = lambda k: A.get(f"p_{k}")
ptxt = lambda p: "ainda sem a régua" if p is None else f2(p, 3)

# ---------- 0 como li e o que fiz
item("resumo", "0. O que eu fiz (resumo)",
 f"""<p>Li a conversa do GPT inteira e o que ele acrescentou ao MCR, olhei o que o Codex já tinha posto (100 mil receitas, pirâmides, rodada contínua) e <b>acrescentei mais que o dobro</b> do que existia, sem tirar nada, e recalculei tudo contra o acaso:</p>
<ul>
<li><b>{mi(B['n_tecnicas'])} técnicas novas "B"</b> (o MCR tinha 401 catalogadas): baldes de condição (P(dezena | estado do sorteio)), sobrevivência e risco, Markov de ordem m, Hawkes entre dezenas, PageRank no grafo de coocorrência, kNN por analogia, indicadores de bolsa sobre a frequência (RSI, MACD, Aroon, Chaikin, OBV...), Fourier e Haar, complexidade (LZ, entropia), classes de módulo, vizinhança na grade 6×10, céu astral. Mais um <b>comitê</b> que escolhe técnicas só com o passado.</li>
<li><b>{mi(R['ghost_total_formulas'])} fórmulas fantasmas afins</b> (dezena = soma de coeficientes × variáveis conhecidas + b, módulo 60 ou 61) em 5 famílias: sorteio anterior, dois sorteios atrás, calendário, céu e estatísticas do anterior. Busca exaustiva.</li>
<li><b>{mi(A['n'])} receitas novas "A"</b> da gramática sinal → transformação → janela → agregador → atraso → combinação (graus 1 a 4); as 100 mil antigas eram de 1 grau; mapeei e rodei {mi(Aa['executadas']) if Aa else '?'} delas e audite as demais (as outras não ordenam dezenas).</li>
<li><b>Régua do acaso refeita:</b> {B['n_nulos']} mundos de 6-em-60 sorteados ao acaso, passando por TODO o pipeline (inclusive a escolha da melhor), para as técnicas B; {n_nulosA} mundos para as receitas A (subamostra de 1/8, 8 vezes no mundo real, para comparar igual com igual).</li>
<li>Baixei o concurso <b>3095</b> (33 36 44 46 47 60) e conferi todos os palpites congelados; congelei a previsão do <b>3096</b>.</li></ul>
<p class="s">Autoria: tudo isto foi escrito por mim (Claude), fora do Nerael; as 100 mil / 500 mil receitas e as pirâmides são do Codex. Pasta: <code>E:\\PROJETOS\\MCR - padro de dados massivos\\DOBRO_07DEZ</code>.</p>""")

# ---------- 1 B
fam_rows = "".join(f"<tr><td>{e(k)}</td><td>{v['n']}</td><td>{f2(v['max_abs_rs'])}</td><td>{f2(v['acaso_media'])}</td><td>{f2(v['acaso_max'])}</td><td>{f2(v['p'], 3)}</td></tr>" for k, v in sorted(B["familias"].items(), key=lambda kv: kv[1]["p"]))
top_rows = "".join(f"<tr><td>{e(t['nome'])}</td><td>{e(t['familia'])}</td><td>{f2(t['z_rs'])}</td><td>{f2(t['z20'])}</td><td>{f2(t['h1'])}</td><td>{f2(t['h2'])}</td><td>{t['ult10_h6']}</td></tr>" for t in B["top"][:12])
rl, rp = B["real"], B["p"]
item("B", f"1. As {mi(B['n_tecnicas'])} técnicas B contra {B['n_nulos']} mundos ao acaso",
 f"""<p>Em cada técnica, a medida é o z de postos (quanto as 6 sorteadas ficam acima do esperado na ordem que a técnica dá às 60 dezenas), contado a partir do concurso 500 (≈2.595 concursos). O acaso foi simulado {B['n_nulos']} vezes refazendo tudo: o que importa é se o <b>melhor entre {mi(B['n_tecnicas'])}</b> passa do melhor que o acaso acha.</p>
<div class="tw"><table><tr><th>medida</th><th>real</th><th>chance de o acaso igualar</th></tr>
<tr><td>maior |z| de postos</td><td>{f2(rl['max_abs_rs'])}</td><td>{f2(rp['max_abs_rs'], 3)}</td></tr>
<tr><td>maior z positivo</td><td>{f2(rl['max_rs'])}</td><td>{f2(rp['max_rs'], 3)}</td></tr>
<tr><td>quantas técnicas com |z| &gt; 2</td><td>{rl['n2']}</td><td>{f2(rp['n2'], 3)}</td></tr>
<tr><td>quantas técnicas com |z| &gt; 3</td><td>{rl['n3']}</td><td>{f2(rp['n3'], 3)}</td></tr>
<tr><td>melhor da 1ª metade medido na 2ª</td><td>{f2(rl['treino_teste'])}</td><td>{f2(rp['treino_teste'], 3)}</td></tr>
<tr><td>melhor comitê (só passado)</td><td>{f2(rl['comite_max'])}</td><td>{f2(rp['comite_max'], 3)}</td></tr></table></div>
<p><b>Leitura sem rótulo automático:</b> nenhum número passa de 0,05 sozinho com folga, mas as <b>contagens</b> (|z|&gt;2: {rl['n2']}, |z|&gt;3: {rl['n3']}) ficam no limite, com chance de {f2(rp['n2'], 2)} e {f2(rp['n3'], 2)} de o acaso fazer igual. Isso é uma <b>pista fraca registrada</b>, não prova: ela só vira prova se a mesma família continuar acima nos próximos concursos (por isso congelei a previsão do 3096).</p>
<h3>Por família (18 famílias; o p é a chance de o acaso igualar a MAIOR da família)</h3>
<div class="tw"><table><tr><th>família</th><th>técnicas</th><th>maior |z|</th><th>acaso (média)</th><th>acaso (máx.)</th><th>p</th></tr>{fam_rows}</table></div>
<p class="s">Com 18 famílias, uma ou duas com p≈0,04 aparecem só por acaso (esperado ≈0,7). As que repetem abaixo de 0,05: frequência, estrutura e bolsa.</p>
<h3>As 12 de maior |z|</h3>
<div class="tw"><table><tr><th>técnica</th><th>família</th><th>z postos</th><th>z20</th><th>1ª metade</th><th>2ª metade</th><th>últimos 10 (acertos top 6)</th></tr>{top_rows}</table></div>""")

# ---------- 2 fantasmas
g_rows = "".join(f"<tr><td>{e(k)}</td><td>{mi(v['n_formulas'])}</td><td>{v['max_hits']}</td><td>{f2(v['z_max'])}</td><td>{min(v['nulos_max'])}–{max(v['nulos_max'])}</td><td>{f2(v['p'], 2)}</td><td>{f2(v['treino_teste_z'])}</td></tr>" for k, v in G.items())
item("fantasmas", f"2. Fórmulas fantasmas afins: {mi(R['ghost_total_formulas'])} testadas",
 f"""<p>Cada fórmula escolhe uma dezena por concurso = (soma de coeficientes × variáveis já conhecidas + b) mod M. Para cada família, a busca exaustiva dá a fórmula que mais acertou no passado. O acaso refaz a mesma busca em mundos simulados.</p>
<div class="tw"><table><tr><th>família</th><th>fórmulas</th><th>melhor: acertos</th><th>z</th><th>melhor do acaso (faixa)</th><th>chance do acaso igualar</th><th>1ª metade → 2ª metade (z)</th></tr>{g_rows}</table></div>
<p>As melhores fórmulas têm z 4 a 6 <b>mas o acaso, procurando entre o mesmo número de fórmulas, acha o mesmo</b> (faixa do acaso na penúltima coluna). Nenhuma passa; na prova da 2ª metade todas ficam perto de zero ou negativas. Registrado como "contradita" para as 5 famílias, sem apagar: se uma fórmula do 3096 acertar, entra na conta.</p>""")

# ---------- 3 A
sub = A["subamostras_reais"]
def tab_sub():
    h = "".join(f"<tr><td>real, parte {i+1}</td><td>{f2(s['max_abs'])}</td><td>{s['n3']}</td><td>{s['n35']}</td><td>{s['n4']}</td></tr>" for i, s in enumerate(sub))
    n = "".join(f"<tr><td>acaso, mundo {w['mundo']}</td><td>{f2(w['max_abs'])}</td><td>{w['n3']}</td><td>{w['n35']}</td><td>{w['n4']}</td></tr>" for w in A.get("nulos", []))
    return h + n
top_a = "".join(f"<tr><td>{e(t['receita'])}</td><td>{t['grau']}</td><td>{f2(t['z_rs'])}</td><td>{f2(t['z20'])}</td><td>{f2(t['h1'])}</td><td>{f2(t['h2'])}</td></tr>" for t in A["top"][:8])
gr = "".join(f"<tr><td>{k}</td><td>{mi(v['n'])}</td><td>{f2(v['max_abs'])}</td></tr>" for k, v in A["por_grau"].items())
pmsg = (f"Chance de o acaso igualar o maior |z|: <b>{ptxt(pA('max_abs'))}</b>; da quantidade com |z|&gt;3: <b>{ptxt(pA('n3'))}</b>; com |z|&gt;3,5: <b>{ptxt(pA('n35'))}</b>." if n_nulosA else "A régua dos mundos ao acaso ainda estava rodando quando gerei esta página.")
item("A", f"3. {mi(A['n'])} receitas novas (gramática com 1 a 4 termos)",
 f"""<p>Cada receita: sinal (53) → transformação (20) → janela → agregador (12) → atraso → combinação (soma, diferença, produto, máximo, mínimo, condicional), com até 4 termos. Total <b>{mi(A['n'])}</b>, além das 100 mil do Codex. Mundo real: maior |z| = <b>{f2(A['max_abs'])}</b>; {A['n3']} receitas com |z|&gt;3, {A['n35']} com |z|&gt;3,5, {A['n4']} com |z|&gt;4.</p>
<div class="tw"><table><tr><th>grau</th><th>receitas</th><th>maior |z|</th></tr>{gr}</table></div>
<p>Para comparar igual com igual, cada mundo ao acaso roda 1/8 das receitas, e o real foi repartido em 8 partes iguais:</p>
<div class="tw"><table><tr><th>mundo</th><th>maior |z|</th><th>|z|&gt;3</th><th>|z|&gt;3,5</th><th>|z|&gt;4</th></tr>{tab_sub()}</table></div>
<p>{pmsg}</p>
<h3>As 8 melhores</h3><div class="tw"><table><tr><th>receita</th><th>grau</th><th>z postos</th><th>z20</th><th>1ª metade</th><th>2ª metade</th></tr>{top_a}</table></div>
<p>A melhor da 1ª metade (z {f2(A['melhor_1a_metade_na_2a']['z_1a'])}) mede <b>{f2(A['melhor_1a_metade_na_2a']['z_2a'])}</b> na 2ª metade: não se sustenta.</p>""")

# ---------- 4 antigas
if Aa:
    s = Aa["auditoria"]["stat"]
    item("antigas", "4. As 100 mil receitas antigas: auditoria e mapa",
     f"""<p>Mapeei as 100 mil receitas do Codex para a mesma medida exata. {mi(s['sem_dezena'])} usam um sinal do sorteio inteiro (soma, amplitude, soma de dígitos...), que dá o mesmo valor a todas as 60 dezenas e <b>não ordena nada</b>: elas não distinguem uma dezena da outra (limite do tipo de sinal, não falha do Codex). Outras {mi(s['agregador_sem_equivalente'] + s['feature_sem_equivalente'])} usam um agregador ou um sinal sem equivalente direto; ficaram fora desta leva. Rodei <b>{mi(Aa['executadas'])}</b>: maior |z| {f2(Aa['max_abs'])}; {Aa['n3']} com |z|&gt;3 e {Aa['n35']} com |z|&gt;3,5.</p>
<p>Isso responde a uma dúvida que ficou na conversa: a parte útil das 100 mil é só uma parte; o resto são variações que não separam dezenas. O dobro de receitas que acrescentei já nasce sobre sinais por dezena.</p>""")

# ---------- 5 3095
rows = "".join(f"<tr><td>{e(p['nome'])}</td><td>{fm(p['dezenas'])}</td><td>{p['acertos']}</td><td>{f2(p['chance_ao_acaso'], 2)}</td></tr>" for p in CONF["palpites"])
rows_g = "".join(f"<tr><td>{e(g['nome'])}</td><td>{g['acertos']} (esperado {f2(g['esperado'], 1)})</td><td>{f2(g['chance_ao_acaso'], 3)}</td></tr>" for g in CONF["grupos"])
item("c3095", f"5. Conferência do concurso 3095 ({fm(CONF['sorteio'])})",
 f"""<p>Todos os palpites congelados antes do sorteio, conferidos com o resultado de hoje. Coluna final: a chance de o acaso fazer igual ou melhor.</p>
<div class="tw"><table><tr><th>palpite</th><th>dezenas</th><th>acertos</th><th>chance do acaso</th></tr>{rows}</table></div>
<h3>Grupos de 20</h3><div class="tw"><table><tr><th>grupo</th><th>acertos</th><th>chance do acaso</th></tr>{rows_g}</table></div>
<p>Dois grupos de 20 (astral e rodada contínua) acertaram 4, chance de 0,089 pelo acaso: é o melhor resultado do dia, e dois grupos de seis com essa chance acontecem ao acaso em cerca de 9% das vezes (e são grupos parecidos). Registro como pista (não como prova); a prova vem se repetir nos próximos concursos.</p>""")

# ---------- 6 previsão
lin = "".join(f"<tr><td>{e(l['nome'])}</td><td>{fm(l['jogo6'])}</td><td>{fm(l['grupo20'])}</td></tr>" for l in PREV["linhas"])
item("c3096", "6. Previsão congelada do concurso 3096 (08/12)",
 f"""<p>Base: sorteios até o 3095. Foi gravada em <code>PREVISAO_3096_CONGELADA.json</code> <b>antes</b> do sorteio, para virar prova no dia 08/12. Cada linha é uma técnica B; "6" é o jogo de seis dezenas, "20" o grupo das 20 mais bem ordenadas.</p>
<div class="tw"><table><tr><th>técnica</th><th>jogo de 6</th><th>grupo de 20</th></tr>{lin}</table></div>
<p class="s">Quando o 3096 sair, o MCR confere sozinho (conferir_3095.py serve de modelo) e a régua do acaso diz se algo passou.</p>""")

# ---------- 6b último faltante (continuação do GPT)
import glob
FD = os.path.join(os.path.dirname(AQUI), "FALTANTE_DIVERGENTE_07DEZ")
vr = {}
for fx in sorted(glob.glob(os.path.join(FD, "RESULTADO_V2*.json"))):
    rr = json.load(open(fx, encoding="utf-8")); vr[rr.get("grupo", "36_diversidade")] = rr
if vr:
    v0 = vr["36_diversidade"]
    linhas = "".join(f"<tr><td>{e(m)}</td><td>{x['top1']}</td><td>{x['top3']}</td><td>{x['top5']}</td><td>{f2(x['posto_medio'])}</td><td>{f2(v0['por_metodo_p'][m]['z_top3'], 3)}</td></tr>" for m, x in v0["real"].items())
    gl = ""
    for g, rr in vr.items():
        mm = max(rr["real"].items(), key=lambda kv: kv[1]["z_top3"]); mx = rr["max_entre_metodos"]
        gl += f"<tr><td>{e(g)}</td><td>{rr['casos']}</td><td>{rr['validacao']}</td><td>{e(mm[0])}</td><td>{mm[1]['top1']}/{mm[1]['top3']}/{mm[1]['top5']}</td><td>{f2(mx['z_top3']['p'], 3)}</td><td>{f2(mx['z_posto']['p'], 3)}</td></tr>"
    eco = ""
    ef = os.path.join(FD, "ECO_TESTE.json")
    if os.path.exists(ef):
        ec = json.load(open(ef, encoding="utf-8"))
        eco = "<h3>Eco do faltante (o número que faltou nos últimos k casos falta de novo?) em toda a série</h3><div class='tw'><table><tr><th>grupo</th><th>casos</th><th>melhor z (posto)</th><th>acaso (média)</th><th>p</th><th>p × 9 grupos</th></tr>" + "".join(f"<tr><td>{e(g)}</td><td>{x['casos']}</td><td>{f2(x['melhor_z_posto'])}</td><td>{f2(x['nulo_media'])}</td><td>{f2(x['p'], 3)}</td><td>{f2(x['p_9_grupos'], 3)}</td></tr>" for g, x in ec.items()) + "</table></div>"
    item("faltante", "6b. Continuação do GPT: o último faltante (5 de 6 no grupo de 36)",
     f"""<p>O GPT parou assim: nos {v0['casos']} concursos em que o grupo 36_diversidade pegou 5 das 6, qual das 24 dezenas de fora faltou? A varredura dele (pares, trios, regras negativas, kNN, resíduos, grafo, comitê) fez 3 a 9 acertos de primeira em 154 casos de validação; <b>ao acaso o esperado é {f2(v0['acaso']['top1'], 1)}</b> (1 em 24), e de top 3 {f2(v0['acaso']['top3'], 1)}. Nos 2 casos do holdout, 1 acerto de primeiro por método: ao acaso cada método tem 8% de chance de acertar 1 de 2, e com 7 métodos a chance de algum acertar é alta. <b>Portanto o "primeiro avanço real" dele ainda é acaso.</b></p>
<p>Fiz a continuação que ele propôs ("seletor de especialista") e mais: Bayes ingênuo, regressão ridge (técnicas, classes, dados do sorteio, tudo), eco do faltante, comitê de postos e dois seletores (adaptativo e por regime), tudo só com o passado, com a régua de {v0['nulos_n']} mundos em que o faltante é sorteado entre as 24 e <b>todo o pipeline é refeito</b>:</p>
<div class="tw"><table><tr><th>método (grupo 36_diversidade)</th><th>top 1</th><th>top 3</th><th>top 5</th><th>posto médio</th><th>chance do acaso (top 3)</th></tr>{linhas}<tr><td><b>acaso</b></td><td>{f2(v0['acaso']['top1'], 1)}</td><td>{f2(v0['acaso']['top3'], 1)}</td><td>{f2(v0['acaso']['top5'], 1)}</td><td>12,50</td><td></td></tr></table></div>
<p>Repeti nos outros 8 grupos de 36 (cada um com 540 a 590 casos):</p>
<div class="tw"><table><tr><th>grupo</th><th>casos</th><th>validação</th><th>melhor método</th><th>top1/top3/top5</th><th>p (melhor entre métodos, top 3)</th><th>p (posto)</th></tr>{gl}</table></div>
{eco}
<p><b>Leitura:</b> o seletor de especialista não melhora nada: escolher entre métodos que estão no acaso dá acaso. O que aparece em alguns grupos (eco do faltante no 36_recente, top1 15 de 160 na validação) some quando olho a série inteira (ver tabela do eco). Fica como <b>pista registrada</b> para vigiar nos próximos casos 5/6, não como regra.</p>""")

# ---------- 7 feedback
item("feedback", "7. Meu feedback e o que falta",
 f"""<p><b>Resultado honesto:</b> {mi(B['n_tecnicas'])} técnicas, {mi(R['ghost_total_formulas'])} fórmulas e {mi(A['n'])} receitas depois, <b>nada passa da régua do acaso com folga</b>. O melhor de cada bloco (B z {f2(rl['max_abs_rs'])}, fantasmas z 4 a 6, A z {f2(A['max_abs'])}) fica dentro do que o acaso acha procurando entre tantas hipóteses; as provas da 2ª metade não se sustentam; os palpites do 3095 acertaram 0 ou 1 de 6.</p>
<p><b>Mas não deixei isso virar rótulo automático:</b> mantive como pistas registradas (a) o grupo de técnicas por "estado do sorteio de 2 atrás, repetidas e soma" (fraca), (b) as frequências longas das dezenas (qui² p≈0,003; persistência fraca), (c) AI_Padrao + G5_rank3 e Asc (antigas). Cada uma tem prova futura (3096+). Se uma delas repetir fora da amostra, sobe de pista para candidata.</p>
<p><b>Programa do MCR (APP_V3):</b> a tela nova <b>Dobro 07/12</b> tem calculadoras que rodam na hora: conferir um sorteio contra os palpites congelados (com a chance exata), o valor do "melhor de N" e o último faltante (cole o grupo de 36 e as linhas de chute do concurso e ele ordena as 24 candidatas por quatro métodos, avisando que o teste foi no nível do acaso).</p>
<p><b>O que falta e é seu:</b> dizer quais famílias você quer ver crescer primeiro (se o foco é 2 a 6 dentro, eu aprofundo bolsa, estrutura e frequência), conferir as pistas ao longo dos próximos concursos e a tela do método astral no programa da Mega (APP_V3), ainda pendente.</p>""")

css = open(r"E:\PROJETOS\MCR - padro de dados massivos\ASTRAL_X_MEGA\MAPA_SORTE_06DEZ\gerar_pagina_sorte.py", encoding="utf-8").read().split('css = """')[1].split('"""')[0]
pag = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MCR: o dobro de técnicas e o recálculo (07/12)</title><style>{css}</style></head><body><main>
<h1>MCR · o dobro de técnicas, fórmulas e receitas, e tudo recalculado (07/12/2026)</h1>
<p class="s">Feito por Claude, fora do Nerael. Em cada bloco: ✅ aprovado / ❌ reprovado / 🟡 revisar, etiquetas, texto ou 🎤. O salvamento é automático.</p>
{''.join(itens)}</main></body></html>"""
dest = os.path.join(SAIDA, "AVAL_DOBRO_07DEZ.html")
if os.path.exists(dest):
    shutil.copy2(dest, dest + ".anterior")
open(dest, "w", encoding="utf-8").write(pag)

# ---------- catálogo CSV
import numpy as np
M = np.load(os.path.join(AQUI, "B_Z_0.npy"))
with open(os.path.join(SAIDA, "CATALOGO_DOBRO_07DEZ.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["bloco", "nome", "familia", "descricao", "z_postos", "z6", "z10", "z20", "z_1a_metade", "z_2a_metade", "ultimos10_acertos_top6"])
    for i, c in enumerate(CAT):
        z = M[i]
        w.writerow(["B", c["nome"], c["familia"], c["descricao"]] + [f2(float(z[j]), 3) for j in range(6)] + [int(z[7])])
    for k, v in G.items():
        w.writerow(["fantasma", k, "afim", f"{mi(v['n_formulas'])} fórmulas; melhor {v['max_hits']} acertos", f2(v["z_max"], 3), "", "", "", "", f2(v["treino_teste_z"], 3), ""])
    for t in A["top"]:
        w.writerow(["A", t["receita"], f"grau {t['grau']}", "receita da gramática", f2(t["z_rs"], 3), f2(t["z6"], 3), "", f2(t["z20"], 3), f2(t["h1"], 3), f2(t["h2"], 3), t["ult10_h6"]])
print("ok", len(pag))
