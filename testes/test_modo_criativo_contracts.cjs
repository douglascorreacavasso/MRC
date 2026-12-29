// Generic mathematical fixture tests; no real project data, no network.
"use strict";
const {test}=require("node:test");
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const ctx=vm.createContext({window:{}});
for(const name of ["modo_criativo_cenas.js","modo_criativo.js"]){
  const file=path.join(__dirname,"..","programa","interface",name);
  vm.runInContext(fs.readFileSync(file,"utf8"),ctx,{filename:name});
}
const M=ctx.window.MRC_MODO_CRIATIVO,C=ctx.window.MRC_CREATIVE_SCENES;
const plain=x=>JSON.parse(JSON.stringify(x));
const near=(a,b,t=.000000001)=>assert.ok(Math.abs(a-b)<t,`${a} != ${b}`);
test("arithmetic and explicit allowlist; no JavaScript evaluation",()=>{
 for(const [s,v] of [["2+3*4",14],["-2^2",-4],["2^3^2",512],["sin(pi/2)",1],["sqrt(4)",2]])near(M.evaluate(M.parse(s,[]),{}),v);
 for(const s of ["alert(1)","Math.sin(1)","x.constructor","x=4","1;2","[1]","window","1e999","sin(1,2)"])assert.throws(()=>M.parse(s,["x"]));
 for(const s of ["1/0","2^99","sqrt(-1)"])assert.throws(()=>M.evaluate(M.parse(s,[]),{}));
});
test("six shape families, source contract immutable",()=>{
 const q=M.preset("fixture-a","circle"),before=JSON.stringify(q);
 const r=M.sampler(q,{});assert.ok(r.lines[0].every(p=>Math.abs(p[0]**2+p[1]**2-2.4**2)<1e-9));
 const p=M.sampler(M.preset("fixture-a","parabola"),{});assert.ok(p.lines[0].every(a=>Math.abs(a[1]-.55*a[0]**2+1)<1e-9));
 for(const key of ["spiral","lissajous","contour","surface"])assert.ok(M.sampler(M.preset("fixture-a",key),{}).lines.length>0);
 M.sampler(q,{parameters:{...q.parameters,a:3}});assert.equal(JSON.stringify(q),before);
});
test("project isolation, strict source/AST/domain",()=>{
 const c=plain(M.preset("fixture-a","circle"));
 assert.throws(()=>M.makeContract("fixture-b",c));
 const altered=plain(c);altered.ast.x.type="number";assert.throws(()=>M.makeContract("fixture-a",altered));
 const domain=plain(c);domain.domain.t=[2,1];assert.throws(()=>M.makeContract("fixture-a",domain));
 const unauthorized=plain(c);unauthorized.project_id="mega";unauthorized.source={kind:"formalized-math",label:"fixture",sha256:"a".repeat(64)};assert.throws(()=>M.makeContract("mega",unauthorized));
 const a=M.readState("fixture-a"),b=M.readState("fixture-b");assert.equal(a.contract.project_id,"fixture-a");assert.equal(b.contract.project_id,"fixture-b");
 a.settings.parameters.a=19;assert.notEqual(M.readState("fixture-a").settings.parameters.a,19);
});
test("explicit aggregate receipt only, no implicit reconstruction",async()=>{
 const a={schema:"mrc-visual-aggregate.v1",project_id:"fixture-a",source:{label:"synthetic",sha256:"b".repeat(64)},rows:[{label:"grupo sintético 1",total:12,distinct:9,redundant:3}]};
 const r=await M.validateAggregate("fixture-a",a,"c".repeat(64));assert.equal(r.rows[0].total,12);assert.equal(r.project_id,"fixture-a");
 await assert.rejects(()=>M.validateAggregate("fixture-b",a,"c".repeat(64)));
 await assert.rejects(()=>M.validateAggregate("fixture-a",a,"not-a-hash"));
 const invalid=plain(a);invalid.rows[0].total=13;await assert.rejects(()=>M.validateAggregate("fixture-a",invalid,"c".repeat(64)));
});
test("camera contract excludes formulas and foreign projects",()=>{
 const c={schema:"mrc-visual-camera.v1",project_id:"fixture-a",source_sha256:"a".repeat(64),alternatives:[{id:"view",yaw:20,pitch:30,scale:1}]};
 assert.equal(M.cameraAlternatives(c,"fixture-a").length,1);assert.throws(()=>M.cameraAlternatives(c,"fixture-b"));
 c.alternatives[0].formula="x";assert.throws(()=>M.cameraAlternatives(c,"fixture-a"));
});
test("animated cylinder exact volume invariant",()=>{
 const s=C.start("fixture-a","cylinder"),a=C.metrics(s);s.phase=.72;const b=C.metrics(s);
 assert.ok(a.volumeInvariant&&b.volumeInvariant);near(a.volume,Math.PI*1.5**2*3);near(a.volume,b.volume);near(a.totalSlices,a.volume);
});
test("Euler exact unit circle and synchronized phase",()=>{
 const s=C.start("fixture-a","euler");s.phase=.25;const m=C.metrics(s);near(m.x,0);near(m.y,1);near(m.norm,1);
});
test("Fourier mathematical partial sum, not audio",()=>{
 const s=C.start("fixture-a","fourier");s.phase=0;near(C.metrics(s).sample(.7),Math.sin(.7));s.phase=1;
 const m=C.metrics(s);assert.equal(m.m,6);near(m.sample(.7),Array.from({length:6},(_,i)=>Math.sin((i+1)*.7)/(i+1)).reduce((a,b)=>a+b,0));
});
