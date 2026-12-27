(function(){
"use strict";
const E=(tag,t)=>{const el=document.createElement(tag);if(t!==undefined)el.textContent=t;return el;};
const svg=(tag,attrs)=>{const el=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);return el;};
function legacyGraph(host,pid){
 const title=E("h3","Grafo atualizado deste projeto"),status=E("p"),controls=E("div"),view=E("div"),details=E("pre");details.style.cssText="white-space:pre-wrap;max-height:400px;overflow:auto";view.style.cssText="overflow:auto;max-height:650px;border:1px solid var(--borda)";host.append(title,controls,status,view,details);
 const refresh=E("button","Atualizar / autovarrer"),all=E("button","Todos os nós"),isolated=E("button","Somente isolados");for(const b of [refresh,all,isolated]){b.className="bt";controls.append(b);}let g=null,only=false;
 function draw(){if(!g)return;view.replaceChildren();const d=g.diagnostico;status.textContent=d.nos+" nós · "+d.arestas+" relações · "+d.componentes.length+" componentes · "+d.isolados.length+" isolados. "+d.duplicadas+" duplicadas ocultadas. Relações documentadas, sem criar vínculos artificiais.";
 const pos=window.MRC_GRAPH.layout(g),ids=new Set(only?d.isolados:g.nos.map(n=>n.id));if(!ids.size){view.append(E("p","Nenhum nó isolado."));return;}
 const coords=[...ids].map(id=>pos.get(id)),x0=Math.min(...coords.map(p=>p.x))-35,y0=Math.min(...coords.map(p=>p.y))-35,w=Math.max(...coords.map(p=>p.x))-x0+65,h=Math.max(...coords.map(p=>p.y))-y0+65;
 const canvas=svg("svg",{width:Math.max(500,w),height:Math.max(220,h),viewBox:[x0,y0,w,h].join(" "),role:"img","aria-label":"Grafo de evidências do projeto"});
 for(const edge of g.arestas){if(!ids.has(edge.de)||!ids.has(edge.para))continue;const a=pos.get(edge.de),b=pos.get(edge.para);const line=svg("line",{x1:a.x,y1:a.y,x2:b.x,y2:b.y,stroke:"#8fa8bf","stroke-opacity":".45","stroke-width":1.4});const label=svg("title",{});label.textContent=edge.tipo;line.append(label);canvas.append(line);}
 const palette={projeto:"#5ce5da",experimento:"#7ba7d5",evidencia:"#e5c37b",metodo:"#a8e3bb",objetivo:"#d2a6e8"};
 for(const n of g.nos){if(!ids.has(n.id))continue;const p=pos.get(n.id);const group=svg("g",{tabindex:0,role:"button","aria-label":n.nome||n.id,style:"cursor:pointer"});const circ=svg("circle",{cx:p.x,cy:p.y,r:n.tipo==="projeto"?12:7,fill:palette[n.tipo]||"#aaa"});const label=svg("title",{});label.textContent=n.nome||n.id;const txt=svg("text",{x:p.x+11,y:p.y+4,fill:"currentColor","font-size":11});txt.textContent=(n.nome||n.id).slice(0,16);group.append(circ,label,txt);const show=()=>{details.textContent=JSON.stringify({no:n,relacoes:g.arestas.filter(e=>e.de===n.id||e.para===n.id)},null,2);};group.onclick=show;group.onkeydown=e=>{if(e.key==="Enter")show();};canvas.append(group);}
 view.append(canvas);}
 refresh.onclick=async()=>{refresh.disabled=true;try{const data=await window.MRC_API("knowledge?project="+encodeURIComponent(pid));g=window.MRC_GRAPH.audit(data);draw();}catch(e){status.textContent=e.message;}finally{refresh.disabled=false;}};
 all.onclick=()=>{only=false;draw();};isolated.onclick=()=>{only=true;draw();};refresh.onclick();
};
const paletteLive={projeto:"#52dad1",receita:"#86b8ff",versao:"#b6a9ec",etapa:"#608bba",combinacao:"#f0bc78",operador:"#59c5a4",execucao:"#bc8cff",recibo:"#4fdf8b",bloqueio:"#f78385",abstencao:"#e5c37b",auditoria_externa:"#c5a6f5",contraprova_externa:"#f0b481",auditoria_sintetica:"#b9a3e7",modelo_calibracao:"#f69fbe",recibo_sintetico_externo:"#9bc9ed",pulso_sintetico_externo:"#9fcb9c"};
const namesLive={projeto:"Projeto",receita:"Receitas únicas",versao:"Versões",etapa:"Etapas planejadas",combinacao:"Combinações",operador:"Operadores",execucao:"Execuções",recibo:"Recibos verificados",bloqueio:"Erros/estados legados verificados",abstencao:"Abstenções verificadas (não calculadas)",auditoria_externa:"Auditorias externas (não nativas)",contraprova_externa:"Contraprovas externas",auditoria_sintetica:"Calibração sintética externa",modelo_calibracao:"Modelo de calibração",recibo_sintetico_externo:"Recibos sintéticos externos",pulso_sintetico_externo:"Pulsos sintéticos externos"};
function button(text,fn){const b=E("button",text);b.className="bt";b.type="button";b.onclick=fn;return b;}
function hash(s){let h=2166136261;for(const ch of s){h=Math.imul(h^ch.charCodeAt(0),16777619)}return h>>>0;}
function positions3(g){
 const types=Object.keys(namesLive),p=new Map(),seed=new Map();
 for(const n of g.nos){
  const r=hash(n.id),idx=Math.max(0,types.indexOf(n.tipo)),a=idx*2*Math.PI/types.length,rad=n.tipo==="projeto"?0:125;
  const v=[rad*Math.cos(a)+((r&255)/255-.5)*110,rad*Math.sin(a)+(((r>>8)&255)/255-.5)*110,(((r>>>16)&65535)/65535-.5)*250];
  p.set(n.id,v.slice());seed.set(n.id,v);
 }
 // Explicit relation weights provide bounded attraction in genuine x/y/z coordinates.
 for(let k=0;k<25;k++){
  const delta=new Map(g.nos.map(n=>[n.id,[0,0,0]]));
  for(const e of g.arestas){const a=p.get(e.de),b=p.get(e.para);if(!a||!b)continue;const d=a.map((x,i)=>b[i]-x),len=Math.hypot(...d)||1,force=.009*(e.peso||1)*(len-38),da=delta.get(e.de),db=delta.get(e.para);for(let i=0;i<3;i++){const v=d[i]/len*force;da[i]+=v;db[i]-=v}}
  for(const [id,v] of p){const q=seed.get(id),d=delta.get(id);for(let i=0;i<3;i++)v[i]+=Math.max(-7,Math.min(7,d[i]))+.06*(q[i]-v[i]);}
 }
 return p;
}
/* Operational cognition bench. It renders only data received from the native project endpoint. */
const FACS={regras:["Regras","Restrições e admissibilidade","#48d5b2"],formulas:["Fórmulas","Instanciação e validação matemática","#a5c8ff"],receitas:["Receitas","Composição e execução documentada","#f5c67a"],metacognicao:["Metacognição","Avaliação e abstenção operacional","#c5a6f5"]};
const routeLabels={exact_reuses:"Reutilizações exatas",typed_instantiations:"Instanciações tipadas",validated_new:"Novas operações validadas",blocked:"Bloqueios / abstenções",reconciled_tasks:"Cálculos históricos verificados"};
function cell(tag,text,style){const a=E(tag,text);if(style)a.style.cssText=style;return a;}
function fmt(v){return v===null||v===undefined?"Não informado":typeof v==="number"&&Number.isFinite(v)?v.toLocaleString("pt-BR",{maximumFractionDigits:8}):typeof v==="boolean"?(v?"Sim":"Não"):typeof v==="object"?JSON.stringify(v):String(v);}
function fieldLabel(name,control){const label=E("label");label.style.cssText="display:grid;gap:3px;min-width:105px";label.append(cell("span",name,"font-size:11px;opacity:.8"),control);return label;}
function makeSelect(id,aria,options){const s=E("select");s.id=id;s.setAttribute("aria-label",aria);s.style.cssText="max-width:100%;min-width:110px";for(const [v,name] of options){const o=E("option",name);o.value=v;s.append(o)}return s;}
function panelTitle(name,sub){const p=E("div");p.append(E("h3",name));if(sub)p.append(E("p",sub));return p;}
function cardGrid(){const g=E("div");g.style.cssText="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;margin:8px 0";return g;}
function metricCard(name,value,description,color="#8398b8"){const c=E("article");c.style.cssText="border:1px solid var(--borda);border-top:3px solid "+color+";padding:12px;border-radius:9px;background:rgba(12,25,42,.18);min-width:0";c.append(cell("div",name,"font-size:12px"),cell("strong",fmt(value),"display:block;font-size:25px;line-height:1.4"),cell("small",description,"display:block;opacity:.8;overflow-wrap:anywhere"));return c;}
function detailsTable(obj){const table=E("div");table.style.cssText="display:grid;gap:6px;overflow-wrap:anywhere";if(!obj||typeof obj!=="object"){table.append(E("p","Nenhuma medição disponível."));return table;}const entries=Object.entries(obj);for(const [k,v] of entries){if(typeof v==="object"&&v!==null){const d=E("details");d.append(E("summary",String(k).replaceAll("_"," ")));const pre=E("pre",JSON.stringify(v,null,2));pre.style.cssText="max-height:300px;overflow:auto;white-space:pre-wrap";d.append(pre);table.append(d);}else{const row=E("div");row.style.cssText="display:flex;justify-content:space-between;gap:16px;border-bottom:1px solid var(--borda);padding:5px";row.append(cell("span",String(k).replaceAll("_"," "),"opacity:.8"),E("strong",fmt(v)));table.append(row)}}return table;}
function renderCognition(host,pid,onClose){
 let payload=null,signature="",fetching=false,selected="",section="overview",phase="",level="",pulsePage=0,angleX=.25,angleY=.4,angleZ=0,zoom=1,drag=null,hit=[],lastPulse="",pollTimer;
 const header=E("div"),h=E("h3","Bancada cognitiva · MRC"),status=E("p","Consultando o motor cognitivo…"),nav=E("div"),content=E("div"),foot=E("details"),footText=E("p");
 host.id="cognition-workspace";host.style.cssText="border:1px solid var(--borda);border-radius:12px;padding:14px;margin:12px 0;background:rgba(16,27,45,.25)";
 header.style.cssText="display:flex;gap:10px;align-items:center;flex-wrap:wrap;justify-content:space-between";
 const close=button("Voltar ao grafo",onClose),reload=button("Atualizar motor",poll);header.append(h,cell("div",undefined,"display:flex;gap:7px;flex-wrap:wrap"));header.lastChild.append(reload,close);
 status.id="cognition-status";status.setAttribute("role","status");
 nav.setAttribute("role","tablist");nav.style.cssText="display:flex;gap:7px;flex-wrap:wrap;margin:9px 0 15px";const navBtns={};
 for(const [key,label] of [["overview","Quatro fábricas"],["pulses","Pulsos cognitivos"],["memory","Memória semântica 3D"],["learning","Aprendizagem operacional"],["external","Auditorias externas"],["calibration","Calibração sintética"]]){const b=button(label,()=>{section=key;render()});b.id="cognition-tab-"+key;b.setAttribute("role","tab");b.setAttribute("aria-controls","cognition-panel");navBtns[key]=b;nav.append(b)}
 content.id="cognition-panel";content.setAttribute("role","tabpanel");foot.append(E("summary","Escopo e limites da integração cognitiva"),footText);host.append(header,status,nav,content,foot);
 function overview(){const g=cardGrid();content.append(panelTitle("Quatro fábricas cognitivas","Cada contagem é o registro nativo de decisões de sua fábrica, não uma previsão de sucesso futuro."),g);
  for(const [key,[name,sub,color]] of Object.entries(FACS)){
   const m=payload?.factories?.[key],c=metricCard(name,m?.checked,sub,color);c.dataset.factory=key;
   const counts=E("div");counts.style.cssText="display:flex;gap:12px;flex-wrap:wrap;margin:9px 0";counts.append(cell("span","Aprovadas: "+fmt(m?.passed),"color:#66e6a9"),cell("span","Bloqueadas: "+fmt(m?.blocked),"color:#f89d9c"));c.append(counts);
   if(Number.isFinite(m?.checked)&&m.checked>0&&Number.isFinite(m.passed)&&m.passed>=0&&m.passed<=m.checked){const p=E("progress");p.max=m.checked;p.value=m.passed;p.style.width="100%";p.title="Etapas de verificação aprovadas / verificadas";p.setAttribute("aria-label",name+" verificações aprovadas");c.append(p,cell("small",(m.passed/m.checked*100).toLocaleString("pt-BR",{maximumFractionDigits:1})+"% de verificações aprovadas","display:block"));}
   c.append(button("Ver pulsos da fábrica",()=>{phase=key;level="";pulsePage=0;section="pulses";render()}));g.append(c);
  }
  const routeGrid=cardGrid();content.append(E("h4","Rotas operacionais registradas"),routeGrid);for(const [key,label] of Object.entries(routeLabels)){const c=metricCard(label,payload?.routes?.[key],"Contagem do motor; não é acurácia.",key==="blocked"?"#f68e8f":"#75c4cb");c.dataset.route=key;routeGrid.append(c)}
  const misc=cardGrid();misc.append(metricCard("Pulsos disponíveis",Array.isArray(payload?.pulses)?payload.pulses.length:null,"Eventos individuais retornados pelo motor"),metricCard("Memórias disponíveis",Array.isArray(payload?.memory)?payload.memory.length:null,"Entradas retornadas pelo motor"));content.append(misc);
 }
 function pulses(){content.append(panelTitle("Pulsos cognitivos","Decisões efetivamente registradas: fábrica, nível e resultado operacional. Filtre o histórico sem alterar a execução."));
  const list=Array.isArray(payload?.pulses)?payload.pulses:[];const pr=E("div");pr.style.cssText="display:flex;gap:9px;flex-wrap:wrap;align-items:end;margin:8px 0";
  const phases=makeSelect("cognition-phase","Filtrar fábrica",[["","Todas as fábricas"],...Object.entries(FACS).map(([k,v])=>[k,v[0]]),...new Set(list.map(p=>String(p.phase??"")).filter(x=>x&&!FACS[x]))].map(x=>Array.isArray(x)?x:[x,x]));phases.value=phase;
  const lv=[...new Set(list.filter(p=>p.level!==null&&p.level!==undefined).map(p=>String(p.level)))].sort((a,b)=>Number(a)-Number(b));
  const levels=makeSelect("cognition-level","Filtrar nível",[["","Todos os níveis"],...lv.map(x=>[x,"Nível "+x])]);levels.value=level;
  const matches=list.filter(p=>(!phase||String(p.phase)===phase)&&(!level||String(p.level)===level));const sorted=[...matches].sort((a,b)=>String(b.at??"").localeCompare(String(a.at??"")));
  const size=25,maxPage=Math.max(0,Math.ceil(sorted.length/size)-1);pulsePage=Math.min(maxPage,pulsePage);
  const n=E("strong",sorted.length+" / "+list.length+" pulsos");n.id="cognition-pulse-count";
  function change(){phase=phases.value;level=levels.value;pulsePage=0;render();}
  phases.onchange=change;levels.onchange=change;
  const prev=button("Anterior",()=>{pulsePage--;render()}),next=button("Próxima",()=>{pulsePage++;render()});prev.disabled=pulsePage===0;next.disabled=pulsePage===maxPage;pr.append(fieldLabel("Fábrica",phases),fieldLabel("Nível",levels),prev,cell("span",(pulsePage+1)+" / "+(maxPage+1)),next,n);content.append(pr);
  const rows=E("div");rows.id="cognition-pulse-list";rows.style.cssText="display:grid;gap:7px;max-height:440px;overflow:auto";
  for(const p of sorted.slice(size*pulsePage,size*(pulsePage+1))){const row=E("details");row.dataset.pulse=String(p.id);row.style.cssText="border:1px solid var(--borda);border-left:4px solid "+(FACS[p.phase]?.[2]||"#8398b8")+";padding:8px;border-radius:6px";const summary=E("summary");summary.append(cell("strong",(FACS[p.phase]?.[0]||fmt(p.phase))+" · Nível "+fmt(p.level),"margin-right:9px"),E("span",fmt(p.decision)));row.append(summary,cell("p",fmt(p.at)+" • Receita "+fmt(p.recipe_id)+" • Etapa "+fmt(p.stage),"font-size:12px"));row.append(cell("pre",fmt(p.detail),"white-space:pre-wrap;overflow-wrap:anywhere;max-height:190px;overflow:auto"));rows.append(row);}
  if(!sorted.length)rows.append(E("p","Nenhum pulso corresponde ao filtro."));content.append(rows);
 }
 function memory(){
  const all=Array.isArray(payload?.memory)?payload.memory:[],valid=all.filter(n=>Array.isArray(n.xyz)&&n.xyz.length===3&&n.xyz.every(Number.isFinite)&&Number.isFinite(n.weight)&&n.weight>=0);
  content.append(panelTitle("Memória semântica 3D","Coordenadas X / Y / Z e pesos empíricos recebidos do motor. O tamanho representa peso, não probabilidade. Nenhuma posição é inventada pela tela."));
  const ctrl=E("div");ctrl.style.cssText="display:flex;gap:8px;align-items:end;flex-wrap:wrap;margin:8px 0";
  const op=makeSelect("cognition-memory-op","Filtrar operador",[["","Todos os operadores"],...[...new Set(valid.map(n=>String(n.operator)))].sort().map(x=>[x,x])]);
  const picks=makeSelect("cognition-memory-pick","Selecionar memória",[["","Selecionar memória"]]);picks.style.maxWidth="240px";
  const cv=E("canvas"),canvasBox=E("div"),detail=E("div"),note=E("p");
  cv.id="cognition-memory-canvas";cv.style.cssText="display:block;width:100%;height:340px;touch-action:none;cursor:grab";cv.setAttribute("aria-label","Memórias semânticas com coordenadas tridimensionais");canvasBox.style.cssText="background:#101b2b;border:1px solid var(--borda);border-radius:11px;overflow:hidden";canvasBox.append(cv);detail.id="cognition-memory-detail";detail.style.cssText="padding:10px;border:1px solid var(--borda);border-radius:9px;margin:8px 0";note.id="cognition-memory-count";
  const ctx=cv.getContext("2d"); const sliders={};
  for(const axis of ["X","Y","Z"]){const input=E("input");input.type="range";input.min="-180";input.max="180";input.step="1";input.id="cognition-rotation-"+axis.toLowerCase();input.setAttribute("aria-label","Rotação eixo "+axis);input.style.width="100px";sliders[axis]=input;ctrl.append(fieldLabel("Girar "+axis,input));}
  const reset=button("Recentrar",()=>{angleX=.25;angleY=.4;angleZ=0;zoom=1;syncSliders();draw()});
  ctrl.prepend(fieldLabel("Operador",op),fieldLabel("Memória",picks));ctrl.append(reset);content.append(ctrl,note,canvasBox,detail);
  const hues={binomial:"#75b9ff",hipergeometrica:"#6fdbb6",frequencia:"#f4bf7a",formula:"#c5a5fa"};
  function color(n){return hues[n.operator]||"#99c8eb";}
  function visible(){return valid.filter(n=>!op.value||String(n.operator)===op.value);}
  function syncSliders(){sliders.X.value=Math.round(angleX*180/Math.PI);sliders.Y.value=Math.round(angleY*180/Math.PI);sliders.Z.value=Math.round(angleZ*180/Math.PI);}
  for(const [axis,input] of Object.entries(sliders))input.oninput=()=>{const a=Number(input.value)*Math.PI/180;if(axis==="X")angleX=a;if(axis==="Y")angleY=a;if(axis==="Z")angleZ=a;draw();};
  function detailFor(){const n=valid.find(n=>String(n.id)===selected);detail.replaceChildren();if(!n){detail.append(E("p","Selecione uma memória no espaço 3D ou na lista para conferir sua assinatura, peso e evidências."));return;}
   detail.append(E("h4","Memória "+fmt(n.operator)),detailsTable({identificador:n.id,assinatura:n.signature,coordenadas_XYZ:n.xyz,caracteristicas_6:n.features,peso_empirico:n.weight,sucessos:n.successes,falhas:n.failures,escopo:n.scope}));
  }
  function repick(){const vis=visible();picks.replaceChildren(E("option","Selecionar memória"));picks.firstChild.value="";for(const n of vis){const x=E("option",fmt(n.operator)+" • "+fmt(n.signature).slice(0,70));x.value=String(n.id);picks.append(x)}if(!vis.some(x=>String(x.id)===selected))selected="";picks.value=selected;note.textContent=vis.length+" visíveis / "+all.length+" memórias retornadas"+(valid.length!==all.length?" • "+(all.length-valid.length)+" sem XYZ ou peso válido, não renderizadas":"");cv.dataset.nodeCount=String(vis.length);}
  let centered=[0,0,0],radius=1;if(valid.length){centered=Array.from({length:3},(_,i)=>(Math.min(...valid.map(n=>n.xyz[i]))+Math.max(...valid.map(n=>n.xyz[i])))/2);radius=Math.max(1e-9,...valid.map(n=>Math.hypot(...n.xyz.map((v,i)=>v-centered[i]))));}
  const maxWeight=Math.max(1e-9,...valid.map(n=>n.weight));
  function project(v,w,h){let [x,y,z]=v,ca=Math.cos(angleX),sa=Math.sin(angleX),cb=Math.cos(angleY),sb=Math.sin(angleY),cc=Math.cos(angleZ),sc=Math.sin(angleZ);
   [y,z]=[y*ca-z*sa,y*sa+z*ca];[x,z]=[x*cb+z*sb,-x*sb+z*cb];[x,y]=[x*cc-y*sc,x*sc+y*cc];const f=4/(4+z),scale=Math.min(w,h)*.37*zoom;return {x:w/2+x*scale*f,y:h/2-y*scale*f,z,f};}
  function draw(){if(!ctx||!cv.isConnected)return;const w=cv.clientWidth||700,h=cv.clientHeight||340,dpr=Math.min(2,devicePixelRatio||1);cv.width=Math.round(w*dpr);cv.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
   for(const [v,label,c] of [[[1,0,0],"X","#f89b99"],[[0,1,0],"Y","#80e1c1"],[[0,0,1],"Z","#8db9fa"]]){const a=project([0,0,0],w,h),b=project(v,w,h);ctx.setLineDash([4,5]);ctx.strokeStyle=c;ctx.globalAlpha=.6;ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();ctx.setLineDash([]);ctx.globalAlpha=1;ctx.fillStyle=c;ctx.font="13px sans-serif";ctx.fillText(label,b.x+5,b.y-4);}
   hit=visible().map(n=>({...project(n.xyz.map((v,i)=>(v-centered[i])/radius),w,h),n})).sort((x,y)=>y.z-x.z);
   for(const a of hit){const n=a.n,chosen=String(n.id)===selected,r=3+Math.sqrt(n.weight/maxWeight)*11;ctx.globalAlpha=selected&&!chosen?.42:1;ctx.fillStyle=color(n);ctx.beginPath();ctx.arc(a.x,a.y,r,0,2*Math.PI);ctx.fill();if(chosen){ctx.strokeStyle="#fff";ctx.lineWidth=2;ctx.stroke();ctx.fillStyle="#fff";ctx.font="12px sans-serif";ctx.fillText(fmt(n.operator)+" • peso "+fmt(n.weight),a.x+r+4,a.y-4);}ctx.globalAlpha=1;}
   ctx.fillStyle="#c4d2e3";ctx.font="12px sans-serif";ctx.fillText("Peso empírico: raio do ponto • arraste para girar • rolagem amplia",10,19);if(!hit.length){ctx.font="15px sans-serif";ctx.fillText("Nenhuma memória com coordenadas verificáveis neste filtro.",12,h/2);}
  }
  function select(id){selected=id;picks.value=id;detailFor();draw();}
  picks.onchange=()=>select(picks.value);op.onchange=()=>{repick();detailFor();draw()};
  cv.addEventListener("pointerdown",e=>{drag={x:e.clientX,y:e.clientY,a:angleX,b:angleY,moved:false};cv.setPointerCapture(e.pointerId);});
  cv.addEventListener("pointermove",e=>{if(!drag)return;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.moved=drag.moved||Math.abs(dx)+Math.abs(dy)>4;angleX=Math.max(-Math.PI,Math.min(Math.PI,drag.a+dy*.008));angleY=((drag.b+dx*.008+3*Math.PI)%(2*Math.PI))-Math.PI;syncSliders();draw();});
  cv.addEventListener("pointerup",e=>{if(!drag)return;if(!drag.moved){const r=cv.getBoundingClientRect();let d0=20,choice=null;for(const o of hit){const d=Math.hypot(o.x-e.clientX+r.left,o.y-e.clientY+r.top);if(d<d0){d0=d;choice=o}}if(choice)select(String(choice.n.id));}drag=null;});
  cv.addEventListener("pointercancel",()=>{drag=null;});cv.addEventListener("wheel",e=>{e.preventDefault();zoom=Math.max(.3,Math.min(4,zoom*Math.exp(-e.deltaY*.001)));draw()},{passive:false});
  syncSliders();repick();detailFor();requestAnimationFrame(draw);
 }
 function learning(){content.append(panelTitle("Aprendizagem operacional e abstenção","Métricas efetivamente disponibilizadas pelo motor. Reutilização e validação não equivalem a treinamento preditivo."));
  const data=payload?.neural;
  if(!data||typeof data!=="object"||!Object.keys(data).length){content.append(E("p","O motor não informou métricas neurais nesta leitura. Nenhum treino ou acurácia é presumido."));}
  else{const n=E("div");n.id="cognition-neural-metrics";n.append(detailsTable(data));content.append(n);}
  const g=cardGrid();for(const [k,v] of Object.entries(routeLabels))g.append(metricCard(v,payload?.routes?.[k],"Registro separado do treinamento neuronal."));content.append(E("h4","Memória de rotas"),g);
 }
 function externalAudits(){content.append(panelTitle("Contraprovas científicas externas","Fonte imutável, recibos e procedência. Não entram nas contagens nativas, não treinam rede e não promovem hipóteses."));
 const audits=payload?.external_audits?.audits||[],issues=payload?.external_audits?.issues||[];
 if(!audits.length){content.append(E("p","Nenhuma auditoria externa verificada neste projeto."));}
 for(const a of audits){const c=a.conclusions||{},g=cardGrid();g.append(metricCard("Recibos externos",c.receipts,"Separados da execução nativa"),metricCard("Controles auditados",c.controls,"Controles conferidos antes da exportação"),metricCard("Associações estruturais não replicadas",c.structural_not_replicated_uniform,"Contraprova uniforme"),metricCard("Promovidas",c.promoted?1:0,"Sem promoção ou atualização neural"));content.append(g,E("p",fmt(c.conclusion)),E("p",fmt(c.advice)),E("p","SHA da fonte: "+fmt(a.source_sha256)));
 const list=E("div");list.style.cssText="display:grid;gap:7px;max-height:450px;overflow:auto";for(const f of a.findings||[]){const d=E("details");d.append(E("summary",f.protocol+" · "+f.title+" · "+f.state),detailsTable(f));list.append(d)}content.append(list);}
 if(issues.length)content.append(E("p",issues.length+" fontes externas não verificadas. Nenhum resultado atribuído a elas."));}
 function scientificCalibration(){content.append(panelTitle("Calibração científica sintética","Experiências externas com efeitos conhecidos. Não são inferência de resultados reais, não modificam o modelo operacional e não representam previsão."));
 const audits=payload?.scientific_calibration?.audits||[],issues=payload?.scientific_calibration?.issues||[];if(!audits.length)content.append(E("p","Nenhuma calibração sintética externa verificada."));
 for(const a of audits){const q=a.r38,m=a.r39,grid=cardGrid();grid.append(metricCard("R38 simulações",q.simulations,"Potência e falso positivo"),metricCard("R39 simulações",m.simulations,"Rótulos de método sintético"),metricCard("Épocas treinadas",m.epochs,"Rede candidata separada"),metricCard("Pulsos externos",m.pulses.length,"Eventos efetivamente registrados"),metricCard("Promoção",m.gate.promoted?"aprovada":"rejeitada","Baseline mantido quando rejeitada"));content.append(grid,E("p","Pesos antes: "+m.weights_before_sha256),E("p","Pesos depois: "+m.weights_after_sha256),E("p","Treino: "+m.train_rows+" rótulos · holdout mesma família: "+m.holdout_same_family_rows+" · holdout famílias inéditas: "+m.holdout_unseen_family_rows),E("p","Loss: "+fmt(m.loss_before)+" → "+fmt(m.loss_after)),E("h4","Métricas comparativas e decisão"),detailsTable(m.metrics),detailsTable(m.gate),E("h4","Calibração R38 (sintética)"),detailsTable({false_positive_nominal:q.false_positive_nominal_range,false_positive_family:q.false_positive_family_range,coverage:q.coverage_range}));const list=E("div");list.style.cssText="max-height:260px;overflow:auto";for(const ev of m.pulses)list.append(E("p",ev.at+" · "+ev.phase+" · "+ev.decision));content.append(E("h4","Pulsos externos, não nativos"),list);}
 if(issues.length)content.append(E("p",issues.length+" fontes sintéticas externas não verificadas."));}
 function render(){for(const [k,b] of Object.entries(navBtns)){b.setAttribute("aria-selected",String(k===section));b.style.borderColor=k===section?"#86b8ff":"";b.style.background=k===section?"rgba(90,151,211,.25)":"";b.tabIndex=k===section?0:-1;}content.setAttribute("aria-labelledby","cognition-tab-"+section);content.replaceChildren();if(!payload){content.append(E("p","Aguardando dados confirmados. Nenhuma atividade simulada."));return;}if(section==="overview")overview();if(section==="pulses")pulses();if(section==="memory")memory();if(section==="learning")learning();if(section==="external")externalAudits();if(section==="calibration")scientificCalibration();}
 nav.addEventListener("keydown",e=>{const keys=Object.keys(navBtns),i=keys.indexOf(section);if(e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();section=keys[(i+(e.key==="ArrowLeft"?-1:1)+keys.length)%keys.length];render();navBtns[section].focus();}});
 async function poll(){if(fetching||!host.isConnected||host.hidden)return;fetching=true;reload.disabled=true;try{
  const d=await window.MRC_API("cognicao?project="+encodeURIComponent(pid));if(!host.isConnected||host.hidden)return;
  if(d?.contract!=="MRC-four-factories-r1"||!d.factories||!Array.isArray(d.pulses)||!Array.isArray(d.memory))throw Error("Contrato cognitivo não reconhecido.");
  const next=JSON.stringify(d);const newest=d.pulses.reduce((a,b)=>String(b.at??"")>a?String(b.at):a,"");status.textContent="Motor consultado • "+d.pulses.length+" pulsos e "+d.memory.length+" memórias retornadas"+(newest?" • último registro "+newest:"")+(lastPulse&&newest!==lastPulse?" • novo registro":"");lastPulse=newest;
  footText.textContent=fmt(d.scope)+" • "+fmt(d.limits)+" • Inconsistências: "+(Array.isArray(d.issues)?d.issues.length:fmt(d.issues));payload=d;
  if(next!==signature){signature=next;render();}
 }catch(e){payload=null;signature="";status.textContent="Motor cognitivo indisponível: "+String(e.message).slice(0,160)+". Nenhuma medição confirmada nesta leitura.";render();}finally{fetching=false;reload.disabled=false;}}
 async function loop(){if(!host.isConnected)return;await poll();pollTimer=setTimeout(loop,5000);}
 render();loop();return {refresh:poll};
}
window.MRC_PROJECT_GRAPH=function(host,pid){
 const title=E("h3","Grafo vivo de receitas • espaço 3D"),status=E("p","Consultando o motor de receitas…"),actions=E("div"),count=E("div"),legend=E("div"),scene=E("div"),cv=E("canvas"),detail=E("pre"),events=E("div");
 title.id="graph-live-title";status.id="graph-live-status";status.setAttribute("role","status");count.id="graph-live-counts";count.style.cssText="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0";legend.style.cssText="display:flex;gap:6px;flex-wrap:wrap;margin:8px 0";
 scene.style.cssText="position:relative;border:1px solid var(--borda);border-radius:12px;overflow:hidden;background:#101a28";cv.id="graph-live-canvas";cv.style.cssText="width:100%;height:350px;display:block;touch-action:none;cursor:grab";cv.setAttribute("aria-label","Grafo tridimensional de receitas. Use a seleção de nó para consultar detalhes.");scene.append(cv);
 detail.style.cssText="white-space:pre-wrap;overflow:auto;max-height:230px;font-size:12px";detail.id="graph-live-detail";
 const pick=E("select");pick.id="graph-live-node";pick.setAttribute("aria-label","Selecionar nó do grafo");pick.style.maxWidth="310px";pick.style.minWidth="190px";
 const filter=E("input");filter.type="search";filter.placeholder="Filtrar nome ou identificador";filter.setAttribute("aria-label","Filtrar grafo");filter.style.minWidth="180px";
 let graph=null,positions=null,signature="",active=false,selected="",mode3=true,angle=.4,tilt=.3,zoom=1,drag=null,screenNodes=[],disabled=new Set(),timer=null,fetching=false,lastCount=null;
 const ctx=cv.getContext("2d");
 function filtered(){const q=filter.value.trim().toLowerCase();return graph?.nos.filter(n=>!disabled.has(n.tipo)&&(!q||(n.nome+" "+n.id).toLowerCase().includes(q)))||[]}
 function updatePick(){const vis=filtered();pick.replaceChildren(E("option","Selecionar nó ("+vis.length+")"));pick.firstChild.value="";for(const n of vis){const o=E("option",n.nome+" • "+(namesLive[n.tipo]||n.tipo));o.value=n.id;pick.append(o)}pick.value=selected;}
 function showDetail(){const n=graph?.nos.find(x=>x.id===selected);detail.textContent=n?JSON.stringify({no:n,relacoes:graph.arestas.filter(e=>e.de===n.id||e.para===n.id)},null,2):"Selecione um nó; receitas cadastradas e etapas são planos, não descobertas.";}
 function draw(){
  if(!graph||!positions||!ctx||!host.isConnected)return;
  const w=cv.clientWidth||800,h=cv.clientHeight||420,dpr=Math.min(2,window.devicePixelRatio||1);if(cv.width!==Math.round(w*dpr)||cv.height!==Math.round(h*dpr)){cv.width=Math.round(w*dpr);cv.height=Math.round(h*dpr)}
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);const ca=Math.cos(angle),sa=Math.sin(angle),cb=Math.cos(tilt),sb=Math.sin(tilt),scale=Math.min(w,h)/330*zoom,vis=filtered(),ids=new Set(vis.map(n=>n.id)),proj=new Map();
  for(const n of vis){const [x,y,z]=positions.get(n.id),rx=mode3?x*ca-z*sa:x,rz=mode3?x*sa+z*ca:0,ry=mode3?y*cb-rz*sb:y,dep=mode3?y*sb+rz*cb:0,f=550/(550+dep);proj.set(n.id,{x:w/2+rx*scale*f,y:h/2+ry*scale*f,z:dep,r:(n.tipo==="receita"?5:3)*Math.max(.65,f)});}
  const related=new Set();for(const e of graph.arestas){if(e.de===selected)related.add(e.para);if(e.para===selected)related.add(e.de);}
  for(const e of graph.arestas){if(!ids.has(e.de)||!ids.has(e.para))continue;const a=proj.get(e.de),b=proj.get(e.para),highlight=e.de===selected||e.para===selected;ctx.strokeStyle=highlight?"#c9e7ff":selected?"rgba(140,179,217,.045)":"rgba(140,179,217,.24)";ctx.lineWidth=highlight?2:.45+.18*(e.peso||1);ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();}
  screenNodes=vis.map(n=>({...proj.get(n.id),n})).sort((a,b)=>b.z-a.z);
  for(const o of screenNodes){const chosen=o.n.id===selected;ctx.globalAlpha=selected&&!chosen&&!related.has(o.n.id)?.23:1;ctx.fillStyle=paletteLive[o.n.tipo]||"#aaa";ctx.beginPath();ctx.arc(o.x,o.y,chosen?o.r+4:o.r,0,2*Math.PI);ctx.fill();if(chosen||vis.length<35){ctx.fillStyle="#eef6ff";ctx.font="11px sans-serif";ctx.fillText(o.n.nome.slice(0,46),o.x+9,o.y-5);}ctx.globalAlpha=1;}
  ctx.font="11px sans-serif";ctx.fillStyle="#bbcad9";ctx.fillText("X / Y / Z · "+(mode3?"arraste para rotacionar":"projeção frontal")+" · rolagem amplia · "+vis.length+" nós visíveis",12,20);
 }
 function redraw(){updatePick();showDetail();draw();}
 filter.oninput=redraw;pick.onchange=()=>{selected=pick.value;showDetail();draw()};
 const bMode=button("Alternar 2D / 3D",()=>{mode3=!mode3;draw()}),center=button("Recentrar",()=>{angle=.4;tilt=.3;zoom=1;draw()}),refresh=button("Atualizar recibos",poll);
 const cogHost=E("section");cogHost.hidden=true;let cogBench=null;
 const cogButton=button("Bancada cognitiva",()=>{cogHost.hidden=false;if(!cogBench)cogBench=renderCognition(cogHost,pid,()=>{cogHost.hidden=true;title.scrollIntoView({block:"start"});cogButton.focus();});else cogBench.refresh();cogHost.scrollIntoView({block:"start"});});cogButton.id="graph-live-cognition";cogButton.style.cssText="border:1px solid #86b8ff;color:#c9e5ff;background:rgba(55,126,190,.2)";
 actions.append(cogButton,refresh,bMode,center,filter,pick);actions.style.cssText="display:flex;gap:8px;flex-wrap:wrap;align-items:center";
 cv.addEventListener("pointerdown",e=>{drag={x:e.clientX,y:e.clientY,a:angle,t:tilt,move:false};cv.setPointerCapture(e.pointerId);cv.style.cursor="grabbing"});
 cv.addEventListener("pointermove",e=>{if(!drag)return;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.move=true;if(mode3){angle=drag.a+dx*.007;tilt=Math.max(-1.5,Math.min(1.5,drag.t+dy*.007));draw()}});
 cv.addEventListener("pointerup",e=>{if(!drag)return;if(!drag.move){const box=cv.getBoundingClientRect();let best=null,dist=16;for(const x of screenNodes){const d=Math.hypot(x.x-e.clientX+box.left,x.y-e.clientY+box.top);if(d<dist){best=x;dist=d}}if(best){selected=best.n.id;redraw()}}drag=null;cv.style.cursor="grab"});
 cv.addEventListener("pointercancel",()=>{drag=null;cv.style.cursor="grab"});
 cv.addEventListener("wheel",e=>{e.preventDefault();zoom=Math.max(.4,Math.min(5,zoom*Math.exp(-e.deltaY*.001)));draw()},{passive:false});
 let ro=new ResizeObserver(()=>draw());ro.observe(cv);
 const neural=E("div");neural.id="graph-live-neural";neural.style.cssText="border:1px solid var(--borda);padding:10px;margin:12px 0;border-radius:8px";const scope=E("details"),scopeText=E("p");scope.append(E("summary","Como interpretar relações/pesos e limites"),scopeText);const legacy=E("details"),summary=E("summary","Grafo anterior de fontes, experiências e modelos locais");legacy.append(summary);legacy.ontoggle=()=>{if(legacy.open&&!active){active=true;const slot=E("section");legacy.append(slot);legacyGraph(slot,pid);}};
 events.id="graph-live-events";events.style.cssText="max-height:180px;overflow:auto";
 host.append(title,status,count,actions,cogHost,scene,scope,detail,E("h4","Pulsos registrados — eventos de recebimento reais"),events,neural,legacy);
 async function poll(){
  if(fetching||!host.isConnected)return;fetching=true;refresh.disabled=true;
  try{
   const g=await window.MRC_API("knowledge-recipes?project="+encodeURIComponent(pid));
   if(!host.isConnected)return;
   const next=JSON.stringify([g.nos,g.arestas,g.issues]);
   const curr=g.nos.length,inc=lastCount===null?"":curr===lastCount?" · sem alteração desde a última leitura":" · variação "+(curr-lastCount>0?"+":"")+(curr-lastCount)+" nós";
   status.textContent=curr+" nós · "+g.arestas.length+" relações"+inc+" · "+g.issues.length+" inconsistências. Clique numa categoria para filtrar.";scopeText.textContent=g.modelo+" "+g.pesos+" "+g.limites;
   lastCount=curr;graph=g;
   try{
    const l=await window.MRC_API("learning?project="+encodeURIComponent(pid));neural.replaceChildren(E("h4","Motor neural local — medições separadas do grafo"),E("p","Rede incremental existente 6→4→1 por objetivo. A varredura de receitas não alimenta essa rede automaticamente. Nenhum peso neural é atualizado por esta visualização."));
    const models=Array.isArray(l.modelos)?l.modelos:[];if(!models.length)neural.append(E("p","Sem modelo local com treino registrado."));
    for(const m of models){neural.append(E("p",m.objetivo+" · treino "+m.treino+" · avaliação de receitas "+m.avaliacao_receitas+" · MSE modelo "+(m.mse_modelo??"sem medida")+" · MSE referência "+(m.mse_referencia??"sem medida")+" · promoção "+(m.promovido?"sim":"não")));}
   }catch(e){neural.replaceChildren(E("h4","Motor neural local"),E("p","Medições não disponíveis nesta leitura."));}
   if(signature!==next){
    signature=next;positions=positions3(g);count.replaceChildren();legend.replaceChildren();
    for(const [type,label] of Object.entries(namesLive)){const card=button(label+": "+(g.categorias[type]||0),()=>{disabled.has(type)?disabled.delete(type):disabled.add(type);card.style.opacity=disabled.has(type)?.45:1;card.setAttribute("aria-pressed",String(!disabled.has(type)));redraw()});card.style.cssText="border:1px solid "+paletteLive[type]+";padding:5px 9px;border-radius:9px;color:"+paletteLive[type]+";opacity:"+(disabled.has(type)?.45:1);card.setAttribute("aria-pressed",String(!disabled.has(type)));card.dataset.category=type;count.append(card)}
    events.replaceChildren();for(const ev of g.eventos.slice(0,50))events.append(E("p",(ev.at||"Sem data")+" · "+ev.estado+" · "+ev.receita+" / "+ev.etapa));if(!g.eventos.length)events.append(E("p","Nenhum recibo de etapa verificado."));
    if(g.issues.length){const ul=E("details");ul.append(E("summary","Recibos ou entradas não demonstrados"));ul.append(E("pre",JSON.stringify(g.issues,null,2)));events.append(ul)}
    redraw();
   }
  }catch(e){status.textContent="Motor indisponível; grafo não atualizado: "+String(e.message).slice(0,150)}
  finally{fetching=false;refresh.disabled=false;}
 }
 async function loop(){if(!host.isConnected){ro.disconnect();return;}await poll();timer=setTimeout(loop,5000);}
 loop();
};
})();