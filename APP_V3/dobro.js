// MCR · tela "Dobro 07/12" (Claude, 07/12/2026): resultado do dobro de técnicas + calculadoras ao vivo (conferir sorteio, melhor entre N, último faltante).
// Todos os números do resumo vêm de dados_dobro.js (montar_dobro.py); as calculadoras rodam aqui, na hora, sem servidor.
(function () {
  "use strict";
  const DB = window.MCR_DOBRO;
  const f = (x, d = 2) => (x === null || x === undefined || Number.isNaN(+x)) ? "–" : (+x).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
  const mi = x => (+x).toLocaleString("pt-BR");
  const erfc = x => { const z = Math.abs(x), t = 1 / (1 + 0.5 * z); const r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277))))))))); return x >= 0 ? r : 2 - r; };
  const parse = txt => [...new Set((String(txt).match(/\d+/g) || []).map(Number).filter(n => n >= 1 && n <= 60))];
  const fm = v => v.map(x => String(x).padStart(2, "0")).join(" ");

  window.MCR_TELA_DOBRO = function (c, H) {
    const { $, $$, esc, nf, pct, linha, cauda } = H;
    if (!DB) { c.insertAdjacentHTML("beforeend", `<div class="vidro painel"><p>dados_dobro.js não carregou (rode montar_dobro.py).</p></div>`); return; }
    const R = DB.resumo, B = R.B, A = R.A_novas, Aa = R.A_antigas, V = DB.faltante;
    // ------------------------------------------------------------ 1. resumo
    const kp = [
      [mi(B.n_tecnicas), "técnicas B novas", `melhor |z| ${f(B.real.max_abs_rs)}; chance de o acaso igualar ${f(B.p.max_abs_rs, 3)} (${B.n_nulos} mundos)`],
      [mi(R.ghost_total_formulas), "fórmulas fantasmas afins", "5 famílias; o acaso procurando entre o mesmo número acha igual"],
      [mi(A.n), "receitas novas (1 a 4 termos)", `maior |z| ${f(A.max_abs)}; ${A.nulos.length} mundos ao acaso${A.p_max_abs !== undefined ? "; p " + f(A.p_max_abs, 3) : ""}`],
      [mi(Aa ? Aa.executadas : 0), "receitas antigas mapeadas", Aa ? `maior |z| ${f(Aa.max_abs)}` : ""]
    ];
    c.insertAdjacentHTML("beforeend", `<div class="g4">${kp.map(k => `<div class="vidro kpi"><div class="v">${k[0]}</div><div class="d">${esc(k[1])}</div><p class="sub" style="font-size:12px">${esc(k[2])}</p></div>`).join("")}</div>
      <div class="vidro painel"><h3>Leitura honesta</h3><p>${esc(DB.leitura)}</p></div>`);
    // ------------------------------------------------------------ 2. conferir sorteio ao vivo
    const conjuntos = DB.conjuntos;
    c.insertAdjacentHTML("beforeend", `<div class="vidro painel"><h3>Conferir um sorteio ao vivo</h3>
      <p class="sub">Digite as 6 dezenas sorteadas. O programa confere todos os palpites congelados e diz a chance exata de o acaso fazer igual.</p>
      <div class="controles"><label>conjunto <select id="dc-conj">${conjuntos.map((k, i) => `<option value="${i}">${esc(k.nome)}</option>`).join("")}</select></label>
      <label>sorteio <input id="dc-sorteio" type="text" size="26" placeholder="ex.: 33 36 44 46 47 60" data-dica="6 dezenas separadas por espaço"></label>
      <button class="bt" id="dc-3095" data-dica="Preenche com o concurso 3095">usar o 3095</button></div><div id="dc-res"></div></div>`);
    const confere = () => {
      const k = conjuntos[+$("#dc-conj").value], s = new Set(parse($("#dc-sorteio").value));
      if (s.size !== 6) { $("#dc-res").innerHTML = `<p class="sub">faltam dezenas (${s.size} de 6)</p>`; return; }
      $("#dc-res").innerHTML = `<div class="tab-rola"><table><thead><tr><th>palpite</th><th>dezenas</th><th class="n">acertos</th><th class="n">chance do acaso (≥ esses acertos)</th></tr></thead><tbody>${k.itens.map(p => {
        const h = p.dezenas.filter(x => s.has(x)).length, ch = cauda(p.dezenas.length, h);
        return `<tr><td>${esc(p.nome)}</td><td>${fm(p.dezenas)}</td><td class="n">${h}</td><td class="n">${pct(ch, 2)}</td></tr>`; }).join("")}</tbody></table></div>`;
    };
    $("#dc-conj").onchange = confere; $("#dc-sorteio").oninput = confere;
    $("#dc-3095").onclick = () => { $("#dc-conj").value = conjuntos.findIndex(k => k.nome.indexOf("3095") >= 0); $("#dc-sorteio").value = "33 36 44 46 47 60"; confere(); };
    // ------------------------------------------------------------ 3. melhor entre N
    c.insertAdjacentHTML("beforeend", `<div class="vidro painel"><h3>Quanto vale o "melhor de N"</h3>
      <p class="sub">Procurar entre N hipóteses sempre acha uma que parece forte. Informe o z da melhor e o N: o programa diz a chance de o acaso achar um z desses só por procurar.</p>
      <div class="controles"><label>z da melhor <input id="dn-z" type="number" step="0.1" value="${f(B.real.max_abs_rs, 2).replace(",", ".")}" style="width:90px"></label>
      <label>N hipóteses <input id="dn-n" type="number" min="1" value="${B.n_tecnicas}" style="width:110px"></label></div><div id="dn-res"></div></div>`);
    const melhor = () => {
      const z = +$("#dn-z").value || 0, N = Math.max(1, +$("#dn-n").value || 1), p = erfc(Math.abs(z) / Math.SQRT2), pa = 1 - Math.pow(1 - p, N);
      $("#dn-res").innerHTML = `${linha("chance de UMA hipótese chegar a |z| ≥ " + f(Math.abs(z)), pct(p, 4))}${linha("chance de PELO MENOS UMA em " + mi(N) + " chegar lá, só por acaso", pct(pa, 2))}${linha("quantas esperar chegar lá, só por acaso", f(N * p, 2))}
        <p class="sub">${pa > 0.05 ? "Dentro do que o acaso faz sozinho: não é evidência." : "O acaso raramente faria isso: vale vigiar nos próximos concursos."}</p>`;
    };
    ["#dn-z", "#dn-n"].forEach(s => $(s).oninput = melhor); melhor();
    // ------------------------------------------------------------ 4. último faltante ao vivo
    const NOMES = { votos: "votos das técnicas", bayes: "Bayes ingênuo", ridge_tecnicas: "regressão nas técnicas", ridge_classes: "regressão nas classes (resto, década, final, signo)", comite: "comitê dos 4" };
    const rv = V.real, pm = V.por_metodo_p;
    c.insertAdjacentHTML("beforeend", `<div class="vidro painel"><h3>Último faltante ao vivo</h3>
      <p class="sub">Quando o grupo de 36 pega 5 das 6, qual das 24 dezenas de fora faltou? Cole o grupo e as linhas de chute do concurso (<code>fonte,n1,...,n6</code>, uma por linha, como em linhas_de_chute.csv). O programa ordena as 24 candidatas por quatro métodos com pesos treinados em ${mi(V.pesos.n_treino)} casos. <b>Aviso:</b> no teste cada método acertou no nível do acaso (1 em 24).</p>
      <div class="controles"><label>grupo de 36 <textarea id="uf-grupo" rows="2" cols="46" placeholder="as 36 dezenas do grupo"></textarea></label>
      <label>signo do sorteio <select id="uf-signo">${V.signos.map((s, i) => `<option value="${i}">${esc(s)}</option>`).join("")}</select></label></div>
      <label>linhas de chute <textarea id="uf-linhas" rows="6" cols="60" placeholder="TEC_ESPELHO,3,12,14,40,50,52"></textarea></label>
      <div><button class="bt" id="uf-ir">Ordenar candidatas</button></div><div id="uf-res"></div></div>
      <div class="vidro painel"><h3>Como cada método foi no teste (${V.validacao} casos de validação, ${V.nulos_n} mundos ao acaso)</h3><div class="tab-rola"><table><thead><tr><th>método</th><th class="n">top 1</th><th class="n">top 3</th><th class="n">top 5</th><th class="n">posto médio</th><th class="n">p (top 3)</th></tr></thead><tbody>${Object.keys(rv).map(m => `<tr><td>${esc(m)}</td><td class="n">${rv[m].top1}</td><td class="n">${rv[m].top3}</td><td class="n">${rv[m].top5}</td><td class="n">${f(rv[m].posto_medio)}</td><td class="n">${f(pm[m].z_top3, 3)}</td></tr>`).join("")}<tr><td><b>acaso</b></td><td class="n">${f(V.acaso.top1, 1)}</td><td class="n">${f(V.acaso.top3, 1)}</td><td class="n">${f(V.acaso.top5, 1)}</td><td class="n">12,50</td><td class="n">–</td></tr></tbody></table></div>
      <p class="sub">Melhor entre os métodos: z ${f(V.max_entre_metodos.z_top3.real)} contra ${f(V.max_entre_metodos.z_top3.acaso_media)} que o acaso acha em média (chance de igualar ${f(V.max_entre_metodos.z_top3.p, 3)}).</p></div>`);
    $("#uf-ir").onclick = () => {
      const grupo = new Set(parse($("#uf-grupo").value)), sg = +$("#uf-signo").value; const W = V.pesos;
      if (grupo.size < 6 || grupo.size > 59) { $("#uf-res").innerHTML = `<p class="sub">Informe as dezenas do grupo (36).</p>`; return; }
      const idx = {}; W.tecnicas.forEach((t, i) => idx[t] = i); const cand = []; for (let n = 1; n <= 60; n++) if (!grupo.has(n)) cand.push(n);
      const bits = cand.map(() => new Array(W.tecnicas.length).fill(0)); let conhecidas = 0, desconhecidas = new Set();
      ($("#uf-linhas").value || "").split(/\r?\n/).forEach(l => { const m = l.split(","); if (m.length < 7) return; const nome = m[0].trim().replace(/^\d+\s*;/, ""); const ns = m.slice(m.length - 6).map(Number);
        if (!(nome in idx)) { desconhecidas.add(nome); return; } conhecidas++; ns.forEach(n => { const k = cand.indexOf(n); if (k >= 0) bits[k][idx[nome]] = 1; }); });
      const cls = cand.map(n => { const v = new Array(30).fill(0); v[n % 12] = 1; v[12 + Math.floor((n - 1) / 10)] = 1; v[18 + n % 10] = 1; v[28] = ((n - 1) % 12 === sg) ? 1 : 0; v[29] = ((n - 1) % 12 === (sg + 6) % 12) ? 1 : 0; return v; });
      const dot = (a, w) => a.reduce((s, x, i) => s + x * w[i], 0);
      const S = { votos: bits.map(b => b.reduce((s, x) => s + x, 0)), bayes: bits.map(b => dot(b, W.bayes)), ridge_tecnicas: bits.map(b => dot(b, W.ridge_tecnicas)), ridge_classes: cls.map(v => dot(v, W.ridge_classes)) };
      const pos = v => { const o = v.map((x, i) => [x, i]).sort((a, b) => b[0] - a[0] || a[1] - b[1]); const r = new Array(v.length); o.forEach((e, k) => r[e[1]] = k); return r; };
      const P = Object.fromEntries(Object.keys(S).map(m => [m, pos(S[m])])); S.comite = cand.map((_, i) => Object.keys(P).reduce((s, m) => s + (cand.length - P[m][i]) / cand.length, 0)); P.comite = pos(S.comite);
      const rows = Object.keys(NOMES).map(m => { const o = cand.map((n, i) => [n, P[m][i]]).sort((a, b) => a[1] - b[1]).slice(0, 5).map(e => String(e[0]).padStart(2, "0")); return `<tr><td>${esc(NOMES[m])}</td><td>${o.join("  ")}</td></tr>`; }).join("");
      $("#uf-res").innerHTML = `<p class="sub">${conhecidas} linhas reconhecidas${desconhecidas.size ? "; ignoradas (nome não treinado): " + esc([...desconhecidas].slice(0, 6).join(", ")) : ""}. ${cand.length} candidatas.</p><div class="tab-rola"><table><thead><tr><th>método</th><th>5 primeiras candidatas</th></tr></thead><tbody>${rows}</tbody></table></div><p class="sub">Lembrete: nenhuma ordem aqui é melhor que sorteio ao acaso entre as candidatas (1 em ${cand.length}) nos testes feitos.</p>`;
    };
  };
})();
