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
  window.MRC_API=api;
  window.MRC_UPLOAD_SOURCE=async function(project,file){
    if((location.protocol!=="http:"||location.hostname!=="127.0.0.1"))throw Error("Abra o aplicativo local.");
    if(!session){const r=await fetch("/api/session");session=(await r.json()).token;}
    const r=await fetch("/api/source?project="+encodeURIComponent(project)+"&name="+encodeURIComponent(file.name),{method:"POST",headers:{"X-MRC-Token":session,"Content-Type":"application/octet-stream"},body:file});
    const obj=await r.json();if(!r.ok){if(r.status===403)session=null;throw Error(obj.erro||r.statusText);}return obj;
  };
  window.MRC_CALCULOS=function(host,project,options={}){
    const panel=E("section");panel.className="vidro painel";panel.dataset.calculos="1";
    panel.id="pj-instrucoes";panel.append(E("h3","2 · Importar arquivo de padrões e executar"));
    panel.append(E("p","Importe JSON executável ou TXT de hipóteses. Catálogos Mega oficiais são executáveis; textos novos aguardam formalização. O processamento continua sem esta tela aberta."));
    const label=E("label","Projeto: ");const input=E("input");input.value=project||"mega";input.maxLength=160;input.readOnly=!!project;label.append(input);panel.append(label);
    const file=E("input");file.id="pj-arquivo-padroes";file.type="file";file.multiple=true;file.title="Selecione um ou mais arquivos JSON ou TXT";file.accept=".json,.txt,application/json,text/plain";file.style.margin="12px";file.setAttribute("aria-label","Arquivos de padrões");panel.append(file);
    const importBtn=E("button","Importar padrões (JSON / TXT)");importBtn.id="pj-importar-padroes";importBtn.title="Selecione vários arquivos; a importação é automática. Depois clique Calcular";importBtn.className="bt prim";panel.append(importBtn);
    const example=E("a","Baixar exemplo JSON");example.href="calculos_exemplo.json";example.download="calculos_exemplo.json";example.style.margin="12px";panel.append(example);
    const notice=E("p");notice.setAttribute("role","status");panel.append(notice);
    const batchBtn=E("button","Calcular");batchBtn.id="pj-calcular-lote";batchBtn.className="bt prim";batchBtn.title="Executa todas as filas elegíveis, do menor número de cálculos ao maior";panel.append(batchBtn);
    const summary=E("p");summary.id="pj-resumo-filas";panel.append(summary);
    const audit=E("button","Auditar duplicidades");audit.className="bt";audit.id="pj-auditar-duplicidades";panel.append(audit);
    const auditOut=E("div");auditOut.setAttribute("role","status");panel.append(auditOut);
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
    const pauseAll=E("button","Pausar lote");pauseAll.className="bt";pauseAll.id="pj-pausar-lote";pauseAll.disabled=true;panel.append(pauseAll);
    if(options.toolbar){options.toolbar.append(importBtn,batchBtn,pauseAll);file.style.display="none";panel.hidden=true;const open=E("button","Ver fila");open.className="bt";open.onclick=()=>{panel.hidden=!panel.hidden;};options.toolbar.append(open);}
    panel.append(E("p","Ordem padrão: menor quantidade de cálculos primeiro. TXT sem fórmula executável permanece na biblioteca."));
    if(project==="mega"){const quick=E("div");quick.append(E("p","Catálogos Mega disponíveis: carregue 1 milhão, conclua e depois carregue 5 milhões."));for(const [label,path] of [["Carregar 1 milhão","MRC_LEVA_1000000.json"],["Carregar 5 milhões","MRC_LEVA_5000000.json"]]){const b=E("button",label);b.className="bt";b.title="Importa o catálogo existente sem repetir uma fila idêntica";b.onclick=async()=>{b.disabled=true;try{const r=await fetch(path);if(!r.ok)throw Error("Catálogo não disponível");const doc=await r.json();const result=await api("import",{project:"mega",document:doc,filename:path});notice.textContent="Catálogo carregado: "+result.id.slice(0,12)+". Clique Executar / retomar.";await refresh();}catch(e){notice.textContent=e.message;}finally{b.disabled=false;}};quick.append(b);}panel.append(quick);}
    const list=E("div");panel.append(list);
    const library=E("button","Consultar biblioteca de hipóteses");library.className="bt";panel.append(library);
    const preview=E("div");panel.append(preview);
    const query=E("input");query.type="search";query.placeholder="Pesquisar técnicas e hipóteses";query.maxLength=200;panel.insertBefore(query,library);
    let nextCursor=null;
    const more=E("button","Próxima página");more.className="bt";more.hidden=true;panel.append(more);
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
    host.append(panel);
    let busy=false,refreshing=false,batchActive=false;
    async function refresh(){
      if(refreshing||!panel.isConnected)return;
      refreshing=true;
      try{
        const projectId=input.value.trim();
        const rows=await api("jobs?project="+encodeURIComponent(projectId));
        rows.sort((a,b)=>a.total-b.total||a.id.localeCompare(b.id));
        const batch=await api("batch-status?project="+encodeURIComponent(projectId));
        if(projectId!==input.value.trim()||!panel.isConnected)return;
        batchActive=["iniciando","executando"].includes(batch?.state);batchBtn.disabled=busy||batchActive||!rows.some(j=>j.kind!=="ideias"&&j.state!=="concluido");
        batchInfo.textContent=batch?("Lote: "+batch.state+" · "+num(batch.done)+" / "+num(batch.jobs.length)+" arquivos concluídos"+(batch.pause_requested?" · pausa solicitada":"")+(batch.error?" · "+batch.error:"")):"";
        pauseAll.disabled=!batchActive||!!batch?.pause_requested;
        const executable=rows.filter(j=>j.kind!=="ideias");const pending=executable.reduce((n,j)=>n+Math.max(0,j.total-j.finished),0);const complete=executable.reduce((n,j)=>n+j.finished,0);const ideas=rows.filter(j=>j.kind==="ideias").reduce((n,j)=>n+j.total,0);
        summary.textContent=num(executable.length)+" filas executáveis · "+num(pending)+" instruções pendentes · "+num(complete)+" concluídas · "+num(ideas)+" hipóteses TXT (contagem importada, não executada).";
        const byId=new Map(rows.map(j=>[j.id,j]));
        const total=batch?batch.totals.reduce((sum,n)=>sum+n,0):0;
        const done=batch?batch.jobs.reduce((sum,id,i)=>sum+Math.min(batch.totals[i],Number(byId.get(id)?.finished||0)),0):0;
        batchProgress.hidden=!batch;batchProgress.max=Math.max(1,total);batchProgress.value=done;
        const active=batch?byId.get(batch.current):null;
        currentInfo.textContent=batch?num(done)+" / "+num(total)+" instruções · "+(total?(100*done/total).toLocaleString("pt-BR",{maximumFractionDigits:2}):"0")+"%"+(active?" · Atual: "+(active.filename||active.id.slice(0,12)):""):"";
        if(batchActive&&options.toolbar)panel.hidden=false;
        list.replaceChildren();
        for(const j of rows){
          const card=E("div");card.style.cssText="border-top:1px solid var(--borda);padding:12px 0";
          card.append(E("strong",(j.filename?j.filename+" · ":"")+num(j.total)+" instruções · "+j.state+" · "+j.id.slice(0,12)+" · "+j.backend));
          card.append(E("small","Última gravação: "+new Date(Number(j.updated)*1000).toLocaleString("pt-BR")));
          const progress=E("progress");progress.max=j.total;progress.value=j.finished;progress.style.cssText="display:block;width:100%;margin:8px 0";card.append(progress);
          card.append(E("p",num(j.finished)+" / "+num(j.total)+" cálculos concluídos · "+num(j.samples)+" amostras simuladas"));
          if(j.current_target)card.append(E("p","Cálculo "+j.current_id+" · "+num(j.current_samples)+" / "+num(j.current_target)+" amostras"));
          if(j.fase)card.append(E("p","Fase: "+j.fase));
          if(j.error)card.append(E("p",j.error));
          if(j.kind==="ideias")card.append(E("p",num(j.novas)+" hipóteses novas · "+num(j.duplicadas)+" duplicadas · aguardam formalização; não são resultados."));
          if(j.kind==="perfis")card.append(E("p","Leva "+j.leva+" · receitas retrospectivas · CPU NumPy"));
          for(const [name,route] of [["Executar / retomar","run"],["Pausar","pause"]]){
            const b=E("button",name);b.className="bt";if(route==="run")b.dataset.executar="1";b.title=route==="run"?"Executa a fila local até concluir ou pausar":"Salva o checkpoint e pausa";b.style.marginRight="8px";
            b.disabled=batchActive||j.kind==="ideias"||j.state==="concluido"||(route==="run"&&["executando","iniciando"].includes(j.state))||(route==="pause"&&!["executando","iniciando"].includes(j.state));
            b.onclick=async()=>{try{await api(route,{id:j.id});notice.textContent="Comando enviado.";await refresh();}catch(e){notice.textContent=e.message;}};
            card.append(b);
          }
          const out=E("button","Exportar resultados JSONL");out.className="bt";
          out.disabled=!j.finished;
          out.onclick=async()=>{try{
            // Download em fluxo pelo navegador, sem materializar toda a resposta em memória quando suportado.
            if(!window.showSaveFilePicker){const t=await api("export-ticket",{id:j.id});const a=E("a");a.href="/api/results?id="+encodeURIComponent(j.id)+"&ticket="+encodeURIComponent(t.ticket);a.download="mrc-"+j.id.slice(0,12)+".jsonl";document.body.append(a);a.click();a.remove();notice.textContent="Download solicitado; confira o diálogo de salvamento.";return;}
            const handle=await window.showSaveFilePicker({suggestedName:"mrc-"+j.id.slice(0,12)+".jsonl"});
            const r=await fetch("/api/results?id="+encodeURIComponent(j.id),{headers:{"X-MRC-Token":session}});
            if(!r.ok||!r.body)throw Error("Exportação indisponível");
            await r.body.pipeTo(await handle.createWritable());
            notice.textContent="Exportação concluída.";
          }catch(e){notice.textContent=e.message;}};
          card.append(out);list.append(card);
        }
        if(!rows.length)list.append(E("p","Nenhum trabalho importado neste projeto."));
      }catch(e){notice.textContent=e.message;}finally{refreshing=false;}
    }
    async function importFiles(){
      if(busy)return;
      const selected=Array.from(file.files||[]);
      if(!selected.length){notice.textContent="Selecione um ou mais arquivos JSON ou TXT.";return;}
      busy=true;importBtn.disabled=true;batchBtn.disabled=true;panel.hidden=false;
      const ok=[],errors=[];
      const projectId=input.value.trim();
      try{
        for(const f of selected){
          try{
            const isTxt=/\.txt$/i.test(f.name);
            if(!isTxt&&!/\.json$/i.test(f.name))throw Error("Formato não suportado");
            if(f.size>(isTxt?3*1024**3:32*1024**2))throw Error("Arquivo acima do limite");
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
        notice.textContent=ok.length+" arquivo(s) importado(s) ou já registrados. "+(errors.length?"Falhas: "+errors.join(" | "):"Clique Calcular para executar em sequência.");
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
})();