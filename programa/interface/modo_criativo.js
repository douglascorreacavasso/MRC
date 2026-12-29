/* Modo Criativo do MRC · contrato v1 · candidato isolado. Sem eval, rede, armazenamento ou acesso a modelos/dados. */
(function(global){
"use strict";
const VERSION="mrc-visual-math.v1", PARAMS=["a","b","c","d","phase"], V2=["x","y"], limit=(n,l,h,name)=>{if(typeof n!=="number"||!Number.isFinite(n)||n<l||n>h)throw Error(name+" fora dos limites");return n;};
const assert=(x,m)=>{if(!x)throw Error(m);}, own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
const freeze=o=>{if(o&&typeof o==="object"&&!Object.isFrozen(o)){Object.freeze(o);Object.values(o).forEach(freeze)}return o;};
const clone=o=>JSON.parse(JSON.stringify(o));const fn=Object.freeze({sin:[1,Math.sin],cos:[1,Math.cos],tan:[1,Math.tan],sqrt:[1,Math.sqrt],abs:[1,Math.abs],exp:[1,Math.exp],log:[1,Math.log],min:[2,Math.min],max:[2,Math.max],atan2:[2,Math.atan2]});
const MODES=Object.freeze({parametric:{keys:["x","y"],vars:["t"]},explicit:{keys:["y"],vars:["x"]},implicit:{keys:["f"],vars:["x","y"]},surface:{keys:["z"],vars:["x","y"]}});
function parse(text,variables){
 assert(typeof text==="string"&&text.trim().length>0&&text.length<=256,"Expressão deve ter 1 a 256 caracteres.");
 assert(Array.isArray(variables)&&variables.every(v=>["x","y","t","r","h","delta","n",...PARAMS].includes(v)),"Variáveis não autorizadas");
 let ats=[],i=0;while(i<text.length){if(/\s/.test(text[i])){i++;continue;}const m=/^(?:((?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)|([A-Za-z][A-Za-z0-9]*)|([+*/^(),-]))/.exec(text.slice(i));assert(m,"Símbolo não permitido na posição "+(i+1));ats.push(m[1]?{k:"n",v:Number(m[1])}:m[2]?{k:"id",v:m[2]}:{k:m[3]});i+=m[0].length;assert(ats.length<=160,"Expressão muito complexa");}
 ats.push({k:"end"});let p=0,nodes=0,depth=0;
 const at=()=>ats[p],take=k=>{if(at().k===k){return ats[p++];}return null},need=k=>{const a=take(k);assert(a,"Esperado "+k);return a},node=(type,extra)=>{assert(++nodes<=128,"AST excede 128 nós");return {type,...extra}};
 function bounded(f){assert(++depth<=32,"Expressão profunda demais");try{return f()}finally{depth--}}
 function primary(){return bounded(()=>{let n=take("n");if(n)return node("number",{value:limit(n.v,-1e6,1e6,"Número")});let a=take("id");if(a){let name=a.v;if(own(fn,name)){need("(");const args=[add()];if(fn[name][0]===2){need(",");args.push(add())}need(")");return node("call",{name,args})}if(name==="pi"||name==="e")return node("constant",{name});assert(variables.includes(name),"Variável não autorizada: "+name);return node("variable",{name})}if(take("(")){const a=add();need(")");return a}throw Error("Expressão incompleta");})}
 function pow(){const a=primary();return take("^")?node("binary",{op:"^",left:a,right:unary()}):a}
 function unary(){return bounded(()=>{if(take("+"))return node("unary",{op:"+",arg:unary()});if(take("-"))return node("unary",{op:"-",arg:unary()});return pow()})}
 function mul(){let a=unary();while(at().k==="*"||at().k==="/"){let op=ats[p++].k;a=node("binary",{op,left:a,right:unary()})}return a}
 function add(){let a=mul();while(at().k==="+"||at().k==="-"){let op=ats[p++].k;a=node("binary",{op,left:a,right:mul()})}return a}
 const ast=add();need("end");return freeze(ast);
}
function evaluate(ast,env){
 let calls=0;const safe=v=>{if(!Number.isFinite(v)||Math.abs(v)>1e8)throw Error("Ponto indefinido");return v};
 function visit(a,depth){assert(++calls<=256&&depth<=40,"AST excessiva");switch(a.type){
 case "number":return safe(a.value);case "constant":assert(a.name==="pi"||a.name==="e","constante");return a.name==="pi"?Math.PI:Math.E;
 case "variable":assert(own(env,a.name),"variável ausente");return safe(env[a.name]);
 case "unary":assert(a.op==="-"||a.op==="+","operador");return safe((a.op==="-"?-1:1)*visit(a.arg,depth+1));
 case "binary":{const x=visit(a.left,depth+1),y=visit(a.right,depth+1);switch(a.op){case "+":return safe(x+y);case "-":return safe(x-y);case "*":return safe(x*y);case "/":return safe(x/y);case "^":if(Math.abs(y)>12)throw Error("Expoente fora dos limites");return safe(Math.pow(x,y));default:throw Error("operador")}}
 case "call":assert(own(fn,a.name)&&a.args.length===fn[a.name][0],"funcao");return safe(fn[a.name][1](...a.args.map(v=>visit(v,depth+1))));
 default:throw Error("AST inválida");}}
 return visit(ast,0);
}
function pid(id){assert(typeof id==="string"&&id.length<=160&&/^[A-Za-z0-9_.:-]+$/.test(id),"Projeto não identificado");return id;}
function exactKeys(o,k){return o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===k.length&&k.every(a=>own(o,a))}
function pair(a,name){assert(Array.isArray(a)&&a.length===2,name);const x=limit(a[0],-80,80,name),y=limit(a[1],-80,80,name);assert(y>x&&y-x>=.01,name+" inválido");return [x,y]}
function domain(mode,d){const keys=MODES[mode].vars;assert(exactKeys(d,keys),"Domínio incompatível");return Object.fromEntries(keys.map(k=>[k,pair(d[k],k)]))}
function parameters(p){assert(exactKeys(p,PARAMS),"Parâmetros incompatíveis");return Object.fromEntries(PARAMS.map(k=>[k,limit(p[k],-20,20,k)]))}
function sourceInfo(s,id){assert(s&&typeof s.label==="string"&&s.label.length>0&&s.label.length<=160,"Fonte não formalizada");
 if(s.kind==="synthetic")return {kind:"synthetic",label:s.label};
 assert(s.kind==="formalized-math"&&id!=="mega","Fonte formal somente em projeto matemático não Mega, mediante contrato explícito");
 assert(typeof s.sha256==="string"&&/^[a-f0-9]{64}$/.test(s.sha256),"SHA de origem declarado obrigatório");
 return {kind:s.kind,label:s.label,sha256:s.sha256};}
function makeContract(id,raw){pid(id);assert(raw&&raw.schema===VERSION&&raw.project_id===id&&own(MODES,raw.mode),"Contrato de outro projeto ou incompatível");
 const spec=MODES[raw.mode],s=sourceInfo(raw.source,id);
 assert(exactKeys(raw.formula_original,spec.keys),"Fórmulas não formalizadas para essa representação");
 const original=Object.fromEntries(spec.keys.map(k=>[k,raw.formula_original[k]]));
 const ast=Object.fromEntries(spec.keys.map(k=>[k,parse(original[k],[...spec.vars,...PARAMS])]));
 if(raw.ast!==undefined)assert(JSON.stringify(raw.ast)===JSON.stringify(ast),"AST declarada diverge da fórmula original");
 return freeze({schema:VERSION,project_id:id,source:s,mode:raw.mode,formula_original:original,ast,parameters:parameters(raw.parameters),domain:domain(raw.mode,raw.domain)});
}
const presets=freeze({
 circle:{name:"Círculo",mode:"parametric",f:{x:"a*cos(t+phase)",y:"a*sin(t+phase)"},d:{t:[0,2*Math.PI]},p:{a:2.4,b:2,c:0,d:0,phase:0}},
 parabola:{name:"Parábola",mode:"explicit",f:{y:"a*x^2+b*x+c"},d:{x:[-3,3]},p:{a:.55,b:0,c:-1,d:0,phase:0}},
 spiral:{name:"Espiral",mode:"parametric",f:{x:"a*t*cos(t+phase)",y:"a*t*sin(t+phase)"},d:{t:[0,4*Math.PI]},p:{a:.23,b:2,c:0,d:0,phase:0}},
 lissajous:{name:"Lissajous",mode:"parametric",f:{x:"sin(a*t+phase)",y:"sin(b*t)"},d:{t:[0,2*Math.PI]},p:{a:3,b:2,c:0,d:0,phase:1.5707963268}},
 contour:{name:"Contorno implícito",mode:"implicit",f:{f:"(x^2+y^2-1)^3-x^2*y^3"},d:{x:[-1.6,1.6],y:[-1.5,1.8]},p:{a:1,b:0,c:0,d:0,phase:0}},
 surface:{name:"Superfície de ondas",mode:"surface",f:{z:"a*sin(x+phase)*cos(y)"},d:{x:[-Math.PI,Math.PI],y:[-Math.PI,Math.PI]},p:{a:1.4,b:0,c:0,d:0,phase:0}}
});
function preset(id,key){assert(own(presets,key),"Exemplo inexistente");const p=presets[key];return makeContract(id,{schema:VERSION,project_id:id,source:{kind:"synthetic",label:"Exemplo matemático: "+p.name},mode:p.mode,formula_original:p.f,parameters:p.p,domain:p.d})}
function config(c,raw={}){const proj=raw.projection||"oblique";assert(["front","oblique","profile"].includes(proj),"Projeção inválida");
 return {parameters:parameters(raw.parameters||c.parameters),domain:domain(c.mode,raw.domain||c.domain),resolution:Math.round(limit(raw.resolution??240,40,600,"Resolução")),scale:limit(raw.scale??1,.5,2,"Escala"),projection:proj,yaw:limit(raw.yaw??35,-180,180,"Rotação"),pitch:limit(raw.pitch??34,-80,80,"Inclinação")}}
function sampler(c,raw){const z=config(c,raw),d=z.domain,p=z.parameters;const evalAt=(k,vars)=>{try{return evaluate(c.ast[k],{...p,...vars})}catch(_){return null}};
 const seq=(a,b,n)=>Array.from({length:n+1},(_,i)=>a+(b-a)*i/n), lines=[];let invalid=0;
 if(c.mode==="parametric"||c.mode==="explicit"){const v=c.mode==="parametric"?"t":"x",list=seq(...d[v],z.resolution);let path=[];
 for(const q of list){const x=c.mode==="parametric"?evalAt("x",{t:q}):q,y=evalAt("y",{[v]:q});if(x===null||y===null){if(path.length>1)lines.push(path);path=[];invalid++;continue} path.push([x,y,0])}if(path.length>1)lines.push(path);}
 else if(c.mode==="surface"){const n=Math.min(32,Math.max(8,Math.round(z.resolution/12))),xs=seq(...d.x,n),ys=seq(...d.y,n),grid=xs.map(x=>ys.map(y=>{const v=evalAt("z",{x,y});if(v===null){invalid++;return null}return [x,y,v]}));
 function collect(path){let a=[];for(const q of path){if(q===null){if(a.length>1)lines.push(a);a=[]}else a.push(q)}if(a.length>1)lines.push(a)}
 for(let i=0;i<=n;i++){collect(grid[i]);collect(grid.map(row=>row[i]))}}
 else{const n=Math.min(70,Math.max(14,Math.round(z.resolution/4))),xs=seq(...d.x,n),ys=seq(...d.y,n),g=xs.map(x=>ys.map(y=>evalAt("f",{x,y})));
 function cross(a,b){if(a[2]===null||b[2]===null)return null;if((a[2]<0)===(b[2]<0))return null;const u=a[2]/(a[2]-b[2]);return [a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1]),0]}
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){const corners=[[xs[i],ys[j],g[i][j]],[xs[i+1],ys[j],g[i+1][j]],[xs[i+1],ys[j+1],g[i+1][j+1]],[xs[i],ys[j+1],g[i][j+1]]];if(corners.some(a=>a[2]===null)){invalid++;continue}const cuts=corners.map((a,k)=>cross(a,corners[(k+1)%4])).filter(x=>x!==null);
 if(cuts.length===2)lines.push(cuts);else if(cuts.length===4){const mid=evalAt("f",{x:(xs[i]+xs[i+1])/2,y:(ys[j]+ys[j+1])/2}),same=mid!==null&&(mid<0)===(corners[0][2]<0);lines.push(same?[cuts[0],cuts[1]]:[cuts[0],cuts[3]],same?[cuts[2],cuts[3]]:[cuts[1],cuts[2]])}}}
 return {lines,invalid,settings:z};
}
const cameras=Object.freeze({front:{yaw:0,pitch:0},oblique:{yaw:35,pitch:34},profile:{yaw:90,pitch:15}});
function project(p,z,is3){if(!is3)return p.slice(0,2);const r=Math.PI/180,a=z.yaw*r,b=z.pitch*r,x=p[0]*Math.cos(a)-p[1]*Math.sin(a),y=p[0]*Math.sin(a)+p[1]*Math.cos(a);return [x,y*Math.sin(b)+p[2]*Math.cos(b)]}
/* Alternativas externas só configuram câmera. AST/expressão jamais entram no contrato de geometria. */
function cameraAlternatives(raw,id){pid(id);assert(raw&&raw.project_id===id&&raw.schema==="mrc-visual-camera.v1"&&typeof raw.source_sha256==="string"&&/^[a-f0-9]{64}$/.test(raw.source_sha256)&&Array.isArray(raw.alternatives)&&raw.alternatives.length<=8&&raw.alternatives.length>0,"Alternativas geométricas não verificadas");let names=new Set();return freeze(raw.alternatives.map(x=>{assert(exactKeys(x,["id","yaw","pitch","scale"])&&typeof x.id==="string"&&/^[a-zA-Z0-9_-]{1,60}$/.test(x.id)&&!names.has(x.id),"Alternativa inválida");names.add(x.id);return {id:x.id,yaw:limit(x.yaw,-180,180,"Rotação"),pitch:limit(x.pitch,-80,80,"Inclinação"),scale:limit(x.scale,.5,2,"Escala")}}))}
async function digest(raw){const v=await crypto.subtle.digest("SHA-256",raw);return [...new Uint8Array(v)].map(x=>x.toString(16).padStart(2,"0")).join("")}
async function validateAggregate(id,raw,sha){pid(id);assert(typeof sha==="string"&&/^[a-f0-9]{64}$/.test(sha),"Hash do recibo inválido");
 assert(raw&&raw.schema==="mrc-visual-aggregate.v1"&&raw.project_id===id&&raw.source&&typeof raw.source.label==="string"&&raw.source.label.length>0&&raw.source.label.length<=160&&/^[a-f0-9]{64}$/.test(raw.source.sha256||"")&&Array.isArray(raw.rows),"Recibo agregado de outro projeto ou não formalizado");
 const rows=raw.rows;
 assert(Array.isArray(rows)&&rows.length>0&&rows.length<=64,"Número de blocos inválido");let labs=new Set();rows.forEach(x=>{assert(exactKeys(x,["label","total","distinct","redundant"])&&typeof x.label==="string"&&x.label.length<=50&&!labs.has(x.label),"Bloco inválido");labs.add(x.label);for(const k of ["total","distinct","redundant"])assert(Number.isSafeInteger(x[k])&&x[k]>=0&&x[k]<=1e9,"Contagem inválida");assert(x.total===x.distinct+x.redundant,"Contagem inconsistente")})
 return freeze({schema:"mrc-visual-result.v1",project_id:id,source:{kind:"aggregate-receipt",sha256:sha},rows:clone(rows),representation:"radial-height-total; split-distinct-redundant; no new calculation"});
}
const states=new Map(), fresh=id=>{const c=preset(id,"circle");return {contract:c,settings:config(c),selected:"circle",sourceDigest:null,aggregate:null,external:[]}};
function state(id){pid(id);if(!states.has(id))states.set(id,fresh(id));return states.get(id)}
function readState(id){return clone(state(id))}
const E=(tag,t,cls)=>{const x=document.createElement(tag);if(t!==undefined)x.textContent=t;if(cls)x.className=cls;return x};
const S=(tag,attrs)=>{const x=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attrs||{}))x.setAttribute(k,String(v));return x};
function drawScene(svg,c,settings){svg.replaceChildren();const z=sampler(c,settings),is3=c.mode==="surface",lines=z.lines.map(p=>p.map(x=>project(x,z.settings,is3)));let all=lines.flat();if(!all.length)return {points:0,segments:0,invalid:z.invalid};let xs=all.map(x=>x[0]),ys=all.map(x=>x[1]),cx=(Math.max(...xs)+Math.min(...xs))/2,cy=(Math.max(...ys)+Math.min(...ys))/2,w=Math.max(.001,Math.max(...xs)-Math.min(...xs)),h=Math.max(.001,Math.max(...ys)-Math.min(...ys)),scale=Math.min(680/w,420/h)*z.settings.scale;
 let map=x=>[400+(x[0]-cx)*scale,260-(x[1]-cy)*scale];
 const g=S("g",{"class":"mrc-shape-group"});svg.append(g);for(let i=0;i<lines.length;i++){let p=lines[i],s=p.map((a,j)=>{const [x,y]=map(a);return (j?"L":"M")+x.toFixed(3)+" "+y.toFixed(3)}).join(" ");const hue=is3?168+100*i/Math.max(1,lines.length-1):c.mode==="implicit"?185:180;g.append(S("path",{d:s,fill:"none",stroke:`hsl(${hue} 88% 68%)`,"stroke-width":is3?1.5:c.mode==="implicit"?2.5:3.2,"stroke-linecap":"round","stroke-linejoin":"round",opacity:is3?.72:.95,"vector-effect":"non-scaling-stroke","class":"mrc-geometry"}))}
 return {points:all.length,segments:lines.length,invalid:z.invalid};
}
function drawAggregate(svg,a,zoom){svg.replaceChildren();const g=S("g",{class:"mrc-shape-group"});svg.append(g);const max=Math.max(1,...a.rows.map(r=>r.total)),width=Math.min(25,2*Math.PI*125/a.rows.length*.73);
 a.rows.forEach((r,i)=>{const a0=2*Math.PI*i/a.rows.length,dx=Math.sin(a0),dy=-Math.cos(a0),x=400+dx*100,y=260+dy*100,L= Math.min(190,140*r.total/max*zoom),D=r.total?L*r.distinct/r.total:0;for(const [start,end,color] of [[0,D,"#40d8d1"],[D,L,"#ffb973"]])if(end>start){const line=S("line",{x1:x+dx*start,y1:y+dy*start,x2:x+dx*end,y2:y+dy*end,stroke:color,"stroke-width":width,"stroke-linecap":"butt",class:"mrc-geometry","data-block":i+1});const t=S("title");t.textContent=r.label+" · "+r.total+" registros · "+r.distinct+" distintos · "+r.redundant+" redundantes";line.append(t);g.append(line)}});g.append(S("circle",{cx:400,cy:260,r:86,fill:"none",stroke:"#46677d",strokeWidth:1}));return {points:a.rows.length,segments:g.querySelectorAll("line").length,invalid:0}}
function mount(host,project){assert(host&&typeof host.append==="function"&&project,"Projeto não aberto");const id=pid(project.id),st=state(id);const outer=E("section",undefined,"mrc-creative");outer.dataset.project=id;
 const title=E("div",undefined,"mc-head");title.append(E("div","Modo Criativo do MRC","mc-heading"),E("p",String(project.name||project.nome||id)+" · laboratório geométrico independente · somente leitura","mc-muted"));outer.append(title);
 const notice=E("p","A fórmula e sua fonte permanecem intactas. Formas sintéticas são exemplos, não resultados do projeto. Fórmula real sem contrato formalizado: abstenção.","mc-notice");outer.append(notice);
 const shell=E("div",undefined,"mc-shell"), controls=E("aside",undefined,"mc-controls"), art=E("div",undefined,"mc-art"), top=E("div",undefined,"mc-arthead"), name=E("h3"), tag=E("span",undefined,"mc-tag");top.append(name,tag);
 const equation=E("div",undefined,"mc-equation");const svg=S("svg",{viewBox:"0 0 800 520",role:"img","aria-label":"Forma matemática gerada pelo contrato",class:"mc-svg"});const info=E("p",undefined,"mc-muted"), status=E("p",undefined,"mc-status");status.setAttribute("role","status");art.append(top,equation,svg,info,status);
 const select=E("select");select.id="mc-preset";select.setAttribute("aria-label","Formas matemáticas de exemplo");
 for(const [k,p] of Object.entries(presets)){const o=E("option",p.name);o.value=k;select.append(o)}
 for(const [kind,label] of Object.entries(global.MRC_CREATIVE_SCENES.names)){const o=E("option",label+" · animação");o.value="scene-"+kind;select.append(o)}
 const chosen=E("option","Contrato/importação");chosen.value="import";select.append(chosen);const loaded=E("option","Resultado agregado");loaded.value="aggregate";select.append(loaded);
 const form=E("div",undefined,"mc-form"), expr=E("div",undefined,"mc-expr"), visual=E("div",undefined,"mc-visual");
 const btn=(t,cb)=>{const b=E("button",t,"bt");b.type="button";b.addEventListener("click",cb);return b};
 function numberField(parent,label,value,min,max,step,cb){const wrapper=E("label",undefined,"mc-field"),t=E("span",label),q=E("input");q.type="number";q.value=String(value);q.min=String(min);q.max=String(max);q.step=String(step);q.setAttribute("aria-label",label);q.addEventListener("change",()=>{try{assert(q.value.trim()!=="","Campo vazio");cb(Number(q.value));status.textContent="";paint()}catch(e){status.textContent=e.message;paint(false)}});wrapper.append(t,q);parent.append(wrapper);return q}
 let sceneUI=null,raf=0,lastFrame=0;
 function sceneActive(){return st.scene&&st.selected==="scene-"+st.scene.contract.kind}
 function stop(){if(raf)cancelAnimationFrame(raf);raf=0;if(st.scene)st.scene.playing=false}
 function play(on){stop();if(!on||!sceneActive())return;const scene=st.scene;scene.playing=true;lastFrame=performance.now();
 function tick(now){if(!outer.isConnected||!scene.playing||st.scene!==scene||!sceneActive()){scene.playing=false;raf=0;return}if(now-lastFrame>=32){scene.phase=(scene.phase+(now-lastFrame)*scene.speed/12000)%1;lastFrame=now;paint();if(sceneUI)sceneUI.update()}raf=requestAnimationFrame(tick)}raf=requestAnimationFrame(tick)}
 function setScene(kind){stop();st.scene=global.MRC_CREATIVE_SCENES.start(id,kind);st.selected="scene-"+kind;build()}
 function genericEquation(c){equation.replaceChildren();for(const [k,v] of Object.entries(c.formula_original)){const row=E("div");row.append(E("span",k+" = ","mc-f-c"));for(const tok of v.split(/([A-Za-z][A-Za-z0-9]*)/)){const col={a:"c",b:"y",c:"g",d:"p",phase:"v",x:"c",y:"y",t:"v"}[tok];row.append(E("span",tok,col?"mc-f-"+col:""))}equation.append(row)}}
 function paint(rebuild=false){try{outer.classList.toggle("mc-in-scene",!!sceneActive());svg.classList.toggle("mc-cinematic",!!sceneActive());
 if(sceneActive()){const sc=st.scene,c=sc.contract;name.textContent=c.source.label;tag.textContent="Demonstração matemática · sem dados reais";global.MRC_CREATIVE_SCENES.equation(equation,sc);info.textContent=global.MRC_CREATIVE_SCENES.paint(svg,sc);pre.textContent=JSON.stringify({contract:c,representation:{phase:sc.phase,speed:sc.speed,params:sc.params,zoom:sc.zoom,yaw:sc.yaw,pitch:sc.pitch}},null,2);return}
 if(st.selected==="aggregate"&&st.aggregate){equation.textContent="R = total − distintos";name.textContent="Escultura radial de contagens";tag.textContent="Recibo agregado · não previsão";let r=drawAggregate(svg,st.aggregate,st.settings.scale);info.textContent=r.points+" blocos · azul: distintos; dourado: redundantes. Visualização proporcional do recibo.";pre.textContent=JSON.stringify({contract:st.aggregate,visual:{scale:st.settings.scale}},null,2);return}
 const c=st.contract;genericEquation(c);name.textContent=c.source.label;tag.textContent=c.source.kind==="synthetic"?"Fórmula sintética":"Fórmula formalizada · fonte declarada";let r=drawScene(svg,c,st.settings);info.textContent=r.points+" pontos renderizados · "+r.segments+" segmentos · "+r.invalid+" pontos/células indefinidos (não preenchidos).";if(!r.points)status.textContent="Sem forma definida no domínio. Nenhum dado substituído.";pre.textContent=JSON.stringify({contract:c,representation:st.settings,contract_file_sha256:st.sourceDigest,geometry_provider:st.external.length?"alternativas externas declaradas":"projeções matemáticas locais"},null,2);}catch(e){status.textContent=e.message}}
 function setPreset(k){st.contract=preset(id,k);st.settings=config(st.contract);st.sourceDigest=null;st.selected=k;build()}
 function changeConfig(key,val){const next=clone(st.settings);next[key]=val;st.settings=config(st.contract,next)}
 const editor=E("div",undefined,"mc-edit");const pre=E("pre");const det=E("details",undefined,"mc-contract");det.append(E("summary","Contrato visual versionado · AST, fonte, operadores e domínio"),pre);outer.append(shell,det);shell.append(controls,art);
 const file=E("input");file.type="file";file.accept=".json";file.setAttribute("aria-label","Importar contrato matemático ou recibo agregado");
 file.addEventListener("change",async()=>{try{const f=file.files[0];assert(f&&f.size<=262144,"Arquivo JSON até 256 KiB");const bytes=await f.arrayBuffer(),sha=await digest(bytes),raw=JSON.parse(new TextDecoder().decode(bytes));if(!outer.isConnected||st!==state(id))return;
 if(raw.schema===VERSION){const c=makeContract(id,raw);assert(c.source.kind!=="synthetic"||raw.project_id===id,"Projeto");st.contract=c;st.sourceDigest=sha;st.settings=config(c);st.selected="import";}
 else if(raw.schema==="mrc-visual-camera.v1"){st.external=cameraAlternatives(raw,id);status.textContent="Alternativas de câmera declaradas; nenhum AST modificado.";}
 else{st.aggregate=await validateAggregate(id,raw,sha);st.selected="aggregate";}
 build();status.textContent="Arquivo validado; fonte e contrato originais somente leitura.";}catch(e){status.textContent="Abstenção: "+e.message}finally{file.value=""}});
 function build(){stop();sceneUI=null;controls.replaceChildren();controls.append(E("h3","Forma e origem"),select,E("p","Importar contrato JSON explícito ou recibo agregado do projeto.","mc-muted"),file);select.value=st.selected;select.onchange=()=>{if(own(presets,select.value))setPreset(select.value);else if(select.value.startsWith("scene-"))setScene(select.value.slice(6));else if(select.value==="import"){status.textContent="Selecione um contrato formalizado.";select.value=st.selected;file.click()}else if(st.aggregate){st.selected="aggregate";build()}else{status.textContent="Nenhum recibo agregado deste projeto foi vinculado.";select.value=st.selected}};
 if(sceneActive()){sceneUI=global.MRC_CREATIVE_SCENES.controls(controls,st.scene,{paint,play});paint();return}
 form.replaceChildren();expr.replaceChildren();visual.replaceChildren();editor.replaceChildren();const c=st.contract;
 if(st.selected!=="aggregate"){expr.append(E("h3","Expressão original"));const fields={};for(const [k,v] of Object.entries(c.formula_original)){const l=E("label",undefined,"mc-expression");l.append(E("span",k+" ="));const input=E("input");input.value=v;input.maxLength=256;input.readOnly=c.source.kind!=="synthetic";input.setAttribute("aria-label","Expressão "+k);l.append(input);fields[k]=input;expr.append(l)}
 if(c.source.kind==="synthetic")expr.append(btn("Aplicar expressão em cópia sintética",()=>{try{const raw=clone(st.contract);delete raw.ast;raw.formula_original=Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.value]));raw.source={kind:"synthetic",label:"Experimento matemático independente"};st.contract=makeContract(id,raw);st.selected="import";st.sourceDigest=null;build();status.textContent="Nova cópia sintética; expressão original anterior não foi modificada."}catch(e){status.textContent="Abstenção: "+e.message}}));
 controls.append(expr);form.append(E("h3","Parâmetros e fase"));
 for(const k of PARAMS){numberField(form,k,st.settings.parameters[k],-20,20,.1,v=>{const ps=clone(st.settings.parameters);ps[k]=v;changeConfig("parameters",ps)})}
 form.append(E("h3","Domínio"));for(const k of Object.keys(st.settings.domain))for(const side of [0,1])numberField(form,k+(side?" máximo":" mínimo"),st.settings.domain[k][side],-80,80,.1,v=>{const d=clone(st.settings.domain);d[k][side]=v;changeConfig("domain",d)});
 numberField(form,"Resolução",st.settings.resolution,40,600,20,v=>changeConfig("resolution",v));controls.append(form)}
 visual.append(E("h3","Geometria da apresentação"));numberField(visual,"Escala",st.settings.scale,.5,2,.1,v=>changeConfig("scale",v));
 if(st.selected!=="aggregate"&&c.mode==="surface"){const sel=E("select");sel.setAttribute("aria-label","Projeção");for(const key of Object.keys(cameras)){const o=E("option",({front:"Frontal",oblique:"Oblíqua",profile:"Perfil"})[key]);o.value=key;sel.append(o)}sel.value=st.settings.projection;sel.onchange=()=>{st.settings=config(c,{...st.settings,projection:sel.value,...cameras[sel.value]});build()};visual.append(sel);numberField(visual,"Rotação",st.settings.yaw,-180,180,5,v=>changeConfig("yaw",v));numberField(visual,"Inclinação",st.settings.pitch,-80,80,5,v=>changeConfig("pitch",v));for(const v of st.external)visual.append(btn("Câmera "+v.id,()=>{st.settings=config(c,{...st.settings,...v});build()}))}
 controls.append(visual);paint()}
 host.append(outer);build();return outer;
}
global.MRC_MODO_CRIATIVO=Object.freeze({version:VERSION,parse,evaluate,makeContract,preset,config,sampler,project,cameraAlternatives,validateAggregate,readState,mount});
})(window);
