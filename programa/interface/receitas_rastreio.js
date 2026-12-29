/* New project-scoped hypotheses / scans. Read-only until explicit backend commands. */
(function(){
"use strict";
const NS="receitas-rastreio",cache=new Map(),projectCounts=new Map(),routeChoice=new Map(),clone=x=>JSON.parse(JSON.stringify(x));
const E=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e};
const safe=(v,n=300)=>String(v??"").slice(0,n);
const uid=p=>p+"-"+(globalThis.crypto?.randomUUID?.()||Date.now().toString(36)+"-"+Math.random().toString(36).slice(2,9));
const btn=(text,fn,id,cls="bt")=>{const x=E("button",text,cls);x.type="button";x.onclick=fn;if(id)x.id=id;return x};
const p=(text,cl="sub")=>E("p",text,cl);
const box=(title,sub)=>{const x=E("section",undefined,"vidro painel rr-box");if(title)x.append(E("h3",title));if(sub)x.append(p(sub));return x};
const grid=(n="rr-two")=>E("div",undefined,n);
const operators={pesquisa_retrospectiva:"Pesquisa retrospectiva tipada",calculo_declarativo:"Cálculos declarativos por combinação",inventario_historico:"Inventário histórico",mapas_20h:"Mapas às 20h",cruzamento_descritivo:"Cruzamento descritivo",validacao:"Validação independente",manual:"Manual — formalização necessária"};
const familyList={fechamentos:"Receitas históricas com fechamento",eco:"Ecos / repetições",pares:"Pares / coocorrências",trios:"Trios / multissucessos",temporais:"Períodos / microperíodos",transformacoes:"Transformações de valores",astronomia:"Dados astronômicos (hipótese)",massas_quantico:"Massas / analogias quânticas (hipótese)",perfis:"Perfis hipotéticos",generica:"Famílias próprias"};
const stateLabels={queued:"Na fila",pending:"Pendente",running:"Em processamento",paused:"Pausado",blocked:"Erro",completed:"Concluído",complete:"Concluído",failed:"Erro",complete_with_skips:"Finalizado com etapas puladas",skipped:"Pulada",awaiting_inputs:"Aguardando entradas",cancelled:"Cancelado",interrupted:"Interrompido"};
const stateLabel=s=>stateLabels[s]||safe(s||"Não informado",50);
function req(suffix,project,body,extra){
 const path=NS+suffix+(body===undefined?"?"+new URLSearchParams({project:String(project.id),...(extra||{})}).toString():"");
 return window.MRC_API(path,body===undefined?undefined:{project:project.id,...body});
}
function defaults(project){
 const m=project.id==="mega";
 const stages=(m?[
 ["inventario_historico","Receitas históricas com seis inclusões","Inventariar receitas com acertos retrospectivos e suas origens."],
 ["mapas_20h","Mapas às 20h e períodos","Anexar contexto astronômico, período e microperíodo do acerto; local exato pendente."],
 ["cruzamento_descritivo","Receitas multissucesso e semelhanças","Cruzar acertos repetidos, semelhanças e dias consecutivos."],
 ["manual","Variáveis fantasmas e combinações","Formalizar variáveis isoladas/combinadas antes de executar."],
 ["cruzamento_descritivo","Mapear todos os concursos históricos","Catalogar cobertura e diferenças em relação ao controle."],
 ["validacao","Validação independente","Preservar dados futuros e reserva até protocolo aprovado."]]:
 [["inventario_historico","Inventário histórico","Preservar origens e entradas."],["cruzamento_descritivo","Cruzamento descritivo","Comparar observações de forma descritiva."],["validacao","Validação independente","Definir controles e preservar a reserva."]]).map(([operator,title,description])=>({id:uid("etapa"),operator,title,description}));
 return {name:m?"Rastreio histórico — Mega":"Nova hipótese",description:"Plano de pesquisa descritiva por projeto; sem previsão.",version:1,stages,combinations:m?[{id:"isoladas",title:"Variáveis isoladas",description:"Medir cada família separadamente."},{id:"combinadas",title:"Variáveis combinadas",description:"Comparar blocos de famílias e manter controle."},{id:"controle",title:"Controle nulo",description:"Referência descritiva."}]:[{id:"principal",title:"Combinação principal",description:"Plano inicial."}],config:{
 families:m?["todas as fórmulas compostas disponíveis","variações de parâmetros","famílias recorrentes"]:[],
 ghosts:{mode:"separadas_e_combinadas",variables:[],notes:""},astro:{natal_date:m?"1996-03-11":"",time:"20:00",city:m?"São Paulo":"",exact_location:m?"pendente; centro da cidade provisório":"",timezone:m?"America/Sao_Paulo":"",lat:m?-23.5505:null,lon:m?-46.6333:null,day:m,opposite:"rotacao_180",profiles:m?["direto","oposto","compatibilidade_simbolica","incompatibilidade_simbolica"]:[],orb_degrees:7,weights:{"0":1,"60":.7,"90":-.55,"120":1,"180":-.7},profile_notes:"",notes:""},
 periods:{period:m?[60,120,240]:[],micro:m?[4,12,24]:[],notes:""},transform:{mode:m?"discretizacao_angular_diagnostica":"identidade",rules:""},
 controls:{baseline:true,shuffle:true,multiple_tests:true,no_future:true,notes:""},
 holdout:{discovery:m?[1,2019]:[],validation:m?[2020,2559]:[],reserve:m?[2560,3099]:[],future:m?3100:null,locked:true,notes:"Nunca selecionar ou recalibrar com dados futuros."},stage_hints:{}}};
}
function normalize(raw,project){
 const d=defaults(project),r={...d,...clone(raw||{})},old=r.config||{};
 r.config={...d.config,...old};
 for(const k of ["ghosts","astro","periods","transform","controls","holdout","stage_hints"])r.config[k]={...d.config[k],...(old[k]||{})};

 r.config.families=Array.isArray(old.families)?old.families.slice():d.config.families;
 r.config.controls.no_future=true;r.config.holdout.locked=true;
 r.stages=Array.isArray(r.stages)?r.stages:d.stages;r.combinations=Array.isArray(r.combinations)?r.combinations:d.combinations;
 return r;
}
function field(parent,label,value,change,opts={}){
 const l=E("label",undefined,"rr-field");l.append(E("span",label));
 const i=opts.multiline?E("textarea"):E("input");if(!opts.multiline)i.type=opts.type||"text";else i.rows=opts.rows||2;
 i.value=value??"";i.maxLength=opts.limit||2000;i.setAttribute("aria-label",label);if(opts.id)i.id=opts.id;if(opts.placeholder)i.placeholder=opts.placeholder;if(opts.readonly)i.readOnly=true;
 i.oninput=()=>change(i.value);l.append(i);parent.append(l);return i;
}
function select(parent,label,value,options,change,id){
 const l=E("label",undefined,"rr-field"),s=E("select");s.setAttribute("aria-label",label);if(id)s.id=id;l.append(E("span",label));
 for(const [k,t] of Object.entries(options)){const o=E("option",t);o.value=k;s.append(o);}s.value=value;if(s.selectedIndex<0)s.selectedIndex=0;s.onchange=()=>change(s.value);l.append(s);parent.append(l);return s;
}
function check(parent,label,value,change,disabled=false){
 const l=E("label",undefined,"rr-check"),i=E("input");i.type="checkbox";i.checked=!!value;i.disabled=disabled;i.onchange=()=>change(i.checked);l.append(i,E("span",label));parent.append(l);return i;
}
function header(host,project,title,sub){
 const h=E("div",undefined,"rr-head"),a=E("div");a.append(E("span","LABORATÓRIO DE RASTREIO  /  "+safe(project.name,120),"rr-eyebrow"),E("h2",title),p(sub));h.append(a,E("span","Pesquisa descritiva • sem previsão","rr-badge"));host.append(h);
}
function section(parent,title){const h=E("div",undefined,"rr-inline");h.append(E("h4",title));parent.append(h);return h}
function controlsRow(parent){const x=E("div",undefined,"rr-actions");parent.append(x);return x}
function arrayField(parent,label,value,change,opts={}){
 return field(parent,label,Array.isArray(value)?value.join(", "):"",v=>{
  if(opts.text)change(v.split(/[,\n]/).map(s=>s.trim()).filter(Boolean));
  else {const a=v.split(",").map(s=>s.trim()).filter(Boolean);change(a.map(s=>/^\d+$/.test(s)?Number(s):s))}
 },opts)
}
function numberField(parent,label,value,change,opts={}){
 return field(parent,label,value??"",v=>change(v.trim()===""?null:Number(v)),{...opts,type:"number"})
}
function validateRecipe(r,project){
 const text=(v,max=2000)=>typeof v==="string"&&v.trim()&&v.length<=max;
 if(!text(r.name,120)||!text(r.description))return "Nome e objetivo são obrigatórios (nome até 120 caracteres).";
 for(const a of [r.stages,r.combinations])if(!Array.isArray(a)||a.length<1||a.length>32||a.some(x=>!text(x.title,120)||!text(x.description)||!/^[a-z0-9_-]{1,80}$/.test(x.id)))return "Informe entre 1 e 32 etapas/combinações, cada uma com título e descrição.";
 const c=r.config;
 for(const a of [c.periods.period,c.periods.micro])if(!Array.isArray(a)||a.some(x=>!Number.isInteger(x)||x<1))return "Períodos e microperíodos devem ser inteiros positivos separados por vírgulas.";
 if(!Array.isArray(c.ghosts.variables)||!Array.isArray(c.astro.profiles))return "Variáveis e perfis devem ser listas.";
 if(project.id==="mega"){
  const h=c.holdout,parts=[h.discovery,h.validation,h.reserve];
  if(!Number.isInteger(h.future)||h.future<3100||parts.some(a=>!Array.isArray(a)||a.length!==2||a.some(x=>!Number.isInteger(x))||a[0]<1||a[1]<a[0]||a[1]>=h.future)||parts[0][1]>=parts[1][0]||parts[1][1]>=parts[2][0])return "Partições inválidas: dois concursos inteiros por intervalo, cronologia sem sobreposição e futuro ≥ 3100.";
  if(c.astro.lat!==null&&(!Number.isFinite(c.astro.lat)||Math.abs(c.astro.lat)>90))return "Latitude inválida.";
  if(c.astro.lon!==null&&(!Number.isFinite(c.astro.lon)||Math.abs(c.astro.lon)>180))return "Longitude inválida.";
 }
 if(!Number.isFinite(c.astro.orb_degrees)||c.astro.orb_degrees<=0||c.astro.orb_degrees>180||Object.values(c.astro.weights||{}).some(v=>!Number.isFinite(v)))return "Orbe ou pesos angulares inválidos.";
 return null;
}
/* A recipe is complete only for the current immutable SHA and all configured combinations.
   Old snapshots remain history; never assume a lightweight progress row belongs to the current version. */
function catalogRows(recipes,runs,summaries=[]){
 const unique=new Map(),live=new Map(summaries.map(x=>[x.id,x]));
 for(const r of recipes){const old=unique.get(r.id);if(!old||Number(r.version)>Number(old.version))unique.set(r.id,r)}
 const sorted=a=>[...a].sort((x,y)=>String(y.updated||"").localeCompare(String(x.updated||""))||String(y.id).localeCompare(String(x.id)));
 const active=x=>["running","queued","pending","pausing","resuming"].includes(x.state);
 return [...unique.values()].map((recipe)=>{
   const same=runs.filter(x=>x.recipe_id===recipe.id);
   const current=same.filter(x=>Boolean(recipe.sha256)&&x.recipe_sha256===recipe.sha256).map(x=>({...x,...live.get(x.id)}));
   const allIds=(recipe.combinations||[]).map(x=>x.id);
   const full=x=>allIds.length>0&&allIds.every(id=>(x.combination_ids||[]).includes(id));
   const total=(recipe.stages||[]).length;
   const isComplete=x=>["complete","completed"].includes(x.state)&&total>0&&x.completed_stages===total&&x.total_stages===total&&full(x);
   const latest=sorted(current);
   const run=latest.find(active)||latest.find(isComplete)||latest[0]||null;
   const completed=Boolean(run&&isComplete(run));
   const partial=run&&["complete","completed"].includes(run.state)&&!completed;
   const status=completed?"complete":partial?"partial":run?run.state:"not_started";
   const done=run&&run.total_stages===total&&Number.isInteger(run.completed_stages)&&run.completed_stages>=0&&run.completed_stages<=total?run.completed_stages:0;
   return {recipe,run,status,done,total,skipped:run?.skipped_stages||0,eligible:Math.max(0,total-(run?.skipped_stages||0)),completed,oldRuns:same.length-current.length,combinationCount:run?(run.combination_ids||[]).filter(id=>allIds.includes(id)).length:0,combinationTotal:allIds.length};
 });
}
function catalogStatus(row){return row.status==="partial"?"Combinações parciais":row.status==="not_started"?"Não iniciada nesta versão":stateLabel(row.status)}
function catalogCounts(rows){
 const count={total:rows.length,complete:0,running:0,blocked:0,paused:0,pending:0,failed:0,skipped:0,partialSkipped:0};
 for(const r of rows){if(r.completed)count.complete++;else if(["running","queued","pending","pausing","resuming"].includes(r.status))count.running++;else if(r.status==="complete_with_skips"){if(r.combinationCount!==r.combinationTotal)count.pending++;else if(r.eligible===0)count.skipped++;else count.partialSkipped++;}else if(r.status==="blocked")count.failed++;else if(r.status==="paused")count.paused++;else if(["failed","interrupted","cancelled"].includes(r.status))count.failed++;else count.pending++}
 return count;
}
function catalogSummary(host,rows,project,archiveRows=[]){
 const c=catalogCounts(rows);projectCounts.set(String(project.id),{...c,at:Date.now()});
 host.replaceChildren();host.classList.add("rr-catalog-summary");host.setAttribute("role","status");
 const h=E("div",undefined,"rr-catalog-title");const total=rows.reduce((a,r)=>a+r.total,0),skipped=rows.reduce((a,r)=>a+r.skipped,0),done=rows.reduce((a,r)=>a+r.done,0),eligible=Math.max(0,total-skipped);h.append(E("strong",c.complete+" / "+c.total+" receitas concluídas integralmente"),E("b",percent(c.complete,c.total),"rr-catalog-pct"));host.append(h);
  for(const [t,den] of [["Etapas calculadas elegíveis",eligible],["Escopo original das etapas ativas",total]]){host.append(p(t+": "+done+" / "+den+" ("+percent(done,den)+")","rr-progress-label"));const bar=E("progress");bar.max=Math.max(1,den);bar.value=done;bar.hidden=den===0;bar.setAttribute("aria-label",t);host.append(bar)}
 const states=E("div",undefined,"rr-catalog-counts");
 for(const [k,label] of [["running","Em andamento"],["paused","Pausadas"],["pending","Pendentes / parciais"],["failed","Erros / retentativas"],["skipped","Sem cálculo executável"],["partialSkipped","Finalizadas com etapas puladas"]]){const b=E("span",c[k]+" "+label);b.dataset.state=k;states.append(b)}
 host.append(states,p("Total por receita única, versão atual e todas as combinações. Execuções anteriores ficam no histórico."));if(archiveRows.length){const original=archiveRows.reduce((a,r)=>a+r.total,0),doneOld=archiveRows.reduce((a,r)=>a+r.done,0);host.append(p(archiveRows.length+" receitas originais arquivadas: "+doneOld+"/"+original+" etapas históricas calculadas; não contam na fila ativa.","rr-notice"))}
}
function catalogItem(row,onClick,selected=false){
 const r=row.recipe,b=btn(safe(r.name,160),onClick,undefined,"rr-item rr-catalog-item"+(selected?" active":""));b.dataset.recipeId=r.id;b.dataset.state=row.status;
 b.append(E("small","Versão "+safe(r.version,20)+" • "+catalogStatus(row),"rr-catalog-status"));
 const label=row.run?"Etapas desta execução: "+row.done+" / "+row.eligible+" elegíveis ("+percent(row.done,row.eligible)+") · "+row.skipped+" puladas de "+row.total:"Etapas previstas: "+row.total+" • nenhuma execução atual";
 b.append(E("small",label));if(row.run){const v=E("progress");v.max=Math.max(1,row.total);v.value=row.done;v.setAttribute("aria-label","Etapas desta execução, não do catálogo");b.append(v);b.append(E("small","Combinações selecionadas: "+row.combinationCount+" / "+row.combinationTotal));if(row.run.error)b.append(E("small","Motivo: "+safe(typeof row.run.error==="string"?row.run.error:row.run.error.message||"Consulte a execução",220),"rr-catalog-reason"));else if(row.run.current_stage_title)b.append(E("small","Etapa: "+safe(row.run.current_stage_title,100)))}
 if(row.oldRuns)b.append(E("small",row.oldRuns+" execução(ões) de versão anterior no histórico"));
 return b;
}
window.MRC_RECEITA_CATALOG={catalogRows,catalogCounts};
function renderConfig(host,project,nav){
 header(host,project,"Configuração de hipóteses","Defina uma receita por projeto. Etapas, famílias, contexto, combinações e controles ficam juntos.");
 const overview=box("Panorama das receitas","Acompanhe o estado de todas, sem confundir com o progresso de uma varredura.");const summary=E("div");overview.append(summary,btn("Abrir varredura →",()=>{if(chosen)routeChoice.set(project.id,chosen);nav("varredura")},"rr-config-scan","bt prim"));host.append(overview);
 const layout=grid("rr-layout"),left=box("Receitas do projeto","Cada projeto possui seu próprio conjunto."),right=box();layout.append(left,right);host.append(layout);
 const status=p("Consultando receitas…","rr-notice"),list=E("div",undefined,"rr-list");status.setAttribute("role","status");left.append(btn("+ Nova receita",newRecipe,"rr-nova","bt prim"),status,list);
 let recipes=[],runs=[],summaries=[],ready=false,saving=false,draft=null,chosen=null,dirty=false,tab="structure",saveBtn,badge,note,lastCatalog=0;
 const mem=cache.get(project.id);if(mem){draft=normalize(mem.draft,project);chosen=mem.chosen;dirty=mem.dirty;}
 function remember(){if(draft)cache.set(project.id,{draft:clone(draft),chosen,dirty})}
 function changed(){dirty=true;remember();if(badge){badge.textContent="Rascunho não salvo";badge.dataset.dirty="true"}}
 function replace(r){if(dirty&&!confirm("Descartar as alterações não salvas?"))return;draft=normalize(r,project);chosen=r.id||null;dirty=!chosen;remember();draw()}
 function newRecipe(){replace(defaults(project))}
 function drawList(){list.replaceChildren();if(!recipes.length)list.append(p(ready?"Nenhuma receita registrada.":"Aguardando motor."));if(!ready)return;const rows=catalogRows(recipes,runs,summaries);catalogSummary(summary,rows,project);for(const row of rows)list.append(catalogItem(row,()=>replace(row.recipe),row.recipe.id===chosen))}
 async function load(){try{const res=await req("",project);if(!host.isConnected)return;if(!Array.isArray(res.recipes)||!Array.isArray(res.runs))throw Error("Lista de receitas inválida.");recipes=res.recipes.filter(r=>String(r.project??project.id)===String(project.id));runs=res.runs;summaries=[];lastCatalog=Date.now();ready=true;status.textContent=recipes.length+" receita(s) registrada(s).";const target=routeChoice.get(project.id);routeChoice.delete(project.id);if(target&&!dirty){const item=recipes.find(x=>x.id===target);if(item){draft=normalize(item,project);chosen=item.id;remember()}}if(!draft&&recipes.length){draft=normalize(recipes[0],project);chosen=recipes[0].id;dirty=false;remember()}draw()}catch(e){if(host.isConnected){ready=false;status.textContent="Motor indisponível: "+safe(e.message)+". Rascunhos não são salvos.";summary.textContent="Contagem indisponível.";projectCounts.delete(String(project.id));draw()}}}
 async function refreshCatalog(){if(!host.isConnected)return;try{if(ready&&!saving){const x=await req("/progresso",project);if(!host.isConnected)return;if(Date.now()-lastCatalog>30000||(x.runs||[]).some(r=>!runs.some(q=>q.id===r.id))){const raw=await req("",project);if(!host.isConnected)return;recipes=raw.recipes;runs=raw.runs;lastCatalog=Date.now()}summaries=x.runs||[];drawList()}}catch(e){summary.textContent="Estado atual indisponível; nenhuma conclusão nova confirmada.";projectCounts.delete(String(project.id))}finally{if(host.isConnected)setTimeout(refreshCatalog,4000)}}
 async function save(){
  if(!ready||saving||!draft)return;
  const invalid=validateRecipe(draft,project);if(invalid){note.textContent=invalid;return}
  saving=true;saveBtn.disabled=true;note.textContent="Salvando no motor…";
  const recipe={name:draft.name.trim(),description:draft.description,stages:clone(draft.stages),combinations:clone(draft.combinations),config:clone(draft.config),version:1};if(chosen)recipe.id=chosen;
  try{const res=await req("/save",project,{recipe});if(!host.isConnected)return;if(!res?.recipe?.id||String(res.recipe.project??project.id)!==String(project.id))throw Error("Salvamento não confirmado.");
   chosen=res.recipe.id;draft=normalize(res.recipe,project);dirty=false;recipes=[...recipes.filter(r=>r.id!==chosen),res.recipe];remember();saving=false;draw();note.textContent="Receita registrada no motor. Nenhuma execução iniciada.";
  }catch(e){if(host.isConnected){saving=false;saveBtn.disabled=!ready;note.textContent="Não salvo: "+safe(e.message)}}
 }
 function draw(){
  drawList();right.replaceChildren();
  if(!draft){right.append(E("h3","Crie uma hipótese de investigação"),p("Descreva o plano e suas condições antes de executar."),btn("Criar receita",newRecipe));return}
  const h=E("div",undefined,"rr-inline");h.append(E("h3",chosen?"Editar hipótese":"Nova hipótese"));badge=E("span",dirty?"Rascunho não salvo":"Receita registrada","rr-state");badge.dataset.dirty=String(dirty);h.append(badge);right.append(h);
  const actionTop=controlsRow(right);actionTop.classList.add("rr-sticky");saveBtn=btn("Salvar receita",save,"rr-salvar","bt prim");saveBtn.disabled=!ready||saving;actionTop.append(saveBtn,btn("Abrir Varredura",()=>{remember();nav("varredura")},"rr-ir-varredura"));note=p("Configurar uma receita não comprova hipótese.","rr-notice");note.setAttribute("role","status");right.append(note);const g=grid();field(g,"Nome da hipótese",draft.name,v=>{draft.name=v;changed()},{id:"rr-nome",limit:120});field(g,"Projeto vinculado",project.name,()=>{},{readonly:true,id:"rr-projeto"});right.append(g);
  field(right,"Objetivo e descrição",draft.description,v=>{draft.description=v;changed()},{multiline:true,id:"rr-descricao"});
  const tabs=E("div",undefined,"rr-tabs"),body=E("div",undefined,"rr-editor");for(const [id,t] of [["structure","01  Etapas e combinações"],["variables","02  Variáveis e contexto"],["controls","03  Transformações e controles"]])tabs.append(btn(t,()=>{tab=id;drawBody()},"rr-tab-"+id,"rr-tab"));
  right.append(tabs,body);
  drawBody();
  function drawBody(){body.replaceChildren();for(const b of tabs.children){const on=b.id==="rr-tab-"+tab;b.classList.toggle("active",on);b.setAttribute("aria-pressed",String(on))}if(tab==="structure")structure(body);else if(tab==="variables")variables(body);else protocol(body)}
  function move(arr,i,d){const j=i+d;if(j<0||j>=arr.length)return;[arr[i],arr[j]]=[arr[j],arr[i]];changed();drawBody()}
  function structure(b){
   const h=section(b,"Etapas ordenadas");h.append(btn("+ Etapa",()=>{draft.stages.push({id:uid("etapa"),title:"Nova etapa",description:"Descrever as entradas e o objetivo da etapa.",operator:"manual"});changed();drawBody()},"rr-add-stage"));
   draft.stages.forEach((s,i)=>{const row=E("article",undefined,"rr-step"),head=E("div",undefined,"rr-stephead");head.append(E("span",String(i+1).padStart(2,"0"),"rr-number"));field(head,"Título da etapa "+(i+1),s.title,v=>{s.title=v;changed()},{limit:160});
    const a=E("div",undefined,"rr-mini");const up=btn("↑",()=>move(draft.stages,i,-1),undefined,"bt rr-small"),down=btn("↓",()=>move(draft.stages,i,1),undefined,"bt rr-small");up.disabled=i===0;down.disabled=i===draft.stages.length-1;up.setAttribute("aria-label","Mover etapa "+(i+1)+" para cima");down.setAttribute("aria-label","Mover etapa "+(i+1)+" para baixo");
    const remove=btn("Remover",()=>{draft.stages.splice(i,1);delete draft.config.stage_hints[s.id];changed();drawBody()},undefined,"bt rr-small");remove.setAttribute("aria-label","Remover etapa "+(i+1));a.append(up,down,remove);head.append(a);row.append(head);
    const more=E("details",undefined,"rr-stage-details");const label=E("summary",(operators[s.operator]||"Manual")+" • descrição e dicas");more.append(label);const opSelect=select(more,"Operador da etapa "+(i+1),s.operator,operators,v=>{s.operator=v;calcs.hidden=v!=="calculo_declarativo";label.textContent=(operators[v]||"Manual")+" • descrição e dicas";changed()});if(s.operator==="pesquisa_retrospectiva"){opSelect.disabled=true;more.append(p("Contrato tipado congelado: "+JSON.stringify(s.research)))}else{Array.from(opSelect.options).find(o=>o.value==="pesquisa_retrospectiva")?.remove()}
    field(more,"Descrição da etapa "+(i+1),s.description,v=>{s.description=v;changed()},{multiline:true});field(more,"Dicas da etapa "+(i+1),s.hint||draft.config.stage_hints[s.id]||"",v=>{s.hint=v;draft.config.stage_hints[s.id]=v;changed()},{multiline:true,placeholder:"Campos, fontes, condições e ressalvas"});const calcs=E("div");calcs.hidden=s.operator!=="calculo_declarativo";more.append(calcs);
    calcs.append(p("Operações nativas: formula, binomial, hipergeometrica, frequencia. Informe um objeto JSON com os IDs das combinações como chaves. Até 32 cálculos por etapa. Sem execução de código."));
    calcs.append(p("IDs disponíveis: "+draft.combinations.map(c=>c.id).join(" · ")));
    const input=field(calcs,"Cálculos por combinação",typeof s.calculations==="string"?s.calculations:JSON.stringify(s.calculations||{},null,2),v=>{try{s.calculations=JSON.parse(v);input.setCustomValidity("")}catch(e){s.calculations=v;input.setCustomValidity("JSON inválido")}changed()},{multiline:true,rows:6,limit:120000,placeholder:'{"principal":[{"operacao":"frequencia","valores":[1,2,3],"limiar":2}]}'});
    row.append(more);b.append(row);
   });
   const c=section(b,"Combinações a investigar");c.append(btn("+ Combinação",()=>{draft.combinations.push({id:uid("comb"),title:"Nova combinação",description:"Descrever as famílias e o escopo da combinação."});changed();drawBody()},"rr-add-combo"));
   draft.combinations.forEach((s,i)=>{const row=E("article",undefined,"rr-step"),h=E("div",undefined,"rr-stephead");field(h,"Combinação "+(i+1),s.title,v=>{s.title=v;changed()},{limit:160});h.append(btn("Remover",()=>{draft.combinations.splice(i,1);changed();drawBody()},undefined,"bt rr-small"));row.append(h);field(row,"Famílias e escopo da combinação "+(i+1),s.description,v=>{s.description=v;changed()},{multiline:true});b.append(row)});
  }
  function variables(b){
   const c=draft.config,f=box("Famílias de fórmulas");const ck=grid();const families={...familyList};for(const k of c.families)if(!(k in families))families[k]=safe(k,120);
   for(const [k,t] of Object.entries(families))check(ck,t,c.families.includes(k),v=>{c.families=v?[...new Set([...c.families,k])]:c.families.filter(x=>x!==k);changed()});
   f.append(ck);const add=controlsRow(f);let newFamily="";field(add,"Família própria",newFamily,v=>{newFamily=v},{limit:120});add.append(btn("Adicionar",()=>{const k=newFamily.trim();if(k&&!c.families.includes(k)){c.families.push(k);changed();drawBody()}}));b.append(f);
   const gh=box("Variáveis fantasmas");select(gh,"Modo",c.ghosts.mode,{separadas:"Separadas",combinadas:"Combinadas",separadas_e_combinadas:"Separadas e combinadas"},v=>{c.ghosts.mode=v;changed()},"rr-ghost-mode");
   arrayField(gh,"Variáveis fantasmas e parâmetros",c.ghosts.variables,v=>{c.ghosts.variables=v;changed()},{text:true,multiline:true,rows:3,placeholder:"Separe por vírgula; informe unidade e fonte nas dicas."});field(gh,"Dicas sobre variáveis",c.ghosts.notes,v=>{c.ghosts.notes=v;changed()},{multiline:true});b.append(gh);
   const a=box("Contexto astronômico e perfis","São hipóteses de contexto. Coordenadas provisórias não confirmam o local exato.");const n=grid();
   for(const [k,t,o] of [["natal_date","Data natal",{type:"date",id:"rr-natal-data"}],["time","Horário natal / referência",{type:"time",id:"rr-natal-hora"}],["city","Cidade natal",{id:"rr-natal-cidade"}],["exact_location","Local exato / confirmação",{id:"rr-natal-local",placeholder:"Pendente de confirmação"}],["timezone","Fuso horário",{id:"rr-natal-fuso"}]])field(n,t,c.astro[k],v=>{c.astro[k]=v;changed()},o);
   numberField(n,"Latitude (confirme a origem)",c.astro.lat,v=>{c.astro.lat=v;changed()},{id:"rr-lat"});numberField(n,"Longitude (confirme a origem)",c.astro.lon,v=>{c.astro.lon=v;changed()},{id:"rr-lon"});numberField(n,"Orbe em graus",c.astro.orb_degrees,v=>{c.astro.orb_degrees=v;changed()},{id:"rr-orbe"});a.append(n);
   check(a,"Mapa do dia de cada evento histórico",c.astro.day??true,v=>{c.astro.day=v;changed()});select(a,"Mapa oposto",c.astro.opposite,{rotacao_180:"Rotação de 180 graus",manual:"Hipótese manual"},v=>{c.astro.opposite=v;changed()},"rr-oposto");
   a.append(E("h4","Perfis de sorte / azar hipotéticos — variáveis de contexto"));const profiles={direto:"Direto",oposto:"Oposto",compatibilidade_simbolica:"Compatibilidade simbólica (sorte)",incompatibilidade_simbolica:"Incompatibilidade simbólica (azar)"};
   for(const k of c.astro.profiles)if(!(k in profiles))profiles[k]=safe(k,120);const pr=grid();for(const [k,t] of Object.entries(profiles))check(pr,t,c.astro.profiles.includes(k),v=>{c.astro.profiles=v?[...new Set([...c.astro.profiles,k])]:c.astro.profiles.filter(x=>x!==k);changed()});a.append(pr);
   a.append(E("h4","Pesos dos aspectos angulares"));const wg=grid();for(const k of Object.keys(c.astro.weights||{}))numberField(wg,k+"°",c.astro.weights[k],v=>{c.astro.weights[k]=v;changed()});a.append(wg);
   field(a,"Definição dos perfis hipotéticos",c.astro.profile_notes,v=>{c.astro.profile_notes=v;changed()},{multiline:true});field(a,"Fonte do mapa e observações",c.astro.notes,v=>{c.astro.notes=v;changed()},{multiline:true});b.append(a);
   const per=box("Períodos e microperíodos"),g2=grid();arrayField(g2,"Períodos (inteiros separados por vírgulas)",c.periods.period,v=>{c.periods.period=v;changed()},{id:"rr-periodos"});arrayField(g2,"Microperíodos (inteiros separados por vírgulas)",c.periods.micro,v=>{c.periods.micro=v;changed()},{id:"rr-microperiodos"});per.append(g2);field(per,"Repetições e dias consecutivos",c.periods.notes,v=>{c.periods.notes=v;changed()},{multiline:true});b.append(per);
  }
  function protocol(b){
   const c=draft.config,t=box("Esquema de transformação dos valores");select(t,"Transformação",c.transform.mode,{discretizacao_angular_diagnostica:"Discretização angular diagnóstica",identidade:"Identidade",aritmetica:"Aritmética declarada",normalizacao:"Normalização",temporal:"Posição temporal / defasagem",manual:"Manual, exige formalização"},v=>{c.transform.mode=v;changed()},"rr-transform-mode");
   field(t,"Regras de transformação, unidades e fontes",c.transform.rules,v=>{c.transform.rules=v;changed()},{multiline:true,rows:4});b.append(t);
   const x=box("Controles e referência");check(x,"Baseline de referência",c.controls.baseline,v=>{c.controls.baseline=v;changed()});check(x,"Controle nulo embaralhado / adequado",c.controls.shuffle,v=>{c.controls.shuffle=v;changed()});check(x,"Correção de comparações múltiplas",c.controls.multiple_tests,v=>{c.controls.multiple_tests=v;changed()});check(x,"Não usar informação futura na descoberta",true,()=>{},true);field(x,"Critério de rejeição",c.controls.notes,v=>{c.controls.notes=v;changed()},{multiline:true});b.append(x);
   const h=box("Separação temporal e holdout","A reserva permanece fechada até protocolo validado."),g=grid();
   for(const [k,t] of [["discovery","Descoberta"],["validation","Validação"],["reserve","Reserva independente"]])arrayField(g,t+" (início, fim)",c.holdout[k],v=>{c.holdout[k]=v;changed()},{id:"rr-holdout-"+k,limit:180});numberField(g,"Primeiro concurso futuro (bloqueado)",c.holdout.future,v=>{c.holdout.future=v;changed()},{id:"rr-holdout-future"});h.append(g);check(h,"Bloquear reserva e futuro durante definição",true,()=>{},true);field(h,"Requisitos para avançar",c.holdout.notes,v=>{c.holdout.notes=v;changed()},{multiline:true});b.append(h);
  }
 }
 draw();load();setTimeout(refreshCatalog,4000);
}

function percent(done,total){return Number.isFinite(done)&&Number.isFinite(total)&&total>0&&done>=0&&done<=total?((100*done/total).toLocaleString("pt-BR",{maximumFractionDigits:1})+"%"):"sem total"}
function runStageLabel(r){const done=r.completed_stages,total=r.total_stages,skip=r.skipped_stages||0,eligible=r.eligible_stages??Math.max(0,total-skip);return Number.isInteger(done)&&Number.isInteger(total)&&total>0?"Etapas "+done+" / "+eligible+" elegíveis ("+percent(done,eligible)+") · "+skip+" puladas de "+total:"Etapas sem total"}
function globalIndicator(){
 const anchors=[document.querySelector(".inicio-topo > div:not(.topo-acoes)"),document.querySelector("#topo .titulo-estudo")].filter(Boolean);
 const controls=anchors.map(a=>{const panel=E("div",undefined,"rr-global-progress");const msg=E("span","Consultando motor…","rr-global-label"),bar=E("progress");bar.max=100;bar.hidden=true;bar.setAttribute("aria-label","Progresso confirmado pelo motor");panel.setAttribute("role","status");panel.append(msg,bar);a.append(panel);return {panel,msg,bar}});
 const paint=(label,detail,value,state)=>{const project=window.MRC_PROJECTS?.current?.();const c=project&&projectCounts.get(String(project.id));const prefix=c&&Date.now()-c.at<12000?c.complete+"/"+c.total+" receitas concluídas · ":"";for(const {panel,msg,bar} of controls){msg.textContent=prefix+label;panel.title=prefix+(detail||label);panel.dataset.state=state;bar.hidden=value===null;if(value!==null)bar.value=value}};
 const active=r=>["queued","pending","running","pausing","resuming"].includes(r.state),activeJob=j=>["executando","iniciando"].includes(j.state);
 async function poll(){try{const d=await window.MRC_API("progresso-global");const runs=Array.isArray(d.runs)?d.runs:[],jobs=Array.isArray(d.jobs)?d.jobs:[];const running=runs.filter(active).sort((a,b)=>String(b.updated).localeCompare(String(a.updated))),working=jobs.filter(activeJob);const n=running.length+working.length;
 const queue=(d.queues||[]).find(q=>q.state==="running");if(queue){paint("Fila "+queue.finished_recipes+"/"+queue.total_recipes+" · calculadas "+queue.completed_stages+"/"+queue.eligible_stages+" elegíveis ("+percent(queue.completed_stages,queue.eligible_stages)+")","Escopo original ativo "+queue.completed_stages+"/"+queue.planned_stages+" ("+percent(queue.completed_stages,queue.planned_stages)+") · "+queue.skipped_stages+" puladas",queue.percent??null,"running")}
 else if(running.length){const a=running[0],w=a.current_calculations;const tasks=w?" · cálculos da etapa "+w.completed+"/"+w.total+" ("+percent(w.completed,w.total)+")":"";paint(stateLabel(a.state)+" · "+(w?"Cálculos da etapa "+w.completed+"/"+w.total+" ("+percent(w.completed,w.total)+")":runStageLabel(a))+" · "+safe(a.recipe_name,60)+" / "+safe(a.current_stage_title||"Etapa",50)+(n>1?" · +"+(n-1)+" ativos":""),safe(a.recipe_name,120)+" — "+safe(a.current_stage_title||"Aguardando etapa",120)+" — "+runStageLabel(a)+tasks+(a.pause_requested?" · pausa solicitada":""),w?w.percent:a.stage_percent??null,"running")}
 else if(working.length){const a=working[0],valid=Number.isFinite(a.finished)&&Number.isFinite(a.total)&&a.total>0&&a.finished>=0&&a.finished<=a.total;paint((a.state==="iniciando"?"Iniciando":"Calculando")+" · "+(valid?a.finished+"/"+a.total+" ("+percent(a.finished,a.total)+")":"total não informado")+" · "+safe(a.filename||a.kind||"tarefa",45)+(working.length>1?" · +"+(working.length-1)+" ativos":""),"Item atual: "+safe(a.current_id??"-",80),valid?100*a.finished/a.total:null,"running")}
 else{const blocked=runs.filter(r=>["failed","blocked","interrupted"].includes(r.state)).length,paused=runs.filter(r=>r.state==="paused").length+jobs.filter(j=>["pausado","pause_requested","interrompido"].includes(j.state)).length;const pending=jobs.filter(j=>["pronto","aguardando","aguarda_formalizacao"].includes(j.state)).length;paint("Nenhum cálculo ativo"+(blocked?" · "+blocked+" execuções com erro (retomáveis)":"")+(paused?" · "+paused+" pausados":"")+(pending?" · "+pending+" pendentes":""),"Sem execução confirmada em andamento.",null,blocked?"failed":"idle")}
 }catch(e){paint("Motor indisponível · progresso não confirmado",safe(e.message||"Sem resposta",180),null,"unavailable")}finally{setTimeout(poll,4000)}}
 poll();
}
globalIndicator();
function renderScan(host,project,nav){
 header(host,project,"Varredura","Execute a fila de análises disponíveis ou selecione receitas individualmente. O motor informa etapas, falhas e checkpoints.");
 const master=box("Calcular tudo","A fila existente processa as receitas ativas elegíveis. As arquivadas e as que exigem entradas manuais ficam explícitas; não são tratadas como validações concluídas.");const masterStatus=p("Consultando o catálogo e a fila…","rr-notice");masterStatus.id="rr-tudo-status";masterStatus.setAttribute("role","status");const masterBtn=btn("Calcular tudo",masterRun,"rr-calcular-tudo","bt prim");masterBtn.setAttribute("aria-describedby","rr-tudo-status");masterBtn.disabled=true;const auditBtn=btn("Auditar recibos",showAudit,"rr-auditar-recibos");const auditStatus=p("Auditoria independente da conclusão da fila.","rr-notice");auditStatus.setAttribute("role","status");const auditList=E("div",undefined,"rr-list");master.append(masterBtn,auditBtn,masterStatus,auditStatus,auditList);host.append(master);
 const overview=box("Acompanhamento de todas as receitas","Uma linha por receita cadastrada, incluindo as ainda não iniciadas. Clique para preparar a execução ou consultar o resultado.");const overviewSummary=E("div"),catalogList=E("div",undefined,"rr-list rr-catalog-list");overview.append(overviewSummary,catalogList,btn("Configurar receitas →",()=>{if(choose.value)routeChoice.set(project.id,choose.value);nav("hipoteses")},"rr-scan-config","bt prim"),btn("Preparar execução ↓",()=>left.scrollIntoView({block:"start",behavior:"auto"}),"rr-scan-prep"));host.append(overview);
 const layout=grid("rr-scan"),left=box("Preparar execução"),right=box("Execução selecionada e recebimentos");layout.append(left,right);host.append(layout);
 let recipes=[],runs=[],summaries=[],archived=[],run=null,ready=false,busy=false,lastAutoActive=null,polling=false,lastCatalog=0,queueKnown=false,queueState={state:"idle"};const archiveDetails=E("details",undefined,"rr-legacy");const archiveSummary=E("summary","Receitas arquivadas — histórico preservado");const archiveList=E("div",undefined,"rr-list");archiveDetails.append(archiveSummary,archiveList);overview.append(archiveDetails);
 const choose=select(left,"Hipótese registrada","",{"":"Selecione a hipótese"},drawComb,"rr-hipotese-run"),comb=E("div"),info=p("Consultando receitas…","rr-notice");info.setAttribute("role","status");left.append(comb,info);
 const a=controlsRow(left),start=btn("Iniciar varredura",begin,"rr-iniciar","bt prim");a.append(start,btn("Configurar hipótese",()=>{if(choose.value)routeChoice.set(project.id,choose.value);nav("hipoteses")},"rr-ir-config"));
 const notice=p("Nenhuma execução confirmada.","rr-notice");notice.setAttribute("role","status");const metrics=grid("rr-metrics"),ctrl=E("div",undefined,"rr-actions"),stages=E("div"),receipts=E("div"),history=E("div",undefined,"rr-list");
 const pause=btn("Pausar",()=>command("pause"),"rr-pausar"),resume=btn("Retomar",()=>command("resume"),"rr-retomar"),refresh=btn("Atualizar estado",getStatus,"rr-atualizar");ctrl.append(pause,resume,refresh);const selectedTitle=E("h4","Nenhuma execução selecionada","rr-selected-title");const old=E("details",undefined,"rr-legacy");old.append(E("summary","Histórico de execuções (inclui versões anteriores)"),history);right.append(selectedTitle,notice,metrics,ctrl,E("h4","Progresso por etapa"),stages,E("h4","Recibos e checkpoints"),receipts,old);
 const selected=()=>recipes.find(r=>r.id===choose.value),selectedIds=()=>[...comb.querySelectorAll("input:checked")].map(q=>q.value);
 const isActive=r=>r&&["queued","pending","running","pausing","resuming"].includes(r.state);const active=()=>isActive(run);
 const queueBox=box("Fila automática de receitas","Formaliza, tenta variantes, executa o verificável e segue para a próxima etapa. Sem cálculo fictício.");const queueInfo=p("Consultando fila…","rr-notice"),queueBar=E("progress"),scopeInfo=p("Escopo original: —","rr-progress-label"),scopeBar=E("progress");queueBar.max=100;scopeBar.max=100;queueBar.setAttribute("aria-label","Execução elegível da fila");scopeBar.setAttribute("aria-label","Escopo original da fila");
 const qStart=btn("Iniciar fila automática",()=>queueCommand("queue-start"),"rr-qstart","bt prim"),qPause=btn("Pausar fila",()=>queueCommand("queue-pause"),"rr-qpause"),qResume=btn("Retomar fila",()=>queueCommand("queue-resume"),"rr-qresume");
 const qctrl=E("div",undefined,"rr-actions");qctrl.append(qStart,qPause,qResume);queueBox.append(queueInfo,queueBar,scopeInfo,scopeBar,qctrl);overview.append(queueBox);
 function drawQueue(){const q=queueState;const activeq=q.state==="running";qStart.disabled=busy||activeq||["paused","failed"].includes(q.state);qPause.disabled=busy||!activeq||q.pause_requested===true;qResume.disabled=busy||!["paused","failed"].includes(q.state);queueInfo.textContent=stateLabel(q.state)+" · receitas "+(q.finished_recipes||0)+"/"+(q.total_recipes||0)+" · etapas calculadas "+(q.completed_stages||0)+"/"+(q.eligible_stages||0)+" elegíveis · "+(q.skipped_stages||0)+" puladas de "+(q.planned_stages||0)+(q.error?" · "+safe(q.error,150):"");queueInfo.textContent+=" · progresso elegível "+percent(q.completed_stages??0,q.eligible_stages??0);queueBar.hidden=q.percent==null;queueBar.value=q.percent??0;scopeInfo.textContent="Escopo original da fila: "+(q.completed_stages??0)+" / "+(q.planned_stages??0)+" ("+percent(q.completed_stages??0,q.planned_stages??0)+")";scopeBar.hidden=q.scope_percent==null;scopeBar.value=q.scope_percent??0;drawMaster()}
 async function queueCommand(action){if(busy)return;busy=true;drawQueue();try{queueState=await req("/"+action,project,{});queueKnown=true;drawQueue()}catch(e){queueKnown=false;queueInfo.textContent="Motor: "+safe(e.message)}finally{busy=false;buttons()}}
 async function queuePoll(){try{queueState=await req("/queue-status",project);queueKnown=true;drawQueue()}catch(e){queueKnown=false;queueInfo.textContent="Fila indisponível: "+safe(e.message);drawMaster()}}
 function allCurrentComplete(){const q=queueState;return q.state==="complete"&&recipes.length>0&&Array.isArray(q.entries)&&q.entries.length===recipes.length&&q.skipped_stages===0&&q.completed_stages===q.planned_stages&&recipes.every(r=>q.entries.some(e=>e.recipe_id===r.id&&e.sha===r.sha256&&e.state==="complete"&&e.completed_stages===e.total_stages));}
 function drawMaster(){const q=queueState,manualActive=(summaries.length?summaries:runs).some(isActive);masterBtn.disabled=!ready||!queueKnown||busy||q.state==="running"||manualActive||!recipes.length;const history=archived.length+" arquivada(s) fora da fila; consulte o histórico e as pendências antes de considerar a análise validada.";masterBtn.textContent="Calcular tudo";if(!ready||!queueKnown){masterStatus.textContent="Aguardando confirmação do catálogo e do estado da fila.";return}if(allCurrentComplete()){masterStatus.textContent="Fila atual concluída: "+recipes.length+"/"+recipes.length+" receitas, "+q.completed_stages+"/"+q.planned_stages+" etapas. "+history;return}masterStatus.textContent=stateLabel(q.state)+" • "+recipes.length+" receitas ativas • "+(q.completed_stages||0)+"/"+(q.planned_stages||0)+" etapas confirmadas. "+history+(q.state==="paused"||q.state==="failed"?" Clique para retomar do checkpoint.":"");}
 async function showAudit(){if(auditBtn.disabled)return;auditBtn.disabled=true;auditStatus.textContent="Verificando recibos e hashes…";auditList.replaceChildren();try{const x=await req("/receipt-audit",project);if(!x?.read_only||!Array.isArray(x.records))throw Error("Auditoria não confirmada pelo motor.");const active=x.records.filter(r=>!r.archived),old=x.records.filter(r=>r.archived),sum=(a,k)=>a.reduce((n,r)=>n+Number(r[k]||0),0);auditStatus.textContent="Artefatos verificados: ativos "+sum(active,"verified")+"/"+sum(active,"total")+" · originais arquivados "+sum(old,"verified")+"/"+sum(old,"total")+". Integridade de arquivos não significa validação científica.";for(const r of x.records.filter(r=>r.state!=="all_artifacts_verified")){const recipe=recipes.find(y=>y.id===r.recipe_id)||archived.find(y=>y.recipe.id===r.recipe_id)?.recipe;const item=E("div",undefined,"rr-item");item.append(E("b",safe(recipe?.name||r.recipe_id,160)),E("small",(r.archived?"Original arquivada — ":"")+"Recibos íntegros "+r.verified+"/"+r.total+"; "+safe(r.state,100)));const labels={missing_receipt:"Recibo ausente",missing_artifact:"Arquivo ausente",checksum_mismatch:"Hash divergente",unreadable_artifact:"Arquivo ilegível",missing_artifact_proof:"Prova de arquivo ausente",receipt_contract_mismatch:"Contrato do recibo divergente",recipe_revision_mismatch:"Versão original divergente",unsafe_artifact_path:"Origem do arquivo não autorizada",blocked_or_skipped:"Bloqueada ou pulada",not_completed:"Não concluída",no_current_run:"Sem execução atual"};const actions={seek_existing_verifiable_evidence:"Localizar evidência verificável",reconcile_original_contract:"Conferir contrato original",isolate_artifact_and_review_provenance:"Revisar procedência",resolve_original_prerequisites:"Resolver pré-requisitos da etapa original"};for(const st of (r.stages||[]).filter(y=>y.state!=="verified"))item.append(E("small",safe(st.id,80)+": "+safe(labels[st.state]||st.state,90)+(st.recovery_action?" · "+safe(actions[st.recovery_action]||st.recovery_action,90):"")));auditList.append(item)}}catch(e){auditStatus.textContent="Auditoria indisponível: "+safe(e.message,150)+"; nenhuma conclusão nova confirmada."}finally{auditBtn.disabled=false}}
 async function masterRun(){if(masterBtn.disabled||busy)return;if(allCurrentComplete()){masterStatus.textContent="Todos os cálculos elegíveis da versão atual já foram concluídos. Nenhum recálculo iniciado. "+archived.length+" receita(s) arquivada(s) continuam fora da fila.";return}if(queueState.state==="running")return;await queueCommand(["paused","failed"].includes(queueState.state)?"queue-resume":"queue-start");}

 function buttons(){start.disabled=!ready||busy||queueState.state==="running"||!selected()||!selectedIds().length||(summaries.length?summaries.some(isActive):runs.some(isActive))||run?.state==="paused";pause.disabled=busy||!["running","queued"].includes(run?.state)||run?.pause_requested===true;resume.disabled=busy||archived.some(x=>x.recipe.id===run?.recipe_id)||queueState.state==="running"||!["paused","failed","blocked","interrupted","queued"].includes(run?.state)||(summaries.length?summaries.some(x=>x.id!==run?.id&&isActive(x)):runs.some(x=>x.id!==run?.id&&isActive(x)));refresh.disabled=busy||!run;drawQueue()}
 function drawComb(){comb.replaceChildren();const r=selected();if(!r){comb.append(p("Nenhuma hipótese selecionada."));buttons();return}comb.append(E("h4","Combinações"));for(const x of r.combinations||[]){const l=E("label",undefined,"rr-combo"),q=E("input");q.type="checkbox";q.value=x.id;q.onchange=buttons;l.append(q,E("b",safe(x.title,160)),E("small",safe(x.description),"sub"));comb.append(l)}comb.append(p("Selecione uma ou mais combinações. Nenhuma começa por padrão."));buttons()}
 function metric(k,v){const x=E("div",undefined,"rr-metric");x.append(E("small",k),E("strong",v));return x}
 function drawHistory(){history.replaceChildren();const rows=summaries.length?summaries:[...runs].sort((a,b)=>String(b.updated).localeCompare(String(a.updated)));if(!rows.length){history.append(p("Sem execuções neste projeto."));return}for(const r of rows){const name=r.recipe_name||r.recipe_snapshot?.name||recipes.find(x=>x.id===r.recipe_id)?.name||r.recipe_id;const b=btn(safe(name,110)+" · "+stateLabel(r.state),()=>{run=runs.find(x=>x.id===r.id)||r;progress();getStatus()},undefined,"rr-item"+(run?.id===r.id?" active":""));const full=runs.find(x=>x.id===r.id)||r;b.append(E("small","Versão "+safe(full.recipe_snapshot?.version??"não informada",20)+" · "+runStageLabel(r)));if(r.current_stage_title)b.append(E("small","Etapa: "+safe(r.current_stage_title,80)));history.append(b)}}
 function drawCatalog(){if(!ready)return;const rows=catalogRows(recipes,runs,summaries);catalogSummary(overviewSummary,rows,project,catalogRows(archived.map(x=>x.recipe),runs,summaries));const scroll=catalogList.scrollTop,focused=catalogList.contains(document.activeElement)?document.activeElement.dataset.recipeId:null;catalogList.replaceChildren();for(const row of rows)catalogList.append(catalogItem(row,()=>{choose.value=row.recipe.id;drawComb();run=row.run?(runs.find(x=>x.id===row.run.id)||row.run):null;progress();if(run)getStatus();right.scrollIntoView({block:"start",behavior:"auto"})},row.recipe.id===choose.value));catalogList.scrollTop=scroll;if(focused)[...catalogList.children].find(x=>x.dataset.recipeId===focused)?.focus({preventScroll:true});}
 function progress(){
  drawCatalog();metrics.replaceChildren();stages.replaceChildren();receipts.replaceChildren();
  selectedTitle.textContent=run?"Execução: "+safe(run.recipe_snapshot?.name||run.recipe_name||recipes.find(x=>x.id===run.recipe_id)?.name||run.recipe_id,120)+(run.recipe_snapshot?.version?" · versão "+run.recipe_snapshot.version:""):"Nenhuma execução selecionada";
  if(!run){metrics.append(metric("Estado","Não iniciado"),metric("Etapas","—"),metric("Recibos","0"));stages.append(p("O progresso será exibido somente após confirmação."));receipts.append(p("Sem checkpoint confirmado."));buttons();return}
  const m=summaries.find(x=>x.id===run.id)||run,total=Number.isInteger(m.total_stages)?m.total_stages:null,done=Number.isInteger(m.completed_stages)?m.completed_stages:null,rs=Array.isArray(run.receipts)?run.receipts:[];
  const skip=m.skipped_stages||0,eligible=m.eligible_stages??Math.max(0,total-skip);metrics.append(metric("Estado",stateLabel(m.state)),metric("Etapas calculadas",done===null||total===null?"—":done+" / "+eligible),metric("Puladas",skip+" / "+total),metric("Recibos",String(m.receipt_count??rs.length)));
  if(total>0&&done!==null&&done>=0&&done<=total){stages.append(p(runStageLabel(m),"rr-progress-label"));const v=E("progress");v.max=Math.max(1,eligible);v.value=done;v.hidden=eligible===0;v.setAttribute("aria-label","Progresso calculado excluindo etapas puladas");stages.append(v)}
  const title=m.current_stage_title||run.recipe_snapshot?.stages?.find(x=>x.id===m.current_stage)?.title||m.current_stage||"-";
  stages.append(p("Etapa atual: "+safe(title,120)));
  if(m.current_calculations){const w=m.current_calculations;stages.append(p("Cálculos da etapa: "+w.completed+" / "+w.total+" ("+percent(w.completed,w.total)+")","rr-progress-label"));const v=E("progress");v.max=w.total;v.value=w.completed;v.setAttribute("aria-label","Cálculos executados da etapa");stages.append(v)}
  if(m.declarative_calculations?.total){const w=m.declarative_calculations;stages.append(p("Cálculos declarativos "+(w.all_stages_declarative?"da varredura":"(subconjunto declarado)")+": "+w.completed+" / "+w.total+" ("+percent(w.completed,w.total)+")"))}
  if(m.state==="running"&&!m.current_calculations)stages.append(p("Progresso interno desta etapa não mensurável; a barra mede somente etapas concluídas."));
  if(run.recipe_sha256)stages.append(p("Snapshot da receita: "+safe(run.recipe_sha256,64),"mono rr-sha"));
  const recipe=run.recipe_snapshot||recipes.find(r=>r.id===run.recipe_id);if(recipe?.stages?.length){const ol=E("ol",undefined,"rr-run-order");for(const s of recipe.stages){const li=E("li"),receipt=[...rs].reverse().find(x=>x&&typeof x==="object"&&(x.stage===s.id||x.stage_id===s.id));const status=receipt?(receipt.status==="done"||receipt.status==="complete"?"Recibo confirmado":receipt.status==="blocked"?"Erro na tentativa":receipt.status==="skipped"?"Pulada após tentativas":safe(receipt.status||"Recibo recebido",40)):(m.current_stage===s.id?stateLabel(m.state):"Não confirmada");li.append(E("span",safe(s.title,160)),E("small",status,"rr-state"));ol.append(li)}stages.append(p("Ordem do snapshot do run, quando fornecido; demais informações são plano cadastrado."),ol)}
  if(!rs.length)receipts.append(p("Nenhum recibo confirmado."));
  for(const r of rs){const c=E("article",undefined,"rr-step");if(typeof r==="string")c.append(p(safe(r,200),"mono rr-sha"));else if(r&&typeof r==="object"){c.append(E("b",safe(r.title??r.stage??r.stage_id??r.operator??"Recibo",160)),p(stateLabel(r.status??r.state??"Metadado recebido")));const sha=r.receipt_sha256??r.sha256;if(typeof sha==="string")c.append(p("SHA do recibo: "+safe(sha,64),"mono rr-sha"));if(typeof r.file==="string")c.append(p("Artefato: "+safe(r.file,120),"mono rr-sha"));if(typeof r.file_sha256==="string")c.append(p("SHA do artefato: "+safe(r.file_sha256,64),"mono rr-sha"));for(const [k,t] of [["rows","Observações"],["maps","Mapas"],["six","Acertos históricos de seis"],["coverage","Cobertura registrada"],["mapped_success_rows","Registros mapeados"]])if(Number.isFinite(r[k]))c.append(p(t+": "+r[k]));if(r.research){const q=r.research,o=q.output||{},src=q.source;c.append(p("Pesquisa: "+safe(q.protocol_definition?.title,180)),p("Escopo: "+safe(q.scope,50)+" · reserva fechada"));if(src)c.append(p("Observações autorizadas: "+src.count+" ("+src.first+"–"+src.last+")"));if(Number.isFinite(o.statistic))c.append(p("Estatística: "+o.statistic.toPrecision(6)+" · controle: "+Number(o.null_median).toPrecision(6)+" · p familiar: "+o.p_family_bonferroni));if(o.result)c.append(p("Resultado sintético: "+safe(JSON.stringify(o.result),600)));if(o.conclusion)c.append(p(safe(o.conclusion,400)));c.append(p("SHA do cálculo: "+safe(r.result_sha256,64),"mono rr-sha"))}if(r.shortcut_stats){const a=r.shortcut_stats;c.append(p("Cálculos novos: "+a.calculated+" · atalhos em memória: "+a.reused_memory+" · atalhos persistentes: "+a.reused_disk));}if(r.adaptation){const a=r.adaptation;c.append(p("Formalização: "+a.strategies_examined+" estratégias · "+a.unique_variants+" variantes · "+(a.attempts||[]).length+" verificações · "+(a.model_used?"rede de ordenação":"fallback determinístico")+" · "+(a.outcome==="formalized"?"formato validado":"sem cálculo executável")));}for(const v of [r.scope,r.note,r.reason,r.original_error,r.message])if(typeof v==="string")c.append(p(safe(v,400)))}receipts.append(c)}
  notice.textContent=m.error?"Motor: "+safe(typeof m.error==="string"?m.error:m.error.message??"Erro de execução. Retome para tentar novamente."):stateLabel(m.state)+" · atualizado: "+safe(m.updated||"não informado",80);buttons();drawHistory();
 }
 function record(r){if(!r||typeof r.id!=="string"||typeof r.state!=="string")throw Error("Execução não confirmada pelo motor.");if(r.project&&String(r.project)!==String(project.id))throw Error("Resposta de outro projeto recusada.");run=r;runs=[...runs.filter(x=>x.id!==r.id),r];summaries=summaries.filter(x=>x.id!==r.id||x.updated===r.updated);progress()}
 function error(e){notice.textContent="Motor: "+safe(e.message)+" • nenhuma confirmação nova."}
 function applyCatalog(x){archived=Array.isArray(x.archived)?x.archived:[];archiveSummary.textContent=archived.length+" receitas arquivadas — histórico preservado";archiveList.replaceChildren();for(const item of archived){const r=item.recipe,old=btn(safe(r.name,160),()=>{const matches=runs.filter(x=>x.recipe_id===r.id).sort((a,b)=>String(b.updated).localeCompare(String(a.updated)));if(matches.length){run=matches[0];progress();getStatus();right.scrollIntoView({block:"start"})}},undefined,"rr-item");const prior=(Array.isArray(x.runs)?x.runs:[]).filter(y=>y.recipe_id===r.id).sort((a,b)=>String(b.updated).localeCompare(String(a.updated)))[0];old.append(E("small",prior?stateLabel(prior.state)+" · "+(prior.completed_stages??0)+"/"+(prior.total_stages??0)+" etapas originais":"Sem execução original confirmada"));if(item.reason)old.append(E("small",safe(item.reason,220)));old.append(E("small","Alternativas (não substituem a validação original): "+(item.alternatives||[]).join(" · ")));archiveList.append(old)}recipes=x.recipes.filter(r=>String(r.project??project.id)===String(project.id));runs=x.runs.filter(r=>!r.project||String(r.project)===String(project.id));lastCatalog=Date.now();ready=true;const previous=choose.value||routeChoice.get(project.id);routeChoice.delete(project.id);const checked=selectedIds();choose.replaceChildren(E("option","Selecione a hipótese"));choose.options[0].value="";for(const r of recipes){const o=E("option",safe(r.name,160));o.value=r.id;choose.append(o)}if(previous&&recipes.some(r=>r.id===previous))choose.value=previous;info.textContent=recipes.length+" hipótese(s) disponíveis.";drawComb();for(const q of comb.querySelectorAll("input"))q.checked=checked.includes(q.value);buttons()}
 async function load(){try{const x=await req("",project);if(!host.isConnected)return;if(!Array.isArray(x.recipes)||!Array.isArray(x.runs))throw Error("Lista inválida.");applyCatalog(x);if(runs.length)run=runs.find(r=>r.recipe_id===choose.value&&r.recipe_sha256===selected()?.sha256)||runs.find(isActive)||[...runs].sort((a,b)=>String(b.updated).localeCompare(String(a.updated)))[0];progress();drawHistory()}catch(e){if(host.isConnected){info.textContent="Motor indisponível: "+safe(e.message);overviewSummary.textContent="Contagem indisponível.";ready=false;buttons()}}}
 async function begin(){const r=selected(),ids=selectedIds();if(start.disabled||!r||!ids.length)return;busy=true;buttons();notice.textContent="Solicitação enviada…";try{const x=await req("/start",project,{recipe_id:r.id,combination_ids:ids});if(host.isConnected)record(x.run)}catch(e){if(host.isConnected)error(e)}finally{busy=false;buttons()}}
 async function command(kind){if(!run||busy)return;busy=true;buttons();try{const x=await req("/"+kind,project,{id:run.id});if(host.isConnected)record(x.run)}catch(e){if(host.isConnected)error(e)}finally{busy=false;buttons()}}
 async function getStatus(){if(!run||busy||!host.isConnected)return;busy=true;buttons();const id=run.id;try{const x=await req("/status",project,undefined,{id});if(host.isConnected&&run?.id===id)record(x)}catch(e){if(host.isConnected)error(e)}finally{busy=false;buttons()}}
 async function tick(){if(!host.isConnected)return;if(!polling&&!busy&&ready){polling=true;try{await queuePoll();const x=await req("/progresso",project);if(!host.isConnected)return;summaries=Array.isArray(x.runs)?x.runs:[];if(Date.now()-lastCatalog>30000||summaries.some(r=>!runs.some(q=>q.id===r.id))){const raw=await req("",project);if(!host.isConnected)return;applyCatalog(raw)}const live=summaries.find(isActive);
  if(live&&lastAutoActive!==live.id){lastAutoActive=live.id;run=runs.find(r=>r.id===live.id)||live;await getStatus()}
  else if(!run&&summaries.length){run=summaries[0];await getStatus()}
  else if(run){const m=summaries.find(r=>r.id===run.id);if(m&&(m.updated!==run.updated||!run.recipe_snapshot))await getStatus();else progress()}
  else progress();
 }catch(e){notice.textContent="Progresso indisponível; nenhum avanço confirmado.";overviewSummary.textContent="Contagem atual indisponível; nenhuma conclusão nova confirmada.";projectCounts.delete(String(project.id))}finally{polling=false}}setTimeout(tick,2000)}
 buttons();progress();drawHistory();load();tick();
}
window.MRC_RECEITAS={config:renderConfig,scan:renderScan};
})();
