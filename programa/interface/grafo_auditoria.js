(function(){
"use strict";
function audit(g,mesa){
 const nos=g.nos.map(n=>({...n})), ids=new Set(nos.map(n=>n.id)), arestas=[], keys=new Set(),degree=new Map(nos.map(n=>[n.id,0]));let duplicates=0,invalid=0,restored=0;
 function add(e,derived=false){if(!ids.has(e.de)||!ids.has(e.para)||e.de===e.para){invalid++;return;}const k=JSON.stringify([e.de,e.para,e.tipo,e.peso??null,e.taxa_justa??null,e.taxa_pior_nulo??null]);if(keys.has(k)){duplicates++;return;}keys.add(k);arestas.push({...e});degree.set(e.de,degree.get(e.de)+1);degree.set(e.para,degree.get(e.para)+1);if(derived)restored++;}
 for(const e of g.arestas)add(e);
 if(mesa)for(const [name,r] of Object.entries(mesa.tecnicas||{})){for(let i=0;i<(mesa.atacantes||[]).length;i++){const de="tec:"+name,para="atq:"+(i+1),v=r.taxa_com_limiar_justo?.[i],w=r.taxa_com_limiar_pior_nulo?.[i];if(ids.has(de)&&ids.has(para)&&Number.isFinite(v)&&Number.isFinite(w))add({de,para,tipo:"medição da mesa",peso:1,taxa_justa:v,taxa_pior_nulo:w,origem:"dados.js / leva.ciclos"},true);}}
 const adj=new Map(nos.map(n=>[n.id,[]]));for(const e of arestas){adj.get(e.de).push(e.para);adj.get(e.para).push(e.de);}
 const groups=[],seen=new Set();for(const n of nos){if(seen.has(n.id))continue;let group=[],stack=[n.id];seen.add(n.id);while(stack.length){const k=stack.pop();group.push(k);for(const v of adj.get(k))if(!seen.has(v)){seen.add(v);stack.push(v);}}groups.push(group);}groups.sort((a,b)=>b.length-a.length||a[0].localeCompare(b[0]));
 return {nos,arestas,diagnostico:{nos:nos.length,arestas:arestas.length,duplicadas:duplicates,invalidas:invalid,reconstruidas:restored,isolados:nos.filter(n=>degree.get(n.id)===0).map(n=>n.id),componentes:groups}};
}
function layout(g){const d=g.diagnostico||audit(g).diagnostico,positions=new Map(),byId=new Map(g.nos.map(n=>[n.id,n]));let left=0;
 for(const group of d.componentes){const bins=new Map();for(const id of group){const t=byId.get(id).tipo||"outro";if(!bins.has(t))bins.set(t,[]);bins.get(t).push(id);}let col=0;
 for(const [type,list] of [...bins].sort((a,b)=>a[0].localeCompare(b[0]))){list.sort();for(let j=0;j<list.length;j++)positions.set(list[j],{x:left+col*100+Math.floor(j/12)*100,y:(j%12)*65});col+=Math.max(1,Math.ceil(list.length/12));}
 left+=Math.max(200,col*100+100);
 }return positions;}
window.MRC_GRAPH={audit,layout};
})();