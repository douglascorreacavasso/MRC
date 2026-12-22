const cp=require('node:child_process'),rev='c6d26d7df8c22c0488c831f4afeea99caf8f5c5a';
const path=require('node:path');
if (!process.argv[2]) throw new Error('Informe o diretório do checkout ORIGAMI');
const dir=path.resolve(process.argv[2]);
if (cp.execFileSync('git',['-C',dir,'rev-parse','HEAD'],{encoding:'utf8'}).trim()!==rev) throw new Error('Use o commit ORIGAMI '+rev);
const api=require(path.join(dir,'js','popup180.js'));
const p=api,angles=[15,45,90,135,165], rows=[];
for(const [id,model] of Object.entries(p.MODELOS)){
 const parts=model.p(); if(!Array.isArray(parts))continue;
 rows.push({id,parts:parts.length,child:parts.filter(x=>x.pai!=null).length,fat:parts.some(x=>x.fatias),asym:parts.some(x=>x.aE!=null&&x.aD!=null&&x.aE!==x.aD),complex:parts.some(x=>x.forma.length>=30),loose:p.soltas(parts).length,cross:p.cruzamentos(parts,{angulos:angles}).length,below:p.abaixoDaPagina(parts,{angulos:angles}).length});
}
const fixtures=[];
for(const [id,model] of Object.entries(p.MODELOS)){
 const original=model.p(); if(!Array.isArray(original))continue;
 for(const child of original.filter(x=>x.pai!=null&&!x.fatias)){
   const parent=original.find(x=>x.id===child.pai);if(!parent)continue;
   const h=Math.max(...parent.forma.map(q=>q[0])); if(!(h>0))continue;
   for(const f of [null,-1.2,-.8,-.5,0,.5,.8,1.2]){
     const parts=original.map(x=>x.id===child.id&&f!==null?{...x,y0:f*h}:x);
     const c=parts.find(x=>x.id===child.id);
     fixtures.push({model:id,part:c.id,offset:f!==null,ratio:c.y0/h,large:c.forma.length>=30,steep:c.a>=45,loose:p.soltas(parts).some(x=>x.id===c.id)});
   }
 }
}
console.log(JSON.stringify({rev,angles,rows,fixtures}));