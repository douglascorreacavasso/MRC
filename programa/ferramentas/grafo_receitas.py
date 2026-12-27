"""Read-only graph projection from immutable recipe snapshots and native receipts.

No training, forecasting, or opening historical/reserved datasets. Nodes for plans
are not evidence. Only a matching file SHA and receipt body can prove a receipt.
"""
from collections import Counter
from pathlib import Path
import re

try:
    from . import receitas_rastreio as rr
except ImportError:
    import receitas_rastreio as rr


def project_graph(e, pid):
    base = rr.root(e, pid)
    nodes, edges = {}, {}
    events, issues = [], []
    native_results = {}
    archived=rr.archive_entries(e,pid)
    def node(key, kind, name, **meta):
        nodes.setdefault(key, dict(id=key, tipo=kind, nome=name, **meta))
        return key
    def link(a,b,t,w=1):
        if a != b:
            edges[(a,b,t)] = dict(de=a,para=b,tipo=t,peso=w)
    def valid(r):
        return isinstance(r, dict) and r.get("project")==pid and r.get("sha256")==rr.digest({k:v for k,v in r.items() if k!="sha256"})
    def add_recipe(r, current=False):
        assert valid(r)
        root_id = node("recipe:"+r["id"],"receita",r["name"],estado="hipótese arquivada" if r["id"] in archived else "hipótese cadastrada",arquivada=r["id"] in archived)
        link(p, root_id, "cadastrou")
        ver = node("version:"+r["sha256"],"versao",r["name"]+" v"+str(r["version"]),sha256=r["sha256"],atual=current)
        if current: nodes[ver]["atual"]=True
        link(root_id,ver,"versão")
        for st in r["stages"]:
            sk=node(ver+":stage:"+st["id"],"etapa",st["title"],operator=st["operator"],estado="plano")
            link(ver,sk,"planeja")
            op=node("operator:"+st["operator"],"operador",st["operator"])
            link(sk,op,"usa operador",2)
        for co in r["combinations"]:
            ck=node(ver+":combo:"+co["id"],"combinacao",co["title"],estado="plano")
            link(ver,ck,"propõe combinação")
        return ver
    p=node("project:"+pid,"projeto",e.projetos.require(e,pid)["name"])
    for path in sorted((base/"recipes").glob("*.json")):
        try:
            r=rr.read(path); add_recipe(r,r["id"] not in archived)
        except Exception as ex:
            issues.append(dict(tipo="receita não demonstrada",arquivo=path.name,erro=type(ex).__name__))
    for path in sorted((base/"runs").glob("*/run.json")):
        try:
            r=rr.read(path)
            if r["project"]!=pid or r["id"]!=path.parent.name: raise ValueError("wrong project/run")
            snapshot=r["recipe_snapshot"]
            if not valid(snapshot) or snapshot["sha256"]!=r["recipe_sha256"] or snapshot["id"]!=r["recipe_id"]: raise ValueError("bad snapshot")
            ver=add_recipe(snapshot)
            rid=node("run:"+r["id"],"execucao",snapshot["name"],estado=r["state"],etapas=r["completed_stages"],total=r["total_stages"],updated=r.get("updated"),recipe_sha256=r["recipe_sha256"])
            link(ver,rid,"execução")
            for co in r["combination_ids"]:
                key=ver+":combo:"+co
                if key in nodes: link(rid,key,"selecionou")
            st_map={s["id"]:(i,s) for i,s in enumerate(snapshot["stages"])}
            verified=set()
            for ordinal,rc in enumerate(r.get("receipts",[]),1):
                try:
                    i,stage=st_map[rc["stage"]]
                    # Native worker journals by receipt ordinal, not stage index; retried stages may repeat.
                    file=path.parent/f"receipt-{ordinal:02d}.json"
                    body={k:v for k,v in rc.items() if k!="receipt_sha256"}
                    if rc["recipe_sha256"]!=snapshot["sha256"] or rc["operator"]!=stage["operator"] or not re.fullmatch(r"[0-9a-f]{64}",rc["receipt_sha256"]) or rr.sha(file)!=rc["receipt_sha256"] or rr.read(file)!=body:
                        raise ValueError("receipt differs")
                    key="receipt:"+rc["receipt_sha256"]
                    if key in verified: continue
                    verified.add(key)
                    state=rc["status"]; complete=state in ("complete","done")
                    # Receipt integrity proves record provenance, not mathematical validity.
                    kind="recibo" if complete else "abstencao" if state=="skipped" else "bloqueio"
                    meta=dict(estado=state,sha256=rc["receipt_sha256"],verificacao="SHA do arquivo e corpo do recibo íntegros",operator=stage["operator"],at=rc.get("at"),ordem_recebimento=ordinal,indice_etapa=i+1,calculada=complete,aprendizagem_aprovada=(rc["cognitive"]["approved"] if complete and isinstance(rc.get("cognitive",{}).get("approved"),bool) else False if not complete else None))
                    if complete and stage["operator"]=="calculo_declarativo":
                        # Declaration artifact is not opened. Its digest is recorded as a reference.
                        meta["calculos_declarados_no_recibo"]=rc.get("count",0)
                        meta["artefato_sha_declarado"]=rc.get("result_sha256")
                        if isinstance(rc.get("shortcut_stats"),dict):
                            meta["atalhos"]=rc["shortcut_stats"]
                    if not complete: meta["motivo"]=str(rc.get("reason",""))[:300]
                    node(key,kind,stage["title"],**meta); link(rid,key,"registrou",3); link(ver+":stage:"+stage["id"],key,"recebimento",3)
                    # Link external findings only to a native artifact whose physical SHA is verified.
                    if complete and stage["operator"]=="pesquisa_retrospectiva":
                        name=rc.get("result_file","")
                        artifact=path.parent/name if isinstance(name,str) and Path(name).name==name else None
                        if artifact is not None and name.startswith("retrospective-") and artifact.is_file() and rr.sha(artifact)==rc.get("result_sha256"):
                            native_results.setdefault(rc["result_sha256"],[]).append(key)
                    events.append(dict(id=key,at=rc.get("at",""),estado=state,receita=snapshot["name"],etapa=stage["title"],run=r["id"]))
                except Exception as ex:
                    issues.append(dict(tipo="recibo não demonstrado",execucao=r["id"],etapa=rc.get("stage"),erro=type(ex).__name__))
        except Exception as ex:
            issues.append(dict(tipo="execução não demonstrada",arquivo=path.parent.name,erro=type(ex).__name__))
    for original,info in archived.items():
        key="recipe:"+original
        if key not in nodes:continue
        for alternative in info.get("alternatives",[]):
            target="recipe:"+alternative
            if target in nodes:link(key,target,"arquivada; alternativa ativa",1)
    # External scientific audits are a separate graph category, never native execution/receipt.
    try:from .auditoria_externa import registered
    except ImportError:from auditoria_externa import registered
    external=registered(e,pid)
    issues.extend(external["issues"])
    for audit in external["audits"]:
        a=node("external-audit:"+audit["audit_id"],"auditoria_externa","R36/R36B · contraprova retrospectiva externa",estado="externa verificada, não promovida",source_sha256=audit["source_sha256"],audit_id=audit["audit_id"],conclusoes=audit["conclusions"],escopo=audit["source_scope"],verificacao=audit["verification"])
        link(p,a,"documentou auditoria externa",1)
        for f in audit["findings"]:
            key=node(a+":finding:"+f["protocol"],"contraprova_externa",f["title"],estado=f["state"],protocol=f["protocol"],promovido=False,escopo=f["scope"],comparacoes=f["comparisons"],orientacao=f["advice"])
            link(a,key,"contraprova documental",3)
            recipe="recipe:"+f["native_recipe_id"]
            if recipe in nodes:link(key,recipe,"audita hipótese existente",2)
            for result_sha in f["native_r35_result_sha256"]:
                for rid in native_results.get(result_sha,[]):link(key,rid,"referencia artefato nativo verificado",3)
    # Synthetic calibration and actual model-training receipts are documentary external evidence, not native recipe runs.
    try:from .calibracao_auditoria import registered as calibration_registered
    except ImportError:from calibracao_auditoria import registered as calibration_registered
    synthetic=calibration_registered(e,pid);issues.extend(synthetic["issues"])
    for audit in synthetic["audits"]:
        a=node("synthetic-audit:"+audit["audit_id"],"auditoria_sintetica","R38/R39 · calibração científica sintética",estado="externa verificada",source_sha256=audit["source_sha256"],scope=audit["scope"],verificacao=audit["verification"],r38_simulacoes=audit["r38"]["simulations"],r39_simulacoes=audit["r39"]["simulations"])
        link(p,a,"documentou calibração sintética externa",1)
        for x in external["audits"]:
            prior="external-audit:"+x["audit_id"]
            if prior in nodes:link(a,prior,"informa sensibilidade; não valida resultado real",1)
        model=audit["r39"]
        mk=node(a+":model","modelo_calibracao","Rede de calibração sintética · treino comprovado, rejeitada",estado="não promovida",pesos_antes=model["weights_before_sha256"],pesos_depois=model["weights_after_sha256"],epochs=model["epochs"],treino=model["train_rows"],holdout_mesma_familia=model["holdout_same_family_rows"],holdout_familia_nova=model["holdout_unseen_family_rows"],metrics=model["metrics"],gate=model["gate"],baseline_preservado=True,operacional_alterado=False)
        link(a,mk,"avaliou modelo separado",3);evidence={model["model_sha256"]:mk}
        for unit in audit["r38"]["units"]:
            key=node(a+":r38:"+unit["unit"],"recibo_sintetico_externo","R38 · "+unit["unit"],estado="calibração externa",**unit,resultado=next((x for x in audit["r38"]["rows"] if x["family"]==unit["family"] and x["n"]==unit["n"]),None))
            link(a,key,"recibo sintético verificado",3);evidence[unit["receipt_sha256"]]=key
        for unit in model["units"]:
            key=node(a+":r39:"+unit["unit"],"recibo_sintetico_externo","R39 · "+unit["unit"],estado="simulação sintética externa",**unit)
            link(a,key,"recibo sintético verificado",3);link(key,mk,"rotulou treino sintético" if unit["split"]=="train" else "avaliou sem treinar",2);evidence[unit["receipt_sha256"]]=key
        for pulse in model["pulses"]:
            key=node(a+":pulse:"+pulse["id"],"pulso_sintetico_externo",pulse["phase"]+" · "+pulse["decision"],**{k:v for k,v in pulse.items() if k!="id"})
            link(a,key,"pulso externo registrado",3)
            if pulse["evidence_sha256"] in evidence:link(key,evidence[pulse["evidence_sha256"]],"referencia evidência",3)
    count=Counter(n["tipo"] for n in nodes.values())
    unique_events={x["id"]:x for x in events}
    return dict(nos=list(nodes.values()),arestas=list(edges.values()),categorias=dict(count),eventos=sorted(unique_events.values(),key=lambda x:x["at"] or "",reverse=True),issues=issues,
                modelo="Grafo de proveniência vivo; sem alteração de pesos neurais ou previsão.",
                pesos="Pesos semânticos de relação explícita: 1 organização, 2 operador compartilhado, 3 recebimento verificável. Não são probabilidades nem aprendizagem neural.",
                limites="Não abre dados de origem, reserva ou futuro. Recibos nativos e auditorias externas verificadas são categorias separadas; não equivalem à validação científica, aprendizagem neuronal ou promoção.")
