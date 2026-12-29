/* Modo Criativo do MRC R2 · cenas geométricas sintéticas animadas. Não usa dados do projeto. */
(function(g){"use strict";
const P=[["#48d9df","c"],["#ffd578","y"],["#ac9dff","v"],["#7cedb4","g"],["#ff8cbb","p"],["#6ca4ff","b"],["#e4e0a1","q"],["#f2a362","o"]];
const names={cylinder:"Cilindro · volume por fatias",euler:"Euler · círculo e projeções",fourier:"Fourier · soma de harmônicos"};
const NS="http://www.w3.org/2000/svg",S=(t,a={},txt)=>{const e=document.createElementNS(NS,t);for(const[k,v] of Object.entries(a))e.setAttribute(k,String(v));if(txt!==undefined)e.textContent=txt;return e};
const assert=(x,m)=>{if(!x)throw Error(m)},num=(x,l,h)=>{assert(typeof x==="number"&&Number.isFinite(x)&&x>=l&&x<=h,"Parâmetro fora do domínio");return x};
const freeze=x=>{if(x&&typeof x==="object"&&!Object.isFrozen(x)){Object.freeze(x);Object.values(x).forEach(freeze)}return x};
const E=(t,text,cls)=>{const e=document.createElement(t);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
const copy=x=>JSON.parse(JSON.stringify(x));
const nfmt=(v,d=2)=>Number(v).toLocaleString("pt-BR",{maximumFractionDigits:d,minimumFractionDigits:d});
const SEQ=(n,a=0,b=2*Math.PI)=>Array.from({length:n+1},(_,i)=>a+(b-a)*i/n);
function contract(project,kind){assert(typeof project==="string"&&/^[\w.:-]{1,160}$/.test(project)&&Object.prototype.hasOwnProperty.call(names,kind),"Cena inválida");
 const spec=kind==="cylinder"?{formula_original:{total:"pi*r^2*h",slice:"pi*r^2*delta"},variables:["r","h","delta"],mapping:"Fatia cilindrica de espessura delta=h/n; separação visual das fatias não altera dimensões, volume ou fórmula."}:kind==="euler"?{formula_original:{real:"cos(t)",imaginary:"sin(t)"},variables:["t"],mapping:"e^(it)=cos(t)+i*sin(t): ponto unitário e projeções coordenadas da mesma fase."}:{formula_original:{term:"sin(n*t)/n"},variables:["n","t"],mapping:"S_m(t)=soma de n=1 a m do termo; só termos inteiros e soma parcial matemática, sem áudio."};
 const ast=Object.fromEntries(Object.entries(spec.formula_original).map(([k,v])=>[k,g.MRC_MODO_CRIATIVO.parse(v,spec.variables)]));
 return freeze({schema:"mrc-math-scene.v2",project_id:project,source:{kind:"synthetic",label:names[kind]},kind,...spec,ast});
}
function start(project,kind){return {contract:contract(project,kind),phase:kind==="fourier"?0.48:.5,speed:1,playing:false,zoom:1,yaw:kind==="fourier"?-24:-25,pitch:kind==="fourier"?26:25,params:kind==="cylinder"?{r:1.5,h:3,n:10}:kind==="fourier"?{n:6}:{} }}
function validate(s){num(s.phase,0,1);num(s.speed,.25,2);num(s.zoom,.6,1.4);num(s.yaw,-100,100);num(s.pitch,10,70);if(s.contract.kind==="cylinder"){num(s.params.r,.5,3);num(s.params.h,1,5);assert(Number.isInteger(s.params.n),"Fatia inteira");num(s.params.n,4,18)}if(s.contract.kind==="fourier"){assert(Number.isInteger(s.params.n),"Termos inteiros");num(s.params.n,2,8)}}
function metrics(s){validate(s);const c=s.contract,A=g.MRC_MODO_CRIATIVO.evaluate;if(c.kind==="cylinder"){const {r,h,n}=s.params,delta=h/n,V=A(c.ast.total,{r,h,delta}),slice=A(c.ast.slice,{r,h,delta});return {r,h,n,delta,volume:V,sliceVolume:slice,totalSlices:n*slice,volumeInvariant:Math.abs(n*slice-V)<1e-10,visualGap:.17*Math.sin(Math.PI*s.phase)}}
 if(c.kind==="euler"){const t=2*Math.PI*s.phase,x=A(c.ast.real,{t}),y=A(c.ast.imaginary,{t});return {t,x,y,norm:x*x+y*y,unitInvariant:Math.abs(x*x+y*y-1)<1e-12}}
 const n=s.params.n,m=Math.min(n,Math.floor(s.phase*n)+1),term=(k,t)=>A(c.ast.term,{n:k,t});return {n,m,term,sample:t=>Array.from({length:m},(_,i)=>term(i+1,t)).reduce((a,b)=>a+b,0)}}
const project=(p,s,scale,cx,cy)=>{let a=s.yaw*Math.PI/180,b=s.pitch*Math.PI/180,x=p[0]*Math.cos(a)-p[1]*Math.sin(a),y=p[0]*Math.sin(a)+p[1]*Math.cos(a);return [cx+scale*x,cy-scale*(y*Math.sin(b)+p[2]*Math.cos(b))]};
const path=(p,close=false)=>p.map((q,i)=>(i?"L":"M")+q[0].toFixed(3)+" "+q[1].toFixed(3)).join(" ")+(close?"Z":"");
const stroke=(svg,p,color,w=1.6,opts={})=>svg.append(S("path",{d:path(p),fill:"none",stroke:color,"stroke-width":w,"stroke-linecap":"round","stroke-linejoin":"round",...opts}));
function label(svg,x,y,t,color="#c1c9d4",size=15,anchor="start"){svg.append(S("text",{x,y,fill:color,"font-size":size,"font-family":"Cambria Math, STIX Two Math, Georgia, serif","text-anchor":anchor},t))}
function cylinder(svg,s){let m=metrics(s),{r,h,n,delta,visualGap}=m;const angle=s.pitch*Math.PI/180,scale=Math.min(230/r,410/(h*Math.cos(angle)+2*r*Math.sin(angle)+(n-1)*visualGap*Math.cos(angle)))*s.zoom,cx=400,cy=245;
 const Q=(x,y,z)=>project([x,y,z],s,scale,cx,cy),ring=z=>SEQ(72).map(t=>Q(r*Math.cos(t),r*Math.sin(t),z));const basez=-h/2,topz=h/2;
 // Ghost envelope at physical height h. Draw exploded congruent slices without changing volume.
 stroke(svg,ring(basez),"#6e9bb064",1.1,{"stroke-dasharray":"5 5"});stroke(svg,ring(topz),"#6e9bb064",1.1,{"stroke-dasharray":"5 5"});
 for(let i=0;i<n;i++){const z=basez+i*delta+(i-(n-1)/2)*visualGap,z1=z+delta,low=ring(z),up=ring(z1);
  const face=up.slice(0,37).concat(low.slice(0,37).reverse());svg.append(S("path",{d:path(face,true),fill:i===Math.floor(s.phase*(n-1))?"#52e2e038":"#1f93be28",stroke:"#66c9db8a","stroke-width":.7}));
  svg.append(S("path",{d:path(up,true),fill:i===Math.floor(s.phase*(n-1))?"#7be9dc29":"#2698c026",stroke:i===Math.floor(s.phase*(n-1))?"#ffdb80":"#51d4e0","stroke-width":i===Math.floor(s.phase*(n-1))?2:1.15,class:"mc-scene-slice","data-slice":i+1,"data-thickness":delta}));
  stroke(svg,low,"#4facc4",.8,{opacity:.7});}
 const left=Q(-r-0.7,0,basez),right=Q(-r-.7,0,topz);stroke(svg,[left,right],"#ffd578",1.6);for(const p of [left,right])stroke(svg,[[p[0]-7,p[1]],[p[0]+7,p[1]]],"#ffd578",1.6);label(svg,(left[0]+right[0])/2-18,(left[1]+right[1])/2,"h","#ffd578",20,"end");
 const c=Q(0,0,basez),edge=Q(r,0,basez);stroke(svg,[c,edge],"#48d9df",2);label(svg,(c[0]+edge[0])/2,(c[1]+edge[1])/2+20,"r","#48d9df",20,"middle");
 label(svg,36,489,"V = "+nfmt(m.volume)+" u³     ·     "+n+" × "+nfmt(m.sliceVolume)+" u³","#e7f4ff",19);label(svg,36,510,"Δh = "+nfmt(delta)+" u    ·    separação apenas visual","#98b6ca",14);
 svg.dataset.volume=m.volume;svg.dataset.sliceVolume=m.sliceVolume;svg.dataset.sliceCount=n;return "Volume total constante · "+n+" fatias congruentes · "+nfmt(m.volume)+" u³";
}
function euler(svg,s){const m=metrics(s),cx=205,cy=260,R=128*s.zoom,t=m.t,p=[cx+R*m.x,cy-R*m.y],c1=P[0][0],c2=P[1][0],c3=P[2][0];svg.append(S("circle",{cx,cy,r:R,fill:"#132c3f42",stroke:"#7ca0ba","stroke-width":1.5}));
 stroke(svg,[[cx-R-24,cy],[cx+R+24,cy]],"#617c92",1);stroke(svg,[[cx,cy-R-24],[cx,cy+R+24]],"#617c92",1);label(svg,cx+R+19,cy+17,"Re","#8ba5ba",14);label(svg,cx+7,cy-R-18,"Im","#8ba5ba",14);
 const arc=SEQ(80,0,t).map(q=>[cx+R*.35*Math.cos(q),cy-R*.35*Math.sin(q)]);stroke(svg,arc,c3,2);label(svg,cx+43,cy-12,"t","#ac9dff",17);
 stroke(svg,[[cx,cy],p],c3,3.2);stroke(svg,[[cx,cy],[p[0],cy]],c1,3.8);stroke(svg,[[p[0],cy],p],c2,3.8);svg.append(S("circle",{cx:p[0],cy:p[1],r:6,fill:"#fff",stroke:c3,"stroke-width":2}));
 const left=395,W=355,amp=64*s.zoom,xx=q=>left+W*q/(2*Math.PI),yy=(q,k)=>k===0?153-amp*Math.cos(q):365-amp*Math.sin(q);
 for(const k of [0,1]){let color=k===0?c1:c2,base=k===0?153:365;stroke(svg,[[left,base],[left+W,base]],"#6c8095",1);stroke(svg,SEQ(180).map(q=>[xx(q),yy(q,k)]),color,1.5,{opacity:.25});stroke(svg,SEQ(180,0,t).map(q=>[xx(q),yy(q,k)]),color,2.8);const q=[xx(t),yy(t,k)];svg.append(S("circle",{cx:q[0],cy:q[1],r:5,fill:color}));stroke(svg,[p,[left-18,p[1]],[left-18,q[1]],q],color,1,{"stroke-dasharray":"4 5",opacity:.65});label(svg,left,base-amp-18,k===0?"cos(t)":"sin(t)",color,19)}
 label(svg,35,491,"t = "+nfmt(m.t)+" rad    cos(t) = "+nfmt(m.x)+"    sin(t) = "+nfmt(m.y),"#e7f4ff",17);label(svg,35,511,"cos²(t) + sin²(t) = 1","#ac9dff",15);svg.dataset.phase=m.t;svg.dataset.cos=m.x;svg.dataset.sin=m.y;return "Mesma fase em círculo e ondas · cos²(t)+sin²(t) = "+nfmt(m.norm,4);
}
function fourier(svg,s){const m=metrics(s),centerX=405,centerY=290,scale=155*s.zoom;const Q=(x,y,z)=>project([x,y,z],s,scale,centerX,centerY);const ts=SEQ(200,-Math.PI,Math.PI);
 for(let k=m.m;k>=1;k--){const y=-1.2+(k-1)*.36,col=P[(k-1)%P.length][0],arr=ts.map(t=>Q(t/Math.PI,y,m.term(k,t)*.65));stroke(svg,[Q(-1.2,y,0),Q(1.2,y,0)],"#66809d",.8,{opacity:.35});stroke(svg,arr,col,k===m.m?2.8:1.7,{opacity:k===m.m?1:.72,class:"mc-fourier-term","data-term":k});
 const pos=Q(-1.25,y,0);label(svg,pos[0]-10,pos[1],String(k),col,14,"end")}
 const Y=1.55;stroke(svg,[Q(-1.25,Y,0),Q(1.25,Y,0)],"#a8bacd",1,{"stroke-dasharray":"3 5"});stroke(svg,ts.map(t=>Q(t/Math.PI,Y,m.sample(t)*.65)),"#e3faff",3.4,{class:"mc-fourier-sum","data-terms":m.m});
 const q=Q(-1.24,Y,0);label(svg,q[0]-15,q[1],"S"+m.m,"#e3faff",20,"end");
 label(svg,36,486,"Sₘ(t) = Σ sin(nt)/n     ·     m = "+m.m+" / "+m.n,"#e3faff",22);label(svg,36,511,"Cada curva colorida é um termo; a forma branca é a soma parcial exata.","#93b1c6",14);svg.dataset.termCount=m.m;return "Construção progressiva · "+m.m+" de "+m.n+" termos ativos · função matemática, sem áudio";
}
function paint(svg,s){validate(s);svg.replaceChildren();svg.removeAttribute("data-volume");svg.removeAttribute("data-term-count");svg.removeAttribute("data-phase");for(const key of ["slice-count","slice-volume","cos","sin"])svg.removeAttribute("data-"+key);svg.classList.add("mc-cinematic");return ({cylinder,euler,fourier})[s.contract.kind](svg,s)}
const formulas={cylinder:[["V = ",null],["π",null],["r²","c"],["h","y"],[" = Σ π",""],["r²","c"],["Δh","g"]],euler:[["e","v"],["ⁱᵗ","v"],[" = ",""],["cos(t)","c"],[" + i",""],["sin(t)","y"]],fourier:[["Sₘ(t)","w"],[" = ∑ₙ₌₁ᵐ ",""],["sin(nt)","c"],[" / ",""],["n","y"]]};
function equation(host,s){host.replaceChildren();for(const [t,k] of formulas[s.contract.kind])host.append(E("span",t,k?"mc-f-"+k:""));host.append(E("span",s.contract.kind==="cylinder"?"Δh = h/n · unidades abstratas":s.contract.kind==="euler"?"Círculo unitário · t em radianos":"Soma parcial de termos inteiros · sem áudio","mc-scene-caption"))}
function controls(host,s,callbacks){let R=E("div",undefined,"mc-scene-controls");host.append(R);const button=E("button",s.playing?"❚❚ Pausa":"▶ Reproduzir","bt mc-play");button.type="button";button.setAttribute("aria-label","Reproduzir ou pausar animação");button.addEventListener("click",()=>{callbacks.play(!s.playing);button.textContent=s.playing?"❚❚ Pausa":"▶ Reproduzir"});R.append(button);
 function slider(parent,label,key,min,max,step,value,onchange){const l=E("label",undefined,"mc-scene-field"),row=E("span",label),out=E("output",nfmt(value,step<1?2:0)),q=E("input");q.type="range";q.min=min;q.max=max;q.step=step;q.value=value;q.dataset.key=key;q.setAttribute("aria-label",label);row.append(out);l.append(row,q);parent.append(l);q.addEventListener("input",()=>{const v=Number(q.value);onchange(v);out.textContent=nfmt(v,step<1?2:0)});return {q,out}}
 let scrub=slider(R,"Fase / progresso","phase",0,1,.01,s.phase,v=>{s.phase=v;callbacks.paint()});
 slider(R,"Velocidade","speed",.25,2,.25,s.speed,v=>{s.speed=v});
 if(s.contract.kind==="cylinder"){slider(R,"r · raio","r",.5,3,.1,s.params.r,v=>{s.params.r=v;callbacks.paint()});slider(R,"h · altura","h",1,5,.1,s.params.h,v=>{s.params.h=v;callbacks.paint()});slider(R,"n · fatias","n",4,18,1,s.params.n,v=>{s.params.n=v;callbacks.paint()})}
 if(s.contract.kind==="fourier")slider(R,"n · termos","n",2,8,1,s.params.n,v=>{s.params.n=v;callbacks.paint()});
 slider(R,"Escala da câmera","zoom",.6,1.4,.05,s.zoom,v=>{s.zoom=v;callbacks.paint()});
 if(s.contract.kind!=="euler"){slider(R,"Rotação da câmera","yaw",-100,100,5,s.yaw,v=>{s.yaw=v;callbacks.paint()});slider(R,"Inclinação da câmera","pitch",10,70,5,s.pitch,v=>{s.pitch=v;callbacks.paint()})}
 R.append(E("p","Tempo, parâmetros e câmera são estados de apresentação/simulação. A expressão original fica imutável.","mc-muted"));
 return {update(){scrub.q.value=s.phase; scrub.out.textContent=nfmt(s.phase);button.textContent=s.playing?"❚❚ Pausa":"▶ Reproduzir"}};
}
g.MRC_CREATIVE_SCENES=Object.freeze({names:freeze(names),contract,start,metrics,paint,equation,controls});
})(window);
