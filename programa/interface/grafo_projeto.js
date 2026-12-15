(function(){
"use strict";
const E=(tag,t)=>{const el=document.createElement(tag);if(t!==undefined)el.textContent=t;return el;};
const svg=(tag,attrs)=>{const el=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);return el;};
window.MRC_PROJECT_GRAPH=function(host,pid){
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
})();