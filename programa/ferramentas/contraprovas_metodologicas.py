"""Controles estatísticos sintéticos. Não lê dados de loteria, não gera palpites,
não usa resultados futuros, não escolhe estratégias, não modifica receitas.
Cada lote usa uma semente independente, estado atômico e recibo verificável.
"""
from __future__ import annotations
import json, pathlib, hashlib, math, random, argparse, os

VERSION=1
N=43
TOTAL=4000
CHUNK=250
ALPHA=.05
SCENARIOS=[
 {'id':'controle_independencia','family_rho':0.,'split_rho':0.,'shift':0.},
 {'id':'dependencia_entre_testes','family_rho':.75,'split_rho':0.,'shift':0.},
 {'id':'contaminacao_entre_particoes','family_rho':0.,'split_rho':.7,'shift':0.},
 {'id':'dependencia_e_contaminacao','family_rho':.75,'split_rho':.7,'shift':0.},
 {'id':'controle_positivo_efeito_conhecido','family_rho':0.,'split_rho':0.,'shift':3.},
]
FIELDS=('replicates','nominal_pairs_total','corrected_pairs_total','at_least_one_nominal_pair','at_least_one_corrected_pair','at_least_six_nominal_pairs','known_effect_pair_detected')

def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(obj):return hashlib.sha256(canonical(obj).encode()).hexdigest()
CONTRACT=digest({'version':VERSION,'n':N,'total':TOTAL,'chunk':CHUNK,'alpha':ALPHA,'scenarios':SCENARIOS})
def pvalue(z):return math.erfc(abs(z)/math.sqrt(2.))
def simulate(s,offset,amount):
 rng=random.Random(int(digest([CONTRACT,s['id'],offset])[:16],16));out={k:0 for k in FIELDS};out['replicates']=amount
 fr,sr=s['family_rho'],s['split_rho'];fs,fi=math.sqrt(fr),math.sqrt(1-fr);sn=math.sqrt(1-sr*sr)
 for _ in range(amount):
  g1,g2=rng.gauss(0,1),rng.gauss(0,1);g2=sr*g1+sn*g2;nom=corr=0
  for i in range(N):
   e1,e2=rng.gauss(0,1),rng.gauss(0,1);e2=sr*e1+sn*e2;shift=s['shift'] if i==0 else 0.;a=pvalue(fs*g1+fi*e1+shift);b=pvalue(fs*g2+fi*e2+shift);nom+=a<ALPHA and b<ALPHA;hit=a<ALPHA/N and b<ALPHA/N;corr+=hit
   if i==0 and s['shift'] and hit:out['known_effect_pair_detected']+=1
  out['nominal_pairs_total']+=nom;out['corrected_pairs_total']+=corr;out['at_least_one_nominal_pair']+=nom>0;out['at_least_one_corrected_pair']+=corr>0;out['at_least_six_nominal_pairs']+=nom>=6
 return out

def atomic(path,state):
 t=path.with_name(path.name+'.pending');assert not t.exists();t.write_text(canonical(state),encoding='utf-8');os.replace(t,path)
def run(path,max_chunks=None):
 p=pathlib.Path(path);state=json.loads(p.read_text()) if p.exists() else {'contract':CONTRACT,'scenarios':{},'synthetic_only':True};assert state['contract']==CONTRACT
 done=0
 for s in SCENARIOS:
  rec=state['scenarios'].setdefault(s['id'],{'chunks':[],'status':'pending'});offset=0
  for block in rec['chunks']:
   assert block['offset']==offset and block['receipt']==digest([CONTRACT,s['id'],offset,block['result']]);offset+=block['result']['replicates']
  while offset<TOTAL:
   if max_chunks is not None and done>=max_chunks:return state
   out=simulate(s,offset,min(CHUNK,TOTAL-offset));rec['chunks'].append({'offset':offset,'result':out,'receipt':digest([CONTRACT,s['id'],offset,out])});offset+=out['replicates'];done+=1;rec['status']='complete' if offset==TOTAL else 'running';atomic(p,state)
  rec['status']='complete';rec['summary']={k:sum(c['result'][k] for c in rec['chunks']) for k in FIELDS};atomic(p,state)
 return state
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--state',required=True);a.add_argument('--max-chunks',type=int);v=a.parse_args();s=run(v.state,v.max_chunks);print(json.dumps({'contract':CONTRACT,'synthetic_only':True,'scenarios':{k:{'status':v['status'],'chunks':len(v['chunks']),'summary':v.get('summary')} for k,v in s['scenarios'].items()}},sort_keys=True))
