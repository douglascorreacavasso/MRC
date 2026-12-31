"""Auditoria genérica somente leitura de recibos de estágios.
Não executa operadores, não reabre reservas, não promove receitas nem escreve no ledger.
"""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path
from collections import Counter

SUCCESS = {'complete', 'completed', 'done'}
HEX = re.compile(r'^[0-9a-f]{64}$', re.I)
RECEIPT_NAME = re.compile(r'^receipt-(\d+)\.json$')

def recovery_action(state):
    if state=='verified': return 'preserve_verified_artifact'
    if state in ('missing_receipt','missing_artifact','checksum_mismatch','unreadable_artifact','missing_artifact_proof'): return 'seek_existing_verifiable_evidence'
    if state in ('receipt_contract_mismatch','recipe_revision_mismatch'): return 'reconcile_original_contract'
    if state=='unsafe_artifact_path': return 'isolate_artifact_and_review_provenance'
    return 'resolve_original_prerequisites'

def load_json(path):
    with path.open(encoding='utf-8-sig') as f:
        return json.load(f)

def recipe_integrity(recipe):
    """Same canonical digest used when the native receipt recipe is frozen."""
    try:
        sha=recipe['sha256']
        body={k:v for k,v in recipe.items() if k!='sha256'}
        raw=json.dumps(body,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        ids=[s['id'] for s in recipe['stages']]
        return (isinstance(sha,str) and HEX.fullmatch(sha) is not None
                and hashlib.sha256(raw).hexdigest()==sha.lower()
                and bool(ids) and all(isinstance(i,str) and i for i in ids)
                and len(set(ids))==len(ids))
    except (KeyError,ValueError,TypeError,AttributeError):
        return False

def safe_inside(root, path):
    root = root.resolve(strict=True)
    raw = path if path.is_absolute() else root / path
    resolved = raw.resolve(strict=False)
    if not resolved.is_relative_to(root):
        raise ValueError('outside_root')
    for part in (raw, *raw.parents):
        if part == root: break
        if part.is_symlink() or (hasattr(part, 'is_junction') and part.is_junction()):
            raise ValueError('redirected_path')
    return resolved

def hash_file(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def artifact_state(receipt, allowed_root, run_dir):
    name = receipt.get('result_file') or receipt.get('file')
    sha = receipt.get('result_sha256') or receipt.get('file_sha256')
    if not isinstance(name, str) or not isinstance(sha, str) or not HEX.fullmatch(sha):
        return 'missing_artifact_proof'
    p = Path(name)
    if not p.is_absolute(): p = run_dir / p
    try:
        p = safe_inside(run_dir, p)
        p = safe_inside(allowed_root, p)
    except (ValueError, OSError): return 'unsafe_artifact_path'
    if not p.is_file(): return 'missing_artifact'
    try: return 'verified' if hash_file(p).lower() == sha.lower() else 'checksum_mismatch'
    except OSError: return 'unreadable_artifact'

def audit_run(run_dir, allowed_root, expected_recipe):
    run_dir = safe_inside(allowed_root, run_dir)
    run = load_json(safe_inside(allowed_root, run_dir / 'run.json'))
    rid, sha = expected_recipe.get('id'), expected_recipe.get('sha256')
    stages = expected_recipe.get('stages', [])
    ids = [stage.get('id') for stage in stages]
    if not isinstance(sha,str) or not HEX.fullmatch(sha) or not ids or any(not isinstance(i,str) for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('invalid_stage_contract')
    if not recipe_integrity(expected_recipe):
        return {'recipe_id':rid,'recipe_sha256':sha,'state':'invalid_recipe_contract','total':len(ids),'verified':0,'stages':[{'id':i,'state':'invalid_recipe_contract'} for i in ids],'scientific_validation_claim':False}
    if run.get('recipe_id') != rid or run.get('recipe_sha256') != sha:
        return {'recipe_id':rid,'state':'recipe_revision_mismatch','total':len(ids),'verified':0,'stages':[{ 'id':i,'state':'recipe_revision_mismatch'} for i in ids], 'scientific_validation_claim':False}
    latest={}; anomalies=Counter()
    for f in sorted(run_dir.glob('receipt-*.json'), key=lambda p:int(RECEIPT_NAME.fullmatch(p.name).group(1)) if RECEIPT_NAME.fullmatch(p.name) else -1):
        if not RECEIPT_NAME.fullmatch(f.name):continue
        try: receipt=load_json(safe_inside(allowed_root,f))
        except (ValueError,OSError,TypeError): anomalies['unreadable_receipt']+=1;continue
        sid=receipt.get('stage') if isinstance(receipt,dict) else None
        if not isinstance(sid,str) or sid not in ids: anomalies['unknown_stage']+=1;continue
        latest[sid]=receipt
    items=[]
    for stage in stages:
        sid=stage['id']; r=latest.get(sid); state='missing_receipt'; terminal=None
        if r is not None:
            terminal=r.get('status')
            if r.get('recipe_sha256')!=sha or r.get('operator')!=stage.get('operator'): state='receipt_contract_mismatch'
            elif terminal not in SUCCESS:state='blocked_or_skipped' if terminal in ('blocked','skipped','failed','error','awaiting_inputs') else 'not_completed'
            else:state=artifact_state(r,allowed_root,run_dir)
        items.append({'id':sid,'state':state,'receipt_status':terminal,'recovery_action':recovery_action(state)})
    counts=Counter(x['state'] for x in items); verified=counts['verified']
    state='all_artifacts_verified' if verified==len(ids) and not anomalies and run.get('state') in SUCCESS else 'original_incomplete'
    return {'recipe_id':rid,'state':state,'source_run':run.get('id'),'reported_run_state':run.get('state'),'total':len(ids),'verified':verified,'counts':dict(counts),'anomalies':dict(anomalies),'stages':items,'scientific_validation_claim':False}

def audit_project(project_dir, allowed_root):
    project_dir=safe_inside(allowed_root,project_dir)
    archive_file=project_dir/'archived_recipes.json'; archived=load_json(safe_inside(allowed_root,archive_file)).get('entries',{}) if archive_file.is_file() else {}
    recipes={}
    for p in (project_dir/'recipes').glob('*.json'):
        r=load_json(safe_inside(allowed_root,p)); recipes[r['id']]=r
    latest={}
    for p in (project_dir/'runs').glob('*/run.json'):
        r=load_json(safe_inside(allowed_root,p)); rid=r.get('recipe_id')
        if rid not in recipes or r.get('recipe_sha256')!=recipes[rid].get('sha256'):continue
        key=(str(r.get('updated','')),str(r.get('id','')))
        if rid not in latest or key>latest[rid][0]:latest[rid]=(key,p.parent)
    audits=[]
    for rid,recipe in sorted(recipes.items()):
        if not recipe_integrity(recipe):
            x={'recipe_id':rid,'state':'invalid_recipe_contract','total':len(recipe.get('stages',[])),'verified':0,'stages':[{'id':s.get('id'),'state':'invalid_recipe_contract','recovery_action':'reconcile_original_contract'} for s in recipe.get('stages',[])],'scientific_validation_claim':False}
        elif rid in latest:x=audit_run(latest[rid][1],allowed_root,recipe)
        else:x={'recipe_id':rid,'state':'no_current_run','total':len(recipe.get('stages',[])),'verified':0,'stages':[{'id':s.get('id'),'state':'no_current_run','recovery_action':'resolve_original_prerequisites'} for s in recipe.get('stages',[])],'scientific_validation_claim':False}
        x['recipe_sha256']=recipe.get('sha256')
        x['archived']=rid in archived
        x['alternatives_do_not_replace_original']=bool(x['archived'])
        audits.append(x)
    return {'recipe_count':len(audits),'active_count':sum(not a['archived'] for a in audits),'archived_count':sum(a['archived'] for a in audits),'active_states':dict(Counter(a['state'] for a in audits if not a['archived'])),'archived_states':dict(Counter(a['state'] for a in audits if a['archived'])),'records':audits,'read_only':True,'scientific_validation_claim':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project-dir',required=True,type=Path);p.add_argument('--allowed-root',required=True,type=Path);p.add_argument('--summary',action='store_true');args=p.parse_args()
    out=audit_project(args.project_dir,args.allowed_root)
    if args.summary:out.pop('records',None)
    print(json.dumps(out,ensure_ascii=True,sort_keys=True))
