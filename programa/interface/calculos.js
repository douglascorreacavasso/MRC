(function(){
  "use strict";
  const E=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
  const num=n=>Number(n||0).toLocaleString("pt-BR");
  let session;
  async function api(path,body){
    if((location.protocol!=="http:"||location.hostname!=="127.0.0.1"))throw Error("Abra o MRC com o motor local integrado.");
    if(!session){const r=await fetch("/api/session");session=(await r.json()).token;}
    const r=await fetch("/api/"+path,{method:body===undefined?"GET":"POST",headers:{"X-MRC-Token":session,"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body)});
    if(!r.ok){let a=await r.json();if(r.status===403)session=null;throw Error(a.erro||r.statusText);}
    return r.json();
  }
// Embed read-only campaign observation in an existing native panel.
function campaignView(host,request,style="MRC") {
 if(host.querySelector(":scope > [data-native-campaign-view]"))return;
 const p=document.createElement("section");p.dataset.nativeCampaignView="1";p.className=style==="MRC"?"vidro painel":"caixa";
 const el=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
 const header=el("h3","Campanhas em acompanhamento · somente leitura");
 const description=el("p","Lotes externos: os trabalhadores existentes continuam independentes. Checkpoints não comprovam resultado ou treino.");description.className="sub";
 const refresh=el("button","Atualizar observação"),status=el("p"),rows=el("div");refresh.className="bt sec";status.setAttribute("role","status");p.append(header,description,refresh,status,rows);host.append(p);
 const labels={manifest_or_path_hold:"Retido: manifesto ou caminho",directory_hold:"Pasta indisponível",checkpoint_conflict:"Checkpoints inválidos ou regressão",checkpoints_complete:"Todos os checkpoints presentes · validação final pendente",pause_requested:"Pausa solicitada · não confirma parada",progress_observed:"Avanço observado",recent_checkpoint:"Checkpoint recente · processo não comprovado",no_recent_progress:"Sem avanço recente",awaiting_checkpoint:"Aguardando primeiro checkpoint"};
 let busy=false,timer;
 async function poll(){
  if(busy||!p.isConnected)return;clearTimeout(timer);if(document.visibilityState==="hidden"){timer=setTimeout(poll,15000);return;}busy=true;refresh.disabled=true;
  try{
   const d=await request();if(d.schema!=="campanha-observada/1"||!Array.isArray(d.rows))throw Error("Resposta incompatível");
   rows.replaceChildren();
   status.textContent=d.configured?"Observação em "+new Date(d.observed_at*1000).toLocaleString("pt-BR"):"Sem descritor autorizado ou descritor inválido · nada iniciado";
   for(const r of d.rows){
    const box=el("div");box.className="caixa";const progress=el("progress");progress.max=r.total_lots;progress.setAttribute("aria-label",r.id+" "+r.engine);
    if(Number.isInteger(r.accepted_lots))progress.value=r.accepted_lots;else progress.hidden=true;
    box.append(el("h4",r.id+" · "+r.engine),el("p",labels[r.status]||"Estado desconhecido"),progress,
     el("p",(r.accepted_lots===null?"—":r.accepted_lots.toLocaleString("pt-BR"))+" / "+r.total_lots.toLocaleString("pt-BR")+" lotes; "+(r.accepted_evaluations===null?"—":r.accepted_evaluations.toLocaleString("pt-BR"))+" / "+r.total_evaluations.toLocaleString("pt-BR")+" avaliações de lotes. Rejeitados: "+(r.rejected_files??"—")));
    rows.append(box);
   }
  }catch(e){rows.replaceChildren();status.textContent="Observação indisponível; progresso não confirmado.";}
  finally{busy=false;refresh.disabled=false;if(p.isConnected)timer=setTimeout(poll,15000);}
 }
 refresh.onclick=poll; // first request occurs after host mounting, no worker control.
 requestAnimationFrame(poll);
}

  window.MRC_CAMPANHA_VIEW=host=>campaignView(host,()=>api("campaign-observation?project=mega"));
  window.MRC_API=api;
  window.MRC_UPLOAD_SOURCE=async function(project,file){
    if((location.protocol!=="http:"||location.hostname!=="127.0.0.1"))throw Error("Abra o aplicativo local.");
    if(!session){const r=await fetch("/api/session");session=(await r.json()).token;}
    const r=await fetch("/api/source?project="+encodeURIComponent(project)+"&name="+encodeURIComponent(file.name),{method:"POST",headers:{"X-MRC-Token":session,"Content-Type":"application/octet-stream"},body:file});
    const obj=await r.json();if(!r.ok){if(r.status===403)session=null;throw Error(obj.erro||r.statusText);}return obj;
  };
  window.MRC_CALCULOS=function(host,project,options={}){
    const panel=E("section");panel.className="vidro painel";panel.dataset.calculos="1";
    panel.id="pj-instrucoes";const heading=E("h3","Importar e calcular padrões");const intro=E("p","Procure um ou mais arquivos JSON ou TXT. A lista mostra só o que foi importado desde que o MRC foi aberto: ao fechar e abrir de novo, ela começa vazia. Resultados e progresso ficam salvos; reimportar o mesmo arquivo retoma de onde parou.");intro.className="sub";panel.append(heading,intro);
    const actions=E("div");actions.className="controles";panel.append(actions);
    const label=E("label","Projeto: ");const input=E("input");input.value=project||"mega";input.maxLength=160;input.readOnly=!!project;label.append(input);label.hidden=true;panel.append(label);
    const file=E("input");file.id="pj-arquivo-padroes";file.type="file";file.multiple=true;file.title="Selecione um ou mais arquivos JSON ou TXT";file.accept=".json,.txt,application/json,text/plain";file.style.display="none";file.setAttribute("aria-label","Arquivos de padrões");panel.append(file);
    const importBtn=E("button","Procurar arquivos…");importBtn.id="pj-importar-padroes";importBtn.title="Selecione um ou vários arquivos JSON/TXT; a importação é automática e eles entram na lista abaixo";importBtn.className="bt prim";actions.append(importBtn);
    const example=E("a","Baixar exemplo JSON");example.href="calculos_exemplo.json";example.download="calculos_exemplo.json";example.className="bt";
    const notice=E("p");notice.setAttribute("role","status");panel.append(notice);
    const batchBtn=E("button","Calcular todos");batchBtn.id="pj-calcular-lote";batchBtn.className="bt prim";batchBtn.title="Calcula todos os itens pendentes da lista, do menor ao maior";actions.append(batchBtn);
    const downloadAll=E("button","Baixar todos os resultados");downloadAll.id="pj-baixar-todos";downloadAll.title="Um arquivo por execução, numerado na ordem da lista";downloadAll.className="bt";downloadAll.disabled=true;actions.append(downloadAll);
    const clear=E("button","Confirmar downloads e limpar");clear.className="bt";clear.disabled=true;actions.append(clear);
    const advanced=E("details");advanced.id="pj-avancado";advanced.append(E("summary","Ferramentas avançadas · auditoria, catálogos e biblioteca"));panel.append(advanced);advanced.append(example);
    const history=E("details");history.append(E("summary","Histórico de resultados (fora da fila atual)"));const historyBtn=E("button","Consultar resultados anteriores");historyBtn.className="bt";const historyList=E("div");historyList.className="mrc-historico";history.append(historyBtn,historyList);panel.append(history);
    const summary=E("p");summary.id="pj-resumo-filas";panel.append(summary);
    // MRC 0.1.19: painel do cruzamento automático
    const auto=E("div");auto.id="pj-automatico";auto.className="mrc-auto";panel.append(auto);
    const autoTit=E("strong","Cruzamento automático");const autoInfo=E("small");const autoPrev=E("div");autoPrev.className="mrc-auto-prev";
    const autoBtns=E("div");
    const rodar=E("button","Rodar agora");rodar.className="bt";rodar.onclick=async()=>{try{await api("automatico-rodar",{});autoInfo.textContent=" · agendado";}catch(e){autoInfo.textContent=" · "+e.message;}};
    const baixar=(nome,rota)=>{const b=E("button",nome);b.className="bt";b.onclick=async()=>{try{const v=await api(rota);const url=URL.createObjectURL(new Blob([JSON.stringify(v,null,2)],{type:"application/json"}));const a=E("a");a.href=url;a.download="MRC-"+rota.replace(/[^\w-]+/g,"-")+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}catch(e){autoInfo.textContent=" · "+e.message;}};return b;};
    autoBtns.append(rodar,baixar("Baixar descobertas","descobertas"),baixar("Baixar descobertas (padrão MRC/MRCF)","descobertas?formato=padroes-v1"),baixar("Baixar previsões e placar","previsao"),baixar("Baixar massas × quântico","massas-quantico"),baixar("Baixar junção total","juncao-total"),baixar("Baixar 500 mil ideias (resumo)","ideias-500mil"),baixar("Baixar estado","automatico"));
    auto.append(autoTit,autoInfo,autoPrev,autoBtns);
    async function atualizarAuto(){
      try{
        const st=await api("automatico");const et=st.etapas||{};const nomes=Object.keys(et);
        const erros=nomes.filter(n=>et[n].fase==="erro");const rodando=nomes.filter(n=>et[n].fase==="executando");
        autoInfo.textContent=" · "+(st.rodando_agora?"rodando: "+(rodando[0]||"…"):"último ciclo "+(st.ultimo_ciclo_fim||"—"))+(erros.length?" · "+erros.length+" etapa(s) com erro: "+erros.join(", "):"")+(st.padroes?" · "+num(st.padroes.regras_testadas)+" regras testadas, "+num(st.padroes.achados)+" achados":"");
        const pv=await api("previsao");autoPrev.textContent="";
        if(pv.ultima_previsao){const f=pv.ultima_previsao.familias;const mostrar=["ensemble:6","ensemble:20","analogia:6","quantico:QUANT_T30:20"].concat(Object.keys(f).filter(k=>k.startsWith("faixa:")||k==="portfolio:1"));
          autoPrev.append(E("div","Previsão congelada do concurso "+pv.ultima_previsao.concurso+" ("+Object.keys(f).length+" palpites, "+pv.ultima_previsao.gerado_em+"):"));
          for(const k of mostrar)if(f[k])autoPrev.append(E("div","  "+k+" → "+f[k].map(x=>String(x).padStart(2,"0")).join(" ")));}
        if(pv.placar&&pv.placar.concursos_conferidos){const p=pv.placar.placar;const fams=["ensemble:6","ensemble:20","analogia:6","analogia:20"].filter(k=>p[k]);
          autoPrev.append(E("div","Placar congelado ("+pv.placar.concursos_conferidos+" concursos): "+fams.map(k=>k+" "+p[k].acerto_medio+" acertos (acaso "+p[k].acerto_esperado_acaso+"), fechou "+p[k].fechou).join(" · ")));}
        // 0.1.22: massas × quântico × acúmulo
        const mq=await api("massas-quantico");const hs=Object.values(mq.hipoteses||{});
        if(hs.length){const d=E("details");d.append(E("summary","Massas × quântico × acúmulo × períodos: "+hs.length+" hipóteses testadas"));
          for(const h of hs){const r=h.veredito?h.veredito:h.testes!==undefined?h.passaram_fdr+" de "+num(h.testes)+" cruzamentos passaram, "+h.confirmados_na_reserva+" confirmados na reserva":h.ganho_pct!==undefined?"prêmio da quadra "+h.ganho_pct+"% maior":"maior z "+h.maior_z;d.append(E("div","  "+h.hipotese+" → "+r));}autoPrev.append(d);}
        // 0.1.24: todas as camadas no mesmo modelo
        const jt=await api("juncao-total");const cs=Object.entries(jt.dezenas||{});
        if(cs.length){const d=E("details");d.append(E("summary","Junção total: "+cs.length+" camadas, "+jt.confirmadas.length+" confirmadas"));
          for(const [k,r] of cs)d.append(E("div","  "+k+" ("+r.variaveis+" variáveis) → "+r.tudo.acertos_em_20+" acertos em 20, controle "+r.tudo.controle+", p "+r.tudo.p+"; reserva "+r.reserva.acertos_em_20+", p "+r.reserva.p));
          const v=Object.entries(jt.dinheiro_apostado_r2||{});if(v.length)d.append(E("div","  Dinheiro apostado explicado (R² na reserva): "+v.map(x=>x[0]+" "+x[1]).join(" · ")));autoPrev.append(d);}
        // 0.1.25: as 500 mil ideias viraram conta
        const id5=await api("ideias-500mil");
        if(id5.resumo){const r=id5.resumo,ac=id5.acaso_em_historicos_embaralhados,d=E("details");d.append(E("summary","Suas 500.000 ideias: "+num(r.com_numero)+" calculadas, "+r.passaram+" receitas passaram, "+r.confirmadas+" confirmadas na reserva"));
          d.append(E("div","  z médio "+r.z_medio+" (históricos embaralhados: "+ac.z_medio[0]+" ± "+ac.z_medio[1]+") · maior z "+r.maior_z+" (embaralhados: "+ac.maior_z[0]+" ± "+ac.maior_z[1]+")"));
          for(const m of id5.melhores)d.append(E("div","  "+m.sinal+" · "+m.tratamento+" · "+m.aplicacao+" → "+m.acertos.toFixed(3)+" acertos em "+m.grupo+" (acaso "+m.acaso+"), reserva z "+m.z_reserva.toFixed(2)));
          const n=E("input");n.type="number";n.min=1;n.max=500000;n.placeholder="nº da ideia (1 a 500000)";n.setAttribute("aria-label","Número da ideia");const b=E("button","Ver ideia");b.className="bt";const o=E("div");o.setAttribute("role","status");
          b.onclick=async()=>{try{const x=await api("ideias-500mil?id="+encodeURIComponent(n.value));o.textContent=x.sinal+" · "+x.tratamento+" · "+x.aplicacao+" · contra "+x.controle+" · "+x.teste+" · "+x.metrica+" → "+(x.resultado===null?x.nota:x.resultado);}catch(e){o.textContent=e.message;}};
          d.append(n,b,o);autoPrev.append(d);}
      }catch(e){autoInfo.textContent=" · "+e.message;}
    }
    atualizarAuto();setInterval(atualizarAuto,60000);
    // 0.1.26: as 110 ideias, calculadas em sequência
    const i110=E("details");i110.id="pj-ideias-110";const i110Tit=E("summary","110 ideias");const i110Info=E("div");i110Info.setAttribute("role","status");
    const i110Lista=E("div");const i110Uso=E("div");i110.append(i110Tit,i110Info,i110Uso,i110Lista);auto.append(i110);
    const dd=x=>x.map(n=>String(n).padStart(2,"0")).join(" ");const reais=v=>Number(v).toLocaleString("pt-BR",{style:"currency",currency:"BRL"});
    const salvar=(texto,nome,tipo)=>{const url=URL.createObjectURL(new Blob([texto],{type:tipo}));const a=E("a");a.href=url;a.download=nome;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);};
    function campo(rotulo,dica,botao,acao,longo){
      const l=E("div");l.className="controles";const t=E("label",rotulo+" ");const i=E(longo?"textarea":"input");i.placeholder=dica;if(longo){i.rows=2;i.style.width="100%";}t.append(i);
      const b=E("button",botao);b.className="bt";const o=E("pre");o.style.whiteSpace="pre-wrap";o.setAttribute("role","status");
      b.onclick=async()=>{b.disabled=true;o.textContent="Calculando…";try{o.textContent=await acao(i.value);}catch(e){o.textContent=e.message;}finally{b.disabled=false;}};
      l.append(t,b);i110Uso.append(l,o);
    }
    const nums=v=>(v.match(/\d+/g)||[]).map(Number);
    const pacote=r=>r.jogos.length+" jogos, "+reais(r.custo)+"\n"+r.jogos.map(dd).join("\n")+"\n"+r.aviso;
    campo("Nota do seu jogo","6 dezenas","Ver nota",async v=>{const r=await api("ideias-110-jogos",{tipo:"nota",dezenas:nums(v)});return "Popularidade "+num(r.popularidade_0_a_100)+" de 100. Divide o prêmio com "+num(r.divide_com)+" vez a gente de um jogo típico. A mais jogada é a "+r.mais_jogada+"; a menos jogada, a "+r.menos_jogada+". Isso não muda a chance de acertar.";});
    campo("Jogos pouco jogados","quantos (1 a 100)","Gerar",async v=>pacote(await api("ideias-110-jogos",{tipo:"gerar",quantos:nums(v)[0]||10})));
    campo("Pacote pelo orçamento","valor em reais","Montar",async v=>{const r=await api("ideias-110-jogos",{tipo:"orcamento",reais:Number(v.replace(/[^\d,]/g,"").replace(",","."))});return "Chance de quadra: até "+num(r.chance_maxima_de_quadra_pct)+"%\n"+pacote(r);});
    campo("Fechamento (garante a quadra)","12, 16, 20 ou 36 dezenas","Fechar",async v=>pacote(await api("ideias-110-jogos",{tipo:"fechamento",dezenas:nums(v),garante:4})));
    campo("Fechamento (garante a quina)","12, 16 ou 20 dezenas","Fechar",async v=>pacote(await api("ideias-110-jogos",{tipo:"fechamento",dezenas:nums(v),garante:5})));
    campo("Escreva uma ideia","ex.: dezenas atrasadas saem mais quando a Lua está cheia","Dá para calcular?",async v=>{const r=await api("ideia-escrita",{texto:v});return r.situacao+". "+r.mensagem+(r.ideias_parecidas.length?"\nParecidas: "+r.ideias_parecidas.map(x=>x.n+" "+x.titulo+" ("+x.veredito+")").join("; "):"");},true);
    {const l=E("div");l.className="controles";const f=E("input");f.type="file";f.accept=".csv,.txt";f.setAttribute("aria-label","Tabela para o buscador de padrões");const b=E("button","Procurar padrões na tabela");b.className="bt";const o=E("pre");o.style.whiteSpace="pre-wrap";o.setAttribute("role","status");
      b.onclick=async()=>{if(!f.files[0]){o.textContent="Escolha uma tabela CSV com 100 linhas ou mais, uma por momento.";return;}b.disabled=true;o.textContent="Calculando…";try{const r=await api("buscar-em-tabela",{texto:await f.files[0].text()});o.textContent=r.leitura+"\n"+r.achados.slice(0,10).map(x=>(x.confirmou?"✓ ":"· ")+x.padrao+": "+num(x.correlacao)+", reserva "+num(x.correlacao_na_reserva)).join("\n");}catch(e){o.textContent=e.message;}finally{b.disabled=false;}};
      l.append(E("span","Outra tabela (bolsa, vendas, sensores): "),f,b);i110Uso.append(l,o);}
    {const l=E("div");l.className="controles";const b=E("button","Baixar relatório da semana");b.className="bt";b.onclick=async()=>{try{salvar((await api("relatorio-semanal")).texto,"MRC-relatorio-semanal.md","text/markdown");}catch(e){i110Info.textContent=e.message;}};
      l.append(baixar("Baixar as 110 ideias","ideias-110-completo"),b);i110Uso.append(l);}
    let i110Ultimo="",arrastada=null;
    async function atualizar110(){
      try{
        const r=await api("ideias-110");i110Tit.textContent="110 ideias: "+r.calculadas+" calculadas"+(r.atual?" · agora: "+r.atual+" "+r.titulo_atual:"");
        i110Info.textContent=Object.entries(r.vereditos).sort((a,b)=>b[1]-a[1]).map(([k,v])=>v+" "+k).join(" · ")+(r.faltam_segundos?" · falta cerca de "+Math.ceil(r.faltam_segundos/60)+" min":"");
        const marca=JSON.stringify(r.ideias);if(marca===i110Ultimo||arrastada)return;i110Ultimo=marca;
        const linhas=r.ideias.map(x=>{const d=E("details");d.dataset.n=x.n;const s=E("summary",x.n+" · "+x.titulo+" · "+x.veredito+(x.falta?" · ~"+Math.ceil(x.segundos_previstos)+" s":""));s.draggable=true;s.title="Arraste para mudar a ordem";
          s.ondragstart=()=>{arrastada=d;};s.ondragend=()=>{arrastada=null;};
          d.ondragover=e=>e.preventDefault();
          d.ondrop=async e=>{e.preventDefault();if(!arrastada||arrastada===d)return;d.before(arrastada);arrastada=null;try{await api("ideias-110-ordem",{ordem:Array.from(i110Lista.children).map(k=>Number(k.dataset.n))});i110Info.textContent="Ordem guardada.";}catch(x){i110Info.textContent=x.message;}};
          const n=E("pre");n.style.whiteSpace="pre-wrap";d.append(s,E("p",x.resumo||"Ainda não calculada."),n);
          d.ontoggle=async()=>{if(d.open&&!n.textContent){try{n.textContent=JSON.stringify((await api("ideias-110?n="+x.n)).numeros||{},null,1).slice(0,6000);}catch(e){n.textContent=e.message;}}};return d;});
        i110Lista.replaceChildren(...linhas);
      }catch(e){i110Info.textContent=e.message;}
    }
    atualizar110();const relogio110=setInterval(()=>{if(!panel.isConnected){clearInterval(relogio110);return;}atualizar110();},15000);
    // 0.1.27: rastreador automático de padrões
    const rast=E("details");rast.id="pj-rastreador";const rastTit=E("summary","Rastreador automático de padrões");const rastInfo=E("p","Ainda não rodou. Começa sozinho no próximo ciclo e continua quando o PC fica parado.");rastInfo.setAttribute("role","status");
    const rastLista=E("div");rast.append(rastTit,rastInfo,rastLista,baixar("Baixar o rastreio","rastreador-completo"));auto.append(rast);
    let rastUltimo="";
    async function atualizarRastreio(){
      try{const r=await api("rastreador");if(!r.rodadas||r.feito_em===rastUltimo)return;rastUltimo=r.feito_em;
        rastTit.textContent="Rastreador automático: "+num(r.tentativas)+" padrões testados";rastInfo.textContent=r.resumo;
        const z=v=>Number(v).toFixed(1).replace(".",",");
        rastLista.replaceChildren(E("div","Próximo ("+r.comite.proximo.concurso+"), 20 dezenas do comitê: "+dd(r.comite.proximo.pools["comite:20"])),
          E("div","Força (z): acima de 2 chama atenção, mas só vale se repetir na reserva e depois de criado."),
          ...r.cofre.map(x=>E("div",(x.candidata?"✓ ":"· ")+x.texto+" · validação "+z(x.z.validacao)+" · reserva "+z(x.z.reserva)+(x.depois_de_criado.concursos?" · depois de criado "+z(x.depois_de_criado.z)+" em "+x.depois_de_criado.concursos:""))));
      }catch(e){rastInfo.textContent=e.message;}
    }
    atualizarRastreio();const relogioRast=setInterval(()=>{if(!panel.isConnected){clearInterval(relogioRast);return;}atualizarRastreio();},60000);
    const audit=E("button","Auditar duplicidades");audit.className="bt";audit.id="pj-auditar-duplicidades";advanced.append(audit);
    const auditOut=E("div");auditOut.setAttribute("role","status");advanced.append(auditOut);
    audit.onclick=async()=>{audit.disabled=true;auditOut.textContent="Comparando assinaturas das instruções em disco. Nenhuma fila será alterada.";try{
      const projectId=input.value.trim();const r=await api("audit-duplicates?project="+encodeURIComponent(projectId));if(projectId!==input.value.trim())return;
      auditOut.replaceChildren(E("strong",num(r.repeticoes)+" instruções repetidas · "+num(r.assinaturas_distintas)+" distintas · "+num(r.instrucoes_verificadas)+" verificadas"),E("p",r.escopo));
      for(const f of r.arquivos)auditOut.append(E("p",f.arquivo+": "+num(f.repetidas)+" repetidas de "+num(f.instrucoes)));
      for(const f of r.excluidos)auditOut.append(E("p",f.arquivo+": "+num(f.total)+" fora do escopo ("+f.tipo+")"));
      if(r.exemplos.length){const d=E("details");d.append(E("summary","Exemplos de repetições (até 20)"));for(const x of r.exemplos)d.append(E("p",x.primeira_fila.slice(0,12)+"/"+x.primeira_instrucao+" = "+x.fila_repetida.slice(0,12)+"/"+x.instrucao_repetida));auditOut.append(d);}
    }catch(e){auditOut.textContent=e.message;}finally{audit.disabled=false;}};
    const batchInfo=E("p");batchInfo.setAttribute("role","status");panel.append(batchInfo);
    const batchProgress=E("progress");batchProgress.style.cssText="width:100%;display:block;margin:8px 0";batchProgress.hidden=true;panel.append(batchProgress);
    const currentInfo=E("p");panel.append(currentInfo);
    const pauseAll=E("button","Pausar lote");pauseAll.className="bt";pauseAll.id="pj-pausar-lote";pauseAll.disabled=true;actions.append(pauseAll);
    advanced.append(E("p","Ordem crescente por quantidade; TXT sem fórmula permanece na biblioteca. Resultados concluídos não são recalculados."));
    // 0.1.15: sem botões fixos de catálogo; só o que for importado aparece na lista.
    const list=E("div");panel.append(list);
    // 0.1.21: painel "Motor agora" — diz sempre o que o motor esta calculando, com ritmo e previsao
    const motorBar=E("div");motorBar.className="mrc-motor";motorBar.setAttribute("role","status");motorBar.style.cssText="display:none;flex-wrap:wrap;gap:4px 18px;align-items:baseline;margin:2px 0 10px;font-size:13px";
    const library=E("button","Consultar biblioteca de hipóteses");library.className="bt";advanced.append(library);
    const preview=E("div");advanced.append(preview);
    const query=E("input");query.type="search";query.placeholder="Pesquisar técnicas e hipóteses";query.maxLength=200;advanced.insertBefore(query,library);
    let nextCursor=null;
    const more=E("button","Próxima página");more.className="bt";more.hidden=true;advanced.append(more);
    library.onclick=()=>showIdeas(0);
    more.onclick=()=>{if(nextCursor!==null)showIdeas(nextCursor);};
    query.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();showIdeas(0);}};
    async function showIdeas(cursor){try{
      const projectId=input.value.trim();const term=query.value;
      const result=await api("pesquisar?project="+encodeURIComponent(projectId)+"&q="+encodeURIComponent(term)+"&cursor="+cursor);
      if(term!==query.value)return;
      const rows=result.itens;
      if(projectId!==input.value.trim())return;
      nextCursor=result.proximo;more.hidden=nextCursor===null;
      preview.replaceChildren(E("h4","Hipóteses e técnicas registradas"));
      for(const row of rows){
        const box=E("div");box.append(E("p",(row.id||"")+" · "+row.descricao+" · "+row.estado));
        const attach=E("button","Vincular JSON de cálculo selecionado");attach.className="bt";
        attach.onclick=async()=>{try{
          if(projectId!==input.value.trim())throw Error("Projeto alterado.");
          if(!file.files[0]||!file.files[0].name.toLowerCase().endsWith(".json")||file.files[0].size>32*1024**2)throw Error("Selecione um JSON executável versão 1 no campo acima.");
          const doc=JSON.parse((await file.files[0].text()).replace(/^\uFEFF/,""));
          const v=await api("formalizar",{project:projectId,chave:row.chave,document:doc});
          notice.textContent="Hipótese vinculada à fila "+v.id.slice(0,12)+"; execute e avalie os resultados.";
          await refresh();await library.onclick();
        }catch(e){notice.textContent=e.message;}};
        const ev=E("button","Consultar evidências");ev.className="bt";
        const info=E("pre");info.style.whiteSpace="pre-wrap";
        ev.onclick=async()=>{try{const r=await api("evidencias?project="+encodeURIComponent(projectId)+"&chave="+encodeURIComponent(row.chave));info.textContent=r.length?JSON.stringify(r,null,2):"Ainda não há cálculo vinculado.";}catch(e){notice.textContent=e.message;}};
        box.append(attach,ev,info);preview.append(box);
      }
      if(!rows.length)preview.append(E("p","Nenhuma hipótese encontrada."));
    }catch(e){notice.textContent=e.message;}}
    // 0.1.13: Procurar → lista importada → Executar todos / Baixar resultados de todos.
    const runActions=E("div");runActions.className="controles";runActions.append(batchBtn,pauseAll,downloadAll,clear);
    panel.replaceChildren(heading,intro,actions,label,file,notice,motorBar,list,runActions,batchInfo,batchProgress,currentInfo,summary,auto,advanced,history);   // 0.1.26: o painel automático ficava de fora
    host.append(panel);
    if((project||"mega")==="mega"){window.MRC_CAMPANHA_VIEW(panel);const observed=panel.querySelector(":scope > [data-native-campaign-view]");if(observed)panel.prepend(observed);}
    let busy=false,refreshing=false,batchActive=false,visibleRows=[],downloading=false;const learned=new Set();let learnedInit=false;
    async function download(j,ordem){const base=String(j.filename||"").replace(/\.[^.]+$/,"").replace(/[^A-Za-z0-9_-]+/g,"_").slice(0,60);const filename="MRC-"+(ordem?String(ordem).padStart(2,"0")+"-":"")+"resultado-"+((j.kind==="perfis"||j.kind==="cobertura")?"leva"+j.leva+"-"+j.total:(base?base+"-":"")+j.id.slice(0,12))+".jsonl.gz";if(j.kind==="ideias"){const blob=new Blob([JSON.stringify({arquivo:j.filename,hipoteses:j.total,estado:j.state,observacao:"Registro de importação; não é cálculo concluído."},null,2)],{type:"application/json"});const url=URL.createObjectURL(blob);const a=E("a");a.href=url;a.download="registro-"+j.id.slice(0,12)+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);return;}const t=await api("export-ticket",{id:j.id});const a=E("a");a.href="/api/results?id="+encodeURIComponent(j.id)+"&ticket="+encodeURIComponent(t.ticket)+"&gzip=1";a.download=filename;document.body.append(a);a.click();a.remove();}
    function showCross(r){
      advanced.open=true;preview.replaceChildren(E("h4","Cruzamento total · "+(r.arquivo||r.calculo.slice(0,12))));
      const ser=r.eventos_por_concurso_x_bases||{};
      preview.append(E("p",num(r.linhas_lidas)+" resultados lidos · métrica principal: "+r.metrica_principal+" · "+r.segundos+" s"),
        E("p","Parâmetros: "+num(r.efeitos_parametros.testes)+" testes, "+r.efeitos_parametros.significativos_fdr_5pct+" com FDR ≤ 5% · Pares: "+num(r.efeitos_pares.testes)+" testes, "+r.efeitos_pares.significativos_fdr_5pct+" com FDR ≤ 5%"),
        E("p","Eventos por concurso × bases: "+(ser.estado==="ok"?num(ser.testes)+" testes em "+num(ser.colunas)+" colunas, "+ser.significativos_fdr_5pct+" com FDR ≤ 5%":ser.estado||"—")));
      const lista=(t,rows,fmt)=>{const d=E("details");d.append(E("summary",t));for(const x of rows.slice(0,15))d.append(E("p",fmt(x)));preview.append(d);};
      lista("Melhores efeitos de parâmetro",r.efeitos_parametros.melhores,x=>x.parametro+" = "+x.valor+" · "+x.metrica+" · média "+Number(x.media).toFixed(4)+" vs "+Number(x.media_geral).toFixed(4)+" · z "+x.z+" · q "+Number(x.q_fdr).toExponential(2));
      if(ser.achados&&ser.achados.length)lista("Melhores cruzamentos com as bases (só passado)",ser.achados,x=>x.coluna+" ["+x.transformacao+", atraso "+x.atraso+"] r "+x.r+" · q "+Number(x.q_fdr).toExponential(2)+(x.p_deslocamento_sem_correcao!==undefined?" · deslocamento (sem correção da seleção) "+x.p_deslocamento_sem_correcao:""));
      lista("Correlação entre métricas",r.correlacao_entre_metricas,x=>x.a+" × "+x.b+" r "+x.r);
      if(r.outros_calculos_do_projeto.length)lista("Outros cálculos do projeto",r.outros_calculos_do_projeto,x=>x.outro_calculo+" · "+x.chaves_em_comum+" chaves · r "+x.r);
      const sp=r.seis_por_periodo;
      if(sp&&!sp.erro){
        preview.append(E("p","Fórmulas que capturam os 6: "+num(sp.formulas_validas)+" fórmulas (grupos "+sp.grupos_analisados.join(", ")+") em "+num(sp.concursos_com_fechamento)+" concursos · "+sp.descartadas_por_divergencia+" divergentes descartadas"));
        lista("Fórmulas que capturaram os 6",sp.formulas,x=>"grupo "+x.grupo+" · "+x.fechamentos+" fechamentos (controle "+x.controle+") · "+Object.entries(x.formula).map(([k,v])=>k+" "+v).join(", ")+" · concursos "+x.concursos.join(", "));
        lista("Famílias (fórmulas que fecham os mesmos concursos)",sp.familias_por_concursos,x=>x.formulas+" fórmulas · concursos "+x.concursos.join(", "));
        lista("Concursos mais capturados",sp.consenso_por_concurso,x=>"concurso "+x.concurso+" · "+num(x.formulas)+" fórmulas · regime "+x.contexto.regime_atraso+(x.contexto.mes?" · mês "+x.contexto.mes:""));
        if(sp.por_periodo_microperiodo.length)lista("Por período e microperíodo",sp.por_periodo_microperiodo,x=>x.chave+" · "+x.formulas+" fórmulas · "+x.fechamentos+" fechamentos");
        if(sp.assinaturas_das_familias&&sp.assinaturas_das_familias.length)lista("Assinatura do dia de cada família (2+ concursos)",sp.assinaturas_das_familias,x=>"concursos "+x.concursos.join(", ")+" · "+x.formulas+" fórmulas · "+x.detalhes_em_comum+" detalhes do dia em comum (esperado à mesma distância "+x.esperado_mesma_distancia+", z "+x.z+") · fórmula fixa: "+Object.entries(x.parametros_fixos_da_familia).map(([k,v])=>k+" "+v).join(", ")+" · comum: "+Object.entries(x.assinatura_do_dia).slice(0,12).map(([k,v])=>k+"="+v).join(", "));
        if(sp.formula_x_dia&&sp.formula_x_dia.achados&&sp.formula_x_dia.achados.length)lista("Fórmula × detalhe do dia",sp.formula_x_dia.achados,x=>x.parametro+" × "+x.detalhe_do_dia+" · V "+x.cramer_v+" · p "+Number(x.p).toFixed(3)+" · q "+Number(x.q_fdr).toFixed(3)+" · "+x.combinacoes_mais_frequentes.map(c=>"dia "+c.dia+"→"+c.parametro+" ("+c.concursos+")").join("; "));
        if(sp.rotas_multiplas&&sp.rotas_multiplas.length)lista("Rotas múltiplas (fórmulas diferentes, mesmo concurso)",sp.rotas_multiplas,x=>"concurso "+x.concurso+" · "+num(x.formulas)+" fórmulas em "+x.rotas_distintas+" rotas · comum a todas: "+(Object.entries(x.parametro_comum_a_todas).map(([k,v])=>k+" "+v).join(", ")||"nenhum parâmetro")+" · faixas: "+Object.entries(x.faixas_dos_demais).map(([k,v])=>k+" "+v[0]+"–"+v[1]).join(", ")+" · dia: "+Object.entries(x.dia).map(([k,v])=>k+" "+v).join(", "));
        if(sp.validacao_assinaturas&&sp.validacao_assinaturas.estado==="ok"){const v=sp.validacao_assinaturas;preview.append(E("p","Validação (deixa um concurso de fora): "+num(v.detalhes_previstos_que_bateram)+" detalhes batidos vs "+num(v.esperado_mesmas_distancias_em_outro_trecho)+" esperados à mesma distância · z "+v.z+" · "+v.leitura));}
        if(sp.observacao_horarios)preview.append(E("p","Horários: "+sp.observacao_horarios));
        lista("Contextos dos fechamentos (astros, lua, regime, mês)",sp.contextos.melhores,x=>x.contexto+" = "+x.valor+" · "+Math.round(x.fracao_fechados*100)+"% dos fechados vs "+Math.round(x.fracao_base*100)+"% da base · lift "+x.lift+" · q "+Number(x.q_fdr).toFixed(3));
      } else if(sp&&sp.erro) preview.append(E("p","Fórmulas por período: "+sp.erro));
      const tl=r.tecnicas_legado;
      if(tl&&!tl.erro){
        preview.append(E("p","Técnicas da Machine_Learning_3 ("+tl.tecnicas+" técnicas, concursos "+tl.primeiro+"–"+tl.ultimo+"): "+num(tl.concursos_fechados)+" concursos fechados por um grupo de até "+tl.k_maximo+" técnicas com no máximo "+tl.limite_dezenas+" dezenas (controle "+tl.controle_concursos_fechados.media+", z "+tl.controle_concursos_fechados.z+") · menor grupo: "+Object.entries(tl.menor_numero_de_tecnicas).map(([k,v])=>k+" técnicas em "+v+" (controle "+tl.controle_menor_numero[k]+")").join(", ")));
        lista("Grupos de técnicas que mais fecham os 6",tl.grupos_que_mais_fecham,x=>x.tecnicas.join(" + ")+" · "+x.concursos+" concursos");
        lista("Técnicas que mais participam dos fechamentos",tl.tecnicas_que_mais_participam,x=>x.tecnica+" · "+x.concursos+" concursos");
        lista("Repetição no mesmo período (vs controle)",tl.recorrencia_no_mesmo_periodo,x=>"período "+x.periodo+" concursos · técnica repetida "+x.tecnica_repetida+" (controle "+x.controle_tecnica+", z "+x.z_tecnica+") · grupo repetido "+x.grupo_repetido+" (controle "+x.controle_grupo+", z "+x.z_grupo+")");
        if(tl.periodos_com_grupo_que_repete.length)lista("Período/microperíodo com o mesmo grupo fechando mais de uma vez",tl.periodos_com_grupo_que_repete,x=>"período "+x.periodo+" · micro "+x.microperiodo+" · "+x.grupo_que_repete.join(" + ")+" · "+x.vezes+"× · concursos "+x.concursos.join(", "));
        lista("Exemplos (concurso → grupos mínimos)",tl.exemplos,x=>"concurso "+x.concurso+" · "+x.menor_k+" técnicas · "+num(x.grupos_minimos)+" grupos · ex.: "+x.grupos.slice(0,3).map(g=>g.tecnicas.join(" + ")+" ("+g.dezenas_no_grupo+" dezenas)").join("; "));
        for(const [nome,c] of Object.entries(tl.contextos_do_dia||{}))lista("Detalhes do dia nos concursos fechados "+nome.replaceAll("_"," ")+" ("+c.concursos+" concursos, "+c.significativos_fdr_5pct+" com FDR ≤ 5%)",c.melhores,x=>x.contexto+" = "+x.valor+" · lift "+x.lift+" · q "+Number(x.q_fdr).toFixed(3));
      } else if(tl&&tl.erro) preview.append(E("p","Técnicas da Machine_Learning_3: "+tl.erro));
      lista("Hipóteses",r.hipoteses,x=>(x.testada?"✓ ":"— ")+x.hipotese+(x.testada?"":" (não computável com estes dados)"));
      preview.append(E("p",r.status_cientifico));preview.scrollIntoView({block:"nearest"});
    }
    historyBtn.onclick=async()=>{historyBtn.disabled=true;try{const rows=await api("jobs?project="+encodeURIComponent(input.value.trim()));historyList.replaceChildren();const finished=rows.filter(x=>x.state==="concluido");for(const j of finished){const row=E("div");row.append(E("span",(j.filename||j.id.slice(0,12))+" · "+num(j.finished)+" concluídos"));const b=E("button","Baixar resultado");b.className="bt";b.onclick=async()=>{try{await download(j);}catch(e){notice.textContent=e.message;}};row.append(b);historyList.append(row);}if(!finished.length)historyList.append(E("p","Nenhum resultado concluído."));}catch(e){historyList.textContent=e.message;}finally{historyBtn.disabled=false;}};
    downloadAll.onclick=async()=>{if(downloading)return;downloading=true;downloadAll.disabled=true;try{let ordem=0;for(const j of visibleRows.filter(x=>x.state==="concluido")){await download(j,++ordem);await new Promise(r=>setTimeout(r,350));}notice.textContent=ordem+" resultado(s) solicitado(s): um arquivo JSONL.GZ por execução, numerado na ordem da lista. Confira os arquivos salvos. TXT pendente não é resultado.";}catch(e){notice.textContent=e.message;}finally{downloading=false;refresh();}};
    clear.onclick=async()=>{if(!confirm("Todos os resultados disponíveis foram salvos? Apenas a lista atual será limpa; TXT não formalizado permanece na biblioteca e os resultados são preservados."))return;try{await api("queue-clear",{project:input.value.trim(),confirmado:true});notice.textContent="Lista atual limpa. Resultados preservados.";await refresh();}catch(e){notice.textContent=e.message;}};
    function fmtDur(seg){if(seg==null)return"—";seg=Math.round(seg);const h=Math.floor(seg/3600),m=Math.round((seg%3600)/60);return h?h+" h "+m+" min":m?m+" min":seg+" s";}
    function renderMotor(m,rows,batch){
      if(!m){motorBar.style.display="none";return;}   // motor sem a rota nova (versao antiga): barra fica oculta
      motorBar.style.display="flex";motorBar.replaceChildren();
      const t=m.trabalhando;
      if(t&&m.ocupado){
        motorBar.append(E("strong","🟢 Motor ocupado"));
        const naLista=rows.some(j=>j.id===t.id);
        motorBar.append(E("span",(t.filename||t.id.slice(0,12))+(naLista?"":" · fora da lista atual (importado em abertura anterior)")));
        if(t.fase)motorBar.append(E("span",t.fase));
        motorBar.append(E("span",num(t.finished)+" / "+num(t.total)+" ("+t.percentual+"%)"));
        if(t.por_segundo)motorBar.append(E("span",num(t.por_segundo)+" receitas/s"));
        if(t.faltam_segundos!=null)motorBar.append(E("span","falta ~"+fmtDur(t.faltam_segundos)));
        if(t.processos)motorBar.append(E("span",t.processos+" processo(s) de calculo"));
        else if(t.workers)motorBar.append(E("span",t.workers+" thread(s)"));
        motorBar.append(E("span","atualizado as "+(t.atualizado||"—")));
      }else if(m.ocupado){
        motorBar.append(E("strong","🟢 Motor ocupado"),E("span","um calculo pesado esta em andamento (identificando…)"));
      }else{
        motorBar.append(E("strong","🔵 Motor livre"),E("span","nada calculando agora"));
      }
      for(const p of (m.travados||[]))motorBar.append(E("span","⚠ "+(p.filename||p.id.slice(0,12))+" sem atualizar ha "+p.minutos+" min · volta sozinho"));
      if(batch&&batch.state==="aguardando"&&t)batchInfo.textContent="Lote: aguardando · "+num(batch.done)+" / "+num(batch.jobs.length)+" arquivos executaveis concluidos · esperando terminar: "+(t.filename||"")+(batch.pause_requested?" · pausa solicitada":"");
    }
    let again=false,crossState={fila:[],prontos:{}};
    async function refresh(){
      if(!panel.isConnected)return;
      if(refreshing){again=true;return;}
      refreshing=true;again=false;
      try{
        const projectId=input.value.trim();
        const rows=await api("queue?project="+encodeURIComponent(projectId));
        const ended=j=>j.state==="concluido";
        rows.sort((a,b)=>Number(ended(a))-Number(ended(b))||a.total-b.total||a.id.localeCompare(b.id));
        let batch=rows.length?await api("batch-status?project="+encodeURIComponent(projectId)):null;
        try{crossState=await api("cross-all-status?project="+encodeURIComponent(projectId));}catch(_){crossState={fila:[],prontos:{}};}
        let motor=null;try{motor=await api("engine-status");}catch(_){motor=null;}
        if(batch&&!batch.jobs.some(id=>rows.some(j=>j.id===id)))batch=null;
        if(projectId!==input.value.trim()||!panel.isConnected)return;
        // 0.1.14: cada cálculo concluído alimenta o aprendizado/grafo do projeto automaticamente.
        {const fresh=rows.filter(j=>ended(j)&&!learned.has(j.id));fresh.forEach(j=>learned.add(j.id));if(learnedInit&&fresh.length)api("learning-refresh",{project:projectId}).then(()=>{notice.textContent=fresh.length+" resultado(s) somado(s) ao aprendizado e ao grafo do projeto; aparecem também em Fontes.";}).catch(()=>{});learnedInit=true;}
        visibleRows=rows;downloadAll.disabled=downloading||!rows.some(ended);clear.disabled=busy||downloading||!rows.length||!rows.every(j=>ended(j)||j.kind==="ideias");
        batchActive=["iniciando","executando","aguardando"].includes(batch?.state);batchBtn.disabled=busy||batchActive||!rows.some(j=>j.kind!=="ideias"&&j.state!=="concluido");
        batchInfo.textContent=batch?("Lote: "+batch.state+" · "+num(batch.done)+" / "+num(batch.jobs.length)+" arquivos executáveis concluídos"+(batch.pause_requested?" · pausa solicitada":"")+(batch.error?" · "+batch.error:"")):"";
        pauseAll.disabled=!batchActive||!!batch?.pause_requested;
        const executable=rows.filter(j=>j.kind!=="ideias");const pending=executable.reduce((n,j)=>n+Math.max(0,j.total-j.finished),0);const complete=executable.reduce((n,j)=>n+j.finished,0);const ideas=rows.filter(j=>j.kind==="ideias"&&j.state!=="concluido").reduce((n,j)=>n+j.total,0);
        summary.textContent=num(rows.length)+" arquivos na lista · "+num(executable.filter(ended).length)+" concluídos · "+num(executable.filter(j=>!ended(j)).length)+" executáveis pendentes · "+num(rows.filter(j=>j.kind==="ideias"&&j.state!=="concluido").length)+" aguardando formalização. "+num(pending)+" cálculos pendentes · "+num(complete)+" cálculos concluídos · "+num(ideas)+" hipóteses TXT não executadas.";
        const byId=new Map(rows.map(j=>[j.id,j]));
        const total=batch?batch.totals.reduce((sum,n)=>sum+n,0):0;
        const done=batch?batch.jobs.reduce((sum,id,i)=>sum+Math.min(batch.totals[i],Number(byId.get(id)?.finished||0)),0):0;
        batchProgress.hidden=!batch;batchProgress.max=Math.max(1,total);batchProgress.value=done;
        const active=batch?byId.get(batch.current):null;
        currentInfo.textContent=batch?num(done)+" / "+num(total)+" instruções · "+(total?(100*done/total).toLocaleString("pt-BR",{maximumFractionDigits:2}):"0")+"%"+(active?" · Atual: "+(active.filename||active.id.slice(0,12)):""):"";
        renderMotor(motor,rows,batch);
        list.replaceChildren();
        for(const j of rows){
          const card=E("div");card.className="mrc-fila-row";card.dataset.job=j.id;
          const done=j.state==="concluido",ideas=j.kind==="ideias";const info=E("div");info.className="mrc-fila-nome";const nome=E("strong",(done?"✓ ":ideas?"◇ ":"")+(j.filename||j.id.slice(0,12)));nome.title=j.filename||j.id;info.append(nome,E("small"," · "+num(j.total)+(ideas?" hipóteses":" cálculos")+(j.kind==="cobertura"&&j.fase?" · "+j.fase:"")));card.append(info);
          const statusBox=E("div");statusBox.className="mrc-fila-estado";const progress=E("progress");progress.max=Math.max(1,j.total);progress.value=j.finished;progress.style.width="100%";progress.hidden=ideas;statusBox.append(E("small",ideas&&done?"100% · calculado (resumo no painel automático)":ideas?"Aguardando formalização · não executado":done?"100% · concluído":(100*j.finished/Math.max(1,j.total)).toLocaleString("pt-BR",{maximumFractionDigits:2})+"% · "+num(j.finished)+" / "+num(j.total)+" · "+j.state),progress);if(j.error)statusBox.append(E("p",j.error));card.append(statusBox);
          const controls=E("div");controls.className="mrc-fila-actions";const out=E("button",ideas?"Baixar registro":"Baixar resultado");out.className="bt";out.disabled=!done&&!ideas;out.onclick=async()=>{try{await download(j);notice.textContent="Download solicitado. Confira o arquivo salvo.";}catch(e){notice.textContent=e.message;}};controls.append(out);const more=E("details");more.append(E("summary","Detalhes"));
          if(done&&!ideas){const pos=crossState.fila.find(x=>x.id===j.id),ready=crossState.prontos[j.id];
            const cross=E("button","Cruzar");cross.className="bt prim";cross.dataset.cruzar="1";
            cross.title="Cruza estes resultados com todas as hipóteses, colunas e cálculos do banco, em várias transformações (curvatura, reta, diferenças, ângulos, atrasos). Entra na fila; o número mostra a posição (1 = próximo).";
            if(pos){const badge=E("span",String(pos.posicao));badge.className="fila-num";badge.title=pos.posicao===1?(pos.estado==="executando"?"Executando agora":"É o próximo"):"Posição na fila";cross.append(badge);cross.disabled=true;if(pos.estado==="executando"){cross.firstChild.textContent="Cruzando… ";if(pos.progresso)cross.title=pos.progresso;}}
            cross.onclick=async()=>{cross.disabled=true;try{const r=await api("cross-all",{project:projectId,id:j.id});notice.textContent="Cruzamento total na fila: posição "+r.posicao+(r.posicao===1?" (é o próximo).":".");await refresh();}catch(e){notice.textContent=e.message;cross.disabled=false;}};
            controls.insertBefore(cross,out);
            if(ready&&ready.estado==="concluido"){const ver=E("button","Ver cruzamento");ver.className="bt";ver.onclick=async()=>{try{const r=await api("cross-all-report?project="+encodeURIComponent(projectId)+"&id="+encodeURIComponent(j.id));showCross(r);}catch(e){notice.textContent=e.message;}};
              const baixar=E("button","Baixar cruzamento");baixar.className="bt";baixar.onclick=async()=>{try{const r=await api("cross-all-report?project="+encodeURIComponent(projectId)+"&id="+encodeURIComponent(j.id));const url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:"application/json"}));const a=E("a");a.href=url;a.download="MRC-cruzamento-total-"+String(j.filename||j.id.slice(0,12)).replace(/\.[^.]+$/,"")+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}catch(e){notice.textContent=e.message;}};
              more.append(ver,baixar);cross.title+=" · Último: "+ready.resumo.significativos+" achados com FDR ≤ 5% em "+ready.resumo.testes.toLocaleString("pt-BR")+" testes.";}
            if(ready&&ready.estado==="erro")more.append(E("p","Cruzamento falhou: "+ready.erro));}
          if(j.kind==="cobertura"&&j.finished>0){const cob=E("button","Baixar resumo da cobertura");cob.className="bt";cob.onclick=async()=>{try{const v=await api("coverage-summary?id="+encodeURIComponent(j.id));const url=URL.createObjectURL(new Blob([JSON.stringify(v,null,2)],{type:"application/json"}));const a=E("a");a.href=url;a.download="MRC-resumo-cobertura.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}catch(e){notice.textContent=e.message;}};more.append(cob);}
          if(j.kind==="periodos_astrais"&&j.finished>0){const map=E("button","Baixar mapa de períodos");map.className="bt";map.onclick=async()=>{try{const v=await api("period-map?id="+encodeURIComponent(j.id));const url=URL.createObjectURL(new Blob([JSON.stringify(v)],{type:"application/json"}));const a=E("a");a.href=url;a.download="MRC-mapa-periodos.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}catch(e){notice.textContent=e.message;}};more.append(map);const sum=E("button","Baixar resumo dos cruzamentos");sum.className="bt";sum.onclick=async()=>{try{const v=await api("period-summary?id="+encodeURIComponent(j.id));const url=URL.createObjectURL(new Blob([JSON.stringify(v,null,2)],{type:"application/json"}));const a=E("a");a.href=url;a.download="MRC-resumo-leva4.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}catch(e){notice.textContent=e.message;}};more.append(sum);}
          if(ideas){const diagnostic=E("button","Ver o que falta para calcular");diagnostic.className="bt";diagnostic.onclick=async()=>{diagnostic.disabled=true;try{const r=await api("idea-diagnostics?id="+encodeURIComponent(j.id));advanced.open=true;preview.replaceChildren(E("h4","Diagnóstico da formalização"),E("p",r.explicacao),E("p","Hipóteses importadas: "+num(r.importadas)+" · formalizadas nesta origem: "+num(r.formalizadas)));for(const [k,v] of Object.entries(r.dimensoes))preview.append(E("p",k+": "+v.length+" variantes catalogadas"));for(const x of r.requisitos)preview.append(E("p","Requisito: "+x));preview.scrollIntoView({block:"nearest"});}catch(e){notice.textContent=e.message;}finally{diagnostic.disabled=false;}};controls.append(diagnostic);}
          for(const [name,route] of (ideas||done?[]:[[j.finished>0?"Retomar":"Calcular","run"],["Pausar","pause"]])){const b=E("button",name);b.className=route==="run"?"bt prim":"bt";if(route==="run")b.dataset.executar="1";b.title=route==="run"?"Calcula somente este item":"Pausa este item no próximo checkpoint";b.disabled=batchActive||(route==="run"&&["executando","iniciando"].includes(j.state))||(route==="pause"&&!["executando","iniciando"].includes(j.state));b.onclick=async()=>{b.disabled=true;try{await api(route,{id:j.id});notice.textContent=route==="run"?"Calculando "+(j.filename||j.id.slice(0,12))+".":"Pausa solicitada.";await refresh();}catch(e){notice.textContent=e.message;b.disabled=false;}};controls.insertBefore(b,out);}more.append(E("p",j.backend+" · "+num(j.samples)+" amostras · "+new Date(Number(j.updated)*1000).toLocaleString("pt-BR")));controls.append(more);card.append(controls);list.append(card);
        }
        if(!rows.length)list.append(E("p","Lista atual vazia. Clique Procurar arquivos… para importar. Resultados anteriores ficam no Histórico de resultados, abaixo."));
      }catch(e){notice.textContent=e.message;}finally{refreshing=false;if(again&&panel.isConnected){again=false;refresh();}}
    }
    async function importFiles(){
      if(busy)return;
      const selected=Array.from(file.files||[]);
      if(!selected.length){notice.textContent="Selecione um ou mais arquivos JSON ou TXT.";return;}
      busy=true;importBtn.disabled=true;batchBtn.disabled=true;panel.hidden=false;
      const ok=[],errors=[],avisos=[];
      const projectId=input.value.trim();
      try{
        for(const f of selected){
          try{
            const isTxt=/\.txt$/i.test(f.name);
            if(!isTxt&&!/\.json$/i.test(f.name))throw Error("Formato não suportado");
            if(f.size>(isTxt?3*1024**3:32*1024**2))throw Error("Arquivo acima do limite");
            {const r=await api("reconhecer",{nome:f.name,inicio:await f.slice(0,100000).text()}).catch(()=>null);if(r&&r.acao!=="importar")avisos.push(f.name+": "+r.mensagem);}   // 0.1.26
            notice.textContent="Importando "+f.name+"...";
            let result;
            if(isTxt){
              if(location.protocol!=="http:"||location.hostname!=="127.0.0.1")throw Error("Abra o MRC com motor local integrado.");
              if(!session){const r=await fetch("/api/session");session=(await r.json()).token;}
              const r=await fetch("/api/import-text?project="+encodeURIComponent(projectId)+"&filename="+encodeURIComponent(f.name),{method:"POST",headers:{"X-MRC-Token":session,"Content-Type":"text/plain"},body:f});
              result=await r.json();if(!r.ok)throw Error(result.erro||r.statusText);
            }else{
              const document=JSON.parse((await f.text()).replace(/^\uFEFF/,""));
              result=await api("import",{project:projectId,document,filename:f.name});
            }
            ok.push(f.name);
          }catch(e){errors.push(f.name+": "+e.message);}
        }
        notice.textContent=ok.length+" arquivo(s) importado(s) ou já registrados. "+(errors.length?"Falhas: "+errors.join(" | "):"Clique Calcular todos ou Calcular na linha desejada.")+(avisos.length?" Atenção: "+avisos.join(" | "):"");
      }finally{busy=false;importBtn.disabled=false;await refresh();}
    }
    importBtn.onclick=()=>{file.value="";file.click();};
    file.onchange=()=>importFiles();
    pauseAll.onclick=async()=>{pauseAll.disabled=true;try{const r=await api("pause-batch",{project:input.value.trim()});notice.textContent=r.requested?"Pausa solicitada. O lote para no próximo checkpoint; nenhum arquivo seguinte será iniciado.":"Nenhum lote ativo.";await refresh();}catch(e){notice.textContent=e.message;pauseAll.disabled=false;}};
    batchBtn.onclick=async()=>{
      if(busy||batchActive)return;
      panel.hidden=false;batchBtn.disabled=true;
      try{
        const result=await api("run-batch",{project:input.value.trim()});
        notice.textContent="Lote solicitado: "+result.count+" fila(s), da menor para a maior. A execução não depende da tela aberta.";
        await refresh();
      }catch(e){notice.textContent=e.message;batchBtn.disabled=false;}
    };
    input.onchange=()=>{preview.replaceChildren();auditOut.replaceChildren();nextCursor=null;more.hidden=true;refresh();};
    refresh();
    const timer=setInterval(()=>{if(!panel.isConnected){clearInterval(timer);return;}refresh();},2500);
  };
  // 0.1.26: último resultado, próxima previsão e situação na tela de início
  const casa=document.getElementById("ini-continuar");
  if(casa){
    const caixa=E("div");caixa.id="ini-mega-agora";caixa.setAttribute("role","status");casa.insertBefore(caixa,casa.querySelector("h3"));
    const dz=x=>x.map(n=>String(n).padStart(2,"0")).join(" ");
    let vista=0;const mostrar=async()=>{if(casa.closest("[hidden]")||Date.now()-vista<30000)return;vista=Date.now();try{const r=await api("inicio-mega");const p=r.proxima;caixa.replaceChildren(E("h3","Mega agora"),
      E("p","Concurso "+r.ultimo.concurso+": "+dz(r.ultimo.dezenas)),
      E("p",p&&p.dezenas?"Previsão gravada para o "+p.concurso+(p.data?" ("+p.data.split("-").reverse().join("/")+")":"")+": "+dz(p.dezenas):"A previsão do próximo concurso ainda não foi gravada."),
      E("p",(r.situacao.calculando||r.situacao.tudo_certo?"":"⚠ ")+r.situacao.texto));}catch(e){caixa.replaceChildren();}};
    mostrar();setInterval(mostrar,1500);
  }
})();