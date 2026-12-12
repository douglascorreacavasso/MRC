# -*- coding: utf-8 -*-
"""Página de avaliação: mapa astral de cada sorteio, signo de maior sorte, números do signo. Claude, 06/12/2026."""
import html, json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\06DEZ_mcr_mapa_astral_sorte"
os.makedirs(SAIDA, exist_ok=True)
R = json.load(open(os.path.join(AQUI, "sorte_resultado.json"), encoding="utf-8"))
e = html.escape
f2 = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
itens = []


def item(iid, titulo, corpo):
    itens.append(f'<div class="item" data-id="{iid}"><h2>{titulo}</h2>{corpo}</div>')


NOMES_DEF = {"jupiter": "Júpiter (planeta da sorte)", "parte_fortuna": "Parte da Fortuna", "ascendente": "Ascendente", "meio_ceu": "Meio do Céu", "sol": "Sol", "lua": "Lua",
             "venus": "Vênus", "nodo_norte": "Nodo Norte", "regente_do_dia": "regente do dia da semana", "mais_pontos_de_sorte": "signo com mais pontos de sorte"}
NOMES_MAPA = {"bloco": "5 dezenas seguidas do signo (Áries 1–5 … Peixes 56–60)", "resto12": "dezenas de mesmo resto na divisão por 12", "raiz_digital": "dezenas de mesma raiz digital (numerologia)", "grau_exato": "a dezena do grau exato do ponto do céu"}

item("leitura", "0. O que eu entendi da sua ideia",
     """<p>Para <b>cada sorteio</b>, montar o mapa astral do <b>dia e da hora</b>, achar o <b>signo de maior sorte</b>, pegar os <b>números desse signo</b> e ver se eles saem mais do que o acaso; depois olhar o <b>padrão ao longo da história</b> e fazer o <b>teste cego nos 10 concursos seguintes</b>, fingindo não saber o resultado. Você pediu cuidado para não dizer que há contaminação de dados quando não há.</p>
<p><b>Como eu dividi o que ficou em aberto</b> (a ideia não diz qual é o "signo de maior sorte" nem quais são os "números do signo", então testei todas as leituras razoáveis que consegui listar, <b>fixadas antes de olhar qualquer resultado</b>): 10 definições de signo de sorte × 4 maneiras de ligar signo a dezenas = 40 regras.</p>""")

item("metodo", "1. Como o mapa de cada sorteio foi feito (e por que não há contaminação)",
     f"""<ul><li><b>Mapa:</b> motor do ASTRAL (posições dos 10 planetas, Nodo, Ascendente, Meio do Céu em casas Placidus e Parte da Fortuna) para <b>20:00 de Brasília</b> (com o horário de verão de cada época), <b>cidade de São Paulo</b>, concursos 1 a 3.095.</li>
<li><b>Sem contaminação:</b> o mapa usa só data, hora e cidade. <b>Nenhuma dezena sorteada entra nele</b>. A escolha da regra, nos testes cegos, usa só concursos <b>anteriores</b> ao que está sendo testado. Eu fixei as 40 regras antes de olhar qualquer resultado. Por isso <b>não há contaminação</b> nos números abaixo. A única ressalva honesta é de outro tipo: com 40 regras testadas, algumas vão parecer boas por sorte (por isso a régua do acaso refaz a escolha).</li>
<li><b>Limites do mapa:</b> a hora de 20:00 vale para os sorteios de hoje; sorteios antigos podem ter sido em outra hora e em outras cidades, o que muda o Ascendente e o Meio do Céu (mudam de signo em cerca de 2 horas). Planetas lentos (Júpiter, Sol) quase não sentem isso.</li></ul>
<h3>As 10 definições de "signo de maior sorte"</h3><ul>{''.join(f"<li>{e(v)}</li>" for v in NOMES_DEF.values())}</ul>
<p class="s">"Signo com mais pontos de sorte": soma de pesos por signo (Júpiter 3; Vênus 2; Parte da Fortuna 2; Sol, Lua e Ascendente 1); empate = primeiro signo da roda.</p>
<h3>As 4 maneiras de ligar signo e dezenas</h3><ul>{''.join(f"<li>{e(v)}</li>" for v in NOMES_MAPA.values())}</ul>
<p>Um conjunto de 5 dezenas acerta em média 0,5 por sorteio (6 sorteadas de 60). Calculei o esperado exato concurso a concurso (hipergeométrica), para conjuntos de 5, 6, 7 ou 1 dezena.</p>""")

ex = R["exemplos"]
l = ""
for c in ("2926", "2927", "3094", "3095"):
    x = ex[c]
    l += f"<tr><td>{c}</td>" + "".join(f"<td>{e(x[d])}</td>" for d in NOMES_DEF) + f"<td>{' '.join(str(v).zfill(2) for v in x['dezenas_sorteadas']) if x['dezenas_sorteadas'] else 'ainda não saiu'}</td></tr>"
item("exemplos", "2. O mapa de alguns sorteios (o signo de sorte de cada definição)",
     f"""<div class="tw"><table><tr><th>concurso</th>{''.join(f'<th>{e(v)}</th>' for v in NOMES_DEF.values())}<th>dezenas sorteadas</th></tr>{l}</table></div>
<p>As 3.095 linhas (todas as longitudes e os signos) estão em <code>ASTRAL_X_MEGA\\MAPA_SORTE_06DEZ\\mapas_sorte.csv</code>.</p>""")

mf, an, sp = R["maximo_da_familia"], R["andada_10_em_10"], R["andada_sorte_5mais"]
top = "".join(f"<tr><td>{e(NOMES_DEF[t['definicao']])}</td><td>{e(NOMES_MAPA[t['numeros']])}</td><td>{t['n_medio']}</td><td>{f2(t['media_acertos'], 3)} / {f2(t['esperado'], 3)}</td><td>{t['z_total']}</td><td>{t['z_treino']}</td><td>{t['z_teste']}</td></tr>" for t in R["tabela"][:14])
item("correlacao", "3. Correlação com os sorteados: os números do signo de sorte saem mais?",
     f"""<p>Em {R['concursos']:,} concursos, para cada uma das {R['hipoteses']} regras: acertos médios do conjunto contra o esperado do acaso e o <b>z</b> (desvios padrão). O treino vai até o concurso 1.800 e o teste vai de 1.801 em diante.</p>
<div class="tw"><table><tr><th>signo de sorte</th><th>números do signo</th><th>dezenas</th><th>acertos / esperado por sorteio</th><th>z total</th><th>z treino</th><th>z teste</th></tr>{top}</table></div>
<p><b>Leitura:</b> o maior |z| entre as {R['hipoteses']} regras é <b>{f2(mf['z'])}</b>. Em mundos ao acaso (os sorteios deslocados em círculo contra os mesmos mapas), o maior |z| da família é, em média, {f2(mf['nulo_media'])} (95%: {f2(mf['nulo_p95'])}). Chance de o acaso dar um máximo desse tamanho: <b>{f2(mf['chance'])}</b>. <b>Nenhuma regra passa do que o acaso produz</b> procurando entre 40.</p>
<p>O que mais parece: o <b>Meio do Céu</b> com dezenas de mesmo resto por 12 (z {R['tabela'][1]['z_total']}; 0,529 contra 0,500 por sorteio, 6% acima do esperado). É o tamanho que o acaso dá ao melhor de 40.</p>""")

rows = ""
for dn, lins in R["por_signo"].items():
    for ln in lins:
        if ln and abs(ln["z"]) > 2:
            rows += f"<tr><td>{e(NOMES_DEF[dn])}</td><td>{ln['signo']}</td><td>{ln['concursos']}</td><td>{ln['media']} / {ln['esperado']}</td><td>{ln['z']}</td></tr>"
rs = R["por_signo_resumo"]
item("signos", "4. Algum signo carrega mais sorte? (cada signo, em cada definição)",
     f"""<p>Para cada definição e cada um dos 12 signos, quantas das 5 dezenas do signo saem, contra o esperado. São {rs['celulas']} células; com o acaso, uns 5% (≈ {round(0.05 * rs['celulas'])}) passam de |z| 2 e 0,3% (≈ {round(0.003 * rs['celulas'], 1)}) passam de 3.</p>
<p>Passam de 2: <b>{rs['acima_2']}</b>; passam de 3: <b>{rs['acima_3']}</b>; maior |z|: <b>{rs['maior']}</b>.</p>
<div class="tw"><table><tr><th>definição</th><th>signo</th><th>concursos em que foi o signo de sorte</th><th>acertos / esperado</th><th>z</th></tr>{rows}</table></div>
<p>O número de células acima de 2 está dentro do que o acaso dá. Nenhum signo mostra "sorte" que se repita em todas as definições.</p>""")

l10 = R["ultimos_10_sem_olhar"]
lit = "".join(f"<tr><td>{e(NOMES_DEF[t['definicao']])}</td><td>{t['z_total']}</td><td>{t['z_teste']}</td><td>{t['ultimos10_acertos']} / {t['ultimos10_esperado']}</td><td>{' '.join(str(x) for x in t['ultimos10_por_concurso'])}</td></tr>" for t in R["hipotese_literal_bloco"])
item("cego", "5. Teste cego: padrão histórico e os 10 concursos seguintes sem olhar",
     f"""<h3>(a) Os últimos 10 concursos (3085 a 3094), escolhendo a regra só com o passado até o 3084</h3>
<p>A regra escolhida (a de maior z positivo no passado, com 5 ou mais dezenas) foi <b>{e(l10['regra'].replace('meio_ceu', 'Meio do Céu').replace('resto12', 'dezenas de mesmo resto por 12'))}</b> (z {l10['z_no_passado']} no passado). Nos 10 seguintes: <b>{l10['acertos']} acertos contra {l10['esperado']} esperados</b> (por concurso: {' '.join(str(x) for x in l10['acertos_por_concurso'])}); z {l10['z']}. <b>Igual ao acaso.</b></p>
<h3>(b) A mesma coisa em 129 janelas de 10 concursos (do 1.801 em diante)</h3>
<p>Em cada janela, a regra é escolhida só com o que veio antes e medida nos 10 concursos seguintes. No total: <b>{sp['acertos_total']} acertos contra {sp['esperado_total']} esperados</b>, z <b>{sp['z']}</b>. Se tudo fosse acaso, o z dessa conta seria em média {sp['nulo_media']} ± {sp['nulo_dp']} (chance de dar mais que o nosso: {sp['chance']}). Dentro do acaso.</p>
<p>A versão que escolhe também o sentido (sorte ou azar): z {an['z']}, chance {an['chance']}. A regra mais escolhida: {e(an['regras_mais_escolhidas'][0][0].replace('meio_ceu', 'Meio do Céu').replace('resto12', 'resto por 12'))} ({an['regras_mais_escolhidas'][0][1]} das {an['janelas']} janelas).</p>
<h3>(c) A leitura literal da sua ideia, sem escolher nada: signo de sorte × 5 dezenas seguidas</h3>
<div class="tw"><table><tr><th>signo de sorte</th><th>z total</th><th>z teste</th><th>últimos 10: acertos / esperado</th><th>por concurso</th></tr>{lit}</table></div>
<p>Nenhuma definição se sustenta. O regente do dia (9 contra 5 esperados nos últimos 10) e Júpiter (7 contra 5) parecem bem nos 10 últimos, e em todo o histórico dão z {R['hipotese_literal_bloco'][8]['z_total']} e {R['hipotese_literal_bloco'][0]['z_total']}: 10 concursos têm variação grande (o desvio padrão de 5 esperados é ≈ 2,1).</p>""")

cg = R["congelado_3095_sorte"]
todas = "".join(f"<tr><td>{e(NOMES_DEF[d])}</td><td>{v['signo']}</td><td>{' '.join(str(x).zfill(2) for x in v['dezenas'])}</td></tr>" for d, v in cg["todas_as_definicoes_bloco"].items())
item("futuro", "6. Prova de verdade: congelei os números para o concurso 3095 (hoje, 06/12, 20:00)",
     f"""<p>Registrado hoje de manhã, antes do sorteio, com a regra de maior z positivo em todo o passado: <b>{e(cg['regra'].replace('meio_ceu', 'Meio do Céu').replace('resto12', 'dezenas de mesmo resto por 12'))}</b>, signo <b>{cg['signo']}</b>, dezenas <b>{' '.join(str(x).zfill(2) for x in cg['dezenas'])}</b>. O esperado é 0,5 acerto. Quando o 3095 sair, o acerto fica na tabela (um sorteio sozinho não prova nada: a prova útil é a soma de 30 a 60 concursos).</p>
<p>Todas as definições com 5 dezenas seguidas para o 3095:</p><div class="tw"><table><tr><th>signo de sorte</th><th>signo hoje</th><th>dezenas</th></tr>{todas}</table></div>
<p>O mapa dos próximos concursos sai pelo mesmo script (<code>gerar_mapas.py</code> e <code>analisar_sorte.py</code>).</p>""")

item("meu_feedback", "7. Meu feedback e o que eu sugiro",
     f"""<p><b>O que eu acho:</b> a ideia é bem definida e é a que eu <b>mais gostei de poder testar direito</b>, porque o mapa é calculado só de data e hora, então é fácil provar que não há contaminação. O resultado, do jeito que ela foi formulada: <b>acaso</b>. Em 3.094 concursos, 40 regras, régua do acaso refazendo a escolha e teste cego em 129 janelas de 10, nada passa.</p>
<p><b>O que eu não fiz e posso fazer:</b></p><ul>
<li>Se você tiver <b>uma tabela sua</b> de "números do signo" (a maneira como você enxerga, não as 4 que eu inventei), eu testo como a quinta maneira. É a parte que mais depende de você.</li>
<li>Usar a <b>hora real</b> de cada sorteio (os antigos podem ter sido em outro horário e cidade) muda o Ascendente e o Meio do Céu.</li>
<li>Testar o <b>signo de sorte do sorteio anterior</b> (mapa de t−1 prevendo t) e <b>aspectos</b>: "Sol sextil Nó → dezena 16" (z 3,32 no teste de 29/11) é o único que passou no passado e está em prova futura em outra pasta.</li></ul>
<p>Com isso, esta ideia fica registrada no MCR como família de céu × dezenas (junto de <code>ceu_detalhado_x_dezenas</code>), e a prova do 3095 fica pronta para ser lida depois do sorteio.</p>""")

css = """:root{--bg:#f4f2ee;--card:#fffdf9;--tx:#2b2a28;--mu:#6d665d;--ln:#e3ddd3;--ok:#3f7d5a}
@media (prefers-color-scheme:dark){:root{--bg:#1c2127;--card:#242a31;--tx:#e8e4dd;--mu:#a9a297;--ln:#39414a;--ok:#8fc7a4}}
body{margin:0;background:var(--bg);color:var(--tx);font:17px/1.55 system-ui,Segoe UI,Arial,sans-serif}
main{max-width:1100px;margin:0 auto;padding:16px}h1{font-size:23px}h2{font-size:19px;margin:0 0 8px}h3{font-size:16px;margin:14px 0 6px}
.item{background:var(--card);border:1px solid var(--ln);border-radius:10px;padding:14px 16px;margin:14px 0}
.tw{overflow-x:auto}table{border-collapse:collapse;font-size:14px;min-width:100%}th,td{border:1px solid var(--ln);padding:5px 7px;text-align:left;vertical-align:top}th{background:var(--bg);font-weight:600}
.s{color:var(--mu);font-size:14px}code{font-size:13px;word-break:break-all}"""
pag = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MCR: mapa astral de cada sorteio, signo de maior sorte</title><style>{css}</style></head><body><main>
<h1>MCR · mapa astral de cada sorteio e o signo de maior sorte (06/12/2026)</h1>
<p class="s">Feito por Claude, fora do Nerael. Em cada bloco: ✅ aprovado / ❌ reprovado / 🟡 revisar, etiquetas, texto ou 🎤. O salvamento é automático. Leitura simbólica: o resultado é medido contra o acaso, sem suavizar.</p>
{''.join(itens)}
</main></body></html>"""
open(os.path.join(SAIDA, "AVAL_MAPA_SORTE.html"), "w", encoding="utf-8").write(pag)
print("página", len(pag))
