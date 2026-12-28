"use strict";
const G=require("./R17/motores/grafo_aprendizado"),{createHash}=require("crypto");
const c=x=>Array.isArray(x)?"["+x.map(c).join(",")+"]":x!==null&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+c(x[k])).join(",")+"}":JSON.stringify(x);
let s="";process.stdin.setEncoding("utf8");process.stdin.on("data",x=>{s+=x;if(s.length>100000)process.exit(2)});process.stdin.on("end",()=>{try{
const p=JSON.parse(s),key="grafo-aprendizado:cain24-civil-audit";let raw=p.graph||null;
const g=new G("cain24-civil-audit",{tarefa:"abstract-civil-instrument-calibration",armazenamento:{getItem:k=>k===key?raw:null,setItem:(k,v)=>{if(k===key)raw=v}},maxEventos:1000});
const prior=Object.fromEntries(["null","offset"].map(k=>[k,g.sugerir(k,8)]));for(const r of p.new){const d={...r};delete d.receipt;if(createHash("sha256").update(c(d)).digest("hex")!==r.receipt||![0,1].includes(r.label)||!["mean","median","trimmed"].includes(r.method))throw Error("receipt");g.registrar(r.case,"aggregation_"+r.method,"civil-calibration",r.label===1,1,{synthetic:true},r.receipt)}
console.log(JSON.stringify({graph:raw,stats:g.estatisticas(),prior}));
}catch(e){console.error(String(e.message));process.exitCode=1}});

