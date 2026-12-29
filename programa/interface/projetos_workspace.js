(function(){
"use strict";
// 0.1.14: a aba Projetos só lista os projetos. Abrir um projeto leva ao Painel dele;
// Fontes, Grafo, Hipóteses e Varredura mostram cada um o seu bloco do projeto aberto.
const E=(tag,t)=>{const x=document.createElement(tag);if(t!==undefined)x.textContent=t;return x;};
const button=(t,fn,id)=>{let b=E("button",t);b.className="bt";b.type="button";b.onclick=fn;if(id)b.id=id;b.title=t;return b;};
const block=(title)=>{const d=E("section");d.className="vidro painel";d.append(E("h3",title));return d;};
const mega={id:"mega",name:"Mega — pesquisa de valores",types:["valores"],objective:"Histórico de cruzamentos numéricos"};
let current=null, pendingNew=false;
window.MRC_PROJECTS={
  createNew(){pendingNew=true;window.MCR.mostrarApp("projetos");},
  openMega(){current=mega;window.MCR.setProjectScope(true,mega.name);},
  current(){return current;}
};

window.MCR_TELA_PROJETOS=function(c,H){
  const api=window.MRC_API;
  const top=block("Seus projetos");const status=E("p");status.setAttribute("role","status");
  const list=E("div");list.id="pj-seus";list.className="g2";
  const legacy=E("div");legacy.id="pj-detalhe";
  const form=block("Novo projeto de pesquisa");form.id="pj-form";form.hidden=true;
  const name=E("input");name.placeholder="Nome do projeto";name.maxLength=120;name.setAttribute("aria-label","Nome do projeto");
  const obj=E("textarea");obj.placeholder="O que deseja investigar?";obj.maxLength=2000;obj.setAttribute("aria-label","Objetivo");
  const kinds=E("div");const choices={valores:"Valores / Excel / CSV / TXT",textos:"Textos",imagens:"Imagens",audios:"Áudios WAV",videos:"Vídeos",codigo:"Código de programação"};
  for(const [id,label] of Object.entries(choices)){const l=E("label");l.style.display="block";const ck=E("input");ck.type="checkbox";ck.value=id;l.append(ck,document.createTextNode(" "+label));kinds.append(l);}
  const create=button("Criar projeto",async()=>{try{
    const types=[...kinds.querySelectorAll("input:checked")].map(x=>x.value);
    const r=await api("create-project",{name:name.value,types,objective:obj.value});
    const p={id:r.id,name:name.value.trim(),types,objective:obj.value};form.hidden=true;name.value="";obj.value="";open(p);
  }catch(e){status.textContent=e.message;}},"pj-criar");
  form.append(name,obj,kinds,create,button("Cancelar",()=>{form.hidden=true;}));
  const add=button("+ Novo projeto",()=>{form.hidden=false;name.focus();},"pj-novo");add.classList.add("prim");
  top.append(add,status,list);c.append(top,form,legacy);
  if(pendingNew){form.hidden=false;pendingNew=false;name.focus();}
  function open(p){current=p;window.MCR.setProjectScope(p.id==="mega",p.name);H.irPara("painel");}
  function renderList(rows){
    list.replaceChildren();
    for(const p of rows){
      const isOpen=!!(current&&current.id===p.id);
      const b=button(p.name,()=>open(p),p.id==="mega"?"pj-mega":undefined);b.className="cartao"+(isOpen?" on":"");
      b.append(E("span",p.types.join(" · ")+" · "+(p.id==="mega"?"Histórico preservado":"Projeto local")+(isOpen?" · aberto":"")));list.append(b);
    }
    for(const old of (window.MCR_PROJETOS?.projetos||[]).filter(x=>x.id!=="mega")){const b=button(old.nome,()=>{current=null;legacy.replaceChildren();window.MCR.setProjectScope(false,old.nome);const d=block("Histórico de "+old.nome);d.append(E("p","Registro legado preservado (somente consulta). Para novas pesquisas, crie um projeto local."));const creativeHost=E("div");d.append(button("Modo Criativo do MRC",()=>{creativeHost.replaceChildren();window.MRC_MODO_CRIATIVO.mount(creativeHost,{id:"legado:"+old.id,name:old.nome});}));legacy.append(d,creativeHost);window.MRC_HISTORICO_LEGADO(legacy,H,old.id);});b.className="cartao";b.append(E("span","Histórico legado"));list.append(b);}
  }
  async function reload(){renderList([mega]);try{const rows=await api("projects");if(!c.contains(top))return;renderList(rows);}catch(e){status.textContent="Modo histórico: "+e.message;}}
  reload();
  if(!current)window.MCR.setProjectScope(false);
};

// ---- Painel de um projeto local (não Mega)
window.MRC_PROJECT_PANEL=function(host,p,H){
  const api=window.MRC_API;
  const head=block(p.name);head.append(E("p",p.objective||"Projeto de pesquisa"),E("p","Tipos de dado: "+(p.types.join(" · ")||"—")));
  const info=E("p");info.setAttribute("role","status");head.append(info);
  const go=E("div");go.className="controles";
  for(const [id,label] of [["fontes","Fontes"],["varredura","Varredura (importar e calcular padrões)"],["hipoteses","Hipóteses"],["grafo","Grafo"],["criativo","Modo Criativo do MRC"]])go.append(button(label,()=>H.irPara(id)));
  head.append(go);host.append(head);
  api("sources?project="+encodeURIComponent(p.id)).then(rows=>{info.textContent=rows.length+" fonte(s) vinculada(s).";}).catch(e=>{info.textContent=e.message;});
};

// ---- Fontes de pesquisa do projeto (aba Fontes)
window.MRC_PROJECT_SOURCES=function(host,p){
  const api=window.MRC_API;
  const source=block("Fontes de pesquisa deste projeto");source.id="pj-fontes";
  source.append(E("p","Selecione os arquivos do projeto. O MRC guarda cópias locais identificadas por SHA-256; nunca modifica os originais. Áudio WAV PCM e vídeo local: amostra inicial de até 30 segundos."));
  const file=E("input");file.type="file";file.multiple=true;file.setAttribute("aria-label","Arquivos de pesquisa");
  file.accept=".wav,.avi,.mp4,.mov,.mkv,.webm,.csv,.tsv,.txt,.json,.xlsx,.xlsm,.png,.jpg,.jpeg,.bmp,.webp,.py,.js,.ts,.sql,.java,.cs,.cpp,.c,.h,.md,.html,.css,.log,.go,.rs,.php,.rb";
  const msg=E("p");msg.setAttribute("role","status");const files=E("ul");files.className="lista-compacta";
  let mediaPick=null;
  async function refreshSources(){try{const rows=await api("sources?project="+encodeURIComponent(p.id));files.replaceChildren();for(const r of rows)files.append(E("li",r.name+" · "+r.size.toLocaleString("pt-BR")+" bytes"));if(!rows.length)files.append(E("li","Nenhuma nova fonte vinculada."));if(mediaPick)mediaPick(rows);}catch(e){msg.textContent=e.message;}}
  const upload=button("Vincular arquivos",async()=>{upload.disabled=true;try{for(const f of file.files){msg.textContent="Importando "+f.name;await window.MRC_UPLOAD_SOURCE(p.id,f);}msg.textContent="Fontes vinculadas.";await refreshSources();}catch(e){msg.textContent=e.message;}finally{upload.disabled=false;}});
  const analyze=button("Preparar análise das fontes",async()=>{analyze.disabled=true;try{const r=await api("analyze-project",{project:p.id});msg.textContent="Fila "+r.id.slice(0,12)+" criada. Abra a aba Varredura e clique Calcular.";}catch(e){msg.textContent=e.message;}finally{analyze.disabled=false;}});
  source.append(file,upload,analyze);
  if(p.types.includes("valores")){const key=E("input");key.placeholder="Coluna chave comum (ex.: ID, concurso, data)";key.setAttribute("aria-label","Coluna chave comum");key.maxLength=120;const cross=button("Cruzar arquivos por chave",async()=>{cross.disabled=true;try{const r=await api("cross-project",{project:p.id,key:key.value});msg.textContent="Fila de cruzamento "+r.id.slice(0,12)+" criada. Abra a aba Varredura e clique Calcular.";}catch(e){msg.textContent=e.message;}finally{cross.disabled=false;}});source.append(E("p","Cruzamento entre planilhas e textos tabulares: informe a mesma coluna identificadora em todos os arquivos. Não são cruzados registros sem chave em comum."),key,cross);}
  if(p.types.includes("audios")&&p.types.includes("videos")){
    const a=E("select"),v=E("select"),off=E("input");a.setAttribute("aria-label","Fonte de áudio WAV");v.setAttribute("aria-label","Fonte de vídeo");off.type="number";off.min="-30";off.max="30";off.step=".1";off.placeholder="Offset em segundos";off.setAttribute("aria-label","Deslocamento explícito em segundos");
    function fill(el,rows,label){const prior=el.value;el.replaceChildren();const first=E("option",label);first.value="";el.append(first);for(const x of rows){const opt=E("option",x.name);opt.value=JSON.stringify({digest:x.digest,ext:x.ext});el.append(opt);}el.value=[...el.options].some(x=>x.value===prior)?prior:"";}
    mediaPick=rows=>{fill(a,rows.filter(x=>x.ext==="wav"),"Selecione WAV");fill(v,rows.filter(x=>["avi","mp4","mov","mkv","webm"].includes(x.ext)),"Selecione vídeo");};
    const auto=E("input");auto.type="checkbox";const autoLabel=E("label");autoLabel.append(auto,document.createTextNode(" Estimar deslocamento (experimental)"));auto.onchange=()=>{off.disabled=auto.checked;};
    const cross=button("Preparar cruzamento audiovisual",async()=>{cross.disabled=true;try{if(!a.value||!v.value||(!auto.checked&&off.value.trim()===""))throw Error("Selecione as fontes e informe o deslocamento, inclusive zero quando sincronizadas.");const r=await api("cross-media",{project:p.id,audio:JSON.parse(a.value),video:JSON.parse(v.value),offset_s:auto.checked?"auto":Number(off.value)});msg.textContent="Fila "+r.id.slice(0,12)+" criada. Abra a aba Varredura e clique Calcular todos.";}catch(e){msg.textContent=e.message;}finally{cross.disabled=false;}});
    source.append(E("p","Cruzamento audiovisual inicial: áudio RMS e mudança visual em janelas de 0,5 s. Tempo do vídeo = tempo do áudio + deslocamento informado. Estimativa opcional por associação, não certifica sincronização."),a,v,off,autoLabel,cross);
  }
  const metricMap={imagem:["contraste","simetria_horizontal","simetria_vertical","curvatura_media","fracao_bordas_retas","k1_distorcao","fracao_iluminacao","fracao_sombra","retidao_contornos"],texto:["linhas","termos_distintos","termos_total"],audio:["rms_medio","pico_hz_medio"],video:["brilho_medio","contraste_medio","mudanca_media"]};
  const typeMap={imagem:"imagens",texto:"textos",audio:"audios",video:"videos"};const enabled=Object.keys(metricMap).filter(k=>p.types.includes(typeMap[k]));
  if(enabled.length>=2){
    const box=E("details");box.append(E("summary","Cruzar modalidades por entidade"),E("p",'Vincule os arquivos e um JSON com 20 a 49 pares: [{"id":"entidade1","a":"foto.png","b":"descricao.txt"}, ...]. Nomes exatos, cada arquivo usado uma única vez. Compara medidas, não significado semântico.'));
    const manifest=E("select");manifest.setAttribute("aria-label","Manifesto JSON de entidades");const old=mediaPick;
    mediaPick=rows=>{if(old)old(rows);const prior=manifest.value;manifest.replaceChildren();const opt=E("option","Selecione manifesto JSON");opt.value="";manifest.append(opt);for(const x of rows.filter(x=>x.ext==="json")){const opt=E("option",x.name);opt.value=x.digest;manifest.append(opt);}manifest.value=[...manifest.options].some(x=>x.value===prior)?prior:"";};
    function selector(label,initial){const type=E("select"),metric=E("select");type.setAttribute("aria-label","Tipo "+label);metric.setAttribute("aria-label","Métrica "+label);for(const k of enabled){const opt=E("option",k);opt.value=k;type.append(opt);}type.value=initial;type.onchange=()=>{metric.replaceChildren();for(const k of metricMap[type.value]){const opt=E("option",k);opt.value=k;metric.append(opt);}};type.onchange();box.append(type,metric);return ()=>({tipo:type.value,metrica:metric.value});}
    box.append(manifest);const a=selector("A",enabled[0]),b=selector("B",enabled[1]);
    const cross=button("Preparar cruzamento por entidade",async()=>{cross.disabled=true;try{if(!manifest.value)throw Error("Selecione manifesto");const r=await api("cross-entities",{project:p.id,manifesto:manifest.value,lado_a:a(),lado_b:b()});msg.textContent="Fila "+r.id.slice(0,12)+" criada. Abra a aba Varredura e clique Calcular todos.";}catch(e){msg.textContent=e.message;}finally{cross.disabled=false;}});box.append(cross);source.append(box);
  }
  source.append(msg,files);host.append(source);refreshSources();
  // Resultados das varreduras do projeto (dados gerados pelo MRC, salvos no banco dele)
  const results=block("Resultados de varreduras deste projeto");results.id="pj-resultados";
  results.append(E("p","Cada cálculo concluído na Varredura fica salvo aqui e soma ao aprendizado do projeto. A lista da Varredura é temporária; estes resultados não."));
  const rlist=E("ul");rlist.className="lista-compacta";results.append(rlist);host.append(results);
  api("jobs?project="+encodeURIComponent(p.id)).then(rows=>{const done=rows.filter(x=>x.state==="concluido");rlist.replaceChildren();for(const j of done)rlist.append(E("li",(j.filename||j.id.slice(0,12))+" · "+Number(j.finished||0).toLocaleString("pt-BR")+" cálculos · "+new Date(Number(j.updated)*1000).toLocaleString("pt-BR")));if(!done.length)rlist.append(E("li","Nenhum cálculo concluído ainda."));}).catch(e=>{rlist.replaceChildren(E("li",e.message));});
  if(p.id==="mega"&&window.MCR_PROJETOS&&window.MRC_HISTORICO_LEGADO){const legacy=E("div");host.append(legacy);window.MRC_HISTORICO_LEGADO(legacy,{irPara:window.MCR.irPara});}
};

// ---- Aprendizado e evidências do projeto (aba Grafo)
window.MRC_PROJECT_KNOWLEDGE=function(host,p,withGraph=true){
  const api=window.MRC_API;
  const knowledge=block("Aprendizado e evidências deste projeto");
  const out=E("div");
  function drawGraph(g){out.replaceChildren();out.append(E("p",g.modelo+" · "+g.limites));const nodes=new Map(g.nos.map(n=>[n.id,n]));const root=g.nos[0];const rootCard=E("div",root.nome);rootCard.className="vidro painel";out.append(rootCard);for(const edge of g.arestas.filter(x=>x.de===root.id)){const n=nodes.get(edge.para);const row=E("details");row.className="vidro painel";const summary=E("summary","↳ "+n.tipo+" · "+n.nome+(n.total!==undefined?" · "+n.concluidos+"/"+n.total:""));row.append(summary);for(const ev of g.arestas.filter(x=>x.de===n.id)){const v=nodes.get(ev.para);const d=E("details");d.append(E("summary","↳ Evidência · "+v.nome));const pre=E("pre",JSON.stringify(v.resultado??ev,null,2));pre.style.whiteSpace="pre-wrap";d.append(pre);row.append(d);}out.append(row);}}
  const learning=E("pre");learning.style.whiteSpace="pre-wrap";
  knowledge.append(button("Atualizar aprendizado dos resultados salvos",async()=>{try{const x=await api("learning-refresh",{project:p.id});learning.textContent=JSON.stringify(x,null,2);}catch(e){learning.textContent=e.message;}}),button("Consultar avaliação do aprendizado",async()=>{try{learning.textContent=JSON.stringify(await api("learning?project="+encodeURIComponent(p.id)),null,2);}catch(e){learning.textContent=e.message;}}),learning);
  knowledge.append(E("p","Grafo local de proveniência e aprendizado incremental: relações medidas por projeto."),button("Consultar grafo de conhecimento",async()=>{try{const g=await api("knowledge?project="+encodeURIComponent(p.id));drawGraph(g);}catch(e){out.textContent=e.message;}}),out);
  if(withGraph){const graphHost=E("div");knowledge.append(graphHost);window.MRC_PROJECT_GRAPH(graphHost,p.id);}
  host.append(knowledge);
};
})();
