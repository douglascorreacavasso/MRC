// MCR · Laboratório de Padrões — APP_V3 (Claude, 02/12/2026). Sem biblioteca externa; funciona aberto direto do arquivo.
// Todos os números vêm de window.MCR_DADOS (dados.js, gerado por montar_dados.py a partir dos resultados medidos).
"use strict";
(function () {
  const REAL = window.MCR_DADOS;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const nf = (x, d = 0) => (x === null || x === undefined || Number.isNaN(+x)) ? "–" : (+x).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
  const pct = (x, d = 1) => nf(100 * x, d) + "%";
  const guardar = (k, v) => { try { localStorage.setItem("mcr3_" + k, JSON.stringify(v)); } catch (e) { /* sem armazenamento: segue */ } };
  const ler = (k, pad) => { try { const v = localStorage.getItem("mcr3_" + k); return v === null ? pad : JSON.parse(v); } catch (e) { return pad; } };

  // ------------------------------------------------------------------ conta exata (hipergeométrica das 60 dezenas)
  const C = (n, k) => { if (k < 0 || k > n) return 0; let r = 1; for (let i = 1; i <= k; i++) r = r * (n - k + i) / i; return r; };
  const C606 = C(60, 6);
  const pmf = (K, h) => C(K, h) * C(60 - K, 6 - h) / C606;
  const cauda = (K, m) => { let s = 0; for (let h = m; h <= 6; h++) s += pmf(K, h); return s; };

  // ------------------------------------------------------------------ configurações
  const CFG_PAD = {
    tema: "escuro", texto: "normal", anim: "sim", vidro: 16, regua: "ambas", alfa: 0.01, treino: 60, sims: 300, correcao: "hc",
    niveis: [2, 3, 4, 5, 6], fonteGrade: "nome", ram: 4, paginada: true, pasta: "E:\\MCR_LAB\\workspace", soLeitura: true,
    gravarGrafo: true, exportar: "html", virgula: true, dicas: true, atrasoDica: 450, travaVazamento: true, mostrarSemPoder: true,
    som: false, autosalvar: true, idioma: "pt-BR", grafoRotulos: "auto", grafoForca: 1, capturaTela: true
  };
  let CFG = Object.assign({}, CFG_PAD, ler("cfg", {}));
  const salvarCfg = () => { guardar("cfg", CFG); aplicarCfg(); };
  function aplicarCfg() {
    const r = document.documentElement;
    r.dataset.tema = CFG.tema; r.dataset.texto = CFG.texto; r.dataset.anim = CFG.anim;
    // 0.1.15: pede ao programa desktop para pintar a barra de título com a cor do tema
    try { if (window.chrome && window.chrome.webview) { const st = getComputedStyle(r); window.chrome.webview.postMessage({ barra: st.getPropertyValue("--fundo").trim() || "#161c23", texto: CFG.tema === "claro" ? "#1d2631" : "#dce6f0" }); } } catch (_) {}
    $$(".vidro,.vidro-barra,.cartao,.atalho,.bt").forEach(e => { e.style.backdropFilter = e.style.webkitBackdropFilter = CFG.vidro ? `blur(${CFG.vidro}px) saturate(125%)` : "none"; });
  }

  // ------------------------------------------------------------------ fonte dos dados (real ou aula)
  let emAula = false;
  const D = () => (emAula && window.MCR_AULA) ? window.MCR_AULA : REAL;

  // ------------------------------------------------------------------ ícones (desenho próprio, traço fino)
  const ICO = {
    projetos: '<path d="M3 7h7l2 2h9v10H3z"/><path d="M7 13h10M7 16h6"/>',
    painel: '<path d="M3 13h7V3H3zM14 21h7V11h-7zM3 21h7v-5H3zM14 8h7V3h-7z"/>',
    fontes: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    cinza: '<rect x="3" y="3" width="4" height="18"/><rect x="10" y="8" width="4" height="13"/><rect x="17" y="13" width="4" height="8"/>',
    hipoteses: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14M12 17.5v.5"/>',
    mesa: '<path d="M4 4h16v16H4zM4 9.3h16M4 14.6h16M9.3 4v16M14.6 4v16"/>',
    acaso: '<rect x="4" y="4" width="16" height="16" rx="3"/><circle cx="9" cy="9" r="1.2"/><circle cx="15" cy="15" r="1.2"/><circle cx="15" cy="9" r="1.2"/><circle cx="9" cy="15" r="1.2"/>',
    fantasmas: '<path d="M6 20V10a6 6 0 0 1 12 0v10l-2-1.5-2 1.5-2-1.5-2 1.5-2-1.5z"/><circle cx="10" cy="10" r=".8"/><circle cx="14" cy="10" r=".8"/>',
    varredura: '<circle cx="11" cy="11" r="7"/><path d="M16 16l5 5M8 11h6M11 8v6"/>',
    garantia: '<path d="M12 3l8 4v5c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V7z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    grafo: '<circle cx="5" cy="6" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="12" cy="18" r="2"/><circle cx="12" cy="10" r="2"/><path d="M6.7 7l3.6 2M17.3 7l-3.6 2M12 12v4"/>',
    dobro: '<path d="M4 6h7v7H4zM13 11h7v7h-7z"/><path d="M11 9.5h2.5V13M13 15.5H10.5V11"/>',
    tempo: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    config: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    ajuda: '<path d="M4 5h11a3 3 0 0 1 3 3v12H7a3 3 0 0 1-3-3z"/><path d="M8 9h6M8 13h6"/>'
  };
  const ico = n => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${ICO[n] || ""}</svg>`;
  // ícone do programa: grade 4x4 de pontos com um caminho (o padrão) ligando alguns deles
  const PONTOS = []; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) PONTOS.push([24 + j * 24, 24 + i * 24]);
  const CAMINHO = [12, 9, 5, 6, 2, 3];
  function svgApp(t = 1) {
    let s = `<defs><linearGradient id="gA" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--aco)"/><stop offset="1" stop-color="var(--gelo)"/></linearGradient></defs>`;
    s += `<rect x="4" y="4" width="112" height="112" rx="26" fill="none" stroke="url(#gA)" stroke-opacity=".5" stroke-width="2"/>`;
    const vis = Math.max(0, Math.min(1, t));
    const nLig = Math.floor(vis * (CAMINHO.length - 1) * 10) / 10;
    for (let k = 0; k < CAMINHO.length - 1; k++) {
      const f = Math.max(0, Math.min(1, nLig - k)); if (f <= 0) break;
      const a = PONTOS[CAMINHO[k]], b = PONTOS[CAMINHO[k + 1]];
      s += `<line x1="${a[0]}" y1="${a[1]}" x2="${a[0] + (b[0] - a[0]) * f}" y2="${a[1] + (b[1] - a[1]) * f}" stroke="url(#gA)" stroke-width="5" stroke-linecap="round"/>`;
    }
    PONTOS.forEach((p, i) => {
      const noCaminho = CAMINHO.includes(i);
      s += `<circle cx="${p[0]}" cy="${p[1]}" r="${noCaminho ? 6 : 4}" fill="${noCaminho ? "var(--gelo)" : "var(--aco)"}" fill-opacity="${noCaminho ? 1 : .45 * Math.min(1, vis * 3)}"/>`;
    });
    return s;
  }
  const svgAppTag = () => `<img src="mrc-logo.png" alt="MRC" style="width:100%;height:100%;object-fit:contain">`;

  // ------------------------------------------------------------------ balões de dica (passar o mouse ou segurar o dedo)
  const dica = $("#dica"); let tDica = null;
  function mostrarDica(el) {
    if (!CFG.dicas) return;
    const txt = el.dataset.dica; if (!txt) return;
    const tit = el.dataset.dicaTit || (el.textContent || "").trim().split("\n")[0].slice(0, 40);
    dica.innerHTML = (tit ? `<b>${esc(tit)}</b>` : "") + esc(txt);
    dica.hidden = false;
    const r = el.getBoundingClientRect(), d = dica.getBoundingClientRect();
    let x = r.left + r.width / 2 - d.width / 2, y = r.bottom + 8;
    if (y + d.height > innerHeight - 6) y = r.top - d.height - 8;
    dica.style.left = Math.max(6, Math.min(innerWidth - d.width - 6, x)) + "px"; dica.style.top = Math.max(6, y) + "px";
  }
  document.addEventListener("mouseover", e => { const el = e.target.closest("[data-dica]"); clearTimeout(tDica); if (!el) { dica.hidden = true; return; } tDica = setTimeout(() => mostrarDica(el), CFG.atrasoDica); });
  document.addEventListener("focusin", e => { const el = e.target.closest("[data-dica]"); if (el) mostrarDica(el); });
  document.addEventListener("focusout", () => { dica.hidden = true; });
  let tToque = null;
  document.addEventListener("touchstart", e => { const el = e.target.closest("[data-dica]"); if (el) tToque = setTimeout(() => mostrarDica(el), 500); }, { passive: true });
  document.addEventListener("touchend", () => { clearTimeout(tToque); setTimeout(() => { dica.hidden = true; }, 1800); });

  // ------------------------------------------------------------------ gaveta de detalhes (tudo é clicável)
  const gav = $("#gaveta"), gavCorpo = $("#gaveta-corpo");
  function abrirGaveta(html) { gavCorpo.innerHTML = html; gav.hidden = false; gav.scrollTop = 0; }
  function fecharGaveta() { gav.hidden = true; $$("tr.sel").forEach(t => t.classList.remove("sel")); }
  $("#bt-gaveta-fechar").onclick = fecharGaveta;
  const linha = (a, b) => `<div class="linha"><span>${a}</span><b>${b}</b></div>`;

  // ------------------------------------------------------------------ gráficos simples em SVG
  function barras(itens, { alt = 180, max = null, cores = ["var(--gelo)", "var(--acaso)"], rot = null, clique = "" } = {}) {
    // itens: [{rot, vals:[a,b], dica}]
    const L = 640, H = alt, m = 30, n = itens.length, gw = (L - m - 10) / Math.max(1, n), nv = itens[0]?.vals.length || 1, bw = Math.min(28, (gw - 10) / nv);
    const M = max ?? Math.max(1e-9, ...itens.flatMap(i => i.vals.map(v => Math.abs(v))));
    let s = `<svg class="graf" viewBox="0 0 ${L} ${H + 34}"><line class="eixo" x1="${m}" y1="${H}" x2="${L}" y2="${H}"/>`;
    itens.forEach((it, i) => {
      const x0 = m + i * gw + (gw - bw * nv) / 2;
      it.vals.forEach((v, k) => {
        const h = Math.max(1, (Math.max(0, v) / M) * (H - 14));
        s += `<rect x="${x0 + k * bw}" y="${H - h}" width="${bw - 3}" height="${h}" rx="3" fill="${cores[k % cores.length]}" fill-opacity="${k ? .55 : .85}" style="cursor:pointer" data-dica="${esc(it.dica || "")}" data-dica-tit="${esc(it.rot)}" ${clique ? `data-clique="${clique}" data-i="${i}"` : ""}/>`;
      });
      s += `<text x="${x0 + bw * nv / 2}" y="${H + 16}" text-anchor="middle">${esc(it.rot)}</text>`;
    });
    return s + "</svg>";
  }
  function linhaTempo(valores, { alt = 90, marcas = [], cor = "var(--gelo)" } = {}) {
    const L = 640, H = alt, n = valores.length, mx = Math.max(1, ...valores);
    const pts = valores.map((v, i) => `${(i / (n - 1 || 1)) * L},${H - (v / mx) * (H - 6) - 3}`).join(" ");
    let s = `<svg class="graf" viewBox="0 0 ${L} ${H}" preserveAspectRatio="none"><polyline points="${pts}" style="fill:none;stroke:${cor};stroke-width:1.3px;vector-effect:non-scaling-stroke"/>`;
    marcas.forEach(([i, txt]) => { const x = (i / (n - 1 || 1)) * L; s += `<line x1="${x}" x2="${x}" y1="0" y2="${H}" stroke="var(--cand)" stroke-dasharray="3 3"><title>${esc(txt)}</title></line>`; });
    return s + "</svg>";
  }
  // cor da célula pelo z (escala fria, sem neon)
  function corZ(z) {
    if (z === null || z === undefined || Number.isNaN(z)) return "transparent";
    const a = Math.min(1, Math.abs(z) / 4);
    return z >= 0 ? `rgba(143,198,220,${.10 + .55 * a})` : `rgba(220,161,156,${.08 + .4 * a})`;
  }

  // ------------------------------------------------------------------ telas
  const TELAS = [
    { id: "projetos", nome: "Projetos", ico: "projetos", dica: "Lista de projetos do MCR e o que ele procurou, achou e melhorou em cada um" },
    { id: "painel", nome: "Painel", ico: "painel", dica: "Resumo do estudo: o que foi medido e o que sobrou" },
    { id: "fontes", nome: "Fontes", ico: "fontes", dica: "De onde vêm os dados (só leitura) e o que cada fonte tem" },
    { id: "cinza", nome: "Tons de cinza", ico: "cinza", dica: "511 combinações de grupos × 2, 3, 4, 5 e 6 dentro, com a chance exata" },
    { id: "hipoteses", nome: "Configuração de hipóteses", ico: "hipoteses", dica: "Receita de investigação por projeto; hipóteses anteriores continuam disponíveis" },
    { id: "mesa", nome: "Mesa de atacantes", ico: "mesa", dica: "100 mil ciclos: 20 atacantes tentam enganar cada técnica" },
    { id: "acaso", nome: "Prova do acaso", ico: "acaso", dica: "Higher Criticism e treino → teste: o real contra o acaso do mesmo tamanho" },
    { id: "fantasmas", nome: "Fantasmas", ico: "fantasmas", dica: "Variáveis fantasma nos números que os grupos não pegaram" },
    { id: "varredura", nome: "Varredura", ico: "varredura", dica: "749 colunas de 6 fontes cruzadas; vazamento do futuro marcado" },
    { id: "garantia", nome: "Garantia t se m", ico: "garantia", dica: "Quantas linhas de 6 garantem t acertos se m caírem na união" },
    { id: "criativo", nome: "Modo Criativo do MRC", ico: "grafo", dica: "Formas matemáticas, expressão e resultado em um laboratório somente leitura" },
    { id: "grafo", nome: "Grafo", ico: "grafo", dica: "Grafo de aprendizado: fontes, famílias, técnicas, atacantes, hipóteses e experimentos" },
    { id: "tempo", nome: "Linha do tempo", ico: "tempo", dica: "Cada experimento, na ordem em que foi feito" },
    { id: "dobro", nome: "Técnicas × acaso", ico: "dobro", dica: "O dobro de técnicas, fórmulas e receitas contra o acaso, e calculadoras ao vivo: conferir sorteio, melhor de N, último faltante" },
    { id: "config", nome: "Configurações", ico: "config", dica: "Aparência, régua do acaso, leitura, grafo, exportação, privacidade" },
    { id: "ajuda", nome: "Ajuda e manual", ico: "ajuda", dica: "Manual curto, atalhos, passo a passo e aulas" }
  ];
  const MEGA_TELAS=new Set(["painel","fontes","cinza","hipoteses","mesa","acaso","fantasmas","varredura","garantia","grafo","tempo","dobro"]);
  let megaScope=false, projectTitle="";
  // 0.1.14: com qualquer projeto aberto, Painel, Fontes, Hipóteses, Varredura e Grafo mostram o bloco desse projeto.
  const projetoAtual=()=>(window.MRC_PROJECTS&&window.MRC_PROJECTS.current&&window.MRC_PROJECTS.current())||null;
  const projetoAberto=()=>!!projetoAtual();
  const TELAS_DO_PROJETO=new Set(["painel","fontes","hipoteses","varredura","grafo"]);
  const telaPermitida=id=>id==="criativo"?projetoAberto()&&!emAula:emAula||megaScope||!MEGA_TELAS.has(id)||(TELAS_DO_PROJETO.has(id)&&projetoAberto());
  const visibleTabs=()=>TELAS.filter(t=>telaPermitida(t.id));
  let telaAtual = "projetos";
  const R = {};   // render de cada tela

  function montarAbas() {
    $("#abas").innerHTML = visibleTabs().map(t => `<button data-tela="${t.id}" data-dica="${esc(t.dica)}" data-dica-tit="${esc(t.nome)}">${ico(t.ico)}<span>${t.nome}</span></button>`).join("");
    $$("#abas button").forEach(b => b.onclick = () => irPara(b.dataset.tela));
  }
  function irPara(id) {
    if (!R[id] || !telaPermitida(id)) id = "projetos";
    telaAtual = id; guardar("tela", id);
    $$("#abas button").forEach(b => b.classList.toggle("on", b.dataset.tela === id));
    fecharGaveta();
    grafoAuditoria=null;
    const c = $("#conteudo"); c.innerHTML = ""; c.scrollTop = 0;
    R[id](c);
    aplicarCfg();
    document.dispatchEvent(new CustomEvent("mcr:tela", { detail: id }));
  }
  window.MCR = { setProjectScope(isMega,title=""){megaScope=!!isMega;projectTitle=title;montarAbas();$$("#abas button").forEach(b=>b.classList.toggle("on",b.dataset.tela===telaAtual));$("#topo-estudo").textContent=emAula?"MODO AULA · dados de treino":title?"Projeto: "+title:"Procurador universal de padrões";}, irPara, abrirGaveta, D, get emAula() { return emAula; }, cauda, pmf, C, nf, esc };

  function cabecalho(c, tit, intro, extra = "") {
    c.insertAdjacentHTML("beforeend", `<div class="tela-tit"><h2>${tit}</h2>${emAula ? '<span class="tag candidato">dados de treino</span>' : ""}${extra}</div><p class="tela-intro">${intro}</p>`);
  }

  // --- Painel
  R.painel = c => {
    const d = D(), g = d.grafo?.nos || [];
    const hip = g.filter(n => n.tipo === "hipotese");
    const cont = k => hip.filter(h => h.classe === k).length;
    cabecalho(c, "Painel do estudo", emAula ? "Estudo de treino: 120 sorteios inventados e 9 grupos, com um padrão escondido de propósito. Ache-o nas aulas." :
      "Projeto Mega (treino de procura de padrões): tudo o que já foi medido, com a régua do acaso de cada medida. Clique em qualquer número para ver de onde ele vem.");
    const kp = [
      ["conc", nf(emAula ? d.debate.concursos.length : 3089), "concursos lidos", "Sorteios 1 a 3.089 (no Debate IA: 369 concursos, 2.559 a 2.927)."],
      ["col", nf(emAula ? 9 : d.varredura.total_colunas), emAula ? "grupos de treino" : "colunas cruzadas", "Sorteio, Caixa, céu do ASTRAL, 47 técnicas, Laboratório Esotérico e DNA_CACHE, alinhados por concurso."],
      ["comb", nf(511 * 5 * 2 + (emAula ? 0 : 1128 * 5)), "testes de tons de cinza", "511 combinações × 5 níveis × (nome e posição) no Debate IA + 1.128 combinações × 5 níveis nas 47 técnicas."],
      ["cic", nf(emAula ? 0 : 100000), "ciclos com atacantes", "20 atacantes × 5.000 mundos para cada técnica nova (10 tentam enganar, 10 escondem um efeito de verdade)."]
    ];
    c.insertAdjacentHTML("beforeend", `<div class="g4">${kp.map(k => `<div class="vidro kpi" data-kpi="${k[0]}" data-dica="${esc(k[3])}" data-dica-tit="${esc(k[2])}"><div class="v">${k[1]}</div><div class="d">${k[2]}</div></div>`).join("")}</div>`);
    $$("[data-kpi]", c).forEach(e => e.onclick = () => abrirGaveta(`<h3>${esc(e.querySelector(".d").textContent)}</h3><p>${esc(e.dataset.dica)}</p>`));
    if (!emAula) {
      const p3 = d.leva.parte3;
      c.insertAdjacentHTML("beforeend", `<div class="g2" style="margin-top:14px">
        <div class="vidro painel"><h3>Hipóteses, pelo veredito medido</h3>
          <div class="g2">${[["acaso", "no nível do acaso"], ["candidato", "candidatas (vigiar)"], ["real", "mecânica real"], ["defeito", "defeito na fonte"]].map(([k, t]) =>
            `<div class="vidro kpi" data-classe="${k}" data-dica="Abre a lista das hipóteses com este veredito"><div class="v">${cont(k)}</div><div class="d"><span class="tag ${k}">${t}</span></div></div>`).join("")}</div></div>
        <div class="vidro painel"><h3>Concursos que alcançam cada nível (melhor combinação depois do sorteio)</h3>
          ${barras([2, 3, 4, 5, 6].map(m => ({ rot: m + "+", vals: [p3[m].taxa_real, p3[m].taxa_acaso], dica: `real ${pct(p3[m].taxa_real)} · acaso ${pct(p3[m].taxa_acaso)} · menor união ${nf(p3[m].menor_uniao_media_real, 1)} números` })), { clique: "nivel" })}
          <div class="legenda"><span><i style="background:var(--gelo)"></i>real</span><span><i style="background:var(--acaso)"></i>acaso com as mesmas linhas</span></div></div></div>
        <div class="vidro painel"><h3>O que sobrou na mesa (para vigiar no futuro)</h3>${hip.filter(h => h.classe !== "acaso").map(h => `<div class="linha" style="display:flex;justify-content:space-between;gap:10px;padding:7px 0;border-bottom:1px solid var(--borda);cursor:pointer" data-hip="${esc(h.id)}"><span>${esc(h.rot)}</span><span class="tag ${h.classe}">${esc(h.veredito)}</span></div>`).join("")}</div>`);
      $$("[data-classe]", c).forEach(e => e.onclick = () => { filtroHip = e.dataset.classe; irPara("hipoteses"); });
      $$("[data-hip]", c).forEach(e => e.onclick = () => detalheNo(e.dataset.hip));
      $$("[data-clique=nivel]", c).forEach(e => e.onclick = () => { nivelCinza = 2 + (+e.dataset.i); irPara("cinza"); });
    } else {
      c.insertAdjacentHTML("beforeend", `<div class="vidro painel" style="margin-top:14px"><h3>Comece pelas aulas</h3><p>O painel da esquerda mostra a aula atual e a tarefa. Os números destas telas são de treino.</p></div>`);
    }
  };

  // --- Fontes
  R.fontes = c => {
    cabecalho(c, "Fontes de dados", "Tudo é lido só para consultar: nenhuma fonte de origem é alterada. Cada coluna é alinhada pelo número do concurso.");
    if (emAula) { c.insertAdjacentHTML("beforeend", `<div class="vidro painel"><h3>Fonte de treino</h3><p>120 sorteios inventados + 9 grupos de 6 números por sorteio. Um dos grupos tem um efeito plantado.</p></div>`); return; }
    const f = D().varredura.fontes;
    c.insertAdjacentHTML("beforeend", `<div class="g3">${Object.entries(f).map(([k, v]) => `<div class="vidro painel" style="cursor:pointer" data-fonte="${esc(k)}" data-dica="Clique para ver as colunas de exemplo"><h3>${esc(k)}</h3>${linha("colunas", nf(v.colunas))}${linha("concursos", v.primeiro + "–" + v.ultimo)}</div>`).join("")}</div>
      <div class="vidro painel"><h3><span class="tag defeito">vazamento do futuro</span> 6 colunas barradas</h3><p class="sub">As colunas «Sugestao Fut B - Num 1» a «Num 6» do DNA_CACHE são iguais a uma dezena do concurso SEGUINTE em 2.933 a 2.940 de 3.033 concursos. A trava de vazamento tira colunas assim sozinha.</p>
      ${D().varredura.vazamento.map(v => `<div class="linha" style="display:flex;justify-content:space-between;padding:5px 0;border-bottom:1px solid var(--borda)"><span class="mono">${esc(v)}</span><span class="tag defeito">fora</span></div>`).join("")}</div>`);
    $$("[data-fonte]", c).forEach(e => e.onclick = () => { const v = f[e.dataset.fonte]; abrirGaveta(`<h3>${esc(e.dataset.fonte)}</h3>${linha("colunas", nf(v.colunas))}${linha("primeiro concurso", v.primeiro)}${linha("último concurso", v.ultimo)}<p class="sub">Exemplos de colunas:</p>${v.exemplos.map(x => `<div class="mono" style="font-size:12.5px;padding:2px 0">${esc(x)}</div>`).join("")}`); });
  };

  // --- Tons de cinza
  let nivelCinza = 2, fonteCinza = CFG.fonteGrade, ordemCinza = "chance", tamCinza = "todos", buscaCinza = "";
  R.cinza = c => {
    const d = D().debate;
    cabecalho(c, "Tons de cinza", "Para cada combinação de grupos: em quantos concursos ela teve pelo menos 2, 3, 4, 5 ou 6 das sorteadas, contra o esperado exato para o tamanho dela. Azul = acima do esperado; rosado = abaixo. Clique numa linha para ver concurso a concurso.");
    c.insertAdjacentHTML("beforeend", `<div class="controles">
      <span class="seg" data-dica="Grupos pelo nome da técnica ou pela posição na aba">${["nome", "pos"].map(k => `<button data-fonte-c="${k}" class="${fonteCinza === k ? "on" : ""}">${k === "nome" ? "por nome" : "por posição"}</button>`).join("")}</span>
      <label data-dica="O nível usado para ordenar">nível <select id="cz-nivel">${[2, 3, 4, 5, 6].map(m => `<option ${m === nivelCinza ? "selected" : ""}>${m}</option>`).join("")}</select></label>
      <label data-dica="Quantos grupos entram na combinação">grupos <select id="cz-tam"><option value="todos">todos</option>${[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => `<option ${String(n) === tamCinza ? "selected" : ""}>${n}</option>`).join("")}</select></label>
      <label data-dica="Ordenar a tabela">ordem <select id="cz-ordem">${[["chance", "menor chance"], ["z", "maior z"], ["obs", "mais concursos"], ["k", "menor união"]].map(([k, t]) => `<option value="${k}" ${k === ordemCinza ? "selected" : ""}>${t}</option>`).join("")}</select></label>
      <input type="search" id="cz-busca" placeholder="procurar grupo…" value="${esc(buscaCinza)}" data-dica="Mostra só as combinações com este nome">
      <span class="sub" id="cz-resumo"></span></div>
      <div class="tab-rola vidro"><table><thead><tr><th>combinação</th><th class="n" data-dica="Quantos grupos">gr.</th><th class="n" data-dica="Tamanho médio da união (quantos números diferentes)">união</th>${[2, 3, 4, 5, 6].map(m => `<th class="n" data-dica="concursos com ${m} ou mais dentro: real / esperado">${m}+</th>`).join("")}<th class="n" data-dica="Chance de o acaso dar tanto ou mais, no nível escolhido (sem descontar as 511 combinações)">chance</th></tr></thead><tbody id="cz-corpo"></tbody></table></div>
      <p class="sub" style="margin-top:8px">Lembrete medido: com 511 combinações, o acaso sozinho dá cerca de 5 com chance menor que 1% em cada nível. Níveis 4 a 6 têm esperado menor que 1 por combinação: «0 contra 0,1» não prova nem derruba nada.</p>`);
    const desenhar = () => {
      const g = fonteCinza === "nome" ? d.grade_nome : d.grade_pos, m = String(nivelCinza);
      let ls = g.map((l, j) => ({ l, j }));
      if (tamCinza !== "todos") ls = ls.filter(x => x.l.n === +tamCinza);
      if (buscaCinza) ls = ls.filter(x => x.l.c.toLowerCase().includes(buscaCinza.toLowerCase()));
      const chave = { chance: x => x.l.niv[m][3], z: x => -x.l.niv[m][2], obs: x => -x.l.niv[m][0], k: x => x.l.k }[ordemCinza];
      ls.sort((a, b) => chave(a) - chave(b));
      const n1 = ls.filter(x => x.l.niv[m][3] < 0.01).length;
      $("#cz-resumo").textContent = `${nf(ls.length)} combinações · ${n1} com chance < 1% no nível ${m}`;
      $("#cz-corpo").innerHTML = ls.slice(0, 300).map(({ l, j }) => `<tr data-j="${j}"><td class="mono" style="font-size:12.5px">${esc(l.c)}</td><td class="n">${l.n}</td><td class="n">${nf(l.k, 1)}</td>${[2, 3, 4, 5, 6].map(q => { const v = l.niv[q]; return `<td class="n"><span class="cel" style="background:${corZ(v[2])}">${v[0]}/${nf(v[1], 1)}</span></td>`; }).join("")}<td class="n mono">${nf(l.niv[m][3], 4)}</td></tr>`).join("");
      $$("#cz-corpo tr").forEach(tr => tr.onclick = () => { $$("tr.sel").forEach(t => t.classList.remove("sel")); tr.classList.add("sel"); detalheCombinacao(+tr.dataset.j); });
    };
    $$("[data-fonte-c]", c).forEach(b => b.onclick = () => { fonteCinza = b.dataset.fonteC; $$("[data-fonte-c]", c).forEach(x => x.classList.toggle("on", x === b)); desenhar(); });
    $("#cz-nivel").onchange = e => { nivelCinza = +e.target.value; desenhar(); };
    $("#cz-tam").onchange = e => { tamCinza = e.target.value; desenhar(); };
    $("#cz-ordem").onchange = e => { ordemCinza = e.target.value; desenhar(); };
    $("#cz-busca").oninput = e => { buscaCinza = e.target.value; desenhar(); };
    desenhar();
  };
  function detalheCombinacao(j) {
    const d = D().debate, nome = fonteCinza === "nome";
    const l = (nome ? d.grade_nome : d.grade_pos)[j], H = (nome ? d.H_nome : d.H_pos)[j], K = (nome ? d.K_nome : d.K_pos)[j];
    // distribuição de H: real × esperado exato (soma das hipergeométricas de cada concurso)
    const obs = [0, 0, 0, 0, 0, 0, 0], esp = [0, 0, 0, 0, 0, 0, 0];
    H.forEach((h, i) => { obs[h]++; for (let q = 0; q <= 6; q++) esp[q] += pmf(K[i], q); });
    const melhores = H.map((h, i) => ({ h, i })).filter(x => x.h >= 4).slice(-12);
    document.dispatchEvent(new CustomEvent("mcr:combinacao", { detail: { c: l.c, j, fonte: fonteCinza } }));
    abrirGaveta(`<h3 class="mono">${esc(l.c)}</h3><p class="sub">${l.n} grupo(s) · união média de ${nf(l.k, 1)} números · ${d.concursos.length} concursos</p>
      ${[2, 3, 4, 5, 6].map(m => { const v = l.niv[m]; return linha(`${m} ou mais dentro`, `${v[0]} / ${nf(v[1], 1)} · z ${nf(v[2], 2)} · chance ${nf(v[3], 4)}`); }).join("")}
      <h4 style="margin:14px 0 4px">Quantas das 6 caíram dentro, concurso a concurso</h4>${linhaTempo(H, { marcas: melhores.map(x => [x.i, `concurso ${d.concursos[x.i]}: ${x.h} dentro`]) })}
      <h4 style="margin:14px 0 4px">Distribuição: real × esperado exato</h4>${barras(obs.map((o, q) => ({ rot: String(q), vals: [o, esp[q]], dica: `${q} dentro: ${o} concursos (esperado ${nf(esp[q], 1)})` })), { alt: 140 })}
      <div class="legenda"><span><i style="background:var(--gelo)"></i>real</span><span><i style="background:var(--acaso)"></i>esperado</span></div>
      ${melhores.length ? `<h4 style="margin:14px 0 4px">Concursos com 4 ou mais dentro</h4>${melhores.map(x => linha("concurso " + d.concursos[x.i], `${x.h} de 6 · união ${K[x.i]} · sorteio ${d.sorteios[x.i].join(" ")}`)).join("")}` : ""}`);
  }

  // --- Hipóteses
  let filtroHip = "todas";
  R.hipoteses = c => {
    const hs = (D().grafo?.nos || []).filter(n => n.tipo === "hipotese");
    cabecalho(c, "Hipóteses", "Todas ao mesmo tempo, nenhuma esquecida. Cada uma tem o veredito da medida dela. Clique para ver por que e com o que ela se liga no grafo.");
    const cls = [["todas", "todas"], ["acaso", "acaso"], ["candidato", "candidatas"], ["real", "mecânica real"], ["defeito", "defeito na fonte"]];
    c.insertAdjacentHTML("beforeend", `<div class="controles">${cls.map(([k, t]) => `<button class="chip ${filtroHip === k ? "" : "off"}" data-f="${k}" data-dica="Mostrar: ${t}">${t} (${k === "todas" ? hs.length : hs.filter(h => h.classe === k).length})</button>`).join("")}</div>
      <div class="g3" id="hip-grade"></div>`);
    const des = () => { $("#hip-grade").innerHTML = hs.filter(h => filtroHip === "todas" || h.classe === filtroHip).map(h => `<div class="vidro hip" data-id="${esc(h.id)}" data-dica="Clique para o detalhe e as ligações"><span class="tag ${h.classe}">${esc(h.veredito)}</span><b>${esc(h.rot)}</b><p>${esc(h.nota)}</p></div>`).join("") || `<p class="sub">Nenhuma com este veredito.</p>`; $$("#hip-grade .hip").forEach(e => e.onclick = () => detalheNo(e.dataset.id)); };
    $$("[data-f]", c).forEach(b => b.onclick = () => { filtroHip = b.dataset.f; $$("[data-f]", c).forEach(x => x.classList.toggle("off", x !== b)); des(); });
    des();
    if(!emAula){const holder=document.createElement("section");holder.className="vidro painel";c.append(holder);window.MRC_HISTORICO_PESQUISA(holder);const imported=document.createElement("section");imported.className="vidro painel";c.append(imported);window.MRC_HIPOTESES_IMPORTADAS(imported,"mega");const research=document.createElement("section");research.className="vidro painel";c.prepend(research);window.MRC_RESEARCH(research,"mega",["valores"]);}
  };

  // --- Mesa de atacantes
  let limiarMesa = "pior";
  R.mesa = c => {
    if (emAula) { cabecalho(c, "Mesa de atacantes", "Nas aulas esta tela usa os números reais da mesa (não há mesa de treino)."); }
    const ci = REAL.leva.ciclos;
    if (!emAula) cabecalho(c, "Mesa de atacantes", `Um ciclo = um mundo de 369 sorteios gerado por um atacante contra as mesmas linhas dos 9 grupos. ${nf(ci.ciclos_por_atacante)} ciclos × 20 atacantes por técnica. Colunas 1–10 tentam enganar (a técnica não pode disparar); 11–20 escondem um efeito de verdade (a técnica deve achar).`);
    c.insertAdjacentHTML("beforeend", `<div class="controles"><span class="seg" data-dica="Limiar do mundo justo (1% no atacante 1) ou do pior atacante nulo">${[["justo", "limiar justo"], ["pior", "limiar do pior nulo"]].map(([k, t]) => `<button data-lim="${k}" class="${limiarMesa === k ? "on" : ""}">${t}</button>`).join("")}</span><span class="sub">v1 = conta direta; v2 = refeita com as linhas desalinhadas (corrige o atacante 6, que vicia as dezenas baixas).</span></div>
      <div class="tab-rola vidro"><table><thead><tr><th>técnica</th>${ci.atacantes.map((a, i) => `<th class="n" data-dica="${esc(a)} (${ci.tipos[i]})">${i + 1}</th>`).join("")}</tr></thead><tbody id="mesa-corpo"></tbody></table></div>
      <div class="legenda"><span><i style="background:rgba(152,206,178,.6)"></i>fez o que devia (não disparou no nulo / achou o plantado)</span><span><i style="background:rgba(220,161,156,.6)"></i>errou (alarme falso / não achou)</span></div>`);
    const des = () => {
      $("#mesa-corpo").innerHTML = Object.entries(ci.tecnicas).map(([t, v]) => `<tr><td style="white-space:nowrap">${esc(t)}</td>${(limiarMesa === "justo" ? v.taxa_com_limiar_justo : v.taxa_com_limiar_pior_nulo).map((x, i) => {
        const nulo = ci.tipos[i] === "nulo", bom = nulo ? x <= 0.05 : x >= 0.5, a = nulo ? Math.min(1, x * 3) : x;
        const cor = bom ? `rgba(152,206,178,${.18 + .4 * (nulo ? 1 - a : a)})` : `rgba(220,161,156,${.2 + .45 * (nulo ? a : 1 - a)})`;
        return `<td class="n" data-t="${esc(t)}" data-i="${i}"><span class="cel" style="min-width:40px;background:${cor}">${Math.round(100 * x)}%</span></td>`; }).join("")}</tr>`).join("");
      $$("#mesa-corpo td[data-i]").forEach(td => td.onclick = ev => { ev.stopPropagation(); const v = ci.tecnicas[td.dataset.t], i = +td.dataset.i;
        abrirGaveta(`<h3>${esc(td.dataset.t)}</h3><p><b>Atacante ${i + 1}</b>: ${esc(ci.atacantes[i])} <span class="tag ${ci.tipos[i] === "nulo" ? "acaso" : "real"}">${ci.tipos[i]}</span></p>${linha("disparou (limiar justo)", pct(v.taxa_com_limiar_justo[i]))}${linha("disparou (limiar do pior nulo)", pct(v.taxa_com_limiar_pior_nulo[i]))}${linha("limiar justo", nf(v.limiar_justo, 3))}${linha("limiar do pior nulo", nf(v.limiar_pior_nulo, 3))}${linha("pior alarme falso (limiar justo)", pct(v.alarme_falso_pior_nulo_limiar_justo))}${linha("poder médio nos plantados", pct(v.poder_medio_plantados_limiar_pior_nulo))}<p class="sub">${ci.tipos[i] === "nulo" ? "Este atacante não tem efeito nenhum: a técnica disparar aqui é alarme falso." : "Este atacante esconde um efeito de verdade: a técnica disparar aqui é acerto."}</p>`); });
    };
    $$("[data-lim]", c).forEach(b => b.onclick = () => { limiarMesa = b.dataset.lim; $$("[data-lim]", c).forEach(x => x.classList.toggle("on", x === b)); des(); });
    des();
  };

  // --- Prova do acaso
  R.acaso = c => {
    const L = REAL.leva, hc = L.hc;
    cabecalho(c, "Prova do acaso", "Duas réguas. (1) Higher Criticism: todas as combinações em todos os níveis de uma vez — há mais chances pequenas espalhadas do que o acaso dá? (2) Treino → teste: escolhe a melhor nos primeiros 60% e mede uma vez nos 40% seguintes.");
    const fontes = [["debate_nome", "Debate IA, por nome"], ["debate_posicao", "Debate IA, por posição"], ["tecnicas_47", "47 técnicas"]];
    c.insertAdjacentHTML("beforeend", `<div class="g3">${fontes.map(([k, t]) => `<div class="vidro kpi" data-hc="${k}" data-dica="Chance de o acaso dar um HC global maior. Clique para o detalhe por nível."><div class="d">${t}</div><div class="v">${nf(hc[k].chance_global_desalinhado, 2)}</div><div class="d">chance na régua desalinhada · justa ${nf(hc[k].chance_global_justo, 3)}</div></div>`).join("")}</div>
      <div class="vidro painel" style="margin-top:14px"><h3>HC real × 95% do acaso, por nível</h3><div class="controles"><span class="seg">${fontes.map(([k, t], i) => `<button data-hcf="${k}" class="${i ? "" : "on"}">${t}</button>`).join("")}</span></div><div id="hc-graf"></div>
      <div class="legenda"><span><i style="background:var(--gelo)"></i>real</span><span><i style="background:var(--acaso)"></i>95% do acaso desalinhado</span><span><i style="background:var(--aco)"></i>95% do acaso justo</span></div>
      <p class="sub">Desalinhado = os sorteios reais deslocados em relação às linhas (mantém quantas vezes cada dezena saiu). Justo = sorteios simulados ao acaso. Só o nível 2 das 47 técnicas passa da justa (0,025) e some na desalinhada (0,34): é frequência de dezena, não grupo acertando junto.</p></div>
      <div class="vidro painel"><h3>Treino → teste (escolhida no treino, medida uma vez no teste)</h3><div class="tab-rola"><table><thead><tr><th>fonte</th><th>nível</th><th>escolhida no treino</th><th class="n">teste real / esperado</th><th class="n">chance</th><th class="n">&lt; 1% (acaso 5,1)</th></tr></thead><tbody>
      ${["nome", "posição"].flatMap(f => [2, 3, 4, 5, 6].map(m => { const v = L.cinza[f][m]; return `<tr data-tt="${f}|${m}"><td>${f}</td><td>${m}+</td><td class="mono" style="font-size:12.5px">${esc(v.combinacao_escolhida)}</td><td class="n">${v.observado_no_teste} / ${nf(v.esperado_no_teste_da_melhor_do_treino, 1)}</td><td class="n"><span class="cel" style="background:${v.chance_no_teste < .05 ? "rgba(214,196,142,.35)" : "transparent"}">${nf(v.chance_no_teste, 3)}</span></td><td class="n">${v.combinacoes_com_chance_menor_que_1pct}</td></tr>`; })).join("")}</tbody></table></div></div>`);
    const des = k => { const n = hc[k].niveis; $("#hc-graf").innerHTML = barras([2, 3, 4, 5, 6].map(m => ({ rot: m + "+", vals: [Math.max(0, n[m].hc_real), Math.max(0, n[m].hc_desalinhado_95), Math.max(0, n[m].hc_justo_95)], dica: `HC real ${nf(n[m].hc_real, 2)} · 95% desalinhado ${nf(n[m].hc_desalinhado_95, 2)} (chance ${nf(n[m].chance_desalinhado, 2)}) · 95% justo ${nf(n[m].hc_justo_95, 2)} (chance ${nf(n[m].chance_justo, 3)})` })), { cores: ["var(--gelo)", "var(--acaso)", "var(--aco)"] }); };
    $$("[data-hcf]", c).forEach(b => b.onclick = () => { $$("[data-hcf]", c).forEach(x => x.classList.toggle("on", x === b)); des(b.dataset.hcf); });
    des("debate_nome");
    $$("[data-hc]", c).forEach(e => e.onclick = () => { const v = hc[e.dataset.hc]; abrirGaveta(`<h3>${esc(e.querySelector(".d").textContent)}</h3>${linha("concursos", nf(v.concursos))}${linha("combinações", nf(v.combinacoes))}${linha("HC global real", nf(v.hc_global_real, 2))}${linha("chance (desalinhado)", nf(v.chance_global_desalinhado, 3))}${linha("chance (justo)", nf(v.chance_global_justo, 3))}${Object.entries(v.niveis).map(([m, x]) => linha(`nível ${m}+`, `HC ${nf(x.hc_real, 2)} · < 1%: ${x.p_menor_1pct_real} (acaso ${nf(x.esperado_p_menor_1pct, 1)})`)).join("")}<p class="sub">${nf(v.simulacoes.desalinhado)} deslocamentos e ${nf(v.simulacoes.justo)} sorteios simulados ao acaso.</p>`); });
    $$("[data-tt]", c).forEach(tr => tr.onclick = () => { const [f, m] = tr.dataset.tt.split("|"), v = L.cinza[f][m]; abrirGaveta(`<h3>${f}, nível ${m}+</h3>${linha("escolhida no treino", esc(v.combinacao_escolhida))}${linha("teste: real / esperado", v.observado_no_teste + " / " + nf(v.esperado_no_teste_da_melhor_do_treino, 2))}${linha("chance no teste", nf(v.chance_no_teste, 4))}${linha("poder", esc(v.poder))}<p class="sub">Melhores no histórico todo (escolhidas depois de ver: valem só como pista):</p>${v.melhores_no_geral.slice(0, 5).map(x => linha(esc(x.combinacao), `${x.observado} / ${nf(x.esperado, 1)} · chance ${nf(x.chance, 4)}`)).join("")}`); });
  };

  // --- Fantasmas
  R.fantasmas = c => {
    const p = REAL.leva.parte6;
    cabecalho(c, "Variáveis fantasma", `Nos números que a união dos 9 grupos NÃO pegou, a chance de uma dezena estar no sorteio é exatamente (6 − H)/(60 − K). ${nf(p.templates)} equações fantasma (dezena de t−p, somas, diferenças, cruzamentos) foram medidas contra isso em ${p.concursos} concursos.`);
    const a = p.maior_z_do_acaso_100_embaralhamentos;
    c.insertAdjacentHTML("beforeend", `<div class="g3"><div class="vidro kpi" data-dica="O maior z entre todas as equações, nos sorteios reais"><div class="v">${nf(p.maior_z, 2)}</div><div class="d">maior z real</div></div><div class="vidro kpi" data-dica="Média do maior z quando os sorteios são embaralhados entre os concursos"><div class="v">${nf(a.media, 2)}</div><div class="d">maior z do acaso (média)</div></div><div class="vidro kpi" data-dica="O máximo em 100 embaralhamentos"><div class="v">${nf(a.maximo, 2)}</div><div class="d">maior z do acaso (máximo)</div></div></div>
      <div class="vidro painel" style="margin-top:14px"><h3>As melhores equações (todas dentro do que o acaso dá)</h3><div class="tab-rola"><table><thead><tr><th>equação</th><th class="n">acertos</th><th class="n">esperado</th><th class="n">z</th></tr></thead><tbody>${p.melhores.map((m, i) => `<tr data-eq="${i}"><td class="mono">${esc(m.equacao)}</td><td class="n">${nf(m.acertos)}</td><td class="n">${nf(m.esperado, 1)}</td><td class="n">${nf(m.z, 2)}</td></tr>`).join("")}</tbody></table></div>
      <p class="sub">Sem fantasma que passe da régua, o passo seguinte do seu desenho (trocar o fantasma por uma variável real) não tem o que trocar. O procedimento roda sozinho se algum sobreviver.</p></div>`);
    $$("[data-eq]", c).forEach(tr => tr.onclick = () => { const m = p.melhores[+tr.dataset.eq]; abrirGaveta(`<h3 class="mono">${esc(m.equacao)}</h3>${linha("acertos", nf(m.acertos))}${linha("esperado", nf(m.esperado, 2))}${linha("z", nf(m.z, 2))}${linha("maior z do acaso (média / máximo)", nf(a.media, 2) + " / " + nf(a.maximo, 2))}<p class="sub">O z alto vem de procurar em ${nf(p.templates)} equações: o acaso também chega lá.</p>`); });
  };

  // --- Varredura
  R.varredura = c => {
    const pj = window.MRC_PROJECTS && window.MRC_PROJECTS.current && window.MRC_PROJECTS.current();
    if (!emAula && pj && pj.id !== "mega") {
      cabecalho(c, "Varredura · " + esc(pj.name), "Importe os arquivos de padrões deste projeto, execute e baixe os resultados. O processamento continua mesmo com esta tela fechada.");
      const host = document.createElement("div"); host.id = "vr-padroes-painel"; c.append(host);
      if (window.MRC_CALCULOS) window.MRC_CALCULOS(host, pj.id);
      return;
    }
    const v = REAL.varredura;
    cabecalho(c, "Varredura completa", `${nf(v.total_colunas)} colunas de 6 fontes, alinhadas por concurso, cruzadas no mesmo instante e com atraso de 1 a 12 concursos (resíduos sem a memória própria de cada coluna).`);
    const cab = v.atraso.cab;
    c.insertAdjacentHTML("beforeend", `<div id="vr-padroes-painel"></div><div class="vidro painel"><h3>Maiores cruzamentos com atraso</h3><div class="controles"><input type="search" id="vr-busca" placeholder="procurar coluna…" data-dica="Filtra pelo nome da coluna"><label><input type="checkbox" id="vr-vaz" class="chave" ${CFG.travaVazamento ? "checked" : ""}> esconder vazamento</label></div>
      <div class="tab-rola"><table><thead><tr><th class="n">|r|</th><th class="n">atraso</th><th>coluna em t</th><th>coluna em t + atraso</th><th class="n">z</th><th>fontes</th></tr></thead><tbody id="vr-corpo"></tbody></table></div></div>
      <div class="g2"><div class="vidro painel"><h3>Laboratório Esotérico: teste exato (99 técnicas)</h3><div class="tab-rola" style="max-height:44vh"><table><thead><tr><th>técnica</th><th class="n">z</th><th class="n">1ª metade</th><th class="n">2ª metade</th></tr></thead><tbody>${v.lab.slice().sort((a, b) => Math.abs(b.z) - Math.abs(a.z)).slice(0, 40).map(r => `<tr data-lab="${esc(r.tecnica)}"><td style="font-size:12.5px">${esc(r.tecnica)}</td><td class="n"><span class="cel" style="background:${corZ(+r.z)}">${nf(+r.z, 2)}</span></td><td class="n">${nf(+r.z_1a_metade, 1)}</td><td class="n">${nf(+r.z_2a_metade, 1)}</td></tr>`).join("")}</tbody></table></div><p class="sub">0 de 99 passam da régua de Bonferroni (|z| > 3,35).</p></div>
      <div class="vidro painel"><h3>O que as ferramentas acharam</h3><div id="vr-ferr"></div></div></div>`);
    if(!emAula && window.MRC_CALCULOS) window.MRC_CALCULOS($("#vr-padroes-painel",c),"mega");
    const desTab = () => {
      const b = ($("#vr-busca").value || "").toLowerCase(), sv = $("#vr-vaz").checked;
      $("#vr-corpo").innerHTML = v.atraso.linhas.filter(r => (!b || (r[2] + r[3]).toLowerCase().includes(b)) && (!sv || !/Sugestao Fut/.test(r[2] + r[3]))).slice(0, 120).map((r, i) => { const vz = /Sugestao Fut/.test(r[2] + r[3]);
        return `<tr data-r="${v.atraso.linhas.indexOf(r)}"><td class="n">${nf(+r[0], 3)}</td><td class="n">${r[1]}</td><td style="font-size:12.5px">${esc(r[2])}${vz ? ' <span class="tag defeito">vazamento</span>' : ""}</td><td style="font-size:12.5px">${esc(r[3])}</td><td class="n">${nf(+r[5], 1)}</td><td class="sub" style="font-size:12px">${esc(r[7] || "")}</td></tr>`; }).join("");
      $$("#vr-corpo tr").forEach(tr => tr.onclick = () => { const r = v.atraso.linhas[+tr.dataset.r]; abrirGaveta(`<h3>Cruzamento com atraso de ${r[1]}</h3>${cab.map((h, k) => linha(esc(h), esc(r[k]))).join("")}<p class="sub">${/Sugestao Fut/.test(r[2] + r[3]) ? "Vazamento: esta coluna foi preenchida com o sorteio que já tinha saído." : "Colunas lentas (céu, calendário) e colunas parentes (a mesma conta em duas planilhas) dão correlação alta sem ser padrão das dezenas."}</p>`); });
    };
    $("#vr-busca").oninput = desTab; $("#vr-vaz").onchange = desTab; desTab();
    const f = v.ferramentas || {};
    $("#vr-ferr").innerHTML = Object.entries(f).map(([k, xs]) => `<div class="linha" style="display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--borda);cursor:pointer" data-ferr="${esc(k)}"><span>${esc(k)}</span><b class="mono">${Array.isArray(xs) ? xs.length : "–"}</b></div>`).join("");
    $$("[data-ferr]", c).forEach(e => e.onclick = () => { const xs = f[e.dataset.ferr] || []; abrirGaveta(`<h3>${esc(e.dataset.ferr)}</h3>${(Array.isArray(xs) ? xs : []).slice(0, 40).map(a => `<p style="font-size:13px;margin:6px 0">${esc(typeof a === "object" ? (a.desc || a.descricao || JSON.stringify(a)) : a)}</p>`).join("") || "<p class='sub'>Nada passou da régua.</p>"}`); });
    $$("[data-lab]", c).forEach(tr => tr.onclick = () => { const r = v.lab.find(x => x.tecnica === tr.dataset.lab); abrirGaveta(`<h3>${esc(r.tecnica)}</h3>${Object.entries(r).map(([k, x]) => linha(esc(k), esc(x))).join("")}`); });
  };

  // --- Garantia t se m
  R.garantia = c => {
    const G = REAL.leva.garantia;
    cabecalho(c, "Garantia t se m", "A sua ideia (3 ou 4 linhas de 6 que juntas dão uns 20 números) vista do outro lado: SE a união de v números tiver m das 6 sorteadas, quantas linhas de 6 garantem que uma delas tenha t acertos? Cada plano foi conferido em todos os casos possíveis. Isto não prevê nada: mede o custo.");
    c.insertAdjacentHTML("beforeend", `<div class="vidro painel"><h3>Calculadora</h3><div class="controles">
      <label data-dica="Quantos números na união">v <input type="number" id="ga-v" min="6" max="40" value="20" style="width:80px"></label>
      <label data-dica="Quantas das 6 sorteadas caem na união">m <select id="ga-m">${[3, 4, 5, 6].map(m => `<option ${m === 6 ? "selected" : ""}>${m}</option>`).join("")}</select></label>
      <label data-dica="Acertos garantidos numa linha">t <select id="ga-t">${[3, 4, 5].map(t => `<option>${t}</option>`).join("")}</select></label></div><div id="ga-res"></div></div>
      <div class="vidro painel"><h3>Planos já montados e conferidos</h3><div class="tab-rola"><table><thead><tr><th class="n">v</th><th>garantia</th><th class="n">linhas de 6</th><th class="n">chance de m+ dentro, por acaso</th></tr></thead><tbody>${G.map((g, i) => `<tr data-g="${i}"><td class="n">${g.v}</td><td>${g.t} acertos se ${g.m} caírem dentro</td><td class="n">${g.linhas}</td><td class="n">${pct(g.chance_de_m_dentro, 4)}</td></tr>`).join("")}</tbody></table></div></div>`);
    const calc = () => { const v = Math.max(6, Math.min(40, +$("#ga-v").value || 20)), m = +$("#ga-m").value, t = +$("#ga-t").value;
      const ch = cauda(v, m), pl = G.find(g => g.v === v && g.m === m && g.t === t);
      $("#ga-res").innerHTML = `${linha(`chance exata de ${m} ou mais das 6 caírem em ${v} números escolhidos ao acaso`, pct(ch, 4) + " (1 em " + nf(1 / ch) + ")")}${pl ? linha(`linhas de 6 que garantem ${t} acertos`, pl.linhas) + `<p class="sub">Primeiras linhas do plano: ${pl.exemplo.map(l => l.join("·")).join(" | ")}</p>` : `<p class="sub">Plano para v = ${v}, ${t} se ${m} ainda não montado (a montagem confere todos os ${nf(C(v, m))} casos).</p>`}`; };
    ["#ga-v", "#ga-m", "#ga-t"].forEach(s => $(s).oninput = calc); calc();
    $$("[data-g]", c).forEach(tr => tr.onclick = () => { const g = G[+tr.dataset.g]; abrirGaveta(`<h3>${g.t} se ${g.m} com ${g.v} números</h3>${linha("linhas de 6", g.linhas)}${linha("conferido em todos os casos", g.conferido ? "sim" : "não")}${linha("casos conferidos", nf(C(g.v, g.m)))}${linha("chance de " + g.m + "+ dentro", pct(g.chance_de_m_dentro, 4))}<p class="sub">Números do plano contados de 1 a v (troque pelos números da sua união).</p>${g.exemplo.map((l, i) => linha("linha " + (i + 1), l.join(" "))).join("")}`); });
  };

  // --- Projetos (lista de projetos e histórico do aprendizado)
  R.projetos = c => {
    cabecalho(c, "Projetos", "Crie um projeto, vincule fontes, importe instruções e execute pesquisas. Cada projeto tem seus próprios dados e resultados.");
    if(emAula){c.append(document.createTextNode("Modo aula: os projetos reais e as filas estão protegidos. Saia da aula para criar projetos ou importar arquivos."));return;}
    window.MCR_TELA_PROJETOS && window.MCR_TELA_PROJETOS(c, { $: (s,r=c)=>$(s,r), $$: (s,r=c)=>$$(s,r), esc, nf, pct, linha, abrirGaveta, irPara });
  };

  // --- Técnicas × acaso (antiga aba "Dobro 07/12": técnicas B, fórmulas afins, receitas novas, calculadoras ao vivo)
  R.dobro = c => {
    cabecalho(c, "Técnicas × acaso", "Mais que o dobro de técnicas, fórmulas e receitas, tudo medido contra mundos simulados ao acaso. Embaixo, calculadoras que rodam na hora: conferir um sorteio, o valor do melhor de N e o último faltante.");
    window.MCR_TELA_DOBRO && window.MCR_TELA_DOBRO(c, { $, $$, esc, nf, pct, linha, cauda });
  };

  // --- Grafo de aprendizado
  const CORES_TIPO = { programa: "#e7edf4", fonte: "#8fc6dc", colunas: "#6f98ad", vazamento: "#d3a6cf", tipo_de_dado: "#a9bcd6", familia: "#b9c7e6", ferramenta: "#9fb0c8",
    achado: "#7f8ea3", atacante: "#c9a7a3", tecnica: "#d6c48e", versao: "#b8a978", hipotese: "#98ceb2", concurso: "#cfd8e3", experimento: "#8796a8", gep: "#5f6f80" };
  const NOME_TIPO = { programa: "programa", fonte: "fontes", colunas: "grupos de colunas", vazamento: "vazamento", tipo_de_dado: "tipos de dado", familia: "famílias", ferramenta: "ferramentas",
    achado: "achados", atacante: "atacantes", tecnica: "técnicas", versao: "versões", hipotese: "hipóteses", concurso: "concursos", experimento: "experimentos", gep: "memória antiga (GEP)" };
  let G3 = null;
  let grafoAuditoria=null;
  function detalheNo(id) {
    const g = grafoAuditoria || D().grafo; const n = g.nos.find(x => x.id === id); if (!n) return;
    const viz = g.arestas.filter(a => a.de === id || a.para === id);
    const nome = k => (g.nos.find(x => x.id === k) || { rot: k }).rot;
    abrirGaveta(`<h3>${esc(n.rot)}</h3><p><span class="tag ${n.classe || "acaso"}" style="color:${CORES_TIPO[n.tipo] || "var(--sub)"}">${esc(NOME_TIPO[n.tipo] || n.tipo)}</span> ${n.veredito ? `<span class="tag ${n.classe}">${esc(n.veredito)}</span>` : ""}</p>
      ${n.nota ? `<p>${esc(n.nota)}</p>` : ""}${n.texto ? `<p class="sub" style="font-size:13px">${esc(n.texto)}</p>` : ""}
      ${Object.entries(n).filter(([k]) => !["id", "rot", "tipo", "nota", "texto", "classe", "veredito", "x", "y", "vx", "vy", "fx", "fy", "grau"].includes(k)).map(([k, v]) => linha(esc(k), esc(typeof v === "number" ? nf(v, 4) : v))).join("")}
      <h4 style="margin:14px 0 4px">Ligações (${viz.length})</h4>${viz.slice(0, 60).map(a => `<div class="linha" style="cursor:pointer" data-viz="${esc(a.de === id ? a.para : a.de)}"><span>${a.de === id ? "→" : "←"} ${esc(a.tipo)}</span><b style="font-family:inherit;font-weight:400">${esc(nome(a.de === id ? a.para : a.de)).slice(0, 60)}</b></div>`).join("")}
      <p style="margin-top:12px"><button class="bt" id="bt-ver-grafo" data-dica="Abre o grafo com este nó em destaque">Ver no grafo</button></p>`);
    $$("[data-viz]", gav).forEach(e => e.onclick = () => detalheNo(e.dataset.viz));
    $("#bt-ver-grafo").onclick = () => { grafoFoco = id; irPara("grafo"); };
    document.dispatchEvent(new CustomEvent("mcr:no", { detail: id }));
  }
  let grafoFoco = null, tiposOff = new Set(ler("grafo_off", ["gep"]));
  R.grafo = c => {
    const g=window.MRC_GRAPH.audit(D().grafo,emAula?null:D().leva?.ciclos);grafoAuditoria=g;
    cabecalho(c, "Grafo do projeto", emAula ? "Aula: mapa histórico e conexões demonstradas." : "Receitas e recibos registrados em tempo real; grafo histórico preservado abaixo.");
    if(!emAula){const live=document.createElement("section");live.className="vidro painel";c.append(live);window.MRC_PROJECT_GRAPH(live,"mega");}
    if(!emAula){const hist=document.createElement("h3");hist.textContent="Grafo histórico — "+nf(g.nos.length)+" nós e "+nf(g.arestas.length)+" relações";c.append(hist);}
    const tipos = [...new Set(g.nos.map(n => n.tipo))];
    c.insertAdjacentHTML("beforeend", `<div class="grafo-filtros">${tipos.map(t => `<button class="chip ${tiposOff.has(t) ? "off" : ""}" data-tp="${t}" data-dica="Mostrar ou esconder: ${esc(NOME_TIPO[t] || t)}"><i style="background:${CORES_TIPO[t] || "#999"}"></i>${esc(NOME_TIPO[t] || t)} (${g.nos.filter(n => n.tipo === t).length})</button>`).join("")}
      <input type="search" id="gr-busca" placeholder="procurar nó…" data-dica="Destaca os nós com este texto"><button class="bt" id="gr-centro" data-dica="Recentraliza e ajusta o zoom">Recentrar</button><button class="bt" id="gr-organizar">Organizar por componentes</button><button class="bt" id="gr-isolados">Mostrar isolados</button></div>
      <div id="grafo-caixa" class="vidro"><canvas id="grafo-canvas" aria-label="grafo de aprendizado"></canvas></div>`);
    $$("[data-tp]", c).forEach(b => b.onclick = () => { const t = b.dataset.tp; tiposOff.has(t) ? tiposOff.delete(t) : tiposOff.add(t); b.classList.toggle("off"); guardar("grafo_off", [...tiposOff]); });
    const diag=document.createElement("div");diag.className="vidro painel";diag.id="gr-diagnostico";
    const d=g.diagnostico;diag.textContent=`Autoauditoria: ${d.nos} nós · ${d.arestas} relações · ${d.componentes.length} componentes · ${d.isolados.length} isolados · ${d.reconstruidas} relações medidas recuperadas · ${d.duplicadas} duplicadas ocultadas · ${d.invalidas} inválidas excluídas da vista. Nenhuma conexão inventada.`;
    const check=document.createElement("button");check.className="bt";check.textContent="Revarrer e autocruzar evidências";check.onclick=()=>irPara("grafo");diag.append(document.createElement("br"),check);
    const orphan=document.createElement("details");const title=document.createElement("summary");title.textContent="Nós ainda sem ligação comprovada";orphan.append(title);for(const id of d.isolados){const b=document.createElement("button");b.className="bt";b.textContent=g.nos.find(n=>n.id===id).rot;b.onclick=()=>detalheNo(id);orphan.append(b);}diag.append(orphan);c.insertBefore(diag,$("#grafo-caixa"));
    iniciarGrafo($("#grafo-canvas"), g);

  };
  // 0.1.14: blocos do projeto aberto dentro das próprias abas (sem os "1 · 2 · 3" na tela Projetos).
  {
    const base={painel:R.painel,fontes:R.fontes,hipoteses:R.hipoteses,grafo:R.grafo};
    const local=p=>p&&p.id!=="mega";
    R.painel=c=>{const p=projetoAtual();if(!emAula&&local(p)){cabecalho(c,"Painel · "+esc(p.name),"Resumo do projeto aberto. Use as abas à esquerda: Fontes, Varredura, Hipóteses e Grafo.");window.MRC_PROJECT_PANEL(c,p,{irPara});return;}base.painel(c);};
    R.fontes=c=>{const p=projetoAtual();if(!emAula&&p){if(local(p)){cabecalho(c,"Fontes · "+esc(p.name),"Arquivos deste projeto. Os originais nunca são alterados.");window.MRC_PROJECT_SOURCES(c,p);return;}base.fontes(c);const h=document.createElement("div");c.append(h);window.MRC_PROJECT_SOURCES(h,p);return;}base.fontes(c);};
    R.hipoteses=c=>{const p=projetoAtual();if(!emAula&&local(p)){cabecalho(c,"Hipóteses · "+esc(p.name),"Hipóteses refutáveis e autoquestionamento deste projeto.");const s=document.createElement("section");s.className="vidro painel";c.append(s);window.MRC_RESEARCH(s,p.id,p.types);return;}base.hipoteses(c);};
    R.grafo=c=>{const p=projetoAtual();if(!emAula&&local(p)){cabecalho(c,"Grafo · "+esc(p.name),"Aprendizado e evidências medidas neste projeto.");window.MRC_PROJECT_KNOWLEDGE(c,p,true);return;}base.grafo(c);if(!emAula&&p){const h=document.createElement("div");c.append(h);window.MRC_PROJECT_KNOWLEDGE(h,p,false);}};
  }
  R.criativo=c=>{const p=projetoAtual();if(!p||emAula)return;window.MRC_MODO_CRIATIVO.mount(c,p);};
  // Project-based dashboards, without auto-start. Mode Aula retains original renderers.
  {
    const original={hipoteses:R.hipoteses,varredura:R.varredura};
    for(const id of ["hipoteses","varredura"]){
      R[id]=c=>{
        const project=projetoAtual();
        if(emAula||!project||!window.MRC_RECEITAS)return original[id](c);
        const host=document.createElement("section");host.id="rr-workspace";c.append(host);
        window.MRC_RECEITAS[id==="hipoteses"?"config":"scan"](host,project,irPara);
        const legacy=document.createElement("details");legacy.className="rr-legacy";
        const summary=document.createElement("summary");summary.textContent=id==="hipoteses"?"Consultar hipóteses e evidências anteriores":"Abrir importação de arquivos e varredura anterior";legacy.append(summary);
        const oldHost=document.createElement("div");legacy.append(oldHost);c.append(legacy);
        let mounted=false;legacy.addEventListener("toggle",()=>{if(legacy.open&&!mounted){mounted=true;original[id](oldHost);}});
      };
    }
  }
  function iniciarGrafo(cv, g) {
    const ctx = cv.getContext("2d"); let W = 0, H = 0, dpr = Math.min(2, devicePixelRatio || 1);
    const nos = g.nos.map(n => Object.assign({}, n)); const idx = new Map(nos.map((n, i) => [n.id, i]));
    const ars = g.arestas.map(a => [idx.get(a.de), idx.get(a.para), a]).filter(a => a[0] !== undefined && a[1] !== undefined);
    nos.forEach(n => n.grau = 0); ars.forEach(([a, b]) => { nos[a].grau++; nos[b].grau++; });
    const ang = {}; let k = 0; nos.forEach(n => { if (!(n.tipo in ang)) ang[n.tipo] = (k++) * 2.399; const r = 120 + 240 * Math.random(); n.x = Math.cos(ang[n.tipo]) * r + Math.random() * 40; n.y = Math.sin(ang[n.tipo]) * r + Math.random() * 40; n.vx = n.vy = 0; });
    let cam = { x: 0, y: 0, z: .55 }, sel = grafoFoco ? idx.get(grafoFoco) : null, sobre = null, busca = "", ticks = 0, arr = null, pan = null;
    let onlyOrphans=false,arranged=false;
    const vis = n => !tiposOff.has(n.tipo)&&(!onlyOrphans||n.grau===0);
    function tam() { const r = cv.getBoundingClientRect(); W = r.width; H = r.height; cv.width = W * dpr; cv.height = H * dpr; }
    tam(); new ResizeObserver(tam).observe(cv);
    function passo() {
      const N = nos.length, f = CFG.grafoForca;
      for (let i = 0; i < N; i++) { const a = nos[i]; if (!vis(a)) continue; for (let j = i + 1; j < N; j++) { const b = nos[j]; if (!vis(b)) continue; let dx = a.x - b.x, dy = a.y - b.y, d2 = dx * dx + dy * dy + .01; if (d2 > 90000) continue; const F = 900 * f / d2; a.vx += dx * F; a.vy += dy * F; b.vx -= dx * F; b.vy -= dy * F; } }
      ars.forEach(([i, j]) => { const a = nos[i], b = nos[j]; if (!vis(a) || !vis(b)) return; const dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) + .01, F = (d - 60) * .012; a.vx += dx / d * F; a.vy += dy / d * F; b.vx -= dx / d * F; b.vy -= dy / d * F; });
      nos.forEach(n => { if (n === arr) return; n.vx -= n.x * .004; n.vy -= n.y * .004; n.x += Math.max(-12, Math.min(12, n.vx)); n.y += Math.max(-12, Math.min(12, n.vy)); n.vx *= .55; n.vy *= .55; });
    }
    const raio = n => 3 + Math.min(9, Math.sqrt(n.grau) * 1.4) + (n.tipo === "programa" ? 5 : 0) + (n.tipo === "hipotese" ? 2 : 0);
    const tela = n => [(n.x - cam.x) * cam.z + W / 2, (n.y - cam.y) * cam.z + H / 2];
    const mundo = (x, y) => [(x - W / 2) / cam.z + cam.x, (y - H / 2) / cam.z + cam.y];
    const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
    function desenhar() {
      if (!cv.isConnected) return;
      if (!arranged && ticks < 420) { for (let i = 0; i < 3; i++) passo(); ticks += 3; }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
      const viz = new Set(); if (sel !== null) ars.forEach(([a, b]) => { if (a === sel) viz.add(b); if (b === sel) viz.add(a); });
      const bq = busca.toLowerCase();
      ctx.lineWidth = 1;
      ars.forEach(([a, b, e]) => { const A = nos[a], B = nos[b]; if (!vis(A) || !vis(B)) return; const [x1, y1] = tela(A), [x2, y2] = tela(B); const forte = sel !== null && (a === sel || b === sel);
        ctx.strokeStyle = forte ? css("--gelo") : (/enganou|vazamento/.test(e.tipo) ? "rgba(220,161,156,.35)" : "rgba(169,188,214,.16)"); ctx.globalAlpha = sel !== null && !forte ? .35 : 1; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); });
      ctx.globalAlpha = 1;
      nos.forEach((n, i) => { if (!vis(n)) return; const [x, y] = tela(n), r = raio(n) * Math.sqrt(cam.z); const apagado = (sel !== null && i !== sel && !viz.has(i)) || (bq && !n.rot.toLowerCase().includes(bq));
        ctx.globalAlpha = apagado ? .22 : 1; ctx.fillStyle = CORES_TIPO[n.tipo] || "#999"; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
        if (i === sel || i === sobre) { ctx.strokeStyle = css("--tx"); ctx.lineWidth = 2; ctx.stroke(); ctx.lineWidth = 1; }
        const rot = CFG.grafoRotulos === "todos" || i === sel || i === sobre || viz.has(i) || (bq && !apagado) || (CFG.grafoRotulos !== "nenhum" && (n.grau > 10 || n.tipo === "programa" || n.tipo === "hipotese" || n.tipo === "fonte") && cam.z > .3);
        if (rot) { ctx.fillStyle = css("--tx"); ctx.font = `${11.5}px "Segoe UI",system-ui,sans-serif`; ctx.fillText(n.rot.slice(0, 46), x + r + 4, y + 4); } });
      ctx.globalAlpha = 1; requestAnimationFrame(desenhar);
    }
    function achar(mx, my) { let best = null, bd = 1e9; nos.forEach((n, i) => { if (!vis(n)) return; const [x, y] = tela(n), d = Math.hypot(x - mx, y - my); if (d < raio(n) * Math.sqrt(cam.z) + 5 && d < bd) { bd = d; best = i; } }); return best; }
    const pos = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    cv.onpointerdown = e => { const [x, y] = pos(e), i = achar(x, y); cv.setPointerCapture(e.pointerId); if (i !== null) { arr = nos[i]; arr._m = false; } else pan = { x, y, cx: cam.x, cy: cam.y }; cv.style.cursor = "grabbing"; };
    cv.onpointermove = e => { const [x, y] = pos(e); if (arr) { const [wx, wy] = mundo(x, y); arr.x = wx; arr.y = wy; arr._m = true; ticks = Math.min(ticks, 380); } else if (pan) { cam.x = pan.cx - (x - pan.x) / cam.z; cam.y = pan.cy - (y - pan.y) / cam.z; } else { sobre = achar(x, y); if (sobre !== null) { cv.title = nos[sobre].rot; } } };
    cv.onpointerup = e => { const [x, y] = pos(e); if (arr && !arr._m) { sel = idx.get(arr.id); detalheNo(arr.id); } else if (pan && Math.hypot(x - pan.x, y - pan.y) < 4) { sel = null; fecharGaveta(); } arr = null; pan = null; cv.style.cursor = "grab"; };
    cv.onwheel = e => { e.preventDefault(); const [x, y] = pos(e), [wx, wy] = mundo(x, y); cam.z = Math.max(.01, Math.min(4, cam.z * (e.deltaY < 0 ? 1.12 : 1 / 1.12))); cam.x = wx - (x - W / 2) / cam.z; cam.y = wy - (y - H / 2) / cam.z; };
    $("#gr-busca").oninput = e => { busca = e.target.value; };
    $("#gr-centro").onclick = () => { sel = null; encaixar(); };
    $("#gr-organizar").onclick=()=>{const pos=window.MRC_GRAPH.layout(g);for(const n of nos)Object.assign(n,pos.get(n.id),{vx:0,vy:0});arranged=true;encaixar();};
    $("#gr-isolados").onclick=()=>{onlyOrphans=!onlyOrphans;$("#gr-isolados").textContent=onlyOrphans?"Mostrar todos":"Mostrar isolados";encaixar();};
    if (sel !== null && sel !== undefined) { setTimeout(() => { const n = nos[sel]; cam.x = n.x; cam.y = n.y; cam.z = 1.4; }, 900); }
    function encaixar() {   // enquadra todos os nós visíveis
      const vs = nos.filter(vis); if (!vs.length || !W) return;
      const xs = vs.map(n => n.x).sort((a, b) => a - b), ys = vs.map(n => n.y).sort((a, b) => a - b), q = a => a[0], Q = a => a[a.length-1];
      cam.x = (q(xs) + Q(xs)) / 2; cam.y = (q(ys) + Q(ys)) / 2; cam.z = Math.max(.01, Math.min(2, .88 * Math.min(W / (Q(xs) - q(xs) + 1), H / (Q(ys) - q(ys) + 1))));
    }
    for (let i = 0; i < 300; i++) passo(); ticks = 300; encaixar();   // arruma antes de mostrar (não depende da aba estar visível)
    grafoFoco = null;
    requestAnimationFrame(desenhar);
  }

  // --- Linha do tempo
  R.tempo = c => {
    const h = REAL.historico;
    cabecalho(c, "Linha do tempo dos experimentos", `${h.length} entradas do caderno do projeto (ESTADO.md), da mais antiga para a mais nova. Clique para ler inteira.`);
    c.insertAdjacentHTML("beforeend", `<div class="vidro painel">${h.map((e, i) => `<div class="linha" style="display:flex;gap:12px;padding:8px 0;border-bottom:1px solid var(--borda);cursor:pointer" data-h="${i}"><b class="mono" style="color:var(--gelo);min-width:150px;font-weight:500">${esc(e.quando)}</b><span style="font-size:13.5px">${esc(e.texto.slice(0, 220))}${e.texto.length > 220 ? "…" : ""}</span></div>`).join("")}</div>`);
    $$("[data-h]", c).forEach(e => e.onclick = () => { const x = h[+e.dataset.h]; abrirGaveta(`<h3>${esc(x.quando)}</h3><p style="font-size:14px;white-space:pre-wrap">${esc(x.texto)}</p>`); });
  };

  // --- Configurações (muitas opções; salvam sozinhas)
  R.config = c => {
    cabecalho(c, "Configurações", "Tudo salva sozinho. As opções de régua e leitura valem para os próximos estudos; as de aparência valem na hora.");
    const sec = (t, linhas) => `<div class="vidro cfg-sec"><h3>${t}</h3>${linhas.join("")}</div>`;
    const ch = (k, t, d) => `<div class="cfg-lin"><span>${t}<small>${d}</small></span><input type="checkbox" class="chave" data-cfg="${k}" ${CFG[k] ? "checked" : ""}></div>`;
    const sl = (k, t, d, ops) => `<div class="cfg-lin"><span>${t}<small>${d}</small></span><select data-cfg="${k}">${ops.map(([v, n]) => `<option value="${v}" ${String(CFG[k]) === String(v) ? "selected" : ""}>${n}</option>`).join("")}</select></div>`;
    const nu = (k, t, d, a, b, p) => `<div class="cfg-lin"><span>${t}<small>${d}</small></span><input type="number" data-cfg="${k}" min="${a}" max="${b}" step="${p}" value="${CFG[k]}" style="width:110px"></div>`;
    const tx = (k, t, d) => `<div class="cfg-lin"><span>${t}<small>${d}</small></span><input type="text" data-cfg="${k}" value="${esc(CFG[k])}" style="width:min(340px,50vw)"></div>`;
    c.insertAdjacentHTML("beforeend", `<div class="g2"><div>
      ${sec("Aparência", [sl("tema", "Tema", "escuro grafite ou claro", [["escuro", "escuro"], ["claro", "claro"]]), sl("texto", "Tamanho do texto", "texto maior para ler com conforto", [["normal", "normal"], ["maior", "maior"]]),
        nu("vidro", "Desfoque do vidro", "0 = vidro liso (mais leve no computador)", 0, 30, 2), sl("anim", "Animações", "abertura e grafo se mexendo", [["sim", "ligadas"], ["nao", "desligadas"]]),
        ch("dicas", "Balões de dica", "mostrar o que é cada botão ao passar o mouse ou segurar o dedo"), nu("atrasoDica", "Espera do balão (ms)", "quanto tempo parado antes de aparecer", 0, 2000, 50),
        ch("virgula", "Vírgula decimal", "números no jeito brasileiro (0,05)")])}
      ${sec("Régua do acaso", [sl("regua", "Régua padrão", "desalinhada mantém quantas vezes cada dezena saiu", [["ambas", "as duas"], ["desalinhada", "só desalinhada"], ["justa", "só justa"]]),
        nu("alfa", "Nível de significância", "chance abaixo da qual algo é marcado", 0.001, 0.1, 0.001), nu("treino", "Treino (%)", "parte da história usada para escolher; o resto é teste", 40, 80, 5),
        nu("sims", "Simulações do acaso", "mais = régua mais firme e mais lenta", 50, 5000, 50), sl("correcao", "Correção para muitos testes", "como descontar o número de combinações", [["hc", "Higher Criticism"], ["bonferroni", "Bonferroni"], ["holm", "Holm"], ["bh", "Benjamini-Hochberg"]]),
        ch("mostrarSemPoder", "Mostrar níveis sem poder", "níveis com esperado menor que 1 aparecem marcados")])}
      ${sec("Tons de cinza", [sl("fonteGrade", "Grupos por", "nome da técnica ou posição na aba", [["nome", "nome"], ["pos", "posição"]])])}
    </div><div>
      ${sec("Leitura e memória", [tx("pasta", "Pasta de trabalho", "onde o MCR grava os resultados (a origem nunca muda)"), ch("soLeitura", "Origem só leitura", "nunca grava nas pastas de origem"),
        ch("paginada", "Leitura paginada", "lê arquivos grandes em pedaços para caber na memória"), nu("ram", "Limite de memória (GB)", "acima disso o MCR pagina", 1, 64, 1), ch("travaVazamento", "Trava de vazamento", "tira colunas que trazem o futuro (como a Sugestão Fut B)")])}
      ${sec("Grafo de aprendizado", [ch("gravarGrafo", "Gravar no grafo", "cada experimento vira nó e ligação no grafo do MCR"), sl("grafoRotulos", "Nomes no grafo", "quais nós mostram o nome", [["auto", "os principais"], ["todos", "todos"], ["nenhum", "só ao passar o mouse"]]),
        nu("grafoForca", "Espaçamento do grafo", "mais = nós mais afastados", 0.3, 3, 0.1)])}
      ${sec("Exportar", [sl("exportar", "Formato do relatório", "como sai o relatório do estudo", [["html", "página (HTML)"], ["md", "texto (Markdown)"], ["csv", "tabelas (CSV)"], ["json", "dados (JSON)"], ["docx", "documento (Word)"]])])}
      ${sec("Privacidade e captura", [ch("capturaTela", "Permitir captura de tela", "sem limitação de janela (pedido do doug)"), ch("autosalvar", "Salvar sozinho", "o estado da tela e das aulas fica guardado neste computador"), ch("som", "Sons", "aviso sonoro ao terminar uma rodada")])}
      <div class="vidro cfg-sec"><h3>Restaurar</h3><div class="cfg-lin"><span>Voltar ao padrão<small>desfaz todas as mudanças desta tela</small></span><button class="bt" id="cfg-padrao">Restaurar</button></div>
      <div class="cfg-lin"><span>Rever o passo a passo inicial<small>abre uma demonstração fictícia, sem acessar seus projetos</small></span><button class="bt" id="cfg-tour">Rever</button></div></div>
    </div></div>`);
    $$("[data-cfg]", c).forEach(e => e.onchange = () => { const k = e.dataset.cfg; CFG[k] = e.type === "checkbox" ? e.checked : (e.type === "number" ? +e.value : e.value); salvarCfg(); });
    $("#cfg-padrao").onclick = () => { CFG = Object.assign({}, CFG_PAD); salvarCfg(); irPara("config"); };
    $("#cfg-tour").onclick = iniciarTour;
  };

  // --- Ajuda e manual
  R.ajuda = c => {
    cabecalho(c, "Ajuda e manual", "O MCR procura padrões em dados grandes e mede cada um contra o acaso do mesmo tamanho. Nada é «achado» antes de passar da régua.");
    c.insertAdjacentHTML("beforeend", `<div class="g2"><div class="vidro painel"><h3>Primeiros passos</h3><ol>
      <li>Abra <b>Projetos → + Novo projeto</b>, dê nome, objetivo e marque valores, textos, imagens ou código. Mega já está em Seus projetos.</li><li>Dentro do projeto, em <b>1 · Fontes de pesquisa</b>, vincule arquivos. Prepare uma análise ou abra a aba <b>Varredura</b>: clique Procurar arquivos…, selecione um ou mais JSON/TXT e eles entram na lista. Use Executar todos (do menor número de instruções ao maior) ou Executar em cada item. Cada linha concluída vai ao fim com ✓. Baixar resultados de todos gera um arquivo por execução; confirme os downloads para limpar somente a lista atual. A lista vale só enquanto o MRC está aberto: ao reabrir, ela começa vazia e os resultados continuam no Histórico. Use Auditar duplicidades em Ferramentas avançadas para comparar assinaturas JSON v1 entre arquivos; o relatório não remove instruções. TXT desconhecido precisa de formalização. Os resultados e evidências permanecem no projeto.</li><li>Para acessar as telas históricas abaixo, abra especificamente o projeto Mega. Nenhum novo projeto recebe os dados da Mega.</li>
      <li>Em <b>Fontes</b> confira o que foi lido (tudo só leitura) e o que a trava de vazamento tirou.</li>
      <li>Em <b>Tons de cinza</b> veja cada combinação de grupos nos níveis 2 a 6; clique numa linha para ver concurso a concurso.</li>
      <li>Em <b>Prova do acaso</b> veja se o conjunto inteiro passa do acaso (Higher Criticism) e se o escolhido no treino se repete no teste.</li>
      <li>Em <b>Hipóteses</b> nenhuma hipótese é esquecida; cada uma tem o veredito da sua medida.</li>
      <li>No <b>Grafo</b> tudo o que o MCR aprendeu fica ligado; clique num nó para seguir as ligações.</li></ol>
      <p><button class="bt prim" id="aj-tour">Passo a passo</button> <button class="bt" id="aj-aula">Modo aula</button></p></div>
      <div class="vidro painel"><h3>Atalhos</h3>${[["1 a 9", "ir para a tela"], ["?", "passo a passo"], ["A", "entrar ou sair do modo aula"], ["T", "tema claro/escuro"], ["+", "texto maior/menor"], ["Esc", "fechar o detalhe"], ["H", "tela de início"]].map(([a, b]) => linha(b, a)).join("")}
      <h3 style="margin-top:14px">Palavras</h3>${[["acaso do mesmo tamanho", "o que um conjunto do mesmo tamanho acerta sem padrão nenhum (conta exata)"], ["desalinhado", "os sorteios reais deslocados em relação às linhas: mantém quantas vezes cada dezena saiu"], ["treino → teste", "escolher olhando o passado e medir uma vez no futuro"], ["fantasma", "uma variável inventada por uma conta que marca onde mexer"], ["vazamento", "coluna que traz o resultado que ainda não tinha saído"]].map(([a, b]) => `<p style="margin:6px 0"><b>${a}</b>: <span class="sub">${b}</span></p>`).join("")}</div></div>`);
    $("#aj-tour").onclick = () => iniciarTour(); $("#aj-aula").onclick = () => window.MCR_AULAS && window.MCR_AULAS.entrar();
  };

  // ------------------------------------------------------------------ passo a passo (tour comum dos programas)
  // A demonstração é independente: nenhuma abertura de projeto ou operação de banco.
  function registrarTours() {
    if (!window.Tour) return;
    const steps=[
      ["Projetos","Crie uma pesquisa independente de valores, textos, imagens, áudio, vídeo ou código.","Projeto fictício · Qualidade de sensores","M 18 70 L 58 38 L 98 58 L 138 20 L 178 48"],
      ["Fontes","Vincule arquivos e informe uma chave de entidade ou tempo antes de cruzá-los.","sensor-A.csv × sensor-B.csv","M 18 66 L 58 46 L 98 54 L 138 30 L 178 14"],
      ["Importar padrões","JSON com fórmulas entra na fila de cálculo. TXT de ideias precisa ser formalizado.","2 arquivos executáveis · 1 TXT pendente","M 18 64 H 158 M 18 44 H 98 M 18 24 H 48"],
      ["Executar em sequência","A fila vai do menor ao maior. Pausar preserva checkpoints. TXT não conta como cálculo concluído.","1.000 / 2.000 cálculos · exemplo 50%","M 18 44 H 98"],
      ["Grafo e autoquestionamento","Conecte evidências verificadas e questione associações antes de aceitar uma hipótese.","Fonte A → hipótese → teste","M 18 60 L 98 20 L 178 60 M 18 60 L 178 60"],
      ["Resultados","Baixe arquivos de saída separadamente. Confirme o salvamento antes de limpar a lista.","✓ resultados-exemplo.jsonl.gz","M 58 48 L 88 76 L 148 20"]
    ];
    window.MRC_DEMO_STEPS=steps;
  }
  function iniciarTour() {
    if(document.getElementById("mrc-demo"))return;
    guardar("tour_ok",true);
    window.MRC_API("tutorial",{}).catch(e=>console.warn("Preferência local não gravada:",e.message));
    let pos=0;const dialog=document.createElement("dialog");dialog.id="mrc-demo";dialog.className="vidro";
    dialog.style.cssText="width:min(720px,90vw);max-height:85vh;overflow:auto;padding:24px;color:var(--texto);background:#23313e;border:1px solid #8ca8b6;border-radius:14px";
    const content=document.createElement("div");const foot=document.createElement("div");foot.className="controles";
    const back=document.createElement("button"),next=document.createElement("button"),exit=document.createElement("button");
    for(const [b,t] of [[back,"Voltar"],[next,"Próximo"],[exit,"Sair"]]){b.textContent=t;b.className="bt";foot.append(b);}
    dialog.append(content,foot);document.body.append(dialog);
    function draw(){const [title,description,label,path]=window.MRC_DEMO_STEPS[pos];
      content.innerHTML='<p>DEMONSTRAÇÃO FICTÍCIA · '+(pos+1)+' de 6</p><h2>'+title+'</h2><p>'+description+'</p><figure style="margin:20px 0;background:#16232e;padding:16px;border-radius:10px"><svg viewBox="0 0 200 100" role="img" aria-label="Ilustração fictícia de '+title+'" style="width:100%;height:210px"><path d="M 8 8 V 90 H 192" stroke="#688096" fill="none"/><path d="'+path+'" fill="none" stroke="#79e5e0" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg><figcaption>'+label+' · dados inventados, sem valor científico</figcaption></figure>';
      back.disabled=pos===0;next.textContent=pos===5?"Terminar":"Próximo";
    }
    const close=()=>{dialog.close();dialog.remove();};
    back.onclick=()=>{if(pos>0)pos--;draw();};next.onclick=()=>{if(pos===5)close();else{pos++;draw();}};exit.onclick=close;dialog.addEventListener("cancel",e=>{e.preventDefault();close();});
    draw();dialog.showModal();
  }

  // ------------------------------------------------------------------ início
  function montarInicio() {
    $$("[data-ico-app]").forEach(e => e.innerHTML = svgAppTag());
    const h = REAL.historico.slice(-6).reverse();
    $("#ini-recentes").innerHTML = h.map((x, i) => `<li data-rec="${REAL.historico.length - 1 - i}" data-dica="${esc(x.texto.slice(0, 220))}"><b>${esc(x.quando.slice(0, 22))}</b>${esc(x.texto.slice(0, 80))}…</li>`).join("");
     $$("#ini-recentes li").forEach(li => li.onclick = () => { window.MRC_PROJECTS.openMega(); mostrarApp("tempo"); const x = REAL.historico[+li.dataset.rec]; abrirGaveta(`<h3>${esc(x.quando)}</h3><p style="white-space:pre-wrap">${esc(x.texto)}</p>`); });
    $("#ini-cont-resumo").textContent = `última tela: ${(TELAS.find(t => t.id === telaAtual) || TELAS[0]).nome}`;
    $("#bt-continuar").onclick = () => { window.MRC_PROJECTS.openMega(); mostrarApp(telaAtual==="projetos"?"painel":telaAtual); };
    $$("[data-modo]").forEach(b=>b.onclick=()=>{if(b.dataset.modo==="projetos")mostrarApp("projetos");else window.MRC_PROJECTS.createNew();});
    $$("[data-ir]").forEach(b => b.onclick = () => {window.MRC_PROJECTS.openMega();mostrarApp(b.dataset.ir);});
    $("#bt-inicio-tour").onclick = iniciarTour;
    $("#bt-inicio-aula").onclick = () => { mostrarApp(); window.MCR_AULAS && window.MCR_AULAS.entrar(); };
  }
  function mostrarInicio() { $("#app").hidden = true; $("#inicio").hidden = false; fecharGaveta(); }
  function mostrarApp(tela) { $("#inicio").hidden = true; $("#app").hidden = false; irPara(tela || telaAtual); }
  window.MCR.mostrarApp = mostrarApp; window.MCR.mostrarInicio = mostrarInicio;
  window.MCR.definirAula = v => { emAula = v; document.body.classList.toggle("em-aula", v); montarAbas(); $("#topo-estudo").textContent = v ? "MODO AULA · dados de treino · nada aqui é real" : "procurador de padrões em qualquer arquivo · somente leitura"; if (!$("#app").hidden) irPara(v?telaAtual:"projetos"); };

  // ------------------------------------------------------------------ barra de estado, botões do topo, atalhos
  function estado() {
    const g = REAL.grafo;
    $("#estado").innerHTML = `<span>Projetos locais · fontes preservadas</span><span>Originais: somente leitura</span><span>Resultados por projeto</span>`;
  }
  $("#bt-casa").onclick = mostrarInicio;
  $("#bt-tour").onclick = iniciarTour;
  $("#bt-tema").onclick = () => { CFG.tema = CFG.tema === "claro" ? "escuro" : "claro"; salvarCfg(); };
  $("#bt-texto").onclick = () => { CFG.texto = CFG.texto === "maior" ? "normal" : "maior"; salvarCfg(); };
  $("#bt-aula").onclick = () => window.MCR_AULAS && (emAula ? window.MCR_AULAS.sair() : window.MCR_AULAS.entrar());
  document.addEventListener("keydown", e => {
    if (e.target.matches("input,select,textarea") || document.querySelector(".tour-balao")) return;
    if (e.key === "Escape") fecharGaveta();
    else if (/^[1-9]$/.test(e.key) && !$("#app").hidden) {const tab=visibleTabs()[+e.key-1];if(tab)irPara(tab.id);}
    else if (e.key === "?") iniciarTour();
    else if (e.key.toLowerCase() === "t") $("#bt-tema").click();
    else if (e.key === "+") $("#bt-texto").click();
    else if (e.key.toLowerCase() === "a" && !$("#app").hidden) $("#bt-aula").click();
    else if (e.key.toLowerCase() === "h") mostrarInicio();
  });

  // ------------------------------------------------------------------ abertura animada
  function abertura() {
    const sv = $("#splash-ico"), bar = $("#splash-barra"), txt = $("#splash-txt"), t0 = performance.now(), dur = CFG.anim === "nao" ? 300 : 1900;
    const passos = ["carregando o laboratório", "preparando projetos", "carregando histórico", "preparando ferramentas"];
    function f(t) {
      const p = Math.min(1, (t - t0) / dur);
      sv.innerHTML = `<image href="mrc-logo.png" x="0" y="0" width="120" height="120" opacity="${Math.max(.15,p)}"/>`; bar.style.width = (p * 100).toFixed(0) + "%"; txt.textContent = `${passos[Math.min(3, Math.floor(p * 4))]}… ${(p * 100).toFixed(0)}%`;
      if (p < 1) requestAnimationFrame(f);
      else { const s = $("#splash"); s.classList.add("saindo"); setTimeout(() => { s.remove(); depoisDaAbertura(); }, 450); }
    }
    requestAnimationFrame(f);
  }
  async function depoisDaAbertura() {
    $("#inicio").hidden = false;
    try {
      const p=await window.MRC_API("tutorial");
      if(p.seen){guardar("tour_ok",true);return;}
      if(ler("tour_ok",false)){await window.MRC_API("tutorial",{});return;}
      // Mark on first display (even if the user closes the window before finishing).
      await window.MRC_API("tutorial",{});iniciarTour();
    } catch(e) {
      // Without the local motor, do not force a tutorial on each new origin.
      if(!ler("tour_ok",false)&&location.hostname!=="127.0.0.1")iniciarTour();
    }
  }

  if (!REAL) { $("#splash-txt").textContent = "Histórico indisponível."; $("#splash-recuperacao").hidden=false; return; }
  try { aplicarCfg(); montarAbas(); montarInicio(); registrarTours(); estado(); abertura(); }
  catch (err) { console.error(err); $("#splash-txt").textContent = "Falha na abertura: " + err.message; $("#splash-recuperacao").hidden=false; throw err; }
})();
