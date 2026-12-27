"""Read-only audit bundle checks (no production I/O). Usage: python testes/qa_auditoria_externa.py <audit.json>."""
import sys,json,copy
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/"programa/ferramentas"))
import auditoria_externa as audit
raw=Path(sys.argv[1]).read_bytes();out=audit.validate_bundle(raw);package=json.loads(raw)
assert out["conclusions"]["receipts"]==112 and out["conclusions"]["controls"]==447888
assert out["conclusions"]["structural_not_replicated_uniform"]==6 and out["conclusions"]["uniform_corrected_13"]==0
assert out["conclusions"]["native_execution"] is False and out["conclusions"]["neural_training"] is False and out["conclusions"]["promoted"] is False
assert len(out["findings"])==43 and sum(len(x["comparisons"]) for x in out["findings"])==56
plan=audit.unblob(package["documents"]["R36-plan"]);definition=plan["family"][0]["definition"];scope=package["source_scope"]
key=audit.semantic_repeat_key(definition,definition["null"],scope)
assert audit.semantic_repeat_key({**definition,"title":"Renamed"},definition["null"],scope)==key
assert audit.semantic_repeat_key({**definition,"param":999},definition["null"],scope)!=key
for change in (lambda p:p["source_scope"].update(reserve_locked=False),lambda p:p["conclusions"].update(promoted=True),lambda p:p["receipts"].__setitem__(1,p["receipts"][0])):
 p=copy.deepcopy(package);change(p);p["audit_id"]=audit.digest({k:v for k,v in p.items() if k!="audit_id"})
 try:audit.validate_bundle(json.dumps(p).encode())
 except ValueError:pass
 else:raise AssertionError("Invalid audit accepted")
print(json.dumps({"passed":True,"receipt_count":112,"semantic_findings":43,"source_sha256":out["source_sha256"],"production_modified":False}))

