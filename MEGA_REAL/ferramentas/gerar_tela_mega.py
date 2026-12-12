# -*- coding: utf-8 -*-
"""Gera a tela 08 do MCR (Prova do acaso) com os NÚMEROS REAIS da rodada na Mega, no mesmo desenho das telas V2
(moldura do Windows + mcr.css + nav.js). Claude, 20/11/2026. Grava em TELAS_V2\\tela_08_prova_do_acaso_MEGA_REAL.html.
Uso: python gerar_tela_mega.py <MEGA_REAL>"""
import os, sys, json, html
base = sys.argv[1]; telas = os.path.join(base, '..', 'TELAS_V2')
C = json.load(open(os.path.join(base, 'COMPARACAO.json'), encoding='utf-8'))
V = json.load(open(os.path.join(base, 'VERIFICACAO.json'), encoding='utf-8'))
e = html.escape
linhas = ''.join(f"<tr><td>{e(t['categoria'])}</td><td class='n'>{t['real']}</td><td class='n'>{t['simuladas_media']}</td><td class='n'>{t['simuladas_com_algum']} de {C['simuladas']}</td>"
                 f"<td>{'<span class=\"tag t-sup\">só na real</span>' if t['p_empirico'] < 0.06 and t['real'] > 0 else '<span class=\"tag t-aca\">igual ao acaso</span>'}</td></tr>" for t in C['categorias'])
ap = ''.join(f"<tr><td>{e(k.replace('~', ' × '))}</td><td class='n'>{v['real']:+.3f}</td><td class='n'>{v['simuladas_max']:.3f}</td><td class='n'>{v['p']:.3f}</td></tr>"
             for k, v in V.items() if k != 'previsao')
pv = V['previsao']
r = C['resumo_real']
pagina = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>MCR - Prova do acaso (Mega real)</title>
<link rel="stylesheet" href="../../_MOLDURA_WINDOWS/moldura.css"><link rel="stylesheet" href="mcr.css"><script src="../../_MOLDURA_WINDOWS/icones.js"></script>
<style>.corpo{{grid-template-columns:78px 1fr 380px}} body{{font-size:15px}} table{{font-size:14px}} h4{{font-size:14px}}
.grande{{display:flex;align-items:center;gap:16px;padding:14px 16px;border-radius:14px;background:linear-gradient(135deg,rgba(148,163,184,.18),rgba(148,163,184,.05));border:1px solid rgba(148,163,184,.45)}}
.grande .t{{font-size:28px;font-weight:700;letter-spacing:.5px}} .grande .p{{font-size:15px}}</style></head><body><div class="janela">
<div class="titulo" data-tela="Prova do acaso — rodada REAL na Mega (20/11/2026)"></div>
<div class="fita" data-on="08" data-estado="rodada concluída: 22 de 22"></div>
<div class="corpo">
 <div class="vidro barra-lateral"><a class="ferr on" href="tela_08_prova_do_acaso_MEGA_REAL.html" data-ico="dado">Baterias</a><div class="ferr" data-ico="camada">Controles</div><a class="ferr" href="tela_06_biblioteca.html" data-ico="livro">Padrões</a></div>
 <div class="vidro painel" style="display:flex;flex-direction:column;gap:10px;overflow:auto">
  <div class="grande"><div><div class="t">PARA PREVER O SORTEIO: NÃO DIFERE DO ACASO</div><div class="p">{r['linhas']} concursos (1 a {r['linhas']}), {r['colunas']} colunas. O MCR v5 achou 0 regras que antecipam dezenas; as 20 Megas simuladas (sorteio justo) deram em média {next((t['simuladas_media'] for t in C['categorias'] if 'regra de dezena combinada' in t['categoria']), 0)}. O que ele achou de real é sobre quem APOSTA, não sobre o sorteio.</div></div></div>
  <div class="cx"><h4 data-ico="lista" data-t="14">O que o MCR achou na Mega real × 20 Megas simuladas</h4>
   <table><tr><th>tipo de achado</th><th class="n">real</th><th class="n">simuladas (média)</th><th class="n">simuladas com algum</th><th>resultado</th></tr>{linhas}</table>
   <div class="pequeno" style="margin-top:6px">"Igual ao acaso" = aparece igual numa loteria justa (é matemática do jogo ou do prêmio). Com 20 simuladas, a menor chance mostrável é 1 em 21 (0,048).</div></div>
  <div class="cx"><h4 data-ico="alvo" data-t="14">Conferência independente (por posição, não se engana com picos)</h4>
   <table><tr><th>par</th><th class="n">força na real</th><th class="n">máximo nas simuladas</th><th class="n">chance de acaso</th></tr>{ap}</table>
   <div class="pequeno" style="margin-top:6px">Concurso com muitas dezenas baixas (1–31, datas de aniversário) tem mais ganhadores de quadra e quina e prêmio menor por ganhador: é o comportamento dos apostadores.</div></div>
  <div class="cx"><h4 data-ico="grafico" data-t="14">Previsão: conta do concurso t contra o t+1</h4>
   <p>Maior força na Mega real: <b>{pv['maior_real']:.3f}</b>; nas simuladas a maior ficou entre {pv['simuladas'][0]:.3f} e {pv['simuladas'][1]:.3f}. Acima de 3 desvios do acaso: <b>{pv['acima_3dp']}</b>.</p></div>
 </div>
 <div class="vidro painel" style="overflow:auto"><h3 data-ico="escudo" data-t="14">Honestidade</h3>
  <p class="pequeno">Sorteio da Mega é aleatório. Nada aqui é palpite: cada aposta de 6 dezenas continua com 1 chance em 50.063.860.</p>
  <h3 data-ico="raio" data-t="14" style="margin-top:12px">Defeito do próprio MCR</h3>
  <p class="pequeno">No controle embaralhado (onde não pode haver padrão) o MCR v5 ainda listou relações "ao quadrado" entre colunas de picos (ganhadores). Esses falsos não entraram na conclusão: só conta o que aparece na real e NÃO aparece nas simuladas. Correção proposta: conferir também as relações ao quadrado nas diferenças.</p>
  <h3 data-ico="fio" data-t="14" style="margin-top:12px">SUTIL (o miúdo) confere</h3>
  <p class="pequeno">Concursos 2.541–2.874: 19.890 testes (frequência, pares, ritmo, dezena puxa dezena) e 0 passaram o ajuste; os "quase" (15) ficam abaixo do que o acaso sozinho daria (~20).</p>
 </div>
</div><div class="status" data-msg="dados: MEGA_REAL\\COMPARACAO.json e VERIFICACAO.json"></div></div>
<script src="nav.js"></script></body></html>"""
destino = os.path.join(telas, 'tela_08_prova_do_acaso_MEGA_REAL.html')
open(destino, 'w', encoding='utf-8').write(pagina)
print(destino)
