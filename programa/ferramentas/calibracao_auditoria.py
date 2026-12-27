"""Verified external synthetic research evidence (R38/R39). Read-only; no native training."""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
import json,math
import numpy as np
try:
 from .auditoria_externa import SCHEMA as _OLD,MAX_BUNDLE,SHA,blob,unblob,require,sha,digest
except ImportError:
 from auditoria_externa import SCHEMA as _OLD,MAX_BUNDLE,SHA,blob,unblob,require,sha,digest
SCHEMA="mrc.external_synthetic_calibration.v1"
PREFIX="MRC-External-Audit-R38-R39-"
DOCUMENTS=("R38-plan","R38-proof","R38-verify","R39-plan","R39-proof","R39-model","R39-verify","R39-pulses")
def verify(raw):
 require(isinstance(raw,bytes) and 0<len(raw)<=MAX_BUNDLE,"Synthetic audit too large")
 obj=json.loads(raw.decode("utf-8-sig"))
 require(set(obj)=={"schema","project","scope","documents","receipts","audit_id"} and obj["schema"]==SCHEMA and obj["project"]=="mega","Unknown synthetic audit contract")
 require(obj["audit_id"]==digest({k:v for k,v in obj.items() if k!="audit_id"}),"Synthetic audit ID mismatch")
 require(obj["scope"]=={"synthetic_only":True,"real_data_access":False,"reserve_access":False,"forecast":False,"native_execution":False,"operational_weights_mutated":False,"promoted":False},"Synthetic audit scope mismatch")
 docs=obj["documents"];require(set(docs)==set(DOCUMENTS),"Synthetic proof missing")
 p38,q38,v38,p39,q39,m39,v39=(unblob(docs[k]) for k in DOCUMENTS[:-1])
 # Pulse file is the only JSON list; decode and verify bytes separately.
 import base64
 b=docs["R39-pulses"];require(set(b)=={"sha256","base64"} and SHA.fullmatch(b["sha256"]),"Pulse blob")
 pulse_bytes=base64.b64decode(b["base64"],validate=True);require(sha(pulse_bytes)==b["sha256"],"Pulse SHA");events=json.loads(pulse_bytes)
 require(p38["sha256"]==digest({k:v for k,v in p38.items() if k!="sha256"})==q38["plan_sha256"] and p39["sha256"]==digest({k:v for k,v in p39.items() if k!="sha256"})==q39["plan_sha256"],"Synthetic plan mismatch")
 require(q38["synthetic_only"] is True and q38["real_data_accessed"] is False and q38["reserve_access"] is False and q38["forecast"] is False and q39["source_real_data"] is False and q39["reserve_access"] is False and q39["forecast"] is False and q39["operational_weights_mutated"] is False and q39["external_only"] is True,"Scope mismatch in receipts")
 require(v38["passed"] is True and v38["proof_sha256"]==docs["R38-proof"]["sha256"] and v38["intervals_verified"]==136,"R38 verification missing")
 require(v39["passed"] is True and v39["count"]==83 and v39["proof_sha256"]==docs["R39-proof"]["sha256"] and v39["model_sha256"]==docs["R39-model"]["sha256"]==q39["model_sha256"],"R39 verification missing")
 expected={("R38",k):h for k,h in q38["receipt_hashes"].items()}|{("R39",k):h for k,h in q39["simulation_receipt_sha256"].items()}
 require(len(expected)==44 and isinstance(obj["receipts"],list) and len(obj["receipts"])==44,"Synthetic receipt count")
 rec={};hashes={}
 for entry in obj["receipts"]:
  require(set(entry)=={"round","unit","blob"},"Receipt descriptor")
  key=(entry["round"],entry["unit"]);require(key in expected and key not in rec and entry["blob"]["sha256"]==expected[key],"Receipt mismatch")
  x=unblob(entry["blob"]);require(x["synthetic_only"] is True,"Non-synthetic receipt")
  if key[0]=="R38":require(x["plan_sha256"]==p38["sha256"] and x["observed_real_data"] is False and x["reserve_access"] is False and x["forecast"] is False,"R38 receipt scope")
  else:require(x["plan_sha256"]==p39["sha256"] and x["label_sha256"]==digest(x["labels"]) and x["source"]["synthetic_only"] is True and not x["source"]["observed_real_data"] and not x["source"]["reserve_access"] and not x["source"]["forecast"],"R39 receipt scope")
  rec[key]=x;hashes[key]=entry["blob"]["sha256"]
 require(set(rec)==set(expected),"Missing receipt")
 r38={x["family"]+"-"+str(x["n"]):x for x in q38["results"]};require(len(r38)==12 and all(rec[("R38",k)]==x for k,x in r38.items()),"R38 results mismatch")
 n38=sum(4*x["evaluation_replicates_per_effect"]+(x["calibration"]["replicates"] if x["calibration"] else 0) for x in r38.values())
 groups={f'{x["split"]}-{x["family"]}-{x["n"]}':x for x in p39["groups"]};require(len(groups)==32,"R39 groups")
 rows={"train":[],"in_family_holdout":[],"unseen_family_holdout":[]};n39=0;sim_receipts=[]
 for key,g in groups.items():
  x=rec[("R39",key)];require(x["unit"]==key and x["split"]==g["split"] and x["family"]==g["family"] and x["n"]==g["n"] and x["effects"]==g["effects"] and x["source"]["evaluation_seed"]==g["eval_seed"],"R39 group differs")
  rows[x["split"]]+=x["labels"];n39+=x["simulation_replicates"];sim_receipts.append({"unit":key,"split":x["split"],"family":x["family"],"n":x["n"],"replicates":x["simulation_replicates"],"receipt_sha256":hashes[("R39",key)],"label_sha256":x["label_sha256"]})
 require(n38==q38["total_summary_replicates"]==145152 and n39==q39["simulated_replicates"]==294656,"Replicate totals mismatch")
 require(all(len(rows[s])==q39["split_counts"][s] and digest(rows[s])==q39["label_sha256"][s] for s in rows),"Split labels mismatch")
 group={s:{(r["family"],r["n"],r["effect"]) for r in v} for s,v in rows.items()};seeds={s:{r["source_evaluation_seed"] for r in v} for s,v in rows.items()}
 require(not group["train"]&group["in_family_holdout"] and not group["train"]&group["unseen_family_holdout"] and not seeds["train"]&seeds["in_family_holdout"] and not seeds["train"]&seeds["unseen_family_holdout"],"Leakage detected")
 require(set(r["family"] for r in rows["train"]).isdisjoint({r["family"] for r in rows["unseen_family_holdout"]}) and set(r["n"] for r in rows["train"]).isdisjoint({r["n"] for r in rows["in_family_holdout"]}),"Family/length not held out")
 try:from .calibracao_modelo import weights_hash,gate
 except ImportError:from calibracao_modelo import weights_hash,gate
 tr=m39["training"];require(tr==q39["training"] and m39["labels_sha256"]==q39["label_sha256"],"Model manifest mismatch")
 require(weights_hash({k:np.asarray(v,float) for k,v in tr["weight_arrays"].items()})==tr["weights_after_sha256"]==v39["weights_after_sha256"] and tr["weights_before_sha256"]==v39["weights_before_sha256"] and tr["weights_before_sha256"]!=tr["weights_after_sha256"],"Model weight hash mismatch")
 require(gate(tr,q39["metrics"])==q39["gate"] and q39["gate"]["promoted"] is False and v39["model_promoted"] is False,"Unapproved model cannot be promoted")
 require(isinstance(events,list) and len(events)==v39["external_pulses"]==37,"Pulse count")
 evidence={p39["sha256"],q39["model_sha256"],docs["R39-proof"]["sha256"],digest(q39["label_sha256"]),*q39["simulation_receipt_sha256"].values()};seen=set()
 for e in events:
  require(e["id"] not in seen and e["id"]==digest({k:v for k,v in e.items() if k not in ("id","at")}) and e["scope"]=="external_synthetic_research_calibration" and e["evidence_sha256"] in evidence,"External pulse provenance")
  seen.add(e["id"])
 require(events[-1]["phase"]=="promotion_gate" and events[-1]["decision"]=="abstained","Model promotion pulse missing")
 summary={"audit_id":obj["audit_id"],"source_sha256":sha(raw),"scope":obj["scope"],"r38":{"receipts":12,"simulations":145152,"conditions":48,"false_positive_nominal_range":v38["nominal_false_positive_range"],"false_positive_family_range":v38["family_false_positive_range"],"coverage_range":v38["coverage_range"],"truth_model_analytic_error":v38["analytic_power_max_abs_error"],"rows":v38["rows"],"units":[{"unit":k,"receipt_sha256":hashes[("R38",k)],"family":v["family"],"n":v["n"]} for k,v in sorted(r38.items())]},"r39":{"receipts":32,"simulations":294656,"train_rows":q39["split_counts"]["train"],"holdout_same_family_rows":q39["split_counts"]["in_family_holdout"],"holdout_unseen_family_rows":q39["split_counts"]["unseen_family_holdout"],"epochs":tr["epochs"],"parameters":tr["parameters"],"weights_before_sha256":tr["weights_before_sha256"],"weights_after_sha256":tr["weights_after_sha256"],"loss_before":tr["initial_loss"],"loss_after":tr["final_loss"],"model_sha256":q39["model_sha256"],"metrics":q39["metrics"],"gate":q39["gate"],"units":sim_receipts,"pulses":events},"verification":"44 receipt hashes; independent published-in-document verification; weight array digest and no-promote decision checked, no native training/recalculation."}
 return summary
@lru_cache(maxsize=4)
def _cached(path,expected,mtime,size):
 raw=Path(path).read_bytes();require(sha(raw)==expected,"Synthetic audit source SHA mismatch");return verify(raw)
def registered(e,pid):
 if pid!="mega":return {"audits":[],"issues":[]}
 audits=[];issues=[];seen=set();root=(e.HOME/"fontes"/pid).resolve()
 for x in e.projetos.sources(e,pid):
  if not x["name"].startswith(PREFIX):continue
  try:
   require(x["ext"]=="json" and SHA.fullmatch(x["digest"]),"Source metadata")
   p=(root/(x["digest"]+".json")).resolve();require(p.is_relative_to(root),"Source path outside project");st=p.stat();require(st.st_size==x["size"] and st.st_size<=MAX_BUNDLE,"Source size")
   a=_cached(str(p),x["digest"],st.st_mtime_ns,st.st_size)
   if a["audit_id"] not in seen:audits.append(a);seen.add(a["audit_id"])
  except Exception as exc:issues.append({"tipo":"calibração externa não verificada","fonte":x.get("digest"),"reason":type(exc).__name__})
 return {"audits":audits,"issues":issues}

