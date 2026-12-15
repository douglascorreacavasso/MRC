(function(){
"use strict";
const E=(t,v)=>{const n=document.createElement(t);if(v!==undefined)n.textContent=v;return n;};
window.MRC_RESEARCH=function(host,pid,selected=["valores"]){
 const title=E("h3","Laboratório de hipóteses e autoquestionamento"),intro=E("p","Gere hipóteses e testes refutáveis. Áudio/vídeo nesta versão são planejamento metodológico, não análise nativa de mídia."),modal=E("div"),run=E("button","Levantar e autocruzar hipóteses"),load=E("button","Atualizar auditoria"),save=E("button","Baixar relatório JSON"),status=E("p"),filter=E("input"),body=E("div"),audit=E("details");
 filter.placeholder="Pesquisar hipótese, domínio ou teste";filter.type="search";audit.append(E("summary","Autoquestionamento: fórmulas, métricas, padrões, hipóteses e critérios gerais"));
 for(const [k,v] of Object.entries({valores:"Valores",textos:"Textos",imagens:"Imagens",audios:"Áudios",videos:"Vídeos",codigo:"Código"})){const label=E("label"),c=E("input");c.type="checkbox";c.value=k;c.checked=selected.includes(k);label.append(c,document.createTextNode(" "+v+"  "));modal.append(label);}
 for(const b of [run,load,save])b.className="bt";
 host.append(title,intro,modal,run,load,save,status,filter,body,audit);let data=null;
 function draw(){if(!data)return;status.textContent=data.propostas.length+" propostas únicas persistidas · "+data.total_auditado+" amostras auditadas · "+data.falhas_detectadas+" com falhas em verificações. "+data.escopo;
 const q=filter.value.toLowerCase();body.replaceChildren();for(const h of data.propostas.filter(x=>JSON.stringify(x).toLowerCase().includes(q))){const d=E("details");d.append(E("summary",(h.dominio||h.dominios.join(" × "))+" · "+h.hipotese),E("p","Nula: "+h.nula),E("p","Teste: "+h.teste),E("p","Estado: "+h.estado+" · "+h.capacidade),E("p",h.prerequisito||"Chave e dados precisam ser confirmados"));body.append(d);}
 audit.replaceChildren(E("summary","Autoquestionamento e resultados recentes"));for(const h of data.perguntas_base)audit.append(E("p",h.tipo+" · "+h.pergunta));for(const h of data.auditorias_recentes){const d=E("details"),pre=E("pre",JSON.stringify(h,null,2));pre.style.whiteSpace="pre-wrap";d.append(E("summary",h.operacao+" · "+h.estado+" · "+h.job.slice(0,12)+"/"+h.task),pre);audit.append(d);}
 }
 async function refresh(generate){run.disabled=load.disabled=true;try{if(generate)await window.MRC_API("research-refresh",{project:pid,domains:[...modal.querySelectorAll("input:checked")].map(x=>x.value)});data=await window.MRC_API("research-plan?project="+encodeURIComponent(pid));draw();}catch(e){status.textContent=e.message;}finally{run.disabled=load.disabled=false;}}
 run.onclick=()=>refresh(true);load.onclick=()=>refresh(false);filter.oninput=draw;save.onclick=()=>{if(!data)return;const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=E("a");a.href=url;a.download="mrc-hipoteses-"+pid+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);};refresh(false);
};
})();