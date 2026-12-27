"""External retrospective audit source projection. No native receipt, training or promotion.
Scope v1 is the frozen R36 + R36B aggregate audit pair; other documents are not accepted.
"""
from __future__ import annotations
import base64,hashlib,json,math,re
from pathlib import Path
from functools import lru_cache
SCHEMA="mrc.external_retrospective_audit.v1"
PREFIX="MRC-External-Audit-R36-R36B-"
MAX_BUNDLE=8*1024**2
SHA=re.compile(r"^[0-9a-f]{64}$")
PHASES=("descoberta","validacao")
DOCUMENTS=("R36-plan","R36-proof","R36-verify","R36B-plan","R36B-proof","R36B-verify")
CONCLUSION="Sem evidência demonstrada de diferença frente ao acaso justo nos protocolos avaliados; não é prova de ausência universal de efeito nem vantagem preditiva."
ADVICE="Não repetir automaticamente o mesmo protocolo, fonte, janela e controle. Se houver nova pergunta, documentar a alteração; nova semente/resolução na mesma janela não constitui validação independente."
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def require(value,message):
 if not value:raise ValueError(message)
def blob(raw):return {"sha256":sha(raw),"base64":base64.b64encode(raw).decode("ascii")}
def unblob(x):
 require(isinstance(x,dict) and set(x)=={"sha256","base64"} and isinstance(x["sha256"],str) and SHA.fullmatch(x["sha256"]),"Blob inválido")
 require(isinstance(x["base64"],str) and len(x["base64"])<=MAX_BUNDLE*2,"Limite do blob")
 raw=base64.b64decode(x["base64"],validate=True);require(sha(raw)==x["sha256"],"SHA do blob divergente")
 o=json.loads(raw.decode("utf-8-sig"));require(isinstance(o,dict),"Documento externo não é objeto")
 return o
def _finite(x):return type(x) in (float,int) and math.isfinite(x)
def _prob(x):return _finite(x) and 0<=x<=1
def _sealed(d):return d.get("reserve_locked") is True and d.get("forecast") is False and d.get("validation_already_consulted") is True
def _p_pair(stats,key):
 a,b=(stats[x] for x in PHASES);require(all(_prob(x.get(key)) for x in (a,b)),"Medida externa inválida")
 return a[key],b[key]
def _direction(stats):
 a,b=(stats[x].get("contrast_observed_minus_null_median") for x in PHASES)
 require(_finite(a) and _finite(b),"Contraste externo inválido")
 return a*b>0
def _paired(stats,key):return _direction(stats) and max(_p_pair(stats,key))<=.05
def _interval(stats,key):
 for phase in PHASES:
  x=stats[phase].get(key);require(isinstance(x,list) and len(x)==2 and all(_prob(y) for y in x) and x[0]<=x[1],"Intervalo externo inválido")
 return _direction(stats) and max(stats[phase][key][1] for phase in PHASES)<=.05
def semantic_repeat_key(definition,control,scope):
 # Names, descriptive prose and Monte Carlo budget are not experimental identity.
 # New seed/more controls on the same source and statistic do not form new external validation.
 contract={k:definition[k] for k in ("method","features","param")}
 return digest(["mrc-retrospective-semantic-v1",contract,control,scope["source_data_sha256"],scope["partitions"]])
def _summary(bundle):
 require(set(bundle)=={"schema","project","source_scope","documents","receipts","conclusions","audit_id"},"Campos do pacote externo inválidos")
 require(bundle["schema"]==SCHEMA and bundle["project"]=="mega","Contrato/projeto externo inválido")
 require(bundle["audit_id"]==digest({k:v for k,v in bundle.items() if k!="audit_id"}),"Identidade do pacote divergente")
 docs=bundle["documents"];require(isinstance(docs,dict) and set(docs)==set(DOCUMENTS),"Documentação externa incompleta")
 plan,proof,verification,planb,proofb,verificationb=(unblob(docs[n]) for n in DOCUMENTS)
 require(plan["contract_sha256"]==digest({k:v for k,v in plan.items() if k!="contract_sha256"}) and planb["plan_sha256"]==digest({k:v for k,v in planb.items() if k!="plan_sha256"}),"Plano externo divergente")
 require(plan["revision"]=="036-frozen-retrospective-r1" and planb["revision"]=="036b-fair-uniform-all-structural-r1","Revisão externa desconhecida")
 require(planb["parent_contract_sha256"]==plan["contract_sha256"]==proof["contract_sha256"]==proofb["parent_contract_sha256"] and planb["plan_sha256"]==proofb["plan_sha256"],"Cadeia de planos divergente")
 require(plan["partitions"]=={"descoberta":[1,2019],"validacao":[2020,2559]} and planb["partitions"]==plan["partitions"] and plan["reserve_locked"] is True and plan["no_forecast"] is True and plan["validation_already_consulted"] is True and _sealed(planb) and _sealed(proof) and _sealed(proofb),"Escopo temporal/prospectivo externo inválido")
 require(plan["data_sha256"]==planb["source_sha256"] and SHA.fullmatch(plan["data_sha256"]),"Fonte externa divergente")
 scope={"source_data_sha256":plan["data_sha256"],"partitions":plan["partitions"],"validation_already_consulted":True,"reserve_locked":True,"forecast":False,"native_execution":False,"origin":"external_isolated_retrospective_runner","raw_controls_included":False,"control_arrays_verified_before_export":True}
 require(bundle["source_scope"]==scope,"Escopo declarado divergente")
 family={x["key"]:x["definition"] for x in plan["family"]};struct={k for k,v in family.items() if v["null"]=="columns"}
 require(len(family)==43 and len(struct)==13 and set(planb["keys"])==struct and len(planb["keys"])==13,"Família congelada alterada")
 require(plan["replicates_per_unit"]==planb["control_replicates"]==3999 and plan["family_correction_n"]==60 and planb["family_size"]==13 and planb["conservative_original_family_size"]==60,"Orçamento/correção divergentes")
 expected={("R36",k+"-"+phase) for k in family for phase in PHASES}|{("R36B",k+"-"+phase) for k in struct for phase in PHASES}
 by={};raw_by={};sources={"descoberta":plan["source_discovery"],"validacao":plan["source_validation"]}
 require(isinstance(bundle["receipts"],list) and len(bundle["receipts"])==112,"Contagem externa divergente")
 for item in bundle["receipts"]:
  require(isinstance(item,dict) and set(item)=={"round","unit","blob"},"Recibo externo inválido")
  key=(item["round"],item["unit"]);require(key in expected and key not in by,"Recibo duplicado/desconhecido")
  data=unblob(item["blob"]);r,u=key;k,phase=u.split("-")
  require(data["protocol"]==k and data["phase"]==phase and data.get("unit",data.get("name"))==u and _sealed(data),"Contrato de recibo externo divergente")
  require(data["source"]==sources[phase] and data["source"]["reserved_values_parsed"]==0 and data["source"]["first"]==scope["partitions"][phase][0] and data["source"]["last"]==scope["partitions"][phase][1],"Fonte de recibo divergente")
  for h in (data["checkpoint_sha256"],data["stats"]["control_values_sha256"]):require(isinstance(h,str) and SHA.fullmatch(h),"SHA de controles externo inválido")
  require(data["stats"]["null_replicates"]==3999 and _prob(data["stats"]["p_rank_two_sided"]) and _finite(data["stats"]["observed"]),"Contagem/estatística externa inválida")
  if r=="R36":
   require(data["contract_sha256"]==plan["contract_sha256"] and data["r35_result_sha256"]==plan["prior_r35_receipts"][u]["result_sha256"] and data["r35_observed_unchanged"] is True and data["control"]==family[k]["null"],"Recibo R36 não vinculado")
  else:
   require(data["plan_sha256"]==planb["plan_sha256"] and data["control"]=="uniform_without_replacement" and data["observed_same_as_r35_and_r36"] is True,"Recibo R36B não vinculado")
  by[key]=data;raw_by[key]=item["blob"]["sha256"]
 require(set(by)==expected,"Há recibos faltantes")
 for (r,u),data in by.items():
  if r=="R36B":require(data["r36_original_control_sha256"]==raw_by[("R36",u)] and data["stats"]["observed"]==by[("R36",u)]["stats"]["observed"],"Contraprova uniforme não preserva estatística")
 for rr,pr,v,n,controls in (("R36",proof,verification,86,343914),("R36B",proofb,verificationb,26,103974)):
  hashes={u:h for (r,u),h in raw_by.items() if r==rr}
  require(pr["receipt_hashes"]==hashes and pr["units"]==n and pr["controls"]==controls,"Manifesto de recibos externo divergente")
  require(v["all_receipt_hashes_verified"] is True and v["receipts"]==n and v["controls"]==controls and v["status_percent"]==100 and v["proof_sha256"]==docs[rr+"-proof"]["sha256"],"Verificação exportada divergente")
 require(verificationb["source_r36_receipts_and_observed_values_verified"] is True,"Cadeia uniforme não verificada")
 findings=[];primary_corrected=primary_upper=uniform_raw=uniform13=uniform60=uniform_upper=not_replicated=0
 for key,defn in sorted(family.items()):
  stats={p:by[("R36",key+"-"+p)]["stats"] for p in PHASES}
  pc=_paired(stats,"p_bonferroni");pu=_interval(stats,"p_bonferroni_mc_interval");primary_corrected+=pc;primary_upper+=pu
  comparisons=[{"round":"R36","control":defn["null"],"point_corrected_both_consistent":pc,"mc_upper_corrected_both_consistent":pu,"raw_p":list(_p_pair(stats,"p_rank_two_sided")),"receipt_hashes":[raw_by[("R36",key+"-"+p)] for p in PHASES],"repeat_key":semantic_repeat_key(defn,defn["null"],scope),"controls":7998}]
  if key in struct:
   st={p:by[("R36B",key+"-"+p)]["stats"] for p in PHASES}
   raw=_paired(st,"p_rank_two_sided");c13=_paired(st,"p_bonferroni_secondary_13");c60=_paired(st,"p_bonferroni");up=_interval(st,"p_bonferroni_secondary_13_mc_interval");uniform_raw+=raw;uniform13+=c13;uniform60+=c60;uniform_upper+=up;not_replicated+=pc and not c13
   comparisons.append({"round":"R36B","control":"uniform_without_replacement","raw_both_consistent":raw,"point_corrected_both_consistent":c13,"mc_upper_corrected_both_consistent":up,"raw_p":list(_p_pair(st,"p_rank_two_sided")),"receipt_hashes":[raw_by[("R36B",key+"-"+p)] for p in PHASES],"repeat_key":semantic_repeat_key(defn,"uniform_without_replacement",scope),"controls":7998})
   state="associação estrutural não reproduzida sob uniforme" if pc and not c13 else "sem diferença replicada sob uniforme"
  else:state="sem evidência corrigida nas partições consultadas" if not pu else "resultado não promovido; nova avaliação necessária"
  findings.append({"protocol":key,"title":defn["title"],"native_recipe_id":"mega-retro-035-"+key,"native_r35_result_sha256":[plan["prior_r35_receipts"][key+"-"+p]["result_sha256"] for p in PHASES],"state":state,"comparisons":comparisons,"scope":"auditoria externa retrospectiva; não é resultado nativo","promoted":False,"advice":ADVICE})
 require((primary_corrected,primary_upper)==(proof["bonferroni_both_consistent"],proof["bonferroni_both_mc_upper_consistent"]),"Conclusão R36 divergente")
 require((uniform_raw,uniform13,uniform60,uniform_upper,not_replicated)==(proofb["uniform_raw_both_consistent"],proofb["uniform_secondary13_corrected_consistent"],proofb["uniform_conservative60_corrected_consistent"],proofb["uniform_secondary13_mc_upper_consistent"],proofb["primary_structural_not_replicated_under_uniform"]),"Conclusão R36B divergente")
 # This v1 endpoint only admits the specific, negative frozen round, not arbitrary positive findings.
 require((primary_corrected,primary_upper,uniform_raw,uniform13,uniform60,uniform_upper,not_replicated)==(6,0,0,0,0,0,6),"Resultado não corresponde à auditoria negativa R36/R36B")
 conclusions={"protocols_r36":43,"protocols_r36b":13,"receipts":112,"controls":447888,"structural_point_corrected":primary_corrected,"structural_not_replicated_uniform":not_replicated,"r36_mc_upper_corrected":primary_upper,"uniform_raw_replicated":uniform_raw,"uniform_corrected_13":uniform13,"uniform_corrected_60":uniform60,"uniform_mc_upper_corrected":uniform_upper,"minimum_uniform_raw_p":min(x["stats"]["p_rank_two_sided"] for (r,u),x in by.items() if r=="R36B"),"conclusion":CONCLUSION,"advice":ADVICE,"promoted":False,"native_execution":False,"neural_training":False}
 return scope,conclusions,findings

def validate_bundle(raw):
 require(isinstance(raw,bytes) and 0<len(raw)<=MAX_BUNDLE,"Audit source too large")
 package=json.loads(raw.decode("utf-8-sig"));scope,conclusions,findings=_summary(package)
 require(package["conclusions"]==conclusions,"Conclusões declaradas não conferem")
 return {"audit_id":package["audit_id"],"source_sha256":sha(raw),"source_scope":scope,"conclusions":conclusions,"findings":findings,"verification":"SHA do documento e de 112 recibos embutidos; os controles brutos agregados foram conferidos na exportação e referenciados por SHA, não recalculados pelo MRC."}

@lru_cache(maxsize=8)
def _read_cached(path,expected_sha,mtime,size):
 raw=Path(path).read_bytes();require(sha(raw)==expected_sha,"SHA da fonte registrada divergente")
 return validate_bundle(raw)
def registered(e,pid):
 if pid!="mega":return {"audits":[],"issues":[]}
 audits=[];issues=[];seen=set();root=(e.HOME/"fontes"/pid).resolve()
 for item in e.projetos.sources(e,pid):
  if not item["name"].startswith(PREFIX):continue
  try:
   require(item["ext"]=="json" and SHA.fullmatch(item["digest"]),"Metadado de fonte inválido")
   path=(root/(item["digest"]+".json")).resolve();require(path.is_relative_to(root),"Fonte fora do projeto")
   st=path.stat();require(st.st_size==item["size"] and 0<st.st_size<=MAX_BUNDLE,"Tamanho de fonte divergente")
   audit=_read_cached(str(path),item["digest"],st.st_mtime_ns,st.st_size)
   if audit["audit_id"] in seen:continue
   seen.add(audit["audit_id"]);audits.append(audit)
  except Exception as ex:issues.append({"tipo":"auditoria externa não verificada","fonte":item.get("digest"),"reason":type(ex).__name__})
 return {"audits":audits,"issues":issues}
def advisory(e,pid,repeat_key):
 require(isinstance(repeat_key,str) and SHA.fullmatch(repeat_key),"Chave semântica inválida")
 for audit in registered(e,pid)["audits"]:
  for f in audit["findings"]:
   for c in f["comparisons"]:
    if c["repeat_key"]==repeat_key:return {"already_audited":True,"audit_id":audit["audit_id"],"protocol":f["protocol"],"control":c["control"],"state":f["state"],"advice":ADVICE,"blocked":False,"promotion":False}
 return {"already_audited":False,"blocked":False,"promotion":False}

