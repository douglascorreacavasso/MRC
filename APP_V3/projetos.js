// MCR · tela "Projetos" (Claude, 07/12/2026, pedido do doug): o MCR é um PROCURADOR DE PADRÕES para qualquer tipo de arquivo.
// Cada uso dele é um projeto, com o que procurou, achou e melhorou. A Mega é só o projeto atual de treino. Dados: dados_projetos.js (montar_projetos.py).
(function () {
  "use strict";
  const PJ = window.MCR_PROJETOS;
  const mi = x => (x === null || x === undefined || x === "") ? "–" : (+x).toLocaleString("pt-BR");
  const CLASSE = { acaso: "no nível do acaso", candidato: "candidata (vigiar)", real: "mecânica real", defeito: "defeito achado" };
  let aberto = null;

  window.MCR_TELA_PROJETOS = function (c, H) {
    const { $, $$, esc, linha } = H;
    if (!PJ) { if (window.MRC_CALCULOS && !document.body.classList.contains("em-aula")) window.MRC_CALCULOS(c,"mega"); c.insertAdjacentHTML("beforeend", `<div class="vidro painel"><p>dados_projetos.js não carregou (rode montar_projetos.py).</p></div>`); return; }
    aberto = aberto || PJ.projetos[0].id;
    c.insertAdjacentHTML("beforeend", `<div class="vidro painel"><h3>${esc(PJ.programa)}</h3><p>${esc(PJ.descricao)}</p></div>
      <div class="g4" id="pj-lista">${PJ.projetos.map((p, i) => `<div class="vidro kpi" style="cursor:pointer" data-pj="${p.id}" data-dica="Abre o histórico deste projeto"><div class="v">${i + 1}</div><div class="d">${esc(p.nome)}</div><p class="sub" style="font-size:12px">${esc(p.estado)}</p></div>`).join("")}</div>
      <div id="pj-det"></div>`);
    $$("[data-pj]", c).forEach(e => e.onclick = () => { aberto = e.dataset.pj; mostrar(); });
    const sec = (tit, corpo, abrir = false) => `<details class="vidro painel" ${abrir ? "open" : ""}><summary style="cursor:pointer;font-weight:600">${tit}</summary><div style="margin-top:8px">${corpo}</div></details>`;
    const tab = (cab, linhas) => `<div class="tab-rola"><table><thead><tr>${cab.map(x => `<th>${x}</th>`).join("")}</tr></thead><tbody>${linhas.join("")}</tbody></table></div>`;
    const tag = k => `<span class="tag ${esc(k)}">${esc(CLASSE[k] || k)}</span>`;

    function filtravel(id, itens, cab, lin, max = 300) {
      return `<input type="search" id="${id}-q" placeholder="procurar pelo nome…" style="width:260px;margin-bottom:6px"> <span class="sub" id="${id}-n"></span><div id="${id}-t"></div>`;
    }
    function ligarFiltro(id, itens, cab, lin, max = 300) {
      const f = () => { const q = ($(`#${id}-q`).value || "").toLowerCase(); const xs = itens.filter(x => (x.nome + " " + (x.caminho || "")).toLowerCase().includes(q));
        $(`#${id}-n`).textContent = `${mi(xs.length)} de ${mi(itens.length)}${xs.length > max ? " (mostrando " + max + ")" : ""}`; $(`#${id}-t`).innerHTML = tab(cab, xs.slice(0, max).map(lin)); };
      $(`#${id}-q`).oninput = f; f();
    }

    function mostrar() {
      $$("[data-pj]", c).forEach(e => e.style.outline = e.dataset.pj === aberto ? "2px solid var(--gelo)" : "");
      const p = PJ.projetos.find(x => x.id === aberto), d = $("#pj-det");
      if (p.id === "mega") {
        const comAbas = p.excel.filter(x => x.abas), totAbas = comAbas.reduce((s, x) => s + x.abas, 0);
        const fontes = Object.entries(p.dados_extraidos);
        d.innerHTML = `<div class="vidro painel"><h3>Projeto: ${esc(p.nome)} <span class="tag candidato">${esc(p.estado)}</span></h3>${linha("objetivo", esc(p.objetivo))}<p class="sub">${esc(p.porque)}</p>${p.objetivo_matematico && p.objetivo_matematico.alvo ? `<p><b>OBJ atual:</b> ${esc(p.objetivo_matematico.alvo)} · ${esc(p.objetivo_matematico.prioridade.join(" → "))}<br><small>${esc(p.objetivo_matematico.proxima_prova)}</small></p>` : ""}</div>`
          + sec(`1. Excel pesquisados (${mi(p.excel.length)})`, filtravel("pjx"))
          + sec(`2. Tabelas extraídas de Excel (${mi(totAbas)} abas de ${mi(comAbas.length)} planilhas)`, tab(["planilha", "abas lidas", "linhas", "chutes", "concursos"], comAbas.sort((a, b) => b.abas - a.abas).map((x, i) => `<tr style="cursor:pointer" data-xl="${p.excel.indexOf(x)}"><td>${esc(x.nome)}</td><td class="n">${mi(x.abas)}</td><td class="n">${mi(x.linhas)}</td><td class="n">${mi(x.chutes)}</td><td class="n">${x.cmin ?? "–"}–${x.cmax ?? "–"}</td></tr>`)) + `<p class="sub">Clique numa planilha para ver as abas.</p>`)
          + sec(`3. Dados extraídos (${mi(p.total_colunas)} colunas de ${fontes.length} fontes, alinhadas por concurso)`, tab(["fonte", "colunas", "de", "até", "exemplos"], fontes.map(([k, v]) => `<tr><td>${esc(k)}</td><td class="n">${mi(v.colunas)}</td><td class="n">${v.primeiro}</td><td class="n">${v.ultimo}</td><td style="font-size:12px">${esc(v.exemplos.slice(0, 4).join(", "))}</td></tr>`)))
          + sec(`4. Cruzamentos entre as fontes (cada Excel e texto contra os outros)`, Object.entries(p.cruzamentos).map(([k, v]) => `<h4>${esc(k)}: ${mi(v.guardados)} mais fortes guardados, ${mi(v.acima)} acima do acaso</h4>` + tab(["|r|", "atraso", "coluna A", "coluna B", "fontes"], v.exemplos.map(x => `<tr><td class="n">${esc(x.r)}</td><td class="n">${esc(x.atraso)}</td><td>${esc(x.a)}</td><td>${esc(x.b)}</td><td>${esc(x.fontes)}</td></tr>`))).join("") + `<p class="sub" style="white-space:pre-wrap">${esc(p.leitura_cruzamentos)}</p>`)
          + sec(`5. Arquivos de texto localizados (${mi(p.textos_localizados.length)})`, filtravel("pjt"))
          + sec(`6. Extração de dados de cada arquivo de texto (${p.textos_lidos.length} lidos pelo MCR)`, tab(["o que é", "arquivo", "linhas", "colunas"], p.textos_lidos.map(x => `<tr><td>${esc(x.nome)}</td><td class="mono" style="font-size:12px">${esc(x.arquivo)}</td><td class="n">${mi(x.linhas)}</td><td class="n">${mi(x.colunas)}</td></tr>`)))
          + sec(`7. Grupos de cruzamentos`, `<p>Os cruzamentos viram grupos: as 47 técnicas em 9 grupos e as 511 combinações de grupos, medidas em 2, 3, 4, 5 e 6 dentro; os grupos de 20 e de 36 de cada concurso; o último faltante quando o grupo pega 5 das 6.</p><p><button class="bt" data-ir="cinza">Abrir Tons de cinza (511 combinações)</button> <button class="bt" data-ir="dobro">Abrir Dobro 07/12</button></p>`)
          + sec(`8. Padrões identificados (${Object.values(p.padroes).reduce((s, v) => s + v.length, 0)})`, Object.entries(p.padroes).map(([k, v]) => `<h4>${tag(k)} ${v.length}</h4>` + v.slice(0, 40).map(h => `<div class="linha"><span>${esc(h.nome)}</span><b style="font-weight:400;font-size:12px">${esc(h.veredito || "")}</b></div>`).join("")).join(""))
          + sec(`9. Novos padrões identificados (07/12)`, tab(["padrão procurado", "resultado", "veredito"], p.novos.map(x => `<tr><td>${esc(x.nome)}</td><td>${esc(x.resultado)}</td><td>${tag(x.classe)}</td></tr>`)))
          + sec(`10. Sugestões do usuário e novos padrões verificados (${p.sugestoes.length})`, tab(["quando", "sugestão", "como foi verificada", "veredito"], p.sugestoes.map(x => `<tr><td>${esc(x.quando)}</td><td>${esc(x.sugestao)}</td><td>${esc(x.verificado)}</td><td>${tag(x.classe)}</td></tr>`)))
          + sec(`11. Ciclos de padrões (${p.ciclos.length})`, p.ciclos.map((ci, i) => `<details style="margin:6px 0"><summary style="cursor:pointer"><b>${esc(ci.nome)}</b> · ${esc(ci.foco)} · ${ci.entradas.length} registros</summary>${ci.entradas.map(t => `<p style="font-size:13px;border-bottom:1px solid var(--borda);padding:6px 0">${esc(t)}</p>`).join("") || "<p class='sub'>sem registro</p>"}</details>`).join(""), true)
          + sec(`12. Técnicas reutilizáveis pelo MCR (${p.tecnicas_reutilizaveis.length})`, tab(["técnica", "contrato", "onde pode usar", "arquivo"], p.tecnicas_reutilizaveis.map(x => `<tr><td>${esc(x.nome)}</td><td>${esc(x.contrato)}</td><td>${esc(x.usos)}</td><td class="mono" style="font-size:11px">${esc(x.arquivo)}</td></tr>`)) + `<p class="sub">A Mega é o adaptador atual. O motor não conhece loteria e pode receber atributos de outro projeto.</p>`, true);
        ligarFiltro("pjx", p.excel, ["planilha", "abas lidas", "KB", "modificado", "pasta"], x => `<tr><td>${esc(x.nome)}</td><td class="n">${mi(x.abas || 0)}</td><td class="n">${mi(x.kb)}</td><td>${esc(x.modificado)}</td><td class="mono" style="font-size:11px">${esc(x.caminho.replace(/\\[^\\]*$/, ""))}</td></tr>`);
        ligarFiltro("pjt", p.textos_localizados, ["arquivo", "tipo", "KB", "modificado", "pasta"], x => `<tr><td>${esc(x.nome)}</td><td>${esc(x.ext)}</td><td class="n">${mi(x.kb)}</td><td>${esc(x.modificado)}</td><td class="mono" style="font-size:11px">${esc(x.caminho.replace(/\\[^\\]*$/, ""))}</td></tr>`);
        $$("[data-xl]", d).forEach(tr => tr.onclick = () => { const x = p.excel[+tr.dataset.xl]; H.abrirGaveta(`<h3>${esc(x.nome)}</h3><p class="mono" style="font-size:12px">${esc(x.caminho)}</p>${(x.lista || []).map(a => `<div class="linha"><span>${esc(a.aba)} <small class="sub">${esc(a.cabecalho)}</small></span><b>${mi(a.linhas)} linhas · ${mi(a.chutes)} chutes</b></div>`).join("")}`); });
        $$("[data-ir]", d).forEach(b => b.onclick = () => H.irPara(b.dataset.ir));
      } else if (p.pastas) {
        d.innerHTML = `<div class="vidro painel"><h3>Projeto: ${esc(p.nome)} <span class="tag acaso">${esc(p.estado)}</span></h3>${linha("objetivo", esc(p.objetivo))}</div>`
          + p.pastas.map(x => sec(`${esc(x.pasta)} · ${x.nada ? "nada acima do acaso" : x.n_achados + " padrões encontrados"}${x.alarmes_controle !== null ? " · controle embaralhado: " + x.alarmes_controle + " alarmes" : ""}`,
            `<p class="sub">${esc(x.arquivos.join(", "))} · ${esc(x.resumo)}</p>${x.achados.map(a => `<p style="font-size:13px;border-bottom:1px solid var(--borda);padding:5px 0">${esc(a)}</p>`).join("")}`)).join("");
      } else if (p.tabelas) {
        const t = Object.entries(p.tabelas), m = Object.entries(p.midia);
        d.innerHTML = `<div class="vidro painel"><h3>Projeto: ${esc(p.nome)} <span class="tag acaso">${esc(p.estado)}</span></h3>${linha("objetivo", esc(p.objetivo))}</div>`
          + sec("Tabelas: padrões plantados", tab(["padrão escondido", "achou", "plantados", "alarmes falsos", "controles"], t.map(([k, v]) => `<tr><td>${esc(k)}</td><td class="n">${v.acertos}</td><td class="n">${v.plantados}</td><td class="n">${v.alarmes}</td><td class="n">${v.controles}</td></tr>`)), true)
          + sec("Imagem, áudio e vídeo", tab(["padrão escondido", "achou", "plantados", "alarmes falsos", "controles"], m.map(([k, v]) => `<tr><td>${esc(k)}</td><td class="n">${v.acertos}</td><td class="n">${v.plantados}</td><td class="n">${v.alarmes}</td><td class="n">${v.controles}</td></tr>`)), true)
          + sec("Sorteios justos e viciados", `${linha("loterias testadas", p.acaso.loterias)}${linha("alarme falso nas justas", p.acaso.alarme_falso_em_loterias_justas)}${linha("viciadas achadas", p.acaso.acertos_em_loterias_viciadas)}`, true);
      } else {
        const u = p.ultima || {}; const tt = u.totais || {};
        d.innerHTML = `<div class="vidro painel"><h3>Projeto: ${esc(p.nome)} <span class="tag acaso">${esc(p.estado)}</span></h3>${linha("objetivo", esc(p.objetivo))}${linha("última rodada", esc(u.quando || "–"))}${linha("turnos lidos", mi(u.turnos))}${Object.entries(tt).map(([k, v]) => linha(esc(k), mi(v))).join("")}${linha("rotas vazando", mi(u.rotas_vazando))}</div>`;
      }
      if (window.MRC_CALCULOS && !document.body.classList.contains("em-aula")) window.MRC_CALCULOS(d,p.id);
    }
    mostrar();
  };
})();
