"""Explicit, idempotent review of the 30 non-integral recipes. No original overwritten."""
from __future__ import annotations
import copy
from pesquisa_retrospectiva import SPECS,REVISION,PHASES
import receitas_rastreio as rr

ORDER=[0]+[n for n in range(1,33) if n not in (6,16,18)]
assert len(ORDER)==30
def original_id(n):return "mega-rastreio-integrado-r1" if n==0 else f"mega-sequencia-{n:02d}"
def alternative_id(key):return f"mega-retro-035-{key}"
def alternative(original,key):
    s=SPECS[key];r=copy.deepcopy(original)
    for k in ("sha256","created","updated"):r.pop(k,None)
    r.update(id=alternative_id(key),version=1,name=f"{key.upper()} · {s['title']}",
             description=f"Alternativa de {original['name']}: {s['title']}. {s['limit']}")
    r["config"]={
      "holdout":copy.deepcopy(original["config"]["holdout"]),
      "families":[],"ghosts":{"mode":"separadas","variables":[],"notes":""},
      "controls":{"baseline":True,"shuffle":True,"multiple_tests":True,"no_future":True},
      "review":{"revision":REVISION,"original_id":original["id"],"original_sha256":original["sha256"],"scope":"calibracao_sintetica" if s["null"]=="synthetic" else "retrospectiva_agregada","limit":s["limit"]},
    }
    r["combinations"]=[{"id":"retrospectiva","title":"Protocolo e contraprova","description":"Descoberta congelada, controle e validação independente; sem reserva nem previsão."}]
    titles=["Proveniência e contrato congelado","Descoberta e controle nulo","Validação independente e conclusão"]
    notes=["Verificar origem, limites e representação; fixar parâmetros.", "Calcular estatística/experimento e contraprova com semente independente.", "Repetir contrato em janela autorizada ou semente independente; registrar resultado inclusive negativo."]
    r["stages"]=[{"id":f"{i+1:02d}-{phase}","title":titles[i],"description":notes[i],"operator":"pesquisa_retrospectiva","research":{"revision":REVISION,"protocol":key,"phase":phase}} for i,phase in enumerate(PHASES)]
    return r

def install(e,p):
    if p!="mega":raise ValueError("Revisão registrada é exclusiva do projeto Mega")
    with rr._LOCK:
        b=rr.root(e,p);manifest=b/"archived_recipes.json"
        if any(t.is_alive() for t in rr._WORKERS.values()) or rr.queue_status(e,p).get("state")=="running":raise ValueError("Aguarde o fim da execução antes da revisão")
        old=rr.archive_entries(e,p)
        if old and set(old)!={original_id(n) for n in ORDER}:raise ValueError("Já existe outro arquivo de receitas; preserve-o")
        existing=rr.list_all(e,p);runs=existing["runs"];originals={}
        all_ids={original_id(n) for n in ORDER}|{original_id(n) for n in (6,16,18)}
        for rid in sorted(all_ids):
            original=rr.read(b/"recipes"/f"{rid}.json")
            if rr.digest({k:v for k,v in original.items() if k!="sha256"})!=original["sha256"]:raise ValueError("SHA original divergente: "+rid)
            current=[r for r in runs if r["recipe_id"]==rid and r["recipe_sha256"]==original["sha256"] and set(r.get("combination_ids",[]))=={c["id"] for c in original["combinations"]}]
            full=any(r["state"]=="complete" and r["completed_stages"]==len(original["stages"]) for r in current)
            if rid in {original_id(n) for n in (6,16,18)}:
                if not full:raise ValueError("Receita integral sem recibo da versão atual: "+rid)
                continue
            if full:raise ValueError("Receita agora integral; revisão de arquivo precisa ser reavaliada: "+rid)
            if not current or not any(r["state"] in ("complete_with_skips","failed","interrupted") for r in current):raise ValueError("Sem varredura anterior verificável: "+rid)
            originals[rid]=original
        plans=[];entries={}
        # Pass 1: validate every proposed registration and all archive references before any write.
        for n in ORDER:
            rid=original_id(n);r=originals[rid];ids=[]
            for suffix in ("a","b"):
                key=f"{n:02d}{suffix}";v=alternative(r,key);normalized=rr.normalize(e,p,v);x=b/"recipes"/f"{v['id']}.json"
                if x.exists():
                    cur=rr.read(x)
                    if rr.normalize(e,p,cur)!=normalized or rr.digest({k:z for k,z in cur.items() if k!="sha256"})!=cur.get("sha256"):raise ValueError("Alternativa existente divergente: "+v["id"])
                plans.append((v,x));ids.append(v["id"])
            entries[rid]={"original_sha256":r["sha256"],"alternatives":ids,"reason":"Receita não integral na execução anterior; preservada sem apagar dados ou recibos."}
        if old and old!=entries:raise ValueError("Manifesto de arquivo existente diverge")
        # Pass 2: register alternatives and finally atomically activate the archival manifest.
        created=0
        for v,x in plans:
            if not x.exists():rr.save(e,p,v);created+=1
        if not manifest.exists():rr.atomic(manifest,{"revision":REVISION,"created":rr.now(),"entries":entries})
        result=rr.list_all(e,p)
        return {"revision":REVISION,"originals_archived":len(entries),"new_recipes":len(plans),"created_this_call":created,"active":len(result["recipes"]),"archived":len(result["archived"]),"historical_runs":len(result["runs"]),"archive_sha256":rr.sha(manifest),"archive_manifest":entries,"originals_preserved":True}

