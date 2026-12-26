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
const paletteLive={projeto:"#52dad1",receita:"#86b8ff",versao:"#b6a9ec",etapa:"#608bba",combinacao:"#f0bc78",operador:"#59c5a4",execucao:"#bc8cff",recibo:"#4fdf8b",bloqueio:"#f78385"};
const namesLive={projeto:"Projeto",receita:"Receitas únicas",versao:"Versões",etapa:"Etapas planejadas",combinacao:"Combinações",operador:"Operadores",execucao:"Execuções",recibo:"Recibos verificados",bloqueio:"Bloqueios verificados"};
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
 actions.append(refresh,bMode,center,filter,pick);actions.style.cssText="display:flex;gap:8px;flex-wrap:wrap;align-items:center";
 cv.addEventListener("pointerdown",e=>{drag={x:e.clientX,y:e.clientY,a:angle,t:tilt,move:false};cv.setPointerCapture(e.pointerId);cv.style.cursor="grabbing"});
 cv.addEventListener("pointermove",e=>{if(!drag)return;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.move=true;if(mode3){angle=drag.a+dx*.007;tilt=Math.max(-1.5,Math.min(1.5,drag.t+dy*.007));draw()}});
 cv.addEventListener("pointerup",e=>{if(!drag)return;if(!drag.move){const box=cv.getBoundingClientRect();let best=null,dist=16;for(const x of screenNodes){const d=Math.hypot(x.x-e.clientX+box.left,x.y-e.clientY+box.top);if(d<dist){best=x;dist=d}}if(best){selected=best.n.id;redraw()}}drag=null;cv.style.cursor="grab"});
 cv.addEventListener("pointercancel",()=>{drag=null;cv.style.cursor="grab"});
 cv.addEventListener("wheel",e=>{e.preventDefault();zoom=Math.max(.4,Math.min(5,zoom*Math.exp(-e.deltaY*.001)));draw()},{passive:false});
 let ro=new ResizeObserver(()=>draw());ro.observe(cv);
 const neural=E("div");neural.id="graph-live-neural";neural.style.cssText="border:1px solid var(--borda);padding:10px;margin:12px 0;border-radius:8px";const scope=E("details"),scopeText=E("p");scope.append(E("summary","Como interpretar relações/pesos e limites"),scopeText);const legacy=E("details"),summary=E("summary","Grafo anterior de fontes, experiências e modelos locais");legacy.append(summary);legacy.ontoggle=()=>{if(legacy.open&&!active){active=true;const slot=E("section");legacy.append(slot);legacyGraph(slot,pid);}};
 events.id="graph-live-events";events.style.cssText="max-height:180px;overflow:auto";
 host.append(title,status,count,actions,scene,scope,detail,E("h4","Pulsos registrados — eventos de recebimento reais"),events,neural,legacy);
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