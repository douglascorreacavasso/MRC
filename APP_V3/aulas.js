// MCR · aulas estilo jogo (Claude, 02/12/2026). Dados de TREINO por cima da tela: 120 sorteios inventados e 9 grupos,
// com um efeito plantado de propósito num grupo. Nada aqui vale de verdade. Sair volta aos dados reais; voltar continua de onde parou.
"use strict";
(function () {
  const M = window.MCR; if (!M) return;
  const $ = s => document.querySelector(s), esc = M.esc;
  const guardar = (k, v) => { try { localStorage.setItem("mcr3_" + k, JSON.stringify(v)); } catch (e) { /* segue */ } };
  const ler = (k, p) => { try { const v = localStorage.getItem("mcr3_" + k); return v === null ? p : JSON.parse(v); } catch (e) { return p; } };

  // ------------------------------------------------------------ dados de treino (semente fixa: todo mundo vê o mesmo)
  let s = 20261202; const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296;
  const sortear = (n, de = 60) => { const a = []; while (a.length < n) { const x = 1 + Math.floor(rnd() * de); if (!a.includes(x)) a.push(x); } return a.sort((p, q) => p - q); };
  const NOMES = ["Ciclos", "Quentes", "Frias", "Vizinhança", "Espelho", "Soma alvo", "Primos", "Quadrantes", "Atrasadas"];
  const PLANTADO = 3;                 // "Vizinhança": em 30% dos sorteios, 2 dos números dele saem de verdade
  const N = 120, linhas = [], sorteios = [];
  for (let t = 0; t < N; t++) {
    const gs = NOMES.map(() => sortear(6)); linhas.push(gs);
    let sor = sortear(6);
    if (rnd() < 0.30) { const dois = gs[PLANTADO].slice().sort(() => rnd() - .5).slice(0, 2); sor = [...new Set([...dois, ...sor.filter(x => !dois.includes(x))])].slice(0, 6).sort((p, q) => p - q); }
    sorteios.push(sor);
  }
  const COMB = []; for (let r = 1; r <= 9; r++) (function rec(ini, at) { if (at.length === r) { COMB.push(at.slice()); return; } for (let i = ini; i < 9; i++) { at.push(i); rec(i + 1, at); at.pop(); } })(0, []);
  const H = [], K = [];
  COMB.forEach(c => { const h = [], k = []; for (let t = 0; t < N; t++) { const u = new Set(c.flatMap(g => linhas[t][g])); k.push(u.size); h.push(sorteios[t].filter(x => u.has(x)).length); } H.push(h); K.push(k); });
  // chance exata (Poisson/normal, igual ao montar_dados.py)
  const fat = n => { let r = 0; for (let i = 2; i <= n; i++) r += Math.log(i); return r; };
  const poisSf = (o, l) => { if (o <= 0) return 1; let s0 = 0; for (let k = 0; k < o; k++) s0 += Math.exp(-l + k * Math.log(l) - fat(k)); return Math.max(0, 1 - s0); };
  const normSf = z => .5 * erfc(z / Math.SQRT2);
  function erfc(x) { const z = Math.abs(x), t = 1 / (1 + .5 * z), r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (.37409196 + t * (.09678418 + t * (-.18628806 + t * (.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-.82215223 + t * .17087277))))))))); return x >= 0 ? r : 2 - r; }
  const grade = COMB.map((c, j) => { const niv = {}; for (let m = 2; m <= 6; m++) { let o = 0, l = 0, v = 0; for (let t = 0; t < N; t++) { const p = M.cauda(K[j][t], m); o += H[j][t] >= m; l += p; v += p * (1 - p); }
    const ch = l < 5 ? poisSf(o, Math.max(l, 1e-12)) : normSf((o - .5 - l) / Math.sqrt(Math.max(v, 1e-12))); niv[m] = [o, +l.toFixed(2), +((o - l) / Math.sqrt(Math.max(v, 1e-9))).toFixed(2), +ch.toFixed(5)]; }
    return { c: c.map(g => NOMES[g]).join("+"), n: c.length, k: +(K[j].reduce((a, b) => a + b, 0) / N).toFixed(1), niv }; });
  const gradePos = grade.map(l => Object.assign({}, l, { c: l.c.split("+").map(n => "g" + (NOMES.indexOf(n) + 1)).join("+") }));
  const nosAula = [{ id: "mcr", rot: "MCR (treino)", tipo: "programa" },
    { id: "fonte:treino", rot: "sorteios de treino (120)", tipo: "fonte" }, { id: "fam:tons de cinza", rot: "tons de cinza", tipo: "familia" },
    ...NOMES.map((n, i) => ({ id: "g:" + i, rot: "grupo " + n, tipo: "colunas" })),
    { id: "hip:plantado", rot: "um grupo acerta 2 dentro mais que o acaso", tipo: "hipotese", veredito: "a descobrir", classe: "candidato", nota: "Ache qual grupo é na tela Tons de cinza (nível 2)." },
    { id: "hip:pares", rot: "pares do sorteio no mesmo grupo", tipo: "hipotese", veredito: "acaso", classe: "acaso", nota: "Nos dados de treino nada foi plantado nos pares." },
    { id: "hip:vaz", rot: "coluna igual ao sorteio seguinte", tipo: "hipotese", veredito: "vazamento", classe: "defeito", nota: "Se uma coluna acerta quase sempre, desconfie: ela pode trazer o futuro." }];
  const arAula = [["mcr", "fonte:treino", "lê"], ["mcr", "fam:tons de cinza", "usa"], ...NOMES.map((n, i) => ["fonte:treino", "g:" + i, "tem"]), ["mcr", "hip:plantado", "investigou"], ["mcr", "hip:pares", "investigou"], ["mcr", "hip:vaz", "investigou"], ["hip:plantado", "fam:tons de cinza", "medida por"]]
    .map(([de, para, tipo]) => ({ de, para, tipo, peso: 1 }));
  window.MCR_AULA = Object.assign({}, window.MCR_DADOS, {
    debate: { concursos: Array.from({ length: N }, (_, i) => i + 1), sorteios, nomes: NOMES, grade_nome: grade, grade_pos: gradePos, H_nome: H, K_nome: K, H_pos: H, K_pos: K },
    grafo: { nos: nosAula, arestas: arAula }
  });

  // ------------------------------------------------------------ as aulas
  const quiz = (pergunta, opcoes, certa, explica) => ({ tipo: "quiz", pergunta, opcoes, certa, explica });
  const AULAS = [
    { tit: "1. Conheça as telas", txt: "Cada botão da esquerda é uma etapa do estudo. Passe o mouse em cima de um botão para ver o balão com o que ele faz.", tarefa: "Abra a tela «Tons de cinza».", evento: "mcr:tela", ok: d => d === "cinza" },
    { tit: "2. Ache o grupo plantado", txt: "Nos dados de treino, um dos 9 grupos acerta 2 números do sorteio bem mais vezes do que o acaso. Na tela Tons de cinza, escolha «grupos: 1», nível 2 e ordem «menor chance».", tarefa: "Clique na linha do grupo que tem o efeito plantado.", evento: "mcr:combinacao", ok: d => d.c === NOMES[PLANTADO] || d.c === "g" + (PLANTADO + 1), erro: d => `«${d.c}» não é o plantado. Olhe a coluna 2+: o real bem acima do esperado e a chance bem pequena.` },
    { tit: "3. O nível certo", txt: "O efeito plantado põe 2 números do grupo no sorteio. Pense em qual nível ele aparece.", ...quiz("Em qual nível o grupo plantado se destaca mais?", ["2 ou mais dentro", "4 ou mais dentro", "6 dentro"], 0, "O efeito põe 2 números: aparece no nível 2. Nos níveis altos quase não há concursos, então não dá para saber.") },
    { tit: "4. Treino e teste", txt: "Escolher a melhor combinação DEPOIS de ver os sorteios sempre acha alguma coisa — o acaso também acha.", ...quiz("O que prova de verdade que um padrão existe?", ["Ter a menor chance entre as 511 combinações", "Escolher no treino e ela repetir no teste, que ela nunca viu", "Aparecer no concurso que eu lembro"], 1, "Só o teste, com dados que a escolha não viu, separa padrão de sorte.") },
    { tit: "5. O acaso do mesmo tamanho", txt: "Juntar mais grupos aumenta a união e, com ela, os acertos — mesmo sem padrão nenhum.", ...quiz("Uma união de 20 números contém as 6 sorteadas. Isso é raro por acaso?", ["Sim, quase impossível", "É raro (cerca de 1 em 1.300), mas com centenas de combinações e concursos acontece", "Acontece em metade dos concursos"], 1, "A conta exata dá 0,077% por concurso; com 511 combinações × 369 concursos o acaso produz alguns casos assim.") },
    { tit: "6. A mesa de atacantes", txt: "Antes de confiar numa técnica, 20 atacantes tentam enganá-la: 10 sem efeito nenhum (ela não pode disparar) e 10 com efeito escondido (ela deve achar).", tarefa: "Abra a tela «Mesa de atacantes» e veja a coluna 6 da versão v1.", evento: "mcr:tela", ok: d => d === "mesa" },
    { tit: "7. O grafo de aprendizado", txt: "Tudo o que o MCR testa vira nó e ligação: fontes, grupos, hipóteses e o veredito.", tarefa: "Abra o Grafo e clique em qualquer nó.", evento: "mcr:no", ok: () => true },
    { tit: "8. Vazamento do futuro", txt: "Uma coluna de uma planilha antiga acerta a maior dezena do concurso SEGUINTE em 97% das vezes.", ...quiz("O que isso é?", ["Um padrão fortíssimo para apostar", "Vazamento: a planilha foi preenchida com o resultado que já tinha saído", "Coincidência"], 1, "Nenhuma conta acerta 97%: a coluna traz o futuro. A trava de vazamento do MCR tira colunas assim sozinha.") }
  ];
  let est = ler("aulas", { atual: 0, feitas: [], pontos: 0 });
  const painel = $("#aula-painel"), faixa = $("#aula-faixa");
  function salvar() { guardar("aulas", est); }
  function concluir(i, msg) {
    if (!est.feitas.includes(i)) { est.feitas.push(i); est.pontos += 100; }
    salvar(); desenhar(`<div class="reacao ok">✓ ${esc(msg || "Certo!")} +100 pontos</div>`);
    if (i === AULAS.length - 1 && est.feitas.length === AULAS.length) desenhar(`<div class="reacao ok">Você terminou todas as aulas: ${est.pontos} pontos. Pode sair da aula e usar os dados reais.</div>`);
  }
  function desenhar(extra = "") {
    const a = AULAS[est.atual];
    painel.innerHTML = `<h3>${esc(a.tit)}</h3><div class="pontos">${est.pontos} pontos · ${est.feitas.length} de ${AULAS.length} aulas</div>
      <p style="font-size:14px">${esc(a.txt)}</p>
      ${a.tipo === "quiz" ? `<div class="tarefa"><b>${esc(a.pergunta)}</b>${a.opcoes.map((o, k) => `<div><button class="bt" style="margin-top:6px;width:100%;text-align:left" data-op="${k}">${esc(o)}</button></div>`).join("")}</div>` : `<div class="tarefa"><b>Tarefa:</b> ${esc(a.tarefa)}</div>`}
      ${extra}
      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px"><button class="bt" data-nav="-1" data-dica="Aula anterior">‹ Anterior</button><button class="bt" data-nav="1" data-dica="Próxima aula (pode pular)">Próxima ›</button><button class="bt fant" id="aula-lista" data-dica="Ver todas as aulas e pular para qualquer uma">Todas</button></div>
      <ol hidden id="aula-ol">${AULAS.map((x, k) => `<li class="${est.feitas.includes(k) ? "feita" : ""} ${k === est.atual ? "atual" : ""}" data-ir="${k}">${esc(x.tit.replace(/^\d+\. /, ""))}${est.feitas.includes(k) ? " ✓" : ""}</li>`).join("")}</ol>`;
    painel.querySelectorAll("[data-op]").forEach(b => b.onclick = () => { const k = +b.dataset.op; if (k === a.certa) concluir(est.atual, a.explica); else desenhar(`<div class="reacao ruim">Ainda não. ${esc(a.explica)}</div>`); });
    painel.querySelectorAll("[data-nav]").forEach(b => b.onclick = () => irAula(est.atual + (+b.dataset.nav)));
    $("#aula-lista").onclick = () => { $("#aula-ol").hidden = !$("#aula-ol").hidden; };
    painel.querySelectorAll("[data-ir]").forEach(li => li.onclick = () => irAula(+li.dataset.ir));
  }
  function irAula(i) { est.atual = Math.max(0, Math.min(AULAS.length - 1, i)); salvar(); desenhar(); }
  // as tarefas que dependem de ação na tela escutam os eventos do programa
  ["mcr:tela", "mcr:combinacao", "mcr:no"].forEach(ev => document.addEventListener(ev, e => {
    if (!M.emAula) return; const a = AULAS[est.atual]; if (a.evento !== ev) return;
    if (a.ok(e.detail)) concluir(est.atual); else if (a.erro) desenhar(`<div class="reacao ruim">${esc(a.erro(e.detail))}</div>`);
  }));
  function entrar() { M.definirAula(true); faixa.hidden = false; painel.hidden = false; desenhar(); }
  function sair() { M.definirAula(false); faixa.hidden = true; painel.hidden = true; salvar(); }
  $("#bt-aula-sair").onclick = sair;
  $("#bt-aulas-lista").onclick = () => { painel.hidden = false; const ol = $("#aula-ol"); if (ol) ol.hidden = false; };
  window.MCR_AULAS = { entrar, sair, AULAS, estado: () => est, plantado: NOMES[PLANTADO] };
})();
