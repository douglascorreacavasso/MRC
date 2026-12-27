'''Bounded format adaptation; never invents mathematical semantics or future predictions.'''
import json,math,re,hashlib,copy,random,sqlite3
from pathlib import Path
from contextlib import closing
OPS={'frequencia','binomial','hipergeometrica'}
STRATEGIES=('unwrap_container','combo_list','wrap_single','bind_explicit_scope','unwrap_task','operation_key','operation_alias','field_alias','numeric_strings','json_array')
KEYS={'frequency':'frequencia','frequência':'frequencia','hypergeometric':'hipergeometrica','hipergeométrica':'hipergeometrica','binomial':'binomial'}
FIELDS={'values':'valores','threshold':'limiar','minimum':'minimo','probability':'p','population':'populacao','successes':'favoraveis','name':'nome'}
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def walk(x,fn):
 if isinstance(x,dict):return fn({k:walk(v,fn) for k,v in x.items()})
 if isinstance(x,list):return [walk(v,fn) for v in x]
 return x
def rename(x,mapping):
 if not isinstance(x,dict):return x
 out={}
 for k,v in x.items():
  target=mapping.get(k,k)
  if target in out and out[target]!=v:return x
  out[target]=v
 return out
def transform(name,x,selected):
 if name=='unwrap_container':
  if isinstance(x,dict) and len(x)==1 and next(iter(x)) in ('calculations','calculos','tasks','tarefas'):return next(iter(x.values()))
 if name=='combo_list':
  if isinstance(x,list) and x and all(isinstance(a,dict) and set(a)=={'combination_id','tasks'} and isinstance(a['combination_id'],str) for a in x):
   ids=[a['combination_id'] for a in x]
   if len(set(ids))==len(ids):return {a['combination_id']:a['tasks'] for a in x}
 if name=='wrap_single':
  if isinstance(x,dict) and set(x)==set(selected) and any(isinstance(v,dict) for v in x.values()):return {k:[v] if isinstance(v,dict) else v for k,v in x.items()}
 if name=='bind_explicit_scope':
  # No implicit binding to multiple combinations.
  if len(selected)==1 and isinstance(x,list) and x and all(isinstance(v,dict) for v in x):return {selected[0]:x}
  if len(selected)==1 and isinstance(x,dict) and any(k in x for k in ('operacao','operation','op','tipo')):return {selected[0]:[x]}
 if name=='unwrap_task':
  return walk(x,lambda z:next(iter(z.values())) if len(z)==1 and next(iter(z)) in ('task','calculo','tarefa') and isinstance(next(iter(z.values())),dict) else z)
 if name=='operation_key':return walk(x,lambda z:rename(z,{'operation':'operacao','op':'operacao','tipo':'operacao'}))
 if name=='operation_alias':
  def fn(z):
   op=z.get('operacao')
   if isinstance(op,str) and op.casefold() in KEYS:return {**z,'operacao':KEYS[op.casefold()]}
   return z
  return walk(x,fn)
 if name=='field_alias':return walk(x,lambda z:rename(z,FIELDS))
 if name=='numeric_strings':
  def num(v):
   if isinstance(v,str) and re.fullmatch(r'[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?',v):
    a=float(v)
    if math.isfinite(a):return int(v) if re.fullmatch(r'[-+]?\d+',v) else a
   return v
  def fn(z):
   return {k:([num(a) for a in v] if isinstance(v,list) else num(v)) if k in ('n','minimo','p','populacao','favoraveis','limiar','valores') else v for k,v in z.items()}
  return walk(x,fn)
 if name=='json_array':
  def fn(z):
   if isinstance(z.get('valores'),str):
    try:
     a=json.loads(z['valores'])
     if isinstance(a,list) and len(a)<=100000:return {**z,'valores':a}
    except (ValueError,TypeError):pass
   return z
  return walk(x,fn)
 return x
def material(stage):
 for key in ('formalization','calculations'):
  if key in stage:return stage[key],'explicit '+key
 for key in ('hint','description'):
  x=stage.get(key,'')
  if isinstance(x,str) and x.startswith('JSON:'):
   try:return json.loads(x[5:]),'explicit JSON '+key
   except ValueError:return None,'invalid JSON'
 for key in ('hint','description'):
  x=stage.get(key,'')
  if not isinstance(x,str):continue
  if x.startswith('EXACT:'):
   import ast
   try:
    node=ast.parse(x[6:].strip(),mode='eval').body
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in OPS and not node.args and all(k.arg is not None for k in node.keywords):
     keys=[k.arg for k in node.keywords]
     if len(set(keys))==len(keys):
      return {'operacao':node.func.id,**{k.arg:ast.literal_eval(k.value) for k in node.keywords}},'explicit exact call'
   except (SyntaxError,ValueError,TypeError,MemoryError):return None,'invalid exact call'
 return None,'no explicit structured calculation'
def validate(e,x,selected):
 if not isinstance(x,dict) or set(x)!=set(selected):raise ValueError('combination mapping incomplete or ambiguous')
 count=0
 for k in selected:
  if not isinstance(x[k],list) or not x[k]:raise ValueError('task list missing')
  count+=len(x[k])
  for t in x[k]:
   if not isinstance(t,dict) or t.get('operacao') not in OPS:raise ValueError('exact operator not explicit among admitted operations')
   e.validate_task(t)
 if count>32:raise ValueError('task bound')
 return count
def features(x):
 if x is None:return [0.]*16
 z=canon(x);d=isinstance(x,dict);l=isinstance(x,list)
 return [float(d),float(l),float(d and len(x)==1 and next(iter(x)) in ('tasks','calculations','calculos','tarefas')),float(l and bool(x) and isinstance(x[0],dict) and 'combination_id' in x[0]),float(d and any(isinstance(v,dict) for v in x.values())),float(l and bool(x) and all(isinstance(v,dict) and 'combination_id' not in v for v in x)),float(any(k in z for k in ('"task"','"tarefa"','"calculo"'))),float(any(k in z for k in ('"operation"','"op"','"tipo"'))),float(any(k in z for k in ('"frequency"','"hypergeometric"','"frequência"'))),float(any('"' + k + '"' in z for k in FIELDS)),float(bool(re.search(r':\s*"[-+]?\d',z))),float('"valores":"' in z and '[' in z),float(d and any(k in x for k in ('operacao','operation','op','tipo'))),float(d and any(isinstance(v,list) for v in x.values())),float('"operacao"' in z),float('"valores"' in z)]
def score(model,x,i):
 if not model:return .5
 a=features(x);h=[math.tanh(sum(w*v for w,v in zip(row,a))+b) for row,b in zip(model['w1'],model['b1'])]
 values=[sum(w*v for w,v in zip(row,h))+b for row,b in zip(model['w2'],model['b2'])]
 m=max(values);v=[math.exp(z-m) for z in values];return v[i]/sum(v)
def get_model():
 import sys
 p=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))/'formalization_model.json'
 if not p.is_file():return None
 d=json.loads(p.read_text('utf8'));h=d.pop('sha256')
 if digest(d)!=h or d.get('architecture')!=[16,16,10] or d.get('validated_ranking') is not True:return None
 return d
def log(out,receipt):
 p=Path(out);p.mkdir(parents=True,exist_ok=True)
 with closing(sqlite3.connect(p/'formalization_experience.sqlite3')) as c,c:
  c.execute('CREATE TABLE IF NOT EXISTS attempts(id TEXT PRIMARY KEY,source_sha TEXT NOT NULL,payload TEXT NOT NULL)')
  v=canon(receipt);i=digest(receipt);c.execute('INSERT OR IGNORE INTO attempts VALUES(?,?,?)',(i,receipt['source_sha'],v))
def remembered_paths(out,x):
 if out is None:return []
 db=Path(out)/'formalization_experience.sqlite3'
 if not db.is_file():return []
 try:
  with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)) as c:
   rs=c.execute('SELECT payload FROM attempts ORDER BY rowid DESC LIMIT 512').fetchall()
  paths=[]
  for (raw,) in rs:
   v=json.loads(raw);p=v.get('winning_path',[])
   if v.get('outcome')=='formalized' and v.get('input_features')==features(x) and p and all(k in STRATEGIES for k in p) and p not in paths:paths.append(p)
  return paths[:8]
 except (sqlite3.Error,OSError,ValueError):return []
def attempt(e,stage,selected,out=None,model=None):
 selected=sorted(selected);raw,origin=material(stage);model=model if model is not None else get_model();source=digest([stage,selected]);trials=[];seen=set();q=[];winning_path=[];experience_reused=False
 if raw is not None:
  try:validate(e,raw,selected);winner=raw
  except (ValueError,KeyError,TypeError):winner=None
 else:winner=None
 # All ten strategies examined even if the initial input is absent or already valid.
 for i,name in enumerate(STRATEGIES):
  z=transform(name,raw,selected);changed=raw is not None and z!=raw
  item={'strategy':name,'path':[name],'changed':changed,'candidate_sha':digest(z) if changed else None,'state':'no_new_variant'}
  if changed and digest(z) not in seen:
   seen.add(digest(z));q.append((z,[name]));item['state']='candidate'
  trials.append(item)
 if winner is None:
  for path in remembered_paths(out,raw):
   z=raw
   for name in path:z=transform(name,z,selected)
   try:
    validate(e,z,selected);winner=z;winning_path=path;experience_reused=True;trials.append({'path':path,'state':'validated_memory','candidate_sha':digest(z)});break
   except (ValueError,KeyError,TypeError) as ex:trials.append({'path':path,'state':'memory_rejected','reason':str(ex)[:160]})
 if winner is None:
  # Bounded compositional generator; ranking changes order, never validation or semantics.
  q.sort(key=lambda z:-score(model,raw,STRATEGIES.index(z[1][0])))
  while q and len(trials)<256:
   z,path=q.pop(0)
   try:
    validate(e,z,selected);winner=z;winning_path=path;trials.append({'path':path,'state':'validated','candidate_sha':digest(z)});break
   except (ValueError,KeyError,TypeError) as ex:trials.append({'path':path,'state':'invalid','reason':str(ex)[:160],'candidate_sha':digest(z)})
   if len(path)>=10:continue
   for i in sorted(range(10),key=lambda i:-score(model,z,i)):
    nxt=transform(STRATEGIES[i],z,selected)
    if nxt==z:continue
    h=digest(nxt)
    if h in seen:continue
    seen.add(h);q.append((nxt,path+[STRATEGIES[i]]))
    if len(seen)>=256:break
 receipt={'source_sha':source,'source_scope':origin,'input_features':features(raw),'winning_path':winning_path,'experience_reused':experience_reused,'strategies_examined':10,'unique_variants':len(seen),'attempts':trials,'model_used':bool(model),'outcome':'formalized' if winner is not None else 'skipped','reason':None if winner is not None else 'No explicit semantically preserved validated task after bounded variants','exhausted':winner is None and not q,'bound_reached':winner is None and bool(q),'bound':256,'promotion_allowed':False}
 if out is not None:log(out,receipt)
 return winner,receipt
