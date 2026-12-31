"""Read-only verification of external evidence tied to exact archived recipes.
Never edits native ledger, promotes candidates, or reads result payloads for forecasting.
"""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path
from auditoria_recibos import recipe_integrity
MAX_METADATA_BYTES=32*1024*1024
SAFE_ID=re.compile(r'^[a-z0-9_-]{1,80}$');SAFE_FILE=re.compile(r'^stage-[0-9]{2}\.json$');HEX=re.compile(r'^[a-fA-F0-9]{64}$')
def unique_keys(pairs):
 result={}
 for k,v in pairs:
  if k in result:raise ValueError('duplicate_json_key')
  result[k]=v
 return result
def invalid_constant(v):raise ValueError('nonfinite_json')
def load_bytes(p):
 if not p.is_file():raise ValueError('not_regular_file')
 with p.open('rb') as f:raw=f.read(MAX_METADATA_BYTES+1)
 if len(raw)>MAX_METADATA_BYTES:raise ValueError('metadata_too_large')
 return raw,json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique_keys,parse_constant=invalid_constant)
def load(p):return load_bytes(p)[1]
def safe(base,rel):
 base=Path(base).resolve(strict=True);p=base/rel;resolved=p.resolve(strict=False)
 if not resolved.is_relative_to(base):raise ValueError('outside_root')
 for x in (p,*p.parents):
  if x==base:break
  if x.is_symlink() or (hasattr(x,'is_junction') and x.is_junction()):raise ValueError('redirected_path')
 return resolved

def attach_external(audit,project_dir,external_root,allowed_root):
 project_dir=Path(project_dir).resolve(strict=True);ar=Path(allowed_root).resolve(strict=True);ex=Path(external_root)
 if not ex.is_absolute():ex=ar/ex
 try:
  if any(x.is_symlink() or (hasattr(x,'is_junction') and x.is_junction()) for x in (ex,*ex.parents)):raise ValueError('redirected_root')
  resolved=ex.resolve(strict=False);ex=safe(ar,resolved.relative_to(ar))
 except (ValueError,OSError):return {**audit,'external_evidence':{'state':'unsafe_root','verified_candidate_stages':0}}
 counts={'state':'read_only','verified_candidate_stages':0,'originals_with_evidence':0,'rejected_proofs':0,'pending_without_external':0,'native_completion_claim':False};result={**audit,'records':[dict(x) for x in audit.get('records',[])],'external_evidence':counts}
 for rec in result['records']:
  rid=rec.get('recipe_id');native_pending=max(0,int(rec.get('total',0))-int(rec.get('verified',0)));ext=[];rec['externally_verified_candidate_stages']=ext
  if rec.get('archived') and isinstance(rid,str) and SAFE_ID.fullmatch(rid) and ex.is_dir():
   try:
    folder=safe(ex,Path(rid));proof=safe(folder,Path('proof.json')) if folder.is_dir() else None
    if proof is not None and proof.is_file():
     recipe=load(safe(project_dir,Path('recipes')/(rid+'.json')));q=load(proof);sha=recipe['sha256'];stage_ids={s['id'] for s in recipe['stages']};unverified={s['id'] for s in rec.get('stages',[]) if s.get('state')!='verified'}
     native_stages=rec.get('stages',[])
     if (not recipe_integrity(recipe) or recipe.get('id')!=rid or rec.get('recipe_sha256')!=sha
         or rec.get('state')=='invalid_recipe_contract' or len(native_stages)!=len(stage_ids)
         or {s.get('id') for s in native_stages}!=stage_ids or rec.get('total')!=len(stage_ids)
         or sum(s.get('state')=='verified' for s in native_stages)!=rec.get('verified')):
      raise ValueError('native_recipe_contract_mismatch')
     if q.get('recipe_id')!=rid or q.get('recipe_sha256')!=sha or q.get('native_completed') is not False or not isinstance(sha,str) or not HEX.fullmatch(sha):raise ValueError('recipe_contract')
     seen=set();items=[]
     for item in q.get('receipts',[]):
      sid=item.get('stage_id');name=item.get('artifact');hash0=item.get('artifact_sha256')
      if sid not in stage_ids or sid in seen or not isinstance(name,str) or not SAFE_FILE.fullmatch(name) or not isinstance(hash0,str) or not HEX.fullmatch(hash0):raise ValueError('external_receipt_contract')
      seen.add(sid);p=safe(folder,Path(name));raw,v=load_bytes(p)
      if hashlib.sha256(raw).hexdigest().lower()!=hash0.lower() or v.get('recipe_id')!=rid or v.get('recipe_sha256')!=sha or v.get('stage_id')!=sid or v.get('native_completed') is not False or v.get('status')!='external_evidence_candidate':raise ValueError('external_artifact_mismatch')
      if sid in unverified:items.append(sid)
     if len(items)>native_pending:raise ValueError('external_count_mismatch')
     ext.extend(sorted(items));counts['verified_candidate_stages']+=len(ext);counts['originals_with_evidence']+=bool(ext)
   except (OSError,ValueError,KeyError,TypeError,AttributeError):counts['rejected_proofs']+=1;ext.clear()
  if rec.get('archived'):counts['pending_without_external']+=native_pending-len(ext)
 return result
