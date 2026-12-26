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
        root_id = node("recipe:"+r["id"],"receita",r["name"],estado="hipótese cadastrada")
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
            r=rr.read(path); add_recipe(r,True)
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
            for rc in r.get("receipts",[]):
                try:
                    i,stage=st_map[rc["stage"]]
                    file=path.parent/f"receipt-{i+1:02d}.json"
                    body={k:v for k,v in rc.items() if k!="receipt_sha256"}
                    if rc["recipe_sha256"]!=snapshot["sha256"] or rc["operator"]!=stage["operator"] or not re.fullmatch(r"[0-9a-f]{64}",rc["receipt_sha256"]) or rr.sha(file)!=rc["receipt_sha256"] or rr.read(file)!=body:
                        raise ValueError("receipt differs")
                    key="receipt:"+rc["receipt_sha256"]
                    if key in verified: continue
                    verified.add(key)
                    state=rc["status"]; complete=state in ("complete","done")
                    # Receipt integrity proves record provenance, not mathematical validity.
                    kind="recibo" if complete else "bloqueio"
                    meta=dict(estado=state,sha256=rc["receipt_sha256"],verificacao="SHA do arquivo e corpo do recibo íntegros",operator=stage["operator"],at=rc.get("at"))
                    if complete and stage["operator"]=="calculo_declarativo":
                        # Declaration artifact is not opened. Its digest is recorded as a reference.
                        meta["calculos_declarados_no_recibo"]=rc.get("count",0)
                        meta["artefato_sha_declarado"]=rc.get("result_sha256")
                        if isinstance(rc.get("shortcut_stats"),dict):
                            meta["atalhos"]=rc["shortcut_stats"]
                    if not complete: meta["motivo"]=str(rc.get("reason",""))[:300]
                    node(key,kind,stage["title"],**meta); link(rid,key,"registrou",3); link(ver+":stage:"+stage["id"],key,"recebimento",3)
                    events.append(dict(id=key,at=rc.get("at",""),estado=state,receita=snapshot["name"],etapa=stage["title"],run=r["id"]))
                except Exception as ex:
                    issues.append(dict(tipo="recibo não demonstrado",execucao=r["id"],etapa=rc.get("stage"),erro=type(ex).__name__))
        except Exception as ex:
            issues.append(dict(tipo="execução não demonstrada",arquivo=path.parent.name,erro=type(ex).__name__))
    count=Counter(n["tipo"] for n in nodes.values())
    unique_events={x["id"]:x for x in events}
    return dict(nos=list(nodes.values()),arestas=list(edges.values()),categorias=dict(count),eventos=sorted(unique_events.values(),key=lambda x:x["at"] or "",reverse=True),issues=issues,
                modelo="Grafo de proveniência vivo; sem alteração de pesos neurais ou previsão.",
                pesos="Pesos semânticos de relação explícita: 1 organização, 2 operador compartilhado, 3 recebimento verificável. Não são probabilidades nem aprendizagem neural.",
                limites="Não abre arquivos de dados, reserva ou futuro; comprova arquivo e corpo do recibo, não conteúdo do artefato nem validade científica.")
